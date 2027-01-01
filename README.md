# Quantum Swarm

**v4.0.1 — bounded, review-first self-improvement framework**

Quantum Swarm iterates over candidate implementations, independently verifies them against a fixed test contract, selects a better verified candidate, and saves a local evidence trail. The supported runtime is a practical foundation for supervised autonomous development rather than a claim of unrestricted self-modification.

| Stage | Role |
| --- | --- |
| Coordinator | Owns finite iteration/time/stall budgets and durable checkpoints |
| Generator | Scripted offline candidates or explicitly selected Groq/Ollama model |
| Verifier | Parses a constrained integer/boolean expression language |
| Tester | Checks expected outcomes against training and held-out validation cases |
| Optimizer | Accepts only fully passing candidates that improve deterministic AST complexity, or correct a failing baseline |
| Evidence | Writes a JSON report and a non-executable candidate text file for review |

No arbitrary generated Python is executed. There is **no automatic deployment, package installation, privilege escalation, background persistence, replication, deception, or source-tree self-modification**. This design prioritizes trustworthy progress and the operator's control.

## Quick start (Windows, macOS, Linux)

Prerequisites: Python 3.11+ and Git. On macOS, follow the [native Intel and Apple Silicon installation guide](docs/macos.md) for the exact Terminal commands and troubleshooting. The supported runtime uses only the Python standard library. No cloud account, GPU or quantum hardware is required.

This repository is public for viewing but retains its existing proprietary LICENSE. Use, modification, or redistribution by others requires the copyright owner's permission. These instructions are for authorized users.

```sh
git clone https://github.com/josephjilovec/quantum-swarm.git
cd quantum-swarm
python -m venv .venv
```

Activate the virtual environment: Windows PowerShell `.venv\Scripts\Activate.ps1`; macOS/Linux `source .venv/bin/activate`. From the repository directory:

```sh
python -m pip install -e .
quantum-swarm demo
quantum-swarm quantum-demo
```

Alternatively, without installing the package, run `python -m quantum_swarm demo` or `python main.py demo` from the repository root.

The demo uses a real evaluator and a deterministic scripted candidate list (not an AI model). The baseline calculates absolute difference; an incorrect candidate fails, and the optimizer selects `abs(a - b)` as a simpler fully verified proposal. Inspect `runs/<run-id>/report.json` and `candidate.txt`. Each run has its own directory. The quantum demo is a real two-qubit, one-layer QAOA statevector calculation on the CPU for a toy Max-Cut problem; it is educational, not hardware execution, an improvement metric, or evidence of quantum advantage.

## Run your own task

Start with [examples/absolute-difference.json](examples/absolute-difference.json):

```sh
quantum-swarm run examples/absolute-difference.json --iterations 5 --seconds 60
```

Task fields:
- `name`, `description`: short task name and specification.
- `variables`: one to eight distinct, non-reserved identifiers.
- `baseline`: existing single expression.
- `training`, `validation`: each contains 1–200 cases of `{"inputs": {...}, "expected": ...}`. All input combinations must be distinct across both sets. Expected outputs are integers or booleans. Test edge cases, negative inputs and failure modes.
- `candidates`: up to 20 proposed expressions for scripted mode.

Supported syntax: bounded integers and booleans, input variables, `+ - * // %`, comparisons, `and/or/not`, conditional expressions, `abs`, `min`, and `max`. Inputs are bounded to absolute value 1 billion; intermediates and results to 1 trillion. A candidate may have at most 512 characters, 64 expression nodes, and depth 12. No imports, attributes, indexing, loops, strings, file operations, or arbitrary function calls. Arithmetic requires integer values; conditions require booleans. A division-by-zero or out-of-bounds result fails verification on that test case.

The optimizer minimizes expression-node count among candidates that pass **every** case, including held-out cases; it does not claim lower wall-clock latency or formal equivalence. A test failure never becomes a deployable result. Held-out values are not included in model prompts or failure details. Results depend on the quality of your independent tests.

### Optional AI generation

Explicitly choose a provider and a model ID that you have access to. No automatic fallback sends local data to a cloud provider.

**Ollama (local):** install Ollama from https://ollama.com/, manually obtain a model, and start its server on loopback port 11434. Use your installed model ID:

```sh
ollama list
quantum-swarm run examples/absolute-difference.json --provider ollama --model YOUR_LOCAL_MODEL
```

**Groq (cloud):** set your own `GROQ_API_KEY` as an environment variable (do not commit keys); select an available model in your Groq account. PowerShell: `$env:GROQ_API_KEY = "YOUR_KEY"`; bash: `export GROQ_API_KEY="YOUR_KEY"`.

