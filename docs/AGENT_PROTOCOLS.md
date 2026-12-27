> Historical v3 design notes. Not the maintained runtime or a verification report. See the current [README](https://github.com/josephjilovec/quantum-swarm#readme) for supported commands and limitations.

# Agent Communication Protocols

## Overview

This document describes the inter-agent communication protocol used in the Quantum-Orchestrated Self-Evolving Swarm System.

## Message Types

### Code Generation Messages

#### CODE_GENERATION_REQUEST
Sent by: Meta-Controller  
Received by: Generator Agent

**Payload:**
```json
{
  "specification": {
    "target_component": "string",
    "improvement_type": "optimization|enhancement|new_feature",
    "implementation_plan": "string",
    "requirements": {},
    "test_criteria": {}
  }
}
```

#### CODE_GENERATION_RESPONSE
Sent by: Generator Agent  
Received by: Meta-Controller

**Payload:**
```json
{
  "code": "string",
  "specification": {},
  "metadata": {
    "generation_time": "ISO timestamp",
    "code_length": 1234,
    "lines": 56
  }
}
```

### Verification Messages

#### VERIFICATION_REQUEST
Sent by: Meta-Controller  
Received by: Verifier Agent

**Payload:**
```json
{
  "code": "string",
  "specification": {}
}
```

#### VERIFICATION_RESPONSE
Sent by: Verifier Agent  
Received by: Meta-Controller

**Payload:**
```json
{
  "passed": true|false,
  "results": {
    "syntax": {"passed": true, "errors": []},
    "types": {"passed": true, "errors": []},
    "static_analysis": {"passed": true, "issues": []},
    "formal": {"passed": true, "proofs": []},
    "security": {"passed": true, "issues": []}
  },
  "code": "string",
  "feedback": "string|null"
}
```

### Optimization Messages

#### OPTIMIZATION_REQUEST
Sent by: Meta-Controller  
Received by: Optimizer Agent

**Payload:**
```json
{
  "code": "string",
  "specification": {}
}
```

#### OPTIMIZATION_RESPONSE
Sent by: Optimizer Agent  
Received by: Meta-Controller

**Payload:**
```json
{
  "original_code": "string",
  "optimized_code": "string",
  "metrics_before": {
    "execution_time": 0.123,
    "memory_peak": 1024,
    "memory_current": 512
  },
  "metrics_after": {
    "execution_time": 0.100,
    "memory_peak": 800,
    "memory_current": 400
  },
  "improvement_ratio": 0.15,
  "optimizations_applied": ["loop_optimization", "memory_optimization"]
}
```

### Testing Messages

#### TEST_REQUEST
Sent by: Meta-Controller  
Received by: Tester Agent

**Payload:**
```json
{
  "code": "string",
  "specification": {}
}
```

#### TEST_RESPONSE
Sent by: Tester Agent  
Received by: Meta-Controller

**Payload:**
```json
{
  "passed": true|false,
  "test_count": 10,
  "passed_count": 10,
  "failed_count": 0,
  "coverage": 0.95,
  "details": {
    "stdout": "string",
    "stderr": "string",
    "returncode": 0
  },
  "test_code": "string"
}
```

### System Messages

#### IMPROVEMENT_PROPOSAL
Sent by: Meta-Controller  
Received by: (internal use)

**Payload:**
```json
{
  "target_component": "string",
  "improvement_type": "string",
  "expected_metrics": {},
  "implementation_plan": "string",
  "test_criteria": {}
}
```

#### SYSTEM_STATE_UPDATE
Sent by: Any Agent  
Received by: Meta-Controller

**Payload:**
```json
{
  "agent": "string",
  "status": "idle|working|waiting|error",
  "current_task": "string|null",
  "metrics": {}
}
```

#### ERROR_REPORT
Sent by: Any Agent  
Received by: Meta-Controller

**Payload:**
```json
{
  "error": "string",
  "original_request": {},
  "agent": "string",
  "timestamp": "ISO timestamp"
}
```

#### CRITICAL_FAILURE
Sent by: Meta-Controller  
Received by: All Agents

**Payload:**
```json
{
  "reason": "string",
  "timestamp": "ISO timestamp"
}
```

## Message Priority Levels

1. **Priority 10**: Critical failures, system shutdown
2. **Priority 8-9**: Verification and security checks
3. **Priority 6-7**: Code generation, optimization, testing
4. **Priority 4-5**: Normal operations, state updates
5. **Priority 1-3**: Low-priority updates, metrics

## Correlation IDs

Every request message includes a `correlation_id` (UUID) that is used to:
- Track request-response pairs
- Debug message flows
- Recover from errors
- Generate execution traces

## Error Handling

### Retry Logic
- Generator and Tester agents implement exponential backoff for API calls
- Default: 3 retries with 2^attempt seconds delay

### Timeout Handling
- All agents have configurable timeouts for operations
- Default timeout: 60 seconds
- Timeout exceptions are caught and reported as ERROR_REPORT messages

### Failure Recovery
- Failed operations send ERROR_REPORT to Meta-Controller
- Meta-Controller can retry or abort the workflow
- State is saved after each iteration for crash recovery

## Message Bus Implementation

The MessageBus provides:
- Asynchronous message queues per agent
- Thread-safe message passing
- Message history (last 10,000 messages)
- Priority-based message ordering

## Best Practices

1. **Always include correlation_id** in request messages
2. **Set appropriate priority** for time-sensitive operations
3. **Include error details** in ERROR_REPORT messages
4. **Use structured payloads** (dicts, not strings)
5. **Handle timeouts gracefully** with fallback behavior
6. **Log important messages** for debugging

## Example Workflow

```
1. Meta-Controller sends CODE_GENERATION_REQUEST (correlation_id: "abc123")
2. Generator receives request, generates code
3. Generator sends CODE_GENERATION_RESPONSE (correlation_id: "abc123")
4. Meta-Controller matches response to request using correlation_id
5. Meta-Controller sends VERIFICATION_REQUEST (correlation_id: "def456")
6. Verifier receives request, verifies code
7. Verifier sends VERIFICATION_RESPONSE (correlation_id: "def456")
8. ... and so on
```


