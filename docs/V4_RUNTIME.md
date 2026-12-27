# Maintained runtime and extension contract

`Task` is immutable at the dataclass boundary; its tests are supplied by the operator. A scripted provider is deterministic; an AI provider returns one candidate expression. Neither provider has tool access. The verifier uses an AST allowlist and the evaluator interprets bounded scalar operations rather than Python bytecode. The tester evaluates independent cases and compares both value and type. The optimizer only proposes a fully verified candidate if it corrects a failing baseline or uses fewer expression nodes.

An attempt's public training feedback can inform the next provider completion. Held-out cases and outcomes are not sent to the provider. Privately held-out aggregate counts are stored for human review. The coordinator owns the control flow and enforces finite budgets; a model cannot change it. Each run writes artifacts to its own output directory, not active runtime files. Resume rechecks the candidate against the exact task digest.

The source-review path is separate: two files are syntax-checked and diffed without executing either. Extending support to arbitrary software requires a genuine externally managed sandbox, independent behavioral tests, access controls, and explicit review/approval before source changes or deployment. A temporary directory alone is not sufficient.

The quantum example simulates a two-qubit Max-Cut statevector; this is not used to decide correctness or claim speedup.

Historical v3 modules are not imported by v4. The installed command uses only the standard library.
