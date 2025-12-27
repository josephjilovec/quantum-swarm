# Quantum-Orchestrated Self-Evolving Swarm System

A recursive self-improvement framework where AI agents generate, verify, optimize, and deploy code with **ZERO human intervention**.

**Version 3.0** - Total System Autonomy: Perpetual Loop, Self-Healing, Self-Provisioning, Hardware Watchdog, and Self-Discovery.

## Vision

This system implements a multi-agent autonomous development environment where specialized AI agents collaborate to continuously improve the system itself. The architecture combines:

- **Multi-Agent Architecture**: Specialized agents for generation, verification, optimization, testing, and self-provisioning
- **Perpetual Loop (Daemon Mode)**: Runs 24/7 with automatic crash recovery and restart
- **Self-Healing**: Global try-except blocks log crashes to `failure_log.json` and automatically restart
- **Self-Provisioning**: InstallerAgent automatically installs missing dependencies (pip, ollama models)
- **Self-Discovery Mode**: System audits itself for code smells, bottlenecks, and documentation gaps
- **Hardware Watchdog**: Monitors CPU/GPU temperatures and enforces automatic cooldowns
- **Multi-LLM Support**: Groq (fast cloud) and Ollama (local processing) with automatic rate-limit switching
- **Real Static Analysis**: Ruff, Mypy, and Pylint for actual code verification (no mocks)
- **Sandboxed Execution**: Isolated code testing with timeout protection
- **Advanced Lessons Learned**: Success Memory (Gold Standards) + Context Pruning (LLM summarization)
- **Quantum-Inspired Optimization**: QAOA (Quantum Approximate Optimization Algorithm) for finding optimal code structures
- **Hardware Detection**: Automatic CUDA/GPU detection for accelerated processing

## Architecture Overview

```
quantum-swarm/
├── core/                    # Core system components
│   ├── llm_client.py        # Multi-LLM client (Groq/Ollama) with auto-switching
│   ├── memory.py            # V3: Lessons learned + Success Memory + Context Pruning
│   └── hardware_manager.py  # V3: CUDA/GPU detection + Temperature Watchdog
├── agents/                  # Autonomous agent implementations
│   ├── meta_agent.py        # V3: Master orchestrator + Self-Discovery mode
│   ├── generator_agent.py # Code generation (uses LLMClient)
│   ├── verifier_agent.py    # Static analysis (Ruff/Mypy/Pylint)
│   ├── optimizer_agent.py   # Performance optimization
│   ├── tester_agent.py      # Sandboxed code execution
│   └── installer_agent.py   # V3: Self-provisioning (pip install, ollama pull)
├── quantum/                 # Quantum optimization algorithms
│   ├── qaoa_optimizer.py    # QAOA implementation
│   └── circuit_builder.py   # Quantum circuit construction
├── memory/                  # State persistence and history
│   ├── state_manager.py     # System state management
│   └── failure_log.json     # Lessons learned storage
├── verification/            # Formal verification layer
├── tests/                   # Comprehensive test suite
├── docs/                    # System documentation
└── config/                  # Configuration files
    └── agent_config.yaml    # Agent configuration
```

## Key Components

### Agents

1. **Meta-Controller Agent**: V3: Master orchestrator with Self-Discovery mode that performs system audits (code smells, bottlenecks, documentation gaps) when no specific task is assigned
2. **Generator Agent**: Uses multi-LLM client (Groq/Ollama) to generate new code based on specifications, with lessons learned context injection and Gold Standard patterns
3. **Verifier Agent**: Real static analysis using Ruff (syntax/style), Mypy (type checking), and Pylint (logic errors) - no mocks
4. **Optimizer Agent**: Applies quantum-inspired optimization to improve performance (MVP: mock implementation)
5. **Tester Agent**: Sandboxed code execution in isolated temporary directories with timeout protection and telemetry capture
6. **Installer Agent** (V3): Self-provisioning agent that automatically installs missing dependencies (pip packages, ollama models) and checks environment

### V3 Enhancements (Total System Autonomy)

#### Perpetual Loop (Daemon Mode)
- **24/7 Operation**: System runs indefinitely until manually stopped
- **Self-Healing**: Global try-except blocks catch all crashes, log to `failure_log.json`, and automatically restart
- **Crash Recovery**: Up to 100 automatic restarts with exponential backoff
- **Task Auto-Restart**: Individual agent tasks are automatically restarted if they crash

#### Self-Discovery Mode
- **System Audits**: Automatically performs comprehensive system audits when no specific task is assigned
- **Code Smell Detection**: Uses Ruff to find code quality issues
- **Performance Bottleneck Detection**: Analyzes agent task times and memory usage
- **Documentation Gap Detection**: Checks for missing docstrings and documentation

