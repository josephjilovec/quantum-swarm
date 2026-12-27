"""Build and test the installed CLI in a separate environment and working directory."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def run(*args: str | Path, cwd: Path) -> str:
    result = subprocess.run(
        [str(arg) for arg in args],
        cwd=cwd,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        timeout=180,
    )
    return result.stdout


def main() -> None:
    repo = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="quantum swarm ") as directory:
        root = Path(directory)
        wheels = root / "wheel artifacts"
        env = root / "clean environment"
        work = root / "independent working directory"
        wheels.mkdir()
        work.mkdir()

        run(sys.executable, "-m", "pip", "wheel", "--no-deps", "--wheel-dir", wheels, ".", cwd=repo)
        packages = list(wheels.glob("quantum_swarm-*-py3-none-any.whl"))
        if len(packages) != 1:
            raise RuntimeError(f"Expected one pure-Python wheel; found {packages}")
        run(sys.executable, "-m", "venv", env, cwd=work)
        bin_dir = env / ("Scripts" if sys.platform == "win32" else "bin")
        python = bin_dir / ("python.exe" if sys.platform == "win32" else "python")
        cli = bin_dir / ("quantum-swarm.exe" if sys.platform == "win32" else "quantum-swarm")
        run(python, "-m", "pip", "install", "--no-index", "--no-deps", packages[0], cwd=work)
        version = run(cli, "--version", cwd=work).strip()
        if version != packages[0].name.split("-")[1]:
            raise RuntimeError(f"Unexpected installed version: {version}")

        output = work / "output with spaces"
        demo = json.loads(run(cli, "demo", "--output", output, cwd=work))
        report = json.loads(Path(demo["report"]).read_text(encoding="utf-8"))
        if report["status"] != "proposal_ready" or report["best_candidate"] != "abs(a - b)":
            raise RuntimeError("Installed demo did not produce the verified improvement.")
        if report["deployment"] != "not_performed":
            raise RuntimeError("Unexpected deployment action.")

        task = work / "custom task.json"
        shutil.copyfile(repo / "examples" / "absolute-difference.json", task)
        result = json.loads(run(cli, "run", task, "--output", output, cwd=work))
        if result["status"] != "proposal_ready" or result["candidate"] != "abs(a - b)":
            raise RuntimeError("Installed custom task failed.")
        quantum = json.loads(run(cli, "quantum-demo", cwd=work))
        if abs(quantum["expected_cut"] - 1.0) > 1e-12:
            raise RuntimeError("Installed quantum demo failed.")
        print(f"Verified clean quantum-swarm {version} wheel: demo, custom task, quantum demo.")


if __name__ == "__main__":
    main()
