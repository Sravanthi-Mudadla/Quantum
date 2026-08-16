"""
Grover's Algorithm Implementation
Implements Grover's search algorithm for quantum text search
"""

from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, Aer, execute
from qiskit.quantum_info import Statevector
from qiskit.visualization import plot_histogram
import numpy as np
import time
from typing import Dict, List, Tuple, Optional
from oracle import LegalOracle


class GroverSearch:
    """Implements Grover's algorithm for legal text search"""
    
    def __init__(self, oracle: LegalOracle):
        """
        Initialize Grover search
        
        Args:
            oracle: LegalOracle instance
        """
        self.oracle = oracle
        self.num_qubits = oracle.get_num_qubits()
        self.num_items = len(oracle.chunks)
        self.num_solutions = oracle.get_num_matches()
        
    def create_diffuser(self) -> QuantumCircuit:
        """
        Create Grover diffusion operator
        
        Returns:
            Quantum circuit implementing the diffuser
        """
        n = self.num_qubits
        qr = QuantumRegister(n, 'q')
        diffuser = QuantumCircuit(qr, name='Diffuser')
        
        # Apply H gates to all qubits
        diffuser.h(qr)
        
        # Apply X gates to all qubits
        diffuser.x(qr)
        
        # Apply multi-controlled Z gate
        if n == 1:
            diffuser.z(qr[0])
        elif n == 2:
            diffuser.cz(qr[0], qr[1])
        else:
            diffuser.mcp(np.pi, [qr[i] for i in range(n-1)], qr[n-1])
        
        # Apply X gates again
        diffuser.x(qr)
        
        # Apply H gates again
        diffuser.h(qr)
        
        return diffuser
    
    def calculate_optimal_iterations(self) -> int:
        """
        Calculate optimal number of Grover iterations
        
        Returns:
            Optimal number of iterations
        """
        if self.num_solutions == 0:
            return 0
        
        if self.num_solutions >= self.num_items:
            return 0
        
        # Optimal iterations formula: π/4 * sqrt(N/M) - 1/2
        # where N is total items, M is number of solutions
        iterations = (np.pi / 4) * np.sqrt(self.num_items / self.num_solutions) - 0.5
        return max(1, int(np.round(iterations)))
    
    def create_grover_circuit(self, iterations: Optional[int] = None) -> QuantumCircuit:
        """
        Create complete Grover's algorithm circuit
        
        Args:
            iterations: Number of Grover iterations (if None, uses optimal)
            
        Returns:
            Complete Grover circuit
        """
        if iterations is None:
            iterations = self.calculate_optimal_iterations()
        
        n = self.num_qubits
        qr = QuantumRegister(n, 'q')
        cr = ClassicalRegister(n, 'c')
        circuit = QuantumCircuit(qr, cr)
        
        # Initialize superposition
        circuit.h(qr)
        
        # Get oracle and diffuser
        oracle = self.oracle.create_oracle()
        diffuser = self.create_diffuser()
        
        # Apply Grover iterations
        for _ in range(iterations):
            circuit.append(oracle, qr)
            circuit.append(diffuser, qr)
        
        # Measure
        circuit.measure(qr, cr)
        
        return circuit
    
    def simulate(self, iterations: Optional[int] = None, shots: int = 1024) -> Dict:
        """
        Simulate Grover's algorithm
        
        Args:
            iterations: Number of Grover iterations
            shots: Number of simulation shots
            
        Returns:
            Dictionary with results and metrics
        """
        start_time = time.time()
        
        if self.num_solutions == 0:
            return {
                'success': False,
                'message': 'No matching chunks found',
                'results': {},
                'iterations': 0,
                'time': 0,
                'confidence': 0.0
            }
        
        if iterations is None:
            iterations = self.calculate_optimal_iterations()
        
        # Create and run circuit
        circuit = self.create_grover_circuit(iterations)
        
        # Use statevector simulator for accurate results
        simulator = Aer.get_backend('qasm_simulator')
        job = execute(circuit, simulator, shots=shots)
        result = job.result()
        counts = result.get_counts(circuit)
        
        elapsed_time = time.time() - start_time
        
        # Analyze results
        matching_indices = self.oracle.get_matching_indices()
        correct_counts = {}
        total_matching_prob = 0
        
        for state, count in counts.items():
            idx = int(state, 2)
            if idx in matching_indices:
                correct_counts[state] = count
                total_matching_prob += count
        
        # Calculate confidence (percentage of shots that hit correct answers)
        confidence = (total_matching_prob / shots) * 100 if shots > 0 else 0
        
        # Get top results
        sorted_results = sorted(counts.items(), key=lambda x: x[1], reverse=True)
        top_results = sorted_results[:min(10, len(sorted_results))]
        
        return {
            'success': True,
            'results': dict(top_results),
            'matching_results': correct_counts,
            'iterations': iterations,
            'time': elapsed_time,
            'confidence': confidence,
            'shots': shots,
            'circuit_depth': circuit.depth(),
            'num_qubits': self.num_qubits,
            'num_solutions': self.num_solutions
        }
    
    def get_top_indices(self, results: Dict, top_k: int = 5) -> List[Tuple[int, int]]:
        """
        Extract top K indices from simulation results
        
        Args:
            results: Results dictionary from simulate()
            top_k: Number of top results to return
            
        Returns:
            List of tuples (index, count)
        """
        if 'results' not in results:
            return []
        
        sorted_results = sorted(
            results['results'].items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        top_indices = []
        for state, count in sorted_results[:top_k]:
            idx = int(state, 2)
            if idx < self.num_items:
                top_indices.append((idx, count))
        
        return top_indices

