"""
Result Display Module
Formats and displays search results with quantum metrics
"""

from typing import List, Dict, Tuple
from datetime import datetime


class ResultDisplay:
    """Formats and displays search results"""
    
    def __init__(self):
        """Initialize result display"""
        pass
    
    def display_results(
        self,
        keyword: str,
        chunks: List[str],
        grover_results: Dict,
        top_indices: List[Tuple[int, int]],
        article_map: Dict[int, str],
        classical_results: List[int] = None
    ):
        """
        Display search results
        
        Args:
            keyword: Search keyword
            chunks: List of text chunks
            grover_results: Results from Grover simulation
            top_indices: Top matching indices from quantum search
            article_map: Mapping of chunk indices to article numbers
            classical_results: Classical search results for comparison
        """
        print("\n" + "="*80)
        print("QUANTUM AI LEGAL RESEARCH - SEARCH RESULTS")
        print("="*80)
        
        print(f"\nSearch Query: '{keyword}'")
        print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Display quantum metrics
        print("\n" + "-"*80)
        print("QUANTUM SIMULATION METRICS")
        print("-"*80)
        
        if grover_results.get('success', False):
            print(f"✓ Quantum Search: SUCCESS")
            print(f"  • Number of Qubits: {grover_results.get('num_qubits', 'N/A')}")
            print(f"  • Optimal Iterations: {grover_results.get('iterations', 0)}")
            print(f"  • Simulation Shots: {grover_results.get('shots', 0)}")
            print(f"  • Circuit Depth: {grover_results.get('circuit_depth', 'N/A')}")
            print(f"  • Confidence: {grover_results.get('confidence', 0):.2f}%")
            print(f"  • Execution Time: {grover_results.get('time', 0):.4f} seconds")
            print(f"  • Number of Solutions Found: {grover_results.get('num_solutions', 0)}")
        else:
            print(f"✗ Quantum Search: FAILED")
            print(f"  • Reason: {grover_results.get('message', 'Unknown error')}")
        
        # Display classical comparison if available
        if classical_results:
            print("\n" + "-"*80)
            print("CLASSICAL SEARCH COMPARISON")
            print("-"*80)
            print(f"  • Classical Results Found: {len(classical_results)} matches")
            if grover_results.get('success', False):
                quantum_found = len([idx for idx, _ in top_indices])
                accuracy = (quantum_found / len(classical_results) * 100) if classical_results else 0
                print(f"  • Quantum Accuracy: {accuracy:.2f}%")
        
        # Display top results
        print("\n" + "-"*80)
        print("TOP SEARCH RESULTS")
        print("-"*80)
        
        if not top_indices:
            print("\nNo results found.")
            return
        
        for rank, (idx, count) in enumerate(top_indices[:10], 1):
            chunk = chunks[idx] if idx < len(chunks) else "N/A"
            article = article_map.get(idx, "N/A")
            
            print(f"\n[Result #{rank}]")
            print(f"  Index: {idx}")
            print(f"  Article: {article}")
            print(f"  Quantum Measurement Count: {count}")
            
            # Extract preview (first 200 characters)
            preview = chunk[:200] + "..." if len(chunk) > 200 else chunk
            print(f"\n  Preview:")
            print(f"  {self._indent_text(preview, 2)}")
            
            # Highlight keyword in preview
            if keyword.lower() in preview.lower():
                highlighted = preview.replace(
                    keyword.lower(),
                    f"**{keyword}**"
                ).replace(
                    keyword.upper(),
                    f"**{keyword.upper()}**"
                ).replace(
                    keyword.capitalize(),
                    f"**{keyword.capitalize()}**"
                )
                print(f"\n  (Keyword highlighted: **{keyword}**)")
        
        print("\n" + "="*80)
    
    def _indent_text(self, text: str, indent: int = 2) -> str:
        """
        Indent text for display
        
        Args:
            text: Text to indent
            indent: Number of spaces to indent
            
        Returns:
            Indented text
        """
        lines = text.split('\n')
        indented_lines = [' ' * indent + line for line in lines]
        return '\n'.join(indented_lines)
    
    def display_summary(
        self,
        keyword: str,
        total_chunks: int,
        num_matches: int,
        quantum_time: float,
        classical_time: float = None
    ):
        """
        Display search summary
        
        Args:
            keyword: Search keyword
            total_chunks: Total number of chunks searched
            num_matches: Number of matches found
            quantum_time: Time taken for quantum search
            classical_time: Time taken for classical search (optional)
        """
        print("\n" + "="*80)
        print("SEARCH SUMMARY")
        print("="*80)
        print(f"Keyword: '{keyword}'")
        print(f"Total Chunks Searched: {total_chunks}")
        print(f"Matches Found: {num_matches}")
        print(f"classical Search Time: {quantum_time:.4f} seconds")
        
        if classical_time:
            print(f"quantum Search Time: {classical_time:.4f} seconds")
            speedup = quantum_time / classical_time if quantum_time > 0 else 0
            print(f"Speedup: {speedup:.2f}x")
        
        print("="*80)

