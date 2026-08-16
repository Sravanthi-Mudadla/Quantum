"""
Streamlit Web Application
Quantum AI for Legal Research using Grover's Algorithm
"""

import streamlit as st
import os
import time
from pdf_processor import DocumentProcessor
from preprocessor import TextPreprocessor
from oracle import LegalOracle
from grover_search import GroverSearch
from result_display import ResultDisplay


# Page configuration
st.set_page_config(
    page_title="Quantum AI Legal Research",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .stButton>button {
        width: 100%;
        background-color: #1f77b4;
        color: white;
        font-weight: bold;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
</style>
""", unsafe_allow_html=True)


def initialize_session_state():
    """Initialize session state variables"""
    if 'document_processed' not in st.session_state:
        st.session_state.document_processed = False
    if 'chunks' not in st.session_state:
        st.session_state.chunks = []
    if 'article_map' not in st.session_state:
        st.session_state.article_map = {}
    if 'preprocessor' not in st.session_state:
        st.session_state.preprocessor = None
    if 'raw_text' not in st.session_state:
        st.session_state.raw_text = ""


def process_document(uploaded_file):
    """Process uploaded document"""
    try:
        with st.spinner("Processing document..."):
            # Get file bytes
            file_bytes = uploaded_file.read()
            file_type = uploaded_file.type
            
            # Determine file type
            if 'pdf' in file_type.lower():
                doc_type = 'pdf'
            elif 'word' in file_type.lower() or 'docx' in file_type.lower():
                doc_type = 'docx'
            else:
                # Try to detect from file extension
                ext = os.path.splitext(uploaded_file.name)[1].lower()
                doc_type = 'docx' if ext == '.docx' else 'pdf'
            
            # Process document
            processor = DocumentProcessor(file_bytes=file_bytes, file_type=doc_type)
            raw_text = processor.extract_text()
            
            # Preprocess text
            preprocessor = TextPreprocessor(raw_text)
            chunks, article_map = preprocessor.process(chunk_by_article=True)
            
            # Limit chunks for quantum simulation
            max_chunks = 2**8  # 256 chunks max
            if len(chunks) > max_chunks:
                st.warning(f"Document has {len(chunks)} chunks. Limiting to {max_chunks} for quantum simulation.")
                chunks = chunks[:max_chunks]
                article_map = {k: v for k, v in article_map.items() if k < max_chunks}
            
            # Store in session state
            st.session_state.raw_text = raw_text
            st.session_state.chunks = chunks
            st.session_state.article_map = article_map
            st.session_state.preprocessor = preprocessor
            st.session_state.document_processed = True
            
            return True, processor.get_page_count(), len(chunks)
            
    except Exception as e:
        st.error(f"Error processing document: {str(e)}")
        return False, 0, 0


def perform_search(keyword, chunks, article_map, preprocessor):
    """Perform quantum search"""
    try:
        # Create oracle
        with st.spinner(f"Creating quantum oracle for '{keyword}'..."):
            oracle = LegalOracle(chunks, keyword, case_sensitive=False)
            matching_indices = oracle.get_matching_indices()
            
            if not matching_indices:
                return None, None, None, None, None
            
            # Run Grover's algorithm
            with st.spinner("Running Grover's algorithm..."):
                grover = GroverSearch(oracle)
                grover_results = grover.simulate(shots=1024)
                
                if grover_results.get('success', False):
                    top_indices = grover.get_top_indices(grover_results, top_k=10)
                else:
                    top_indices = []
                
                # Classical search for comparison
                classical_start = time.time()
                classical_results = preprocessor.find_keyword_in_chunks(keyword, case_sensitive=False)
                classical_time = time.time() - classical_start
                
                return grover_results, top_indices, matching_indices, classical_results, classical_time
            
    except Exception as e:
        st.error(f"Error performing search: {str(e)}")
        return None, None, None, None, None


def main():
    """Main application"""
    
    # Header
    st.markdown('<div class="main-header">⚖️ Quantum AI for Legal Research</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Using Grover\'s Algorithm to Search Legal Documents</div>', unsafe_allow_html=True)
    
    # Initialize session state
    initialize_session_state()
    
    # Sidebar
    with st.sidebar:
        st.header("📄 Document Upload")
        st.markdown("---")
        
        uploaded_file = st.file_uploader(
            "Upload a PDF or Word document",
            type=['pdf', 'docx', 'doc'],
            help="Upload a document to search through"
        )
        
        if uploaded_file is not None:
            if st.button("Process Document", type="primary"):
                success, page_count, chunk_count = process_document(uploaded_file)
                
                if success:
                    st.success(f"✅ Document processed successfully!")
                    st.info(f"📊 **Stats:**\n- Pages/Sections: {page_count}\n- Text Chunks: {chunk_count}")
                    st.session_state.document_processed = True
                else:
                    st.session_state.document_processed = False
        
        st.markdown("---")
        st.markdown("### ℹ️ About")
        st.markdown("""
        This application uses **Grover's Quantum Algorithm** to search through legal documents.
        
        **Features:**
        - Upload PDF or Word documents
        - Quantum-powered search
        - Fast retrieval of relevant sections
        - Comparison with classical search
        """)
    
    # Main content area
    if not st.session_state.document_processed:
        st.info("👈 Please upload and process a document using the sidebar to begin searching.")
        
        # Show example
        with st.expander("📖 How to use"):
            st.markdown("""
            1. **Upload Document**: Click "Browse files" in the sidebar and select a PDF or Word document
            2. **Process**: Click "Process Document" button
            3. **Search**: Enter your search query in the search box below
            4. **View Results**: See quantum-powered search results
            
            **Example queries:**
            - "fundamental rights"
            - "equality"
            - "Article 21"
            - "freedom of speech"
            """)
    
    else:
        # Search interface
        st.header("🔍 Search Document")
        
        col1, col2 = st.columns([3, 1])
        
        with col1:
            search_query = st.text_input(
                "Enter your search query:",
                placeholder="e.g., 'fundamental rights', 'equality', 'Article 21'",
                key="search_input"
            )
        
        with col2:
            search_button = st.button("🔎 Search", type="primary", use_container_width=True)
        
        if search_button and search_query:
            if not search_query.strip():
                st.warning("Please enter a search query.")
            else:
                # Perform search
                grover_results, top_indices, matching_indices, classical_results, classical_time = perform_search(
                    search_query,
                    st.session_state.chunks,
                    st.session_state.article_map,
                    st.session_state.preprocessor
                )
                
                if matching_indices is None or len(matching_indices) == 0:
                    st.warning(f"❌ No matches found for '{search_query}'")
                    st.info("Try different keywords or phrases from your document.")
                else:
                    # Display quantum metrics
                    st.header("📊 Quantum Search Results")
                    
                    if grover_results and grover_results.get('success', False):
                        col1, col2, col3, col4 = st.columns(4)
                        
                        with col1:
                            st.metric("Qubits Used", grover_results.get('num_qubits', 'N/A'))
                        
                        with col2:
                            st.metric("Iterations", grover_results.get('iterations', 0))
                        
                        with col3:
                            st.metric("Confidence", f"{grover_results.get('confidence', 0):.2f}%")
                        
                        with col4:
                            st.metric("Time", f"{grover_results.get('time', 0):.4f}s")
                        
                        # Comparison metrics
                        if classical_time:
                            quantum_time = grover_results.get('time', 0)
                            if quantum_time > 0:
                                speedup = classical_time / quantum_time
                                st.metric("Speedup vs Classical", f"{speedup:.2f}x")
                    
                    # Display results
                    st.header("📑 Top Results")
                    
                    if top_indices and len(top_indices) > 0:
                        for rank, (idx, count) in enumerate(top_indices[:10], 1):
                            chunk = st.session_state.chunks[idx] if idx < len(st.session_state.chunks) else "N/A"
                            article = st.session_state.article_map.get(idx, f"Section {idx+1}")
                            
                            with st.expander(f"Result #{rank}: {article} (Confidence: {count})"):
                                # Highlight keyword in chunk
                                highlighted_chunk = chunk
                                if search_query.lower() in chunk.lower():
                                    # Simple highlighting
                                    highlighted_chunk = chunk.replace(
                                        search_query.lower(),
                                        f"**{search_query.lower()}**"
                                    )
                                
                                st.markdown(highlighted_chunk)
                                st.caption(f"Index: {idx} | Measurement count: {count}")
                    else:
                        st.info("No results found by quantum search. Showing classical results...")
                        if classical_results:
                            for rank, idx in enumerate(classical_results[:10], 1):
                                chunk = st.session_state.chunks[idx] if idx < len(st.session_state.chunks) else "N/A"
                                article = st.session_state.article_map.get(idx, f"Section {idx+1}")
                                
                                with st.expander(f"Result #{rank}: {article}"):
                                    st.markdown(chunk)
                                    st.caption(f"Index: {idx}")
                    
                    # Summary
                    st.header("📈 Search Summary")
                    summary_col1, summary_col2, summary_col3 = st.columns(3)
                    
                    with summary_col1:
                        st.metric("Total Chunks", len(st.session_state.chunks))
                    
                    with summary_col2:
                        st.metric("Matches Found", len(matching_indices))
                    
                    with summary_col3:
                        if grover_results and grover_results.get('success', False):
                            st.metric("Search Method", "Quantum")
                        else:
                            st.metric("Search Method", "Classical")
        
        # Document info
        st.markdown("---")
        with st.expander("📄 Document Information"):
            st.write(f"**Total Chunks:** {len(st.session_state.chunks)}")
            st.write(f"**Articles/Sections:** {len(st.session_state.article_map)}")
            st.write(f"**Text Length:** {len(st.session_state.raw_text):,} characters")


if __name__ == "__main__":
    main()

