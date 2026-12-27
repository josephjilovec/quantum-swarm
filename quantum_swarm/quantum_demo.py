"""Two-qubit, one-layer QAOA Max-Cut statevector example, no hardware claims."""
import cmath
import math


def simulate(gamma: float = math.pi / 2, beta: float = -math.pi / 8) -> dict:
    """Simulate H^⊗2, cost phase, then independent X mixers.

    The cut objective is 1 for 01 and 10, else 0. Use the negative cost
    Hamiltonian (maximize cut). This does not select or deploy software.
    """
    if not math.isfinite(gamma) or not math.isfinite(beta):
        raise ValueError("Finite angles required")
    costs = [0, 1, 1, 0]
    amplitudes = [0.5 * cmath.exp(1j * gamma * cost) for cost in costs]
    for qubit in (0, 1):
        mask = 1 << qubit
        amplitudes = [math.cos(beta) * amplitudes[i] - 1j * math.sin(beta) * amplitudes[i ^ mask]
                      for i in range(4)]
    probabilities = [abs(x)**2 for x in amplitudes]
    expected = sum(p * cost for p, cost in zip(probabilities, costs))
    return {"mode":"local_classical_statevector_simulation", "qubits":2, "layers":1,
            "gamma":gamma, "beta":beta, "probabilities":{format(i, "02b"): p for i, p in enumerate(probabilities)},
            "expected_cut":expected, "classical_optimum":1,
            "note":"Educational simulation only; no quantum speedup or candidate-selection authority."}
