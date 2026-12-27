"""Bounded proposal/verification/testing/selection workflow with persistent evidence."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
import time
import uuid

from .expression import Expression, ExpressionError
from .providers import Provider, ProviderError
from .task import Case, Task


@dataclass(frozen=True)
class TestResult:
    passed: int
    total: int
    failures: list[dict]


class Tester:
    """Execute only a verified expression against independent trusted cases."""
    @staticmethod
    def check(expression: Expression, cases: tuple[Case, ...]) -> TestResult:
        passed = 0
        failures: list[dict] = []
        for case in cases:
            try:
                result = expression.evaluate(case.inputs)
                if type(result) is type(case.expected) and result == case.expected:
                    passed += 1
                    continue
                failure = {"actual": result}
            except ExpressionError as exc:
                failure = {"error": str(exc)}
            if len(failures) < 5:
                failures.append({"inputs": dict(case.inputs), "expected": case.expected, **failure})
        return TestResult(passed, len(cases), failures)


class Verifier:
    @staticmethod
    def verify(source: str, task: Task) -> Expression:
        return Expression.parse(source, task.variables)


class Optimizer:
    """Correctness is a hard gate; lower AST complexity is the ranking metric."""
    @staticmethod
    def better(new: dict, best: dict | None) -> bool:
        return new["verified"] and (best is None or new["complexity"] < best["complexity"])


def assessment(source: str, task: Task) -> dict:
    try:
        expression = Verifier.verify(source, task)
    except ExpressionError as exc:
        return {"candidate": source, "verified": False, "status": "rejected", "reason": str(exc)}
    train = Tester.check(expression, task.training)
    validation = Tester.check(expression, task.validation)
    passed = train.passed == train.total and validation.passed == validation.total
    return {
        "candidate": expression.source, "complexity": expression.complexity,
        "training": asdict(train),
        # Hold-out inputs and expected outputs never enter provider feedback or report.
        "validation": {"passed": validation.passed, "total": validation.total},
        "verified": passed,
        "status": "verified" if passed else "test_failed",
    }


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path: Path, value: dict) -> None:
    """Write a complete checkpoint or retain previous checkpoint on failure."""
    fd, temp_name = tempfile.mkstemp(prefix=".report-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=True, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    finally:
        Path(temp_name).unlink(missing_ok=True)


def load_resume(path: Path, task: Task) -> tuple[str | None, int]:
    """Recheck the previous proposed candidate; do not trust recorded test results."""
    with path.open("rb") as handle:
        data = handle.read(512 * 1024 + 1)
    if len(data) > 512 * 1024:
        raise ValueError("Resume report exceeds size limit")
    report = json.loads(data)
    if not isinstance(report, dict) or report.get("task_sha256") != task.digest:
        raise ValueError("Resume report belongs to a different task")
    candidate = report.get("best_candidate")
    if candidate is not None:
        if not isinstance(candidate, str) or len(candidate) > 512:
            raise ValueError("Resume candidate is invalid")
        checked = assessment(candidate, task)
        if not checked["verified"]:
            raise ValueError("Resume candidate no longer passes independent verification")
    count = report.get("next_scripted_index", 1)
    if type(count) is not int or not 1 <= count <= 21:
        raise ValueError("Resume report has invalid iteration position")
    return candidate, count


class Swarm:
    """Single-process coordinator. No shell, installation, deployment or source writes."""
    def __init__(self, task: Task, provider: Provider, output: Path,
                 iterations: int = 5, seconds: float = 60, stall_limit: int = 5):
        if not 1 <= iterations <= 20 or not 1 <= seconds <= 300 or not 1 <= stall_limit <= 20:
            raise ValueError("Run budgets out of range")
        self.task, self.provider = task, provider
        self.iterations, self.seconds, self.stall_limit = iterations, seconds, stall_limit
        self.output = output

    def run(self, resume: Path | None = None) -> tuple[Path, dict]:
        task = self.task
        baseline = assessment(task.baseline, task)
        best = baseline if baseline["verified"] else None
        start_index = 1
        if resume:
            candidate, start_index = load_resume(resume, task)
            if candidate:
                old = assessment(candidate, task)
                if Optimizer.better(old, best):
                    best = old
        if self.provider.name != "scripted":
            start_index = 1
        run_id = uuid.uuid4().hex
        run_dir = self.output / run_id
        run_dir.mkdir(parents=True, exist_ok=False)
        report_path = run_dir / "report.json"
        report = {
            "schema_version": 1, "run_id": run_id, "task": task.name,
            "task_sha256": task.digest, "provider": self.provider.name,
            "mode": "review_only", "status": "running", "started_at": _now(),
            "budgets": {"iterations": self.iterations, "seconds": self.seconds,
                        "stall_limit": self.stall_limit},
            "baseline": baseline, "attempts": [], "best_candidate": best["candidate"] if best else None,
            "best_complexity": best["complexity"] if best else None,
            "next_scripted_index": start_index if self.provider.name == "scripted" else 1,
            "resumed": resume is not None, "deployment": "not_performed",
        }
        atomic_json(report_path, report)
        seen = {baseline.get("candidate")}
        if best:
            seen.add(best["candidate"])
        feedback: list[dict] = []
        deadline = time.monotonic() + self.seconds
        stall = 0
        provider_errors = 0
        stop_reason = "iteration_budget"
        try:
            for offset in range(self.iterations):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    stop_reason = "time_budget"
                    break
                if stall >= self.stall_limit:
                    stop_reason = "stall_limit"
                    break
                position = start_index + offset
                record: dict
                permanent_provider_error = False
                try:
                    source = self.provider.propose(task, feedback, position, remaining)
                except ProviderError as exc:
                    record = {"status": "provider_error", "reason": str(exc), "retryable": exc.retryable}
                    provider_errors += 1
                    permanent_provider_error = not exc.retryable
                    stall += 1
                else:
                    if source is None:
                        stop_reason = "candidate_source_exhausted"
                        break
                    if not isinstance(source, str) or len(source) > 512:
                        record = {"status": "rejected", "reason": "Candidate is not bounded text"}
                        stall += 1
                    else:
                        record = assessment(source, task)
                        canonical = record["candidate"]
                        if canonical in seen:
                            record = {"candidate": canonical, "status": "duplicate", "selected": False}
                            stall += 1
                        else:
                            seen.add(canonical)
                            selected = Optimizer.better(record, best)
                            record["selected"] = selected
                            if selected:
                                best = record
                                stall = 0
                            else:
                                stall += 1
                            # No validation results or other held-out information in model context.
                            if "training" in record:
                                feedback.append({"candidate": canonical, "training": record["training"],
                                                 "complexity": record["complexity"]})
                            elif record["status"] == "rejected":
                                feedback.append({"candidate": canonical, "reason": record["reason"]})
                record["iteration"] = position
                record["recorded_at"] = _now()
                report["attempts"].append(record)
                report["best_candidate"] = best["candidate"] if best else None
                report["best_complexity"] = best["complexity"] if best else None
                if self.provider.name == "scripted":
                    report["next_scripted_index"] = min(position + 1, 21)
                atomic_json(report_path, report)
                if permanent_provider_error:
                    stop_reason = "provider_error"
                    break
                if record["status"] == "provider_error" and stall < self.stall_limit:
                    delay = min(0.25 * 2 ** min(stall - 1, 3), max(0, deadline - time.monotonic()))
                    time.sleep(delay)
        except KeyboardInterrupt:
            stop_reason = "interrupted"
        except Exception:
            # Keep last completed checkpoint, with honest terminal status.
            report["status"] = "error"
            report["stop_reason"] = "unexpected_error"
            report["finished_at"] = _now()
            atomic_json(report_path, report)
            raise
        improved = best is not None and (not baseline["verified"] or best["complexity"] < baseline["complexity"])
        if stop_reason == "interrupted":
            status = "interrupted"
        elif provider_errors and provider_errors == len(report["attempts"]):
            status = "provider_unavailable"
        elif improved:
            status = "proposal_ready"
        elif best is not None:
            status = "no_improvement"
        else:
            status = "no_verified_candidate"
        report.update({"status": status, "stop_reason": stop_reason, "finished_at": _now(),
                       "improved": improved, "best_candidate": best["candidate"] if best else None,
                       "best_complexity": best["complexity"] if best else None})
        atomic_json(report_path, report)
        if improved:
            (run_dir / "candidate.txt").write_text(best["candidate"] + "\n", encoding="utf-8")
        return report_path, report
