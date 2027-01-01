"""Regression checks for a seeded, provider-free finite hold-out benchmark."""
from quantum_swarm.benchmark import benchmark_tasks, run_benchmark


def test_synthetic_partitions_do_not_overlap():
    for task in benchmark_tasks(20270101):
        signatures = lambda cases: {tuple(sorted(case.inputs.items())) for case in cases}
        assert not signatures(task.training) & signatures(task.validation)
        assert len(task.training) == 4
        assert len(task.validation) == 64


def test_overfit_candidates_fail_holdout_and_actual_selection_improves():
    report = run_benchmark()
    assert report == run_benchmark()
    assert report["data"] == "synthetic_only" and report["provider"] == "scripted"
    for result in report["tasks"].values():
        overfit = result["attempts"][0]
        assert overfit["training"] == {"passed": 4, "total": 4}
        assert overfit["validation"]["passed"] < overfit["validation"]["total"]
        assert not overfit["selected"]
        assert overfit["status"] == "test_failed"
        assert result["status"] == "proposal_ready"
        assert result["best_complexity"] < result["baseline_complexity"]
        assert result["deployment"] == "not_performed"
        chosen = [attempt for attempt in result["attempts"] if attempt["selected"]]
        assert chosen[-1]["validation"] == {"passed": 64, "total": 64}
        assert set(chosen[-1]["validation"]) == {"passed", "total"}