#### Self-Provisioning (InstallerAgent)
- **Automatic Dependency Installation**: Installs missing Python packages via pip
- **Ollama Model Management**: Automatically pulls missing Ollama models
- **Environment Checks**: Periodically verifies all required tools (ruff, mypy, pylint) are in PATH
- **Auto-Fix**: Fixes environment issues without human intervention

#### Hardware Watchdog
- **Temperature Monitoring**: Checks CPU and GPU temperatures every 30 seconds
- **Auto-Cooling**: Automatically injects sleep periods when temperatures exceed thresholds
- **Critical Protection**: Forces 60-second cooldown if temperatures reach critical levels
- **Resource Management**: Prevents hardware damage from overheating

#### Advanced Lessons Learned
- **Success Memory**: Records successful code patterns as "Gold Standards" for reuse
- **Context Pruning**: Uses LLM to summarize 10 old failures into 1 permanent lesson (saves tokens)
- **Pattern Reuse**: Generator automatically uses Gold Standard patterns when available
- **Permanent Lessons**: Summarized wisdom persists across sessions

### V2 Enhancements

#### Multi-LLM Protocol
- **Primary Provider (Groq)**: Fast cloud-based responses using Llama 3.1 70B or Mixtral models
- **Secondary Provider (Ollama)**: Local processing with Qwen 2.5 7B/8B for heavy thinking or offline use
- **Automatic Switching**: Based on `PROVIDER` environment variable or availability
- **OpenAI-Compatible**: Uses standard OpenAI client interface for compatibility

#### Anti-Hallucination Verifier
- **Real Static Analysis**: No mock implementations - actual tool execution
- **Ruff**: Fastest syntax and style checking
- **Mypy**: Type safety validation
- **Pylint**: Logic error detection (optional)
- **Trust Exit Codes**: Verification based on actual tool results, not LLM opinions
- **Detailed Error Reporting**: Line numbers and error descriptions captured

#### Sandboxed Tester
- **Isolated Execution**: Code runs in temporary directories that are automatically cleaned up
- **Timeout Protection**: Prevents infinite loops (default: 30 seconds)
- **Full Telemetry**: Captures stdout, stderr, and exit codes
- **Safe Execution**: No risk to host system

#### Lessons Learned Memory Loop
- **Failure Tracking**: Records code, error messages, attempt numbers, and component names
- **Context Injection**: Automatically prepends failure context to generation prompts
- **Prevents Repetition**: Tracks last 3 failures per component to avoid repeating mistakes
- **Persistent Storage**: Failure log saved to `memory/failure_log.json`

#### Hardware Detection
- **CUDA Detection**: Automatically detects NVIDIA GPU availability
- **GPU Acceleration**: Configures Ollama for GPU acceleration if CUDA available
- **Future-Proofing**: Prepared for quantum simulator integration (CUDA-Q)

### Communication Protocol

All agents communicate through a centralized `MessageBus` using structured messages with:
- Type-safe message types
- Correlation IDs for request tracking
- Priority queues for critical operations
- Full message history for debugging

### State Management

The system maintains persistent state including:
- Current system metrics
- Improvement history
- Agent status
- Active workflows
- Failure logs (lessons learned)

## Quick Start

### 1. Clone and Setup

```bash
cd C:\Users\realj\Desktop\quantum-swarm
```

### 2. Create Environment File

Create a `.env` file in the project root:

```bash
# LLM Provider Configuration
PROVIDER=groq

# Groq API Configuration (Primary - Fast Cloud)
GROQ_API_KEY=your_groq_api_key_here

# Ollama Configuration (Secondary - Local)
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_MODEL=qwen2.5:7b

# System Configuration
MAX_RETRIES=5
LOG_LEVEL=INFO
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

**Required static analysis tools:**
```bash
pip install ruff mypy pylint
```

### 4. (Optional) Setup Ollama

If you want to use Ollama for local processing:

```bash
# Install Ollama from https://ollama.ai
# Then pull the model:
ollama pull qwen2.5:7b
```

### 5. Run the System

```bash
python main.py
```

## Self-Improvement Process

The system operates in continuous improvement cycles:

1. **Analyze**: Meta-Controller identifies bottlenecks using system metrics
2. **Propose**: Generate detailed improvement specification (with failure context if retrying)
3. **Generate**: Generator Agent creates new code using Groq or Ollama
4. **Verify**: Verifier Agent runs real static analysis (Ruff, Mypy, Pylint)
5. **Optimize**: Optimizer Agent improves performance (MVP: mock)
6. **Test**: Tester Agent executes code in isolated sandbox
7. **Deploy**: If all checks pass, deploy the improvement
8. **Learn**: Record failures in lessons learned log
9. **Measure**: Update metrics and repeat

### Retry Logic

- **MAX_RETRIES**: Kill-switch prevents infinite loops (default: 5)
- **Failure Context**: Previous failures are injected into generation prompts
- **Exponential Backoff**: API calls use exponential backoff for rate limiting

## Safety Features

- **Real Static Analysis**: Ruff, Mypy, and Pylint (no mocks)
- **Sandboxed Execution**: Isolated code testing with automatic cleanup
- **Security Scanning**: Pattern detection for dangerous code
- **Type Checking**: Mypy type validation
- **Timeout Protection**: Prevents infinite loops and hangs
- **State Persistence**: Crash recovery with saved state
- **Failure Memory**: Lessons learned prevent repeating mistakes
- **Resource Limits**: CPU and memory constraints (configurable)

## Configuration

### Environment Variables

- `PROVIDER`: LLM provider (`groq` or `ollama`)
- `GROQ_API_KEY`: Groq API key for cloud processing
- `OLLAMA_BASE_URL`: Ollama server URL (default: `http://localhost:11434/v1`)
- `MAX_RETRIES`: Maximum retry attempts before stopping (default: 5)

