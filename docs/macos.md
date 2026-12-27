# Quantum Swarm on macOS

The maintained v4 runtime is a native, pure-Python CLI, not a graphical macOS application. It requires Python 3.11 or later and runs without a GPU, Xcode IDE, Qiskit, or a paid AI account. CI targets macOS 15 on both Apple Silicon (arm64) and Intel (x86_64) with Python 3.11 and 3.12. Older macOS versions may also work with a compatible Python installation, but are not part of the test matrix.

## 1. Install prerequisites

Open Terminal (Applications → Utilities → Terminal).

```sh
uname -m
python3 --version
git --version
```

Install a supported Python 3 release from [python.org](https://www.python.org/downloads/macos/) if Python is missing or older than 3.11. The macOS universal2 installer runs natively on both architectures. Alternatively, if you already use Homebrew, install a supported Python with `brew install python@3.12` and use `python3.12` in the commands below.

If Git is missing, run `xcode-select --install` and follow Apple's Command Line Tools installer prompts. No full Xcode installation is needed.

Check that Python is native to your Mac:

```sh
python3 -c 'import platform, sys; print(sys.version); print(platform.machine())'
```

An Apple Silicon Mac should normally report `arm64`; an Intel Mac should report `x86_64`. If an Apple Silicon Mac reports x86_64, check whether Terminal or your Python installation is running under Rosetta. Use native Python for this guide.

## 2. Download and install

```sh
git clone https://github.com/josephjilovec/quantum-swarm.git
cd quantum-swarm
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
quantum-swarm --version
```

This creates an isolated environment in the checkout. The initial installation may download Python build tools; runtime has no third-party dependencies. Do not use sudo or install into Apple's system Python.

If command-line scripts are not on PATH, activate the environment as shown above or invoke `.venv/bin/quantum-swarm` by its full path.

## 3. Verify the keyless functionality

```sh
quantum-swarm demo
quantum-swarm quantum-demo
quantum-swarm audit .
```

The first command should report `proposal_ready` and candidate `abs(a - b)`. Check the generated `runs/<run-id>/report.json`. The second runs an educational two-qubit classical CPU simulation. The audit is read-only.

Run a task with the included example:

```sh
quantum-swarm run examples/absolute-difference.json --output "$HOME/Quantum Swarm Runs"
```

The output directory is created automatically; quotation marks support macOS paths containing spaces. Model-generated candidates are bounded expressions, not arbitrary executable Python. Proposals are saved for review, not deployed.

## 4. Optional local or hosted AI

Scripted mode needs no model. If you want local AI, install [Ollama](https://ollama.com/) using its macOS instructions, start it, and obtain a model compatible with your machine's memory and OS. Use the model ID shown by `ollama list`:

```sh
ollama list
quantum-swarm run examples/absolute-difference.json --provider ollama --model YOUR_LOCAL_MODEL
```

Replace YOUR_LOCAL_MODEL with an installed model ID. Ollama support depends on Ollama's own macOS requirements; no model acceleration or performance is guaranteed. For optional cloud Groq setup, see the [README](../README.md#optional-ai-generation). Never put secrets in task files.

## 5. Troubleshooting and developer verification

- **Python not found / wrong version:** reopen Terminal after installing Python and confirm `python3 --version`; use the versioned command if necessary.
- **Externally managed environment:** create and activate the local virtual environment as above. Do not bypass package-management protections.
- **Wrong architecture:** use a native interpreter and create a new virtual environment; an existing venv cannot be converted between architectures.
- **TLS certificate failure in cloud mode:** if using the python.org installer, follow its supplied certificate installation instructions; do not disable certificate verification.
- **Permission error:** clone into a directory you own and choose a writable output folder.
- **Offline/restricted network:** run directly from the checkout with `python3 -m quantum_swarm demo` or `python3 -m quantum_swarm quantum-demo`; installing the package and optional AI may need network access.

To run the regression tests and clean wheel smoke checks:

```sh
python -m pip install -e ".[test]"
python -m pytest
python scripts/verify_wheel.py
```

The GitHub Actions workflow explicitly tests Intel and Apple Silicon runners; [check the current CI results](https://github.com/josephjilovec/quantum-swarm/actions). Live external provider connectivity and older macOS versions are outside the offline CI scope. The existing repository license still applies.
