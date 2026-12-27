"""Command-line entry point for the maintained, bounded workflow."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys

from . import __version__
from .audit import audit
from .engine import Swarm
from .providers import ChatProvider, ScriptedProvider
from .quantum_demo import simulate
from .review import review_source
from .task import Task, load_task


def demo_task() -> Task:
    data = {
        "name": "absolute difference",
        "description": "Calculate the non-negative absolute difference of signed integers a and b.",
        "variables": ["a", "b"], "baseline": "a - b if a >= b else b - a",
        "training": [{"inputs":{"a":a,"b":b},"expected":abs(a-b)} for a,b in [(5,2),(2,5),(0,0),(-3,4)]],
        "validation": [{"inputs":{"a":a,"b":b},"expected":abs(a-b)} for a,b in [(-8,-3),(10,-10),(-10**9,10**9),(71,71)]],
        "candidates": ["a - b", "max(a, b) - min(a, b)", "abs(a - b)", "abs(b - a)"],
    }
    return Task.from_dict(data)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="quantum-swarm", description="Bounded, review-first candidate improvement")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("demo", "run"):
        command = sub.add_parser(name, help="Keyless example" if name == "demo" else "Evaluate a custom JSON task")
        if name == "run":
            command.add_argument("task", type=Path)
            command.add_argument("--provider", choices=("scripted","groq","ollama"), default="scripted")
            command.add_argument("--model", help="Explicit model ID for Groq or local Ollama")
        command.add_argument("--iterations", type=int, default=5)
        command.add_argument("--seconds", type=float, default=60)
        command.add_argument("--stall-limit", type=int, default=5)
        command.add_argument("--output", type=Path, default=Path("runs"))
        command.add_argument("--resume", type=Path, help="Prior report.json for the identical task")
    scan = sub.add_parser("audit", help="Read-only static scan of Python files")
    scan.add_argument("path", type=Path, nargs="?", default=Path("."))
    scan.add_argument("--max-files", type=int, default=250)
    review = sub.add_parser("review-source", help="Compare explicitly supplied Python files without executing them")
    review.add_argument("original", type=Path)
    review.add_argument("candidate", type=Path)
    review.add_argument("--output", type=Path, default=Path("runs"))
    sub.add_parser("quantum-demo", help="Two-qubit local statevector teaching example")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "audit":
            print(json.dumps(audit(args.path, args.max_files), indent=2))
            return 0
        if args.command == "review-source":
            path, report = review_source(args.original, args.candidate, args.output)
            print(json.dumps({"status": report["status"], "report": str(path),
                              "deployment": report["deployment"], "tests": report["tests"]}, indent=2))
            return 0 if report["candidate"]["syntax_valid"] else 1
        if args.command == "quantum-demo":
            print(json.dumps(simulate(), indent=2))
            return 0
        task = demo_task() if args.command == "demo" else load_task(args.task)
        provider = ScriptedProvider()
        if args.command == "run" and args.provider != "scripted":
            provider = ChatProvider(args.provider, args.model or "")
        path, report = Swarm(task, provider, args.output, args.iterations,
                             args.seconds, args.stall_limit).run(args.resume)
        print(json.dumps({"status":report["status"], "stop_reason":report["stop_reason"],
                          "candidate":report["best_candidate"], "report":str(path),
                          "deployment":report["deployment"]}, indent=2))
        if report["status"] == "interrupted":
            return 130
        return 1 if report["status"] in ("no_verified_candidate", "provider_unavailable") else 0
    except (ValueError, OSError, TypeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
