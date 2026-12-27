"""Read-only Python syntax and maintainability inspection, without importing code."""
from __future__ import annotations
import ast
import os
from pathlib import Path


def audit(root: Path, max_files: int = 250) -> dict:
    if not root.is_dir() or not 1 <= max_files <= 1000:
        raise ValueError("Provide a directory and limit of 1–1000 files")
    root = root.resolve()
    ignored = {"node_modules", "venv", "env", "__pycache__", "build", "dist", "logs",
               "secrets", "artifacts", "runs", "site-packages"}
    findings = []
    scanned = 0
    capped = False
    skipped = 0
    for directory, dirs, files in os.walk(root, followlinks=False):
        current = Path(directory)
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in ignored
                         and not (current / d).is_symlink())
        for name in sorted(files):
            path = current / name
            if not name.endswith(".py") or name.startswith(".") or path.is_symlink() or not path.is_file():
                continue
            if scanned >= max_files:
                capped = True
                break
            scanned += 1
            relative = path.relative_to(root).as_posix()
            try:
                with path.open("rb") as stream:
                    raw = stream.read(256 * 1024 + 1)
                if len(raw) > 256 * 1024:
                    skipped += 1
                    continue
                tree = ast.parse(raw, filename=relative)
            except (SyntaxError, UnicodeError, ValueError):
                findings.append({"file": relative, "severity": "error", "rule": "syntax"})
                continue
            except OSError:
                findings.append({"file": relative, "severity": "warning", "rule": "unreadable"})
                continue
            if ast.get_docstring(tree) is None:
                findings.append({"file": relative, "line": 1, "severity": "info", "rule": "missing_module_docstring"})
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if (node.end_lineno or node.lineno) - node.lineno + 1 > 100:
                        findings.append({"file": relative, "line": node.lineno, "severity": "warning", "rule": "long_function"})
                if isinstance(node, ast.ExceptHandler) and node.type is None:
                    findings.append({"file": relative, "line": node.lineno, "severity": "warning", "rule": "bare_except"})
        if capped:
            break
    return {"mode":"read_only_static_audit", "scanned_files": scanned, "skipped_large_files": skipped,
            "limit_reached": capped, "findings": findings[:1000], "findings_truncated": len(findings) > 1000}