### Agent Configuration

Edit `config/agent_config.yaml` to customize:
- Agent enable/disable
- Model selection
- Timeout values
- Static analysis tools
- Safety limits

## Documentation

- `docs/ARCHITECTURE.md`: Detailed system architecture
- `docs/AGENT_PROTOCOLS.md`: Agent communication protocols
- `docs/EVOLUTION_LOG.md`: Historical improvement log
- `V2_ENHANCEMENTS.md`: Complete V2 feature list
- `SETUP_V2.md`: Detailed setup instructions

## V3 vs V2 vs V1 Comparison

| Feature | V1 (MVP) | V2 (Enhanced) | V3 (Total Autonomy) |
|---------|----------|---------------|---------------------|
| LLM Provider | Claude only | Groq + Ollama | Groq + Ollama + Auto-switching |
| Verification | Mock | Real (Ruff/Mypy/Pylint) | Real (Ruff/Mypy/Pylint) |
| Testing | Mock | Sandboxed execution | Sandboxed execution |
| Failure Memory | None | Lessons Learned | Success Memory + Context Pruning |
| Hardware Detection | None | CUDA/GPU detection | CUDA/GPU + Temperature Watchdog |
| Self-Healing | None | Basic retry | Perpetual loop + Auto-restart |
| Self-Provisioning | None | None | InstallerAgent (auto-install) |
| Self-Discovery | None | None | System audits (code smells, bottlenecks) |
| Operation Mode | Manual | Manual | 24/7 Daemon (perpetual) |
| Cost | Paid API | Free tier (Groq) | Free tier (Groq) |
| Error Context | None | Failure context | Failure + Success context |

## Troubleshooting

### "GROQ_API_KEY not found"
- Ensure `.env` file exists in project root
- Check that `GROQ_API_KEY` is set correctly

### "Ruff/Mypy not found"
- Install: `pip install ruff mypy`
- Or disable in `config/agent_config.yaml`

### "Ollama connection failed"
- Ensure Ollama is running: `ollama serve`
- Check `OLLAMA_BASE_URL` in `.env`

### "CUDA not detected"
- Normal if no NVIDIA GPU
- System will use CPU (works but slower)

## Future Enhancements

- [ ] Real quantum hardware integration (CUDA-Q)
- [ ] Advanced pattern recognition
- [ ] Meta-learning layer
- [ ] Semantic code understanding
- [ ] Production hardening (advanced sandboxing, resource limits)
- [ ] Real optimizer implementation (beyond MVP mock)

## License

**PROPRIETARY SOFTWARE - ALL RIGHTS RESERVED**

Copyright (c) 2025 Joseph Jilovec. All Rights Reserved.

This software is proprietary and confidential. No license is granted to use, copy, modify, or distribute this software without explicit written permission from the copyright owner.

**RESTRICTIONS:**
- Copying, reproduction, or duplication is prohibited
- Modification or creation of derivative works is prohibited
- Distribution or transfer to third parties is prohibited
- Reverse engineering or decompiling is prohibited
- Commercial use without permission is prohibited

For licensing inquiries, please contact the repository owner.

See [LICENSE](LICENSE) file for full terms and conditions.

## V3 Autonomous Operation

The system is now designed to run **24/7 with zero human intervention**:

1. **Start Once**: Run `python main.py` and the system will:
   - Initialize all agents
   - Check and install missing dependencies
   - Begin perpetual self-improvement loop
   - Automatically recover from crashes
   - Monitor hardware temperatures
   - Perform system audits when idle

2. **Self-Management**: The system will:
   - Install missing packages automatically
   - Pull missing Ollama models
   - Restart crashed agents
   - Cool down if hardware overheats
   - Audit itself for improvements
   - Learn from both failures and successes

3. **Stop Safely**: Press Ctrl+C for graceful shutdown:
   - All state is saved
   - Failure logs are persisted
   - Success patterns are stored
   - System can resume from saved state

---

**Status**: ✅ **V3.0 COMPLETE** - Total System Autonomy achieved. System can run 24/7 with zero human intervention.


