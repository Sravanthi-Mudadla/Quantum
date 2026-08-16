# Legal AI - Flask Web Application (MongoDB)

Web version of Quantum AI Legal Research: **Flask** backend, **HTML/CSS** frontend, **MongoDB** for users and chat history.

## MongoDB layout

- **Database**: `legalai_db` (set `MONGODB_DB=plant_disease_db` in `.env` if you prefer that name).
- **Collections**:
  - **users** – User accounts. Username stored encrypted; lookup by `username_lookup` (hash). Password stored hashed (bcrypt).
  - **legal_ai** – Chat history. Each search is stored with `username`, `query`, `response_summary`, `details`, `created_at`. Users see previous chats on login.
  - **user_documents** – Current uploaded document per user (raw text, chunks, article map) for search.

## Setup

1. **MongoDB**  
   Install and start MongoDB (e.g. locally or Atlas). Set connection in `.env` (see below).

2. **Python env and deps**
   ```bash
   pip install -r requirements.txt
   ```

3. **Environment**
   ```bash
   cp .env.example .env
   # Edit .env: SECRET_KEY, MONGODB_URI, optionally MONGODB_DB
   ```

4. **Run**
   ```bash
   python run.py
   ```
   Or: `flask run` (with `FLASK_APP=run.py` or `FLASK_APP=app`).

   Open: **http://localhost:5000**

## Project structure (reorganized)

```
legalai/
├── app/
│   ├── __init__.py       # Flask app factory, MongoDB connection
│   ├── config.py         # SECRET_KEY, MONGODB_URI, collections
│   ├── models/
│   │   ├── user.py       # User create/verify (encrypted username, hashed password)
│   │   ├── chat.py       # Save / list chats (legal_ai)
│   │   └── document.py   # Save / load user document
│   ├── routes/
│   │   ├── auth.py       # /auth/login, /auth/register, /auth/logout
│   │   ├── main.py       # /, /dashboard
│   │   └── search.py     # /api/upload, /api/search, /api/chats, /api/document
│   ├── services/
│   │   ├── document_processor.py  # PDF/Word extraction
│   │   ├── preprocessor.py        # Text chunking
│   │   ├── oracle.py              # Quantum oracle
│   │   ├── grover_search.py      # Grover simulation
│   │   └── search_service.py     # Run search pipeline
│   ├── utils/
│   │   └── security.py   # Password hash, username encrypt/decrypt
│   ├── templates/        # HTML (base, index, login, register, dashboard)
│   └── static/
│       └── css/
│           └── style.css
├── run.py                # Entry point
├── requirements.txt
├── .env.example
├── main.py               # Original CLI (unchanged)
├── app.py                # Original Streamlit (unchanged)
└── ... (other legacy files)
```

## Features

- **Register / Login / Logout** – Credentials in MongoDB (encrypted username, hashed password).
- **Upload document** – PDF or Word; stored per user in `user_documents`.
- **Quantum search** – Grover’s algorithm on uploaded doc; results shown in UI.
- **Chat history** – Every search saved in `legal_ai` by username; visible after re-login.

## API (for dashboard)

- `POST /api/upload` – Form data `file` (PDF/Word). Requires login.
- `POST /api/search` – JSON `{ "query": "keyword" }`. Requires login and prior upload.
- `GET /api/chats` – List current user’s chat history.
- `GET /api/document` – Whether user has a document and basic stats.
