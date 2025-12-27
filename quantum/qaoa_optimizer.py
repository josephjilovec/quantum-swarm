"""
QAOA Optimizer - Quantum Approximate Optimization Algorithm for code structure selection
"""

import numpy as np
from typing import List, Dict, Any
from qiskit import QuantumCircuit, Aer, execute
from qiskit.algorithms.optimizers import COBYLA
from qiskit.algorithms import QAOA
from qiskit.opflow import PauliSumOp
from qiskit.quantum_info import Pauli


class QAOAOptimizer:
    """
    Quantum-inspired optimization for code structure selection
    
    Use Case: Given N possible code implementations, find the optimal one
    based on multiple competing metrics (speed, memory, readability)
    """
    
    def __init__(self, num_qubits: int = 8):
        self.num_qubits = num_qubits
        self.backend = Aer.get_backend('qasm_simulator')
        
    def optimize_architecture(self, candidates: List[Dict[str, Any]]) -> int:
        """
        Find optimal candidate from multiple options
        
        Args:
            candidates: List of dicts with 'code' and 'metrics'
        
        Returns:
            Index of optimal candidate
        """
        if len(candidates) == 0:
            raise ValueError("No candidates provided")
        
        if len(candidates) == 1:
            return 0
        
        # Limit to number of qubits available
        n = min(len(candidates), self.num_qubits)
        candidates = candidates[:n]
        
        try:
            # Encode problem as QUBO (Quadratic Unconstrained Binary Optimization)
            Q = self.build_qubo_matrix(candidates)
            
            # Create QAOA circuit
            circuit = self.create_qaoa_circuit(Q, p=2)
            
            # Optimize parameters
            optimal_params = self.optimize_parameters(circuit, Q)
            
            # Sample from optimized circuit
            result = self.sample_solution(circuit, optimal_params)
            
            # Decode to candidate index
            return self.decode_solution(result, n)
            
        except Exception as e:
            print(f"[QAOAOptimizer] Error in quantum optimization: {e}")
            # Fallback to classical optimization
            return self.classical_optimization(candidates)
    
    def build_qubo_matrix(self, candidates: List[Dict[str, Any]]) -> np.ndarray:
        """
        Build QUBO matrix encoding the optimization problem
        Minimize: -speed_weight * speed + memory_weight * memory
        """
        n = len(candidates)
        Q = np.zeros((n, n))
        
        # Normalize metrics
        speeds = [c.get('metrics', {}).get('speed', 1.0) for c in candidates]
        memories = [c.get('metrics', {}).get('memory', 1.0) for c in candidates]
        
        if speeds:
            max_speed = max(speeds) if max(speeds) > 0 else 1.0
            speeds = [s / max_speed for s in speeds]
        
        if memories:
            max_memory = max(memories) if max(memories) > 0 else 1.0
            memories = [m / max_memory for m in memories]
        
        for i, candidate in enumerate(candidates):
            metrics = candidate.get('metrics', {})
            speed = speeds[i] if i < len(speeds) else 0.5
            memory = memories[i] if i < len(memories) else 0.5
            
            # Diagonal: individual scores (negative because we want to maximize)
            # Higher speed and lower memory is better
            Q[i, i] = -(speed - memory * 0.5)
            
            # Off-diagonal: pairwise preferences
            for j in range(i+1, n):
                other_speed = speeds[j] if j < len(speeds) else 0.5
                other_memory = memories[j] if j < len(memories) else 0.5
                
                # Penalize choosing both similar candidates
                similarity = abs(speed - other_speed) + abs(memory - other_memory)
                Q[i, j] = similarity * 0.1
        
        return Q
    
    def create_qaoa_circuit(self, Q: np.ndarray, p: int = 2) -> QuantumCircuit:
        """Create QAOA ansatz circuit"""
        n = min(Q.shape[0], self.num_qubits)
        qc = QuantumCircuit(n, n)
        
        # Initial superposition
        for i in range(n):
            qc.h(i)
        
        # QAOA layers
        for layer in range(p):
            # Cost Hamiltonian (diagonal terms)
            for i in range(n):
                if Q[i, i] != 0:
                    qc.rz(2 * Q[i, i], i)
            
            # Cost Hamiltonian (off-diagonal terms)
            for i in range(n):
                for j in range(i+1, n):
                    if Q[i, j] != 0:
                        qc.cx(i, j)
                        qc.rz(2 * Q[i, j], j)
                        qc.cx(i, j)
            
            # Mixer Hamiltonian
            for i in range(n):
                qc.rx(1.0, i)
        
        qc.measure_all()
        return qc
    
    def optimize_parameters(self, circuit: QuantumCircuit, Q: np.ndarray) -> List[float]:
        """Find optimal QAOA parameters using classical optimizer"""
        try:
            optimizer = COBYLA(maxiter=50)
            
            def cost_function(params):
                try:
                    bound_circuit = circuit.bind_parameters(params)
                    result = execute(bound_circuit, self.backend, shots=1000).result()
                    counts = result.get_counts()
                    
                    # Calculate expected cost
                    expected_cost = 0
                    total_shots = sum(counts.values())
                    
                    if total_shots == 0:
                        return 1e10
                    
                    for bitstring, count in counts.items():
                        # Convert bitstring to binary array
                        x = np.array([int(b) for b in bitstring[::-1][:Q.shape[0]]])
                        if len(x) == Q.shape[0]:
                            cost = x @ Q @ x
                            expected_cost += cost * count / total_shots
                    
                    return expected_cost
                except Exception as e:
                    print(f"[QAOAOptimizer] Error in cost function: {e}")
                    return 1e10
            
            # Initialize parameters (2p parameters for p layers)
            num_params = circuit.num_parameters
            if num_params == 0:
                return []
            
            initial_params = np.random.uniform(0, 2*np.pi, num_params)
            
            # Optimize
            result = optimizer.minimize(cost_function, initial_params)
            return result.x.tolist() if hasattr(result.x, 'tolist') else result.x
            
        except Exception as e:
            print(f"[QAOAOptimizer] Error optimizing parameters: {e}")
            # Return default parameters
            num_params = circuit.num_parameters
            return [1.0] * num_params if num_params > 0 else []
    
    def sample_solution(self, circuit: QuantumCircuit, params: List[float]) -> Dict[str, int]:
        """Sample from optimized QAOA circuit"""
        try:
            if len(params) > 0:
                bound_circuit = circuit.bind_parameters(params)
            else:
                bound_circuit = circuit
            
            result = execute(bound_circuit, self.backend, shots=1000).result()
            counts = result.get_counts()
            
            # Return the most frequent result
            if counts:
                return max(counts.items(), key=lambda x: x[1])[0]
            else:
                return '0' * circuit.num_qubits
                
        except Exception as e:
            print(f"[QAOAOptimizer] Error sampling solution: {e}")
            return '0' * circuit.num_qubits
    
    def decode_solution(self, bitstring: str, n: int) -> int:
        """Decode bitstring to candidate index"""
        try:
            # Convert bitstring to integer
            # Take first n bits
            bits = bitstring[:n] if len(bitstring) >= n else bitstring
            index = int(bits[::-1], 2)  # Reverse for little-endian
            
            # Ensure index is in valid range
            return min(index, n - 1)
        except Exception:
            # Fallback: return first candidate
            return 0
    
    def classical_optimization(self, candidates: List[Dict[str, Any]]) -> int:
        """Fallback classical optimization"""
        best_index = 0
        best_score = float('-inf')
        
        for i, candidate in enumerate(candidates):
            metrics = candidate.get('metrics', {})
            speed = metrics.get('speed', 0.0)
            memory = metrics.get('memory', 1.0)
            
            # Score: higher speed, lower memory is better
            score = speed - memory * 0.5
            
            if score > best_score:
                best_score = score
                best_index = i
        
        return best_index


