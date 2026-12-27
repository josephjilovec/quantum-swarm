import json
import math
from pathlib import Path
import subprocess
import sys
import pytest

from quantum_swarm.audit import audit
from quantum_swarm.cli import demo_task
from quantum_swarm.engine import Swarm, assessment
from quantum_swarm.providers import ScriptedProvider, ProviderError
from quantum_swarm.quantum_demo import simulate
from quantum_swarm.review import review_source
from quantum_swarm.task import Task


def custom_task(**updates):
    data = {
        "name":"test", "description":"Return positive difference", "variables":["a","b"],
        "baseline":"a-b",
        "training":[{"inputs":{"a":1,"b":2},"expected":1}],
        "validation":[{"inputs":{"a":-3,"b":2},"expected":5}],
        "candidates":["abs(a-b)"]
    }
    data.update(updates)
    return Task.from_dict(data)


def test_demo_actual_improvement(tmp_path):
    path, report = Swarm(demo_task(), ScriptedProvider(), tmp_path).run()
    assert report["status"] == "proposal_ready"
    assert report["baseline"]["verified"]
    assert report["best_candidate"] == "abs(a - b)"
    assert report["best_complexity"] < report["baseline"]["complexity"]
    assert report["attempts"][0]["status"] == "test_failed"
    assert report["attempts"][0]["training"]["passed"] < 4
    assert report["attempts"][2]["validation"] == {"passed":4,"total":4}
    assert report["deployment"] == "not_performed"
    assert json.loads(path.read_text()) == report
    assert (path.parent / "candidate.txt").read_text().strip() == "abs(a - b)"
    assert not list(path.parent.glob("*.tmp"))


def test_fix_failing_baseline(tmp_path):
    _, report = Swarm(custom_task(), ScriptedProvider(), tmp_path).run()
    assert not report["baseline"]["verified"] and report["improved"]
    assert report["status"] == "proposal_ready"


def test_holdout_gate_and_no_false_pass(tmp_path):
    task = custom_task(candidates=["1", "a-b"])
    _, report = Swarm(task, ScriptedProvider(), tmp_path).run()
    assert report["attempts"][0]["training"]["passed"] == 1
    assert report["attempts"][0]["validation"]["passed"] == 0
    assert report["status"] == "no_verified_candidate"
    assert report["best_candidate"] is None


def test_strict_bool_vs_int(tmp_path):
    task = custom_task(baseline="True", candidates=["1"], training=[{"inputs":{"a":1,"b":2},"expected":True}],
                       validation=[{"inputs":{"a":2,"b":3},"expected":True}])
    assert not assessment("1", task)["verified"]


def test_same_candidate_keeps_baseline(tmp_path):
    _, report = Swarm(custom_task(baseline="abs(a-b)", candidates=["abs(b-a)", "abs(a-b)"]),
                      ScriptedProvider(), tmp_path).run()
    assert report["status"] == "no_improvement"
    assert report["best_candidate"] == "abs(a - b)"
    assert report["attempts"][1]["status"] == "duplicate"


def test_checkpoint_resume(tmp_path):
    task = demo_task()
    first, report = Swarm(task, ScriptedProvider(), tmp_path, iterations=2).run()
    assert report["next_scripted_index"] == 3
    second, recovered = Swarm(task, ScriptedProvider(), tmp_path, iterations=2).run(first)
    assert second != first and recovered["resumed"]
    assert recovered["attempts"][0]["iteration"] == 3
    assert recovered["best_candidate"] == "abs(a - b)"


def test_resume_tamper_rejects_bad_proposal(tmp_path):
    task = demo_task()
    first, report = Swarm(task, ScriptedProvider(), tmp_path).run()
    report["best_candidate"] = "0"
    first.write_text(json.dumps(report))
    with pytest.raises(ValueError, match="no longer passes"):
        Swarm(task, ScriptedProvider(), tmp_path).run(first)


def test_resume_wrong_task_rejected(tmp_path):
    first, _ = Swarm(demo_task(), ScriptedProvider(), tmp_path).run()
    with pytest.raises(ValueError, match="different task"):
        Swarm(custom_task(), ScriptedProvider(), tmp_path).run(first)


