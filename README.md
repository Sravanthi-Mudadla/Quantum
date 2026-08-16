# Quantum AI for Legal Research - Web Application

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![Qiskit](https://img.shields.io/badge/Qiskit-0.45.0-blue.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.28.0-red.svg)

A web application that demonstrates how quantum algorithms can assist in searching large unstructured legal texts using Grover's Algorithm. Upload PDF or Word documents and search through them using quantum computing principles.

## 🌟 Features

- **📄 Document Upload**: Upload PDF or Word (.docx) documents
- **⚛️ Quantum Search**: Uses Grover's Algorithm for quantum-powered search
- **🔍 Fast Retrieval**: Get relevant sections faster than classical approaches
- **📊 Metrics Display**: View quantum simulation metrics (iterations, confidence, time)
- **📈 Comparison**: Compare quantum vs classical search performance
- **🎨 Modern UI**: Beautiful Streamlit web interface
- **🔄 CLI Version**: Original command-line interface also available

## 🚀 Quick Start

### Web Application (Recommended)

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Run the web application:**
```bash
streamlit run app.py
```

3. **Open your browser** to `http://localhost:8501`

### Command-Line Interface

```bash
python main.py
```

Then enter your search query when prompted.

## 📖 Usage

### Web Application

1. **Upload Document**: Use the sidebar to upload a PDF or Word document
2. **Process Document**: Click "Process Document" to extract and prepare text
3. **Search**: Enter your search query in the search box
4. **View Results**: See quantum-powered search results with relevant sections

### Example Queries

- "fundamental rights"
- "equality"
- "Article 21"
- "freedom of speech"
- Any keyword or phrase from your document

## 🏗️ Project Structure

```
legalai/
├── app.py                 # Streamlit web application (MAIN WEB APP)
├── main.py                # CLI version (original)
├── pdf_processor.py       # Document processing (PDF & Word)
├── preprocessor.py        # Text cleaning and chunking
├── oracle.py              # Quantum oracle creation
├── grover_search.py       # Grover's algorithm implementation
├── result_display.py      # Result formatting (CLI)
├── requirements.txt       # Python dependencies
├── README.md             # Project documentation
├── DEPLOYMENT.md         # Deployment guide
├── Procfile              # Heroku deployment config
├── runtime.txt           # Python version
├── setup.sh              # Setup script
└── .streamlit/
    └── config.toml       # Streamlit configuration
```

## 🔧 Technologies Used

- **Qiskit**: IBM's quantum computing framework
- **Streamlit**: Web application framework
- **PyPDF2/pdfplumber**: PDF processing
- **python-docx**: Word document processing
- **NumPy**: Numerical computations

## 📊 How It Works

1. **Document Loading**: Extract text from uploaded PDF or Word document
2. **Preprocessing**: Clean and chunk text by articles/sentences
3. **Oracle Creation**: Create quantum oracle that marks matching chunks
4. **Grover's Algorithm**: Amplify and detect matching indices using quantum search
5. **Results Display**: Show relevant sections with quantum metrics

## 🌐 Deployment

### Deploy to Streamlit Cloud (Recommended)

1. Push your code to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your GitHub repository: `raghu22e/Aiassist_for_summury`
4. Set main file: `app.py`
5. Deploy!

See [DEPLOYMENT.md](DEPLOYMENT.md) for detailed deployment instructions.

### Other Platforms

The application can be deployed to:
- Heroku (using Procfile)
- AWS
- Google Cloud Platform
- Any platform supporting Python/Streamlit

## 📝 Requirements

- Python 3.8+
- See `requirements.txt` for full dependency list

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

This project is open source and available under the MIT License.

## 🙏 Acknowledgments

- IBM Qiskit team for the quantum computing framework
- Streamlit team for the web framework
- Indian Constitution for the example legal document

## 📞 Contact

For issues or questions, please open an issue on [GitHub](https://github.com/raghu22e/Aiassist_for_summury).

---

**Built with ❤️ using Quantum Computing**


