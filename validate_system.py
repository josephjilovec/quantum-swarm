"""Run the safe keyless example as a local smoke check."""
import tempfile
from pathlib import Path

from quantum_swarm.cli import demo_task
from quantum_swarm.engine import Swarm
from quantum_swarm.providers import ScriptedProvider


def main() -> int:
    with tempfile.TemporaryDirectory() as directory:
        _, result = Swarm(demo_task(), ScriptedProvider(), Path(directory)).run()
        if result["status"] == "proposal_ready" and result["deployment"] == "not_performed":
            print("PASS: keyless workflow generated and independently verified a review-only candidate.")
            return 0
        print("FAIL: no verified improvement")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