```sh
quantum-swarm run examples/absolute-difference.json --provider groq --model YOUR_GROQ_MODEL
```

Groq mode sends only the task description, variables, baseline, public training cases and recent training feedback to the fixed provider endpoint. Do not place secrets or confidential data in those fields. Provider errors are reported rather than faked. No provider credentials are needed or read in scripted mode. Provider requests are bounded to a 30-second socket timeout, a 64 KiB response and 300 output tokens; the run time budget is checked between requests (not a hard network deadline). Live provider account/model availability is not part of offline tests.

### Recovery and verification

`--iterations` allows 1–20 attempts; `--seconds` allows 1–300 seconds; `--stall-limit` allows 1–20 consecutive non-improving attempts. Defaults: 5, 60 and 5. Press Ctrl+C to stop, without automatic restart. Checkpoints are atomically replaced after each completed attempt.

Resume on the identical task using a prior report:

```sh
quantum-swarm run examples/absolute-difference.json --resume runs/RUN_ID/report.json
```

The previous selected candidate is re-verified; a new run directory is created. A scripted run resumes at its next candidate position. Provider runs begin a new bounded sequence; they do not replay private held-out results or previous provider context. The report's SHA-256 binds it to the identical task, but is not a digital signature. Reports and proposed expressions are evidence for manual review, not installation instructions or execution authority.

## Inspect actual code

```sh
quantum-swarm audit .
quantum-swarm review-source path/to/original.py path/to/proposed.py
```

Audit is a read-only static scan for syntax issues, long functions, bare exception handlers and missing module docstrings. It does not import source files. Source review checks two explicitly supplied UTF-8 Python files (up to 64 KiB each), produces a report and a neutral-path unified diff, and never executes or applies the proposed code. Syntax validity is not an assurance of safety or correctness; a real application needs independently reviewed tests in an isolated environment.

## Developer checks

```sh
python -m pip install -e ".[test]"
python -m pytest
python validate_system.py
quantum-swarm demo
quantum-swarm quantum-demo
```

GitHub Actions installs the maintained package and runs tests plus CLI smoke checks across Linux, Windows, macOS 15 (Apple Silicon/arm64), and macOS 15 (Intel/x86_64), on Python 3.11 and 3.12. Each job also builds a wheel, installs it in a separate virtual environment and runs the installed CLI from outside the checkout, including paths with spaces. The macOS jobs assert the native Python architecture. Tests include the expression boundary, independent case evaluation, candidate selection, checkpoint recovery, mocked provider transport, quantum simulation, audit and source review. Existing message protocol and state persistence tests are also maintained.

## Historical modules

The older `agents/`, `core/`, `security/`, `quantum/`, `verification/` and v3 documents are retained for historical context. They are **not loaded by the v4 CLI or packaged into the maintained install** (except the historical protocol and state persistence are exercised by repository tests). The v3 configuration files are not used. The old host subprocess executor is disabled: a temporary directory and timeout alone are not a sandbox. Historical Qiskit APIs, self-provisioning, daemon recovery, formal verification and cloud orchestration are not validated. The default entry point no longer activates untrusted execution or security prototypes.

The current scope is deliberately narrow: safe numerical/boolean code proposals, transparent source review, and validation evidence. It is not an unrestricted autonomous software engineer.

## License

See [LICENSE](LICENSE). No license change was made in v4.

### Reproducible held-out verification benchmark

```sh
python -m quantum_swarm.benchmark --seed 20270101
```

The synthetic benchmark exercises the actual bounded evaluator and scripted
candidate selection for two scalar arithmetic tasks. Each task has four
training inputs and 64 distinct held-out inputs, including signed/boundary
examples. Expected values are calculated independently by trusted Python
arithmetic. The first candidate for each task intentionally fits all training
cases but fails some held-out cases.

At seed 20270101 the local results were:

| Task | Overfitted candidate train | Overfitted candidate held-out | Selected proposal held-out | Baseline → selected node count |
| --- | ---: | ---: | ---: | ---: |
| Absolute difference | 4/4 | 36/64 | 64/64 | 10 → 4 |
| Nonnegative clamp | 4/4 | 29/64 | 64/64 | 6 → 3 |

The report contains task fingerprints, selected expression, node counts,
and aggregate pass counts. It omits held-out values, run UUIDs, timestamps and
local paths for reproducible comparison, validates that the saved evidence
matches the coordinator's return value, and confirms no deployment occurred.

This is a finite synthetic check of the hold-out gate and ranking invariant,
not mathematical proof of equivalence, a general-purpose code benchmark,
an AI-model evaluation, a latency claim or evidence of quantum advantage.
The benchmark uses only the offline scripted provider and review-only
expression interpreter; no external account, generated source execution,
hardware, or deployment occurs.
