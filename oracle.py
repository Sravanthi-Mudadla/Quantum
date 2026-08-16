"""
Oracle Creation Module
Creates quantum oracle for keyword matching
"""

from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
from qiskit.circuit.library import PhaseOracle
from typing import List, Set
import numpy as np


class LegalOracle:
    """Creates oracle for legal text search"""
    
    def __init__(self, chunks: List[str], keyword: str, case_sensitive: bool = False):
        """
        Initialize oracle
        
        Args:
            chunks: List of text chunks to search
            keyword: Search keyword
            case_sensitive: Whether search is case sensitive
        """
        self.chunks = chunks
        self.keyword = keyword
        self.case_sensitive = case_sensitive
        self.matching_indices = self._find_matching_indices()
        self.num_qubits = self._calculate_qubits(len(chunks))
        
    def _find_matching_indices(self) -> Set[int]:
        """
        Find indices of chunks containing the keyword
        
        Returns:
            Set of matching indices
        """
        matching = set()
        search_text = self.keyword if self.case_sensitive else self.keyword.lower()
        
        for idx, chunk in enumerate(self.chunks):
            chunk_text = chunk if self.case_sensitive else chunk.lower()
            if search_text in chunk_text:
                matching.add(idx)
        
        return matching
    
    def _calculate_qubits(self, num_items: int) -> int:
        """
        Calculate number of qubits needed to represent indices
        
        Args:
            num_items: Number of items to represent
            
        Returns:
            Number of qubits needed
        """
        if num_items == 0:
            return 1
        return int(np.ceil(np.log2(max(num_items, 2))))
    
    def create_oracle(self) -> QuantumCircuit:
        """
        Create quantum oracle that marks matching states
        
        Returns:
            Quantum circuit implementing the oracle
        """
        n = self.num_qubits
        
        # buld quantum register
        qr = QuantumRegister(n, 'q')
        oracle = QuantumCircuit(qr, name='Oracle')
        
        
        for idx in self.matching_indices:
            if idx < 2**n:
                
                binary = format(idx, f'0{n}b')
                
                # convert to qbit
                for i, bit in enumerate(binary):
                    if bit == '0':
                        oracle.x(qr[i])
                
                # Apply multi parallel phase 
                if n == 1:
                    oracle.z(qr[0])
                elif n == 2:
                    oracle.cz(qr[0], qr[1])
                else:
                    
                    oracle.mcp(np.pi, [qr[i] for i in range(n-1)], qr[n-1])
                
                for i, bit in enumerate(binary):
                    if bit == '0':
                        oracle.x(qr[i])
        
        return oracle
    
    def get_matching_indices(self) -> Set[int]:
        """Get set of matching indices"""
        return self.matching_indices
    
    def get_num_matches(self) -> int:
        """Get number of matching chunks"""
        return len(self.matching_indices)
    
    def get_num_qubits(self) -> int:
        """Get number of qubits needed"""
        return self.num_qubits
    
    def is_valid_search(self) -> bool:
        """Check if search is valid (has matches and fits in qubit space)"""
        if len(self.matching_indices) == 0:
            return False
        max_idx = max(self.matching_indices) if self.matching_indices else 0
        return max_idx < 2**self.num_qubits

