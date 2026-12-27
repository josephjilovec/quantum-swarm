# Security and operational boundary

The files in this directory are historical experimental prototypes, not a security system certified for use. The maintained v4 CLI does not import or start these components. It does not conceal operations, resist administrator shutdown, replicate processes, bypass monitoring, or transmit emergency data.

The supported runtime is in `quantum_swarm/`:

- Candidate expressions are interpreted using explicit allowlisted arithmetic and boolean operations. They are never run as Python programs.
- Independent training and validation cases gate proposal selection.
- Runs use finite iteration, time and stall budgets. Interruptions leave durable local checkpoints; nothing restarts automatically.
- Reports and review proposals are local files. Deployment, dependency installation, credential discovery and source modification are not performed.
- Groq/Ollama are explicit optional candidate providers. No provider receives held-out cases or environment contents; only a configured Groq API key is sent to its fixed provider endpoint.

This is not an operating-system sandbox, a formal verification tool, or a comprehensive security guarantee. Do not use historical prototypes to execute model-produced programs, and review proposed source changes before using them. For supported commands and validation steps, see [README.md](../README.md).
