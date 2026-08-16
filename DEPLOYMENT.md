# Deployment Guide for GitHub

This guide will help you deploy the Quantum AI Legal Research web application to GitHub and Streamlit Cloud.

## 📋 Prerequisites

- GitHub account
- Git installed on your local machine
- Python 3.8+ installed

## 🚀 Step-by-Step Deployment

### 1. Initialize Git Repository (if not already done)

```bash
git init
git add .
git commit -m "Initial commit: Quantum AI Legal Research Web App"
```

### 2. Connect to GitHub Repository

```bash
git remote add origin https://github.com/raghu22e/Aiassist_for_summury.git
git branch -M main
git push -u origin main
```

### 3. Deploy to Streamlit Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Sign in with your GitHub account
3. Click "New app"
4. Select your repository: `raghu22e/Aiassist_for_summury`
5. Set the main file path: `app.py`
6. Click "Deploy"

### 4. Alternative: Deploy to Other Platforms

#### Heroku Deployment

1. Install Heroku CLI
2. Login: `heroku login`
3. Create app: `heroku create your-app-name`
4. Push: `git push heroku main`

#### Local Testing

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 📁 Project Structure

```
legalai/
├── app.py                 # Streamlit web application (MAIN FILE)
├── main.py                # CLI version (original)
├── pdf_processor.py       # Document processing (PDF & Word)
├── preprocessor.py        # Text cleaning and chunking
├── oracle.py              # Quantum oracle creation
├── grover_search.py       # Grover's algorithm implementation
├── result_display.py      # Result formatting (CLI)
├── requirements.txt       # Python dependencies
├── README.md             # Project documentation
├── Procfile              # Heroku/Procfile deployment
├── runtime.txt           # Python version specification
├── setup.sh              # Setup script
└── .streamlit/
    └── config.toml       # Streamlit configuration
```

## ✅ Verification Checklist

- [ ] All files committed to git
- [ ] Repository pushed to GitHub
- [ ] Requirements.txt includes all dependencies
- [ ] app.py is the main application file
- [ ] Streamlit Cloud deployment configured
- [ ] Application accessible via web URL

## 🐛 Troubleshooting

### Common Issues

1. **Import errors**: Make sure all dependencies are in requirements.txt
2. **File not found**: Ensure all Python files are in the repository
3. **Port issues**: Check Procfile configuration
4. **Memory issues**: Reduce max_chunks in app.py if needed

## 📝 Notes

- The application uses Streamlit Cloud for free hosting
- Maximum file upload size: 200MB (Streamlit default)
- For large documents, consider chunking optimization
- Quantum simulation may take time for large documents

## 🔗 Useful Links

- [Streamlit Documentation](https://docs.streamlit.io/)
- [Streamlit Cloud](https://share.streamlit.io)
- [GitHub Guides](https://guides.github.com/)