def test_interrupted_run_persists(tmp_path):
    class Interrupted:
        name = "test"
        def propose(self, task, feedback, iteration, timeout):
            raise KeyboardInterrupt()
    path, report = Swarm(demo_task(), Interrupted(), tmp_path).run()
    assert report["status"] == "interrupted"
    assert json.loads(path.read_text())["stop_reason"] == "interrupted"


def test_stall_budget_on_provider_errors(tmp_path):
    class Broken:
        name = "test"
        def propose(self, task, feedback, iteration, timeout):
            raise ProviderError("provider unavailable")
    _, report = Swarm(demo_task(), Broken(), tmp_path, iterations=10, stall_limit=2).run()
    assert len(report["attempts"]) == 2 and report["stop_reason"] == "stall_limit"
    assert all(a["status"] == "provider_error" for a in report["attempts"])


def test_feedback_contains_training_not_validation(tmp_path):
    class Fake:
        name = "fake"
        def propose(self, task, feedback, iteration, timeout):
            if iteration == 1:
                return "a-b"
            assert feedback[0]["training"]["failures"]
            assert "validation" not in feedback[0]
            return "abs(a-b)"
    _, report = Swarm(demo_task(), Fake(), tmp_path, iterations=2).run()
    assert report["status"] == "proposal_ready"


def test_invalid_task_rejected():
    with pytest.raises(ValueError, match="distinct"):
        custom_task(validation=[{"inputs":{"a":1,"b":2},"expected":1}])
    with pytest.raises(ValueError):
        custom_task(variables=["a","abs"])
    with pytest.raises(ValueError):
        custom_task(training=[])
    with pytest.raises(ValueError):
        custom_task(candidates=["x"*513])


def test_read_only_audit_and_source_review(tmp_path):
    original = tmp_path / "original.py"
    candidate = tmp_path / "candidate.py"
    marker = tmp_path / "executed"
    original.write_text("x = 1\n")
    candidate.write_text(f"from pathlib import Path\nPath({str(marker)!r}).write_text('bad')\n")
    (tmp_path / "broken.py").write_text("def nope(\n")
    result = audit(tmp_path)
    assert result["scanned_files"] == 3
    assert any(x["rule"] == "syntax" for x in result["findings"])
    path, report = review_source(original, candidate, tmp_path / "runs")
    assert report["status"] == "syntax_checked_not_executed"
    assert report["tests"] == "not_run"
    assert (path.parent / "proposal.patch").is_file()
    assert original.read_text() == "x = 1\n" and not marker.exists()
    candidate.write_text("return 1\n")
    path, report = review_source(original, candidate, tmp_path / "runs")
    assert report["status"] == "rejected"
    assert not (path.parent / "proposal.patch").exists()


def test_quantum_demo_statevector_normalized():
    result = simulate()
    assert math.isclose(sum(result["probabilities"].values()), 1, abs_tol=1e-12)
    assert math.isclose(result["expected_cut"], 1, abs_tol=1e-12)
    assert result["mode"] == "local_classical_statevector_simulation"


def test_cli_from_module(tmp_path):
    process = subprocess.run([sys.executable, "-m", "quantum_swarm", "demo", "--output", str(tmp_path)],
                             capture_output=True, text=True, timeout=15)
    assert process.returncode == 0, process.stderr
    assert json.loads(process.stdout)["status"] == "proposal_ready"


def test_nonretryable_provider_fails_truthfully(tmp_path):
    class Unauthorized:
        name = "test"
        def propose(self, task, feedback, iteration, timeout):
            raise ProviderError("unauthorized", retryable=False)
    _, report = Swarm(demo_task(), Unauthorized(), tmp_path, iterations=10).run()
    assert report["status"] == "provider_unavailable"
    assert report["stop_reason"] == "provider_error"
    assert len(report["attempts"]) == 1


def test_task_inputs_immutable():
    task = demo_task()
    with pytest.raises(TypeError):
        task.training[0].inputs["a"] = 100
