"""Compare explicitly supplied source files and emit a review-only unified diff."""
from __future__ import annotations
import ast
import difflib
import json
from pathlib import Path
import uuid

MAX_BYTES = 64 * 1024


def _source(path: Path) -> str:
    if not path.is_file() or path.is_symlink() or path.suffix.lower() != ".py":
        raise ValueError("Review inputs must be regular Python source files, not symlinks")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Review input exceeds 64 KiB")
    try:
        return raw.decode("utf-8")
    except UnicodeError as exc:
        raise ValueError("Review files must be UTF-8") from exc


def _inspect(source: str) -> dict:
    try:
        tree = ast.parse(source)
        # Compilation checks context errors, without executing the resulting bytecode.
        compile(tree, "<review-only>", "exec")
    except (SyntaxError, ValueError, RecursionError) as exc:
        return {"syntax_valid":False, "error":type(exc).__name__,
                "line":getattr(exc, "lineno", None)}
    nodes = list(ast.walk(tree))
    functions = [n for n in nodes if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    return {"syntax_valid":True, "ast_nodes":len(nodes), "function_count":len(functions),
            "long_functions":sum((n.end_lineno or n.lineno)-n.lineno+1 > 100 for n in functions),
            "bare_except":sum(isinstance(n, ast.ExceptHandler) and n.type is None for n in nodes)}


def review_source(original: Path, candidate: Path, output: Path) -> tuple[Path, dict]:
    """Both inputs are read-only; output is a new directory, never the repository file."""
    before, after = _source(original), _source(candidate)
    old = _inspect(before)
    new = _inspect(after)
    path = output / ("source-review-" + uuid.uuid4().hex)
    path.mkdir(parents=True, exist_ok=False)
    report = {"mode":"source_review", "status":"syntax_checked_not_executed" if new["syntax_valid"] else "rejected",
              "baseline":old, "candidate":new, "changed":before != after,
              "deployment":"not_performed", "tests":"not_run",
              "note":"Static syntax checks do not establish correctness or security. Review and test in an isolated environment."}
    if new["syntax_valid"] and before != after:
        diff = "".join(difflib.unified_diff(before.splitlines(keepends=True), after.splitlines(keepends=True),
                                            fromfile="a/source.py", tofile="b/source.py"))
        (path / "proposal.patch").write_text(diff, encoding="utf-8")
    (path / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return path / "report.json", report
