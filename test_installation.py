# Test script to verify installation and basic functionality

import sys

def test_imports():
    """Test if all required packages can be imported"""
    print("Testing imports...")
    
    try:
        import qiskit
        print(f"✓ Qiskit {qiskit.__version__}")
    except ImportError as e:
        print(f"✗ Qiskit import failed: {e}")
        return False
    
    try:
        import numpy
        print(f"✓ NumPy {numpy.__version__}")
    except ImportError as e:
        print(f"✗ NumPy import failed: {e}")
        return False
    
    try:
        import PyPDF2
        print(f"✓ PyPDF2")
    except ImportError as e:
        print(f"✗ PyPDF2 import failed: {e}")
        return False
    
    try:
        import pdfplumber
        print(f"✓ pdfplumber")
    except ImportError as e:
        print(f"✗ pdfplumber import failed: {e}")
        return False
    
    try:
        from pdf_processor import PDFProcessor
        from preprocessor import TextPreprocessor
        from oracle import LegalOracle
        from grover_search import GroverSearch
        from result_display import ResultDisplay
        # Store references globally for test functions
        global PDFProcessor, TextPreprocessor, LegalOracle, GroverSearch, ResultDisplay
        print("✓ All project modules imported successfully")
    except ImportError as e:
        print(f"✗ Module import failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

def test_basic_functionality():
    """Test basic functionality with sample data"""
    print("\nTesting basic functionality...")
    
    try:
        from preprocessor import TextPreprocessor
        from oracle import LegalOracle
        from grover_search import GroverSearch
        
        # Test text preprocessing
        sample_text = "Article 1: India is a union of states. Article 2: Parliament may by law admit new states."
        preprocessor = TextPreprocessor(sample_text)
        chunks, article_map = preprocessor.process(chunk_by_article=True)
        print(f"✓ Text preprocessing works: {len(chunks)} chunks created")
        
        # Test oracle creation
        oracle = LegalOracle(chunks, "Article", case_sensitive=False)
        print(f"✓ Oracle creation works: {oracle.get_num_qubits()} qubits needed")
        
        # Test Grover search
        if oracle.get_num_matches() > 0:
            grover = GroverSearch(oracle)
            print(f"✓ Grover search initialization works")
            print(f"  Optimal iterations: {grover.calculate_optimal_iterations()}")
        else:
            print("⚠ No matches found for test query")
        
        return True
        
    except Exception as e:
        print(f"✗ Basic functionality test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("="*60)
    print("QUANTUM AI LEGAL RESEARCH - INSTALLATION TEST")
    print("="*60)
    
    imports_ok = test_imports()
    
    if imports_ok:
        functionality_ok = test_basic_functionality()
        
        if functionality_ok:
            print("\n" + "="*60)
            print("✓ All tests passed! Installation is correct.")
            print("="*60)
            print("\nYou can now run: python main.py")
            sys.exit(0)
    
    print("\n" + "="*60)
    print("✗ Some tests failed. Please check the errors above.")
    print("="*60)
    print("\nTry installing dependencies:")
    print("  pip install -r requirements.txt")
    sys.exit(1)

