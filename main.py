#"""
#Main Application
#Quantum AI for Legal Research using Grover's Algorithm
#"""

import os
import sys
import time
from pdf_processor import PDFProcessor
from preprocessor import TextPreprocessor
from oracle import LegalOracle
from grover_search import GroverSearch
from result_display import ResultDisplay


def perform_search(keyword, chunks, article_map, preprocessor):
    """Perform a single search operation"""
    
    # Step 4: Create oracle for matching indices
    print(f"\n[Step 4/6] Creating quantum oracle for '{keyword}'...")
    try:
        oracle = LegalOracle(chunks, keyword, case_sensitive=False)
        matching_indices = oracle.get_matching_indices()
        
        if not matching_indices:
            print(f"✗ No matches found for '{keyword}'")
            print("\nTry a different search term, such as:")
            print("  - 'fundamental rights'")
            print("  - 'equality'")
            print("  - 'freedom'")
            print("  - 'Article 21'")
            return False
        
        print(f"✓ Oracle created successfully")
        print(f"  Number of qubits needed: {oracle.get_num_qubits()}")
        print(f"  Classical matches found: {len(matching_indices)}")
        print(f"  Valid for quantum search: {oracle.is_valid_search()}")
        
        if not oracle.is_valid_search():
            print(f"\n  Warning: Some matches exceed qubit capacity.")
            print(f"  Only showing results within quantum search range.")
        
    except Exception as e:
        print(f"✗ Error creating oracle: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Step 5: Run Grovers algorithm
    print(f"\n[Step 5/6] Running Grover's algorithm...")
    try:
        grover = GroverSearch(oracle)
        optimal_iterations = grover.calculate_optimal_iterations()
        print(f"  Optimal iterations: {optimal_iterations}")
        print(f"  Simulating quantum circuit...")
        
        grover_results = grover.simulate(shots=1024)
        
        if grover_results.get('success', False):
            print(f"✓ Quantum simulation completed")
            top_indices = grover.get_top_indices(grover_results, top_k=10)
        else:
            print(f"✗ Quantum simulation failed: {grover_results.get('message', 'Unknown error')}")
            top_indices = []
            grover_results = {'time': 0}  # Initialize empty results
        
    except Exception as e:
        print(f"✗ Error running Grover's algorithm: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Step 6: Display results
    print(f"\n[Step 6/6] Displaying results...")
    
    # Classical search for comparison
    classical_start = time.time()
    classical_results = preprocessor.find_keyword_in_chunks(keyword, case_sensitive=False)
    classical_time = time.time() - classical_start
    
    # Display results
    display = ResultDisplay()
    display.display_results(
        keyword=keyword,
        chunks=chunks,
        grover_results=grover_results,
        top_indices=top_indices,
        article_map=article_map,
        classical_results=classical_results
    )
    
    # Display summary
    quantum_time = grover_results.get('time', 0)
    display.display_summary(
        keyword=keyword,
        total_chunks=len(chunks),
        num_matches=len(matching_indices),
        quantum_time=quantum_time,
        classical_time=classical_time
    )
    
    print("\n" + "="*80)
    print("Search completed successfully!")
    print("="*80)
    
    return True


def main():
    """Main application entry point"""
    
    print("="*80)
    print("QUANTUM AI FOR LEGAL RESEARCH")
    print("Using Grover's Algorithm to Search the Indian Constitution")
    print("="*80)
    
    # Configuration
    pdf_path = "20240716890312078.pdf"
    
    # Check if PDF exists
    if not os.path.exists(pdf_path):
        print(f"\nError: PDF file '{pdf_path}' not found!")
        print("Please ensure the PDF file is in the project directory.")
        return
    
    # Step 1: Load PDF
    print("\n[Step 1/6] Loading PDF...")
    try:
        pdf_processor = PDFProcessor(pdf_path)
        raw_text = pdf_processor.extract_text()
        print(f"✓ PDF loaded successfully ({pdf_processor.get_page_count()} pages)")
        print(f"  Text length: {len(raw_text)} characters")
    except Exception as e:
        print(f"✗ Error loading PDF: {e}")
        return
    
    # Step 2: Preprocess text
    print("\n[Step 2/6] Preprocessing text...")
    try:
        preprocessor = TextPreprocessor(raw_text)
        chunks, article_map = preprocessor.process(chunk_by_article=True)
        print(f"✓ Text preprocessed successfully")
        print(f"  Number of chunks: {len(chunks)}")
        print(f"  Articles mapped: {len(article_map)}")
        
        # Limit chunks for quantum simulation (qubit constraints)
        max_chunks = 2**8  # Max 8 qubits (256 chunks) for reasonable simulation
        if len(chunks) > max_chunks:
            print(f"\n  Warning: Too many chunks ({len(chunks)}).")
            print(f"  Limiting to {max_chunks} chunks for quantum simulation...")
            chunks = chunks[:max_chunks]
            article_map = {k: v for k, v in article_map.items() if k < max_chunks}
        
    except Exception as e:
        print(f"✗ Error preprocessing text: {e}")
        return
    
    # Main loop: Keep asking for queries until user quits
    print("\n" + "="*80)
    print("Ready for search queries!")
    print("="*80)
    
    while True:
        # Step 3: Get user query
        print("\n" + "-"*80)
        print("Enter your search query (or 'quit'/'exit' to exit):")
        keyword = input("> ").strip()
        
        if keyword.lower() in ['quit', 'exit', 'q']:
            print("\n" + "="*80)
            print("Thank you for using Quantum AI Legal Research!")
            print("Exiting...")
            print("="*80)
            break
        
        if not keyword:
            print("Error: Empty query. Please enter a search term.")
            continue
        
        # Perform the search
        perform_search(keyword, chunks, article_map, preprocessor)
        
        # After search completes, loop continues to ask for next query


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user. Exiting...")
        sys.exit(0)
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

