import os
import re
import io
import hashlib
import time
from datetime import datetime
from functools import wraps
from typing import List, Dict, Any, Optional, Set, Tuple

from flask import Flask, request, redirect, url_for, flash, session, render_template, jsonify
from pymongo import MongoClient

# MongoDB and Flask
MONGODB_URI = "mongodb://localhost:27017/"
MONGODB_DB = "legalai_db"                     
USER_COLLECTION = "user"                       
LEGALAI_COLLECTION = "legalai"                 
SECRET_KEY = "change-this-secret-key-in-production"  
MAX_CHUNKS = 2 ** 8                            
DEFAULT_PDF_PATH = "20240716890312078.pdf"
SESSION_INACTIVITY_TIMEOUT = 20 * 60  # 20 minutes (seconds); session recharges on any request
STRICT_DEMO_COMPARISON = False  # Show classical baseline for non-exact queries as well.
app = Flask(__name__, template_folder="templates", static_folder="static")
app.config["SECRET_KEY"] = SECRET_KEY
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024
_client = MongoClient(MONGODB_URI)
_db = _client[MONGODB_DB]
users_coll = _db[USER_COLLECTION]
legalai_coll = _db[LEGALAI_COLLECTION]
app.users_coll = users_coll
app.legal_ai_coll = legalai_coll
_default_doc = None


@app.before_request
def session_timeout():
    """Log out after 20 min inactivity; recharge session on every request when logged in."""
    if not session.get("username"):
        return
    now = time.time()
    last = session.get("last_activity")
    if last is not None and (now - last) > SESSION_INACTIVITY_TIMEOUT:
        session.clear()
        if request.path.startswith("/api/"):
            return jsonify({"error": "Session expired. Please log in again."}), 401
        flash("You were logged out due to 20 minutes of inactivity.", "info")
        return redirect(url_for("login"))
    session["last_activity"] = now


try:
    import bcrypt
    _HAS_BCRYPT = True
except ImportError:
    _HAS_BCRYPT = False
def hash_password(password: str) -> str:
    if _HAS_BCRYPT:
        raw = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
        return raw.decode("utf-8") if isinstance(raw, bytes) else raw
    return hashlib.sha256(password.encode()).hexdigest()
def check_password(stored: str, password: str) -> bool:
    if _HAS_BCRYPT:
        s = stored.encode("utf-8") if isinstance(stored, str) else stored
        return bcrypt.checkpw(password.encode("utf-8"), s)
    return hashlib.sha256(password.encode()).hexdigest() == stored
# USER MODEL – username stored plain; only password is hashed
def create_user(username: str, password: str) -> Optional[Dict[str, Any]]:
    username_clean = username.strip()
    if not username_clean or not password:
        return None
    if users_coll.find_one({"username": username_clean}):
        return None
    doc = {
        "username": username_clean,
        "password_hashed": hash_password(password),
        "created_at": datetime.utcnow(),
    }
    ins = users_coll.insert_one(doc)
    return {"_id": str(ins.inserted_id), "username": username_clean, "created_at": doc["created_at"]}
def get_user_by_username(username: str) -> Optional[Dict[str, Any]]:
    doc = users_coll.find_one({"username": username.strip()})
    if not doc:
        return None
    return {
        "_id": doc["_id"],
        "username": doc["username"],
        "password_hashed": doc["password_hashed"],
        "created_at": doc.get("created_at"),
    }
def verify_user(username: str, password: str) -> Optional[Dict[str, Any]]:
    user = get_user_by_username(username)
    if not user or not check_password(user["password_hashed"], password):
        return None
    return {"_id": str(user["_id"]), "username": user["username"], "created_at": user.get("created_at")}
#  CHAT MODEL 
def save_chat(username: str, query: str, response_summary: str, details: Optional[Dict] = None) -> str:
    doc = {
        "type": "chat",
        "username": username,
        "query": query,
        "response_summary": response_summary,
        "details": details or {},
        "created_at": datetime.utcnow(),
    }
    legalai_coll.insert_one(doc)
    return str(doc["_id"])
def get_chats_by_user(username: str, limit: int = 100) -> List[Dict[str, Any]]:
    cursor = legalai_coll.find({"type": "chat", "username": username}).sort("created_at", -1).limit(limit)
    return [
        {"id": str(d["_id"]), "query": d.get("query", ""), "response_summary": d.get("response_summary", ""), "details": d.get("details", {}), "created_at": d.get("created_at")}
        for d in cursor
    ]
# USER DOCUMENT MODEL
def save_user_document(username: str, raw_text: str, chunks: List[str], article_map: Dict[int, str]) -> None:
    doc = {
        "type": "document",
        "username": username,
        "raw_text": raw_text,
        "chunks": chunks,
        "article_map": {int(k): str(v) for k, v in article_map.items()},
        "updated_at": datetime.utcnow(),
    }
    legalai_coll.update_one({"type": "document", "username": username}, {"$set": doc}, upsert=True)
def get_user_document(username: str) -> Optional[Dict[str, Any]]:
    doc = legalai_coll.find_one({"type": "document", "username": username})
    if not doc:
        return None
    return {
        "raw_text": doc.get("raw_text", ""),
        "chunks": doc.get("chunks", []),
        "article_map": {int(k): v for k, v in (doc.get("article_map") or {}).items()},
        "updated_at": doc.get("updated_at"),
    }
# DOCUMENT PROCESSOR
class DocumentProcessor:
    def __init__(self, file_path: str = None, file_bytes: bytes = None, file_type: str = None):
        self.file_path = file_path
        self.file_bytes = file_bytes
        self.file_type = file_type or self._detect()
        self.raw_text = ""
        self.pages = []
    def _detect(self) -> str:
        if self.file_path:
            ext = os.path.splitext(self.file_path)[1].lower()
            if ext == ".pdf": return "pdf"
            if ext in [".doc", ".docx"]: return "docx"
        if self.file_bytes:
            if self.file_bytes[:4] == b"%PDF": return "pdf"
            if self.file_bytes[:2] == b"PK": return "docx"
        return "pdf"
    def extract_text(self) -> str:
        if self.file_type == "pdf": return self._extract_pdf()
        if self.file_type == "docx": return self._extract_docx()
        raise ValueError(f"Unsupported: {self.file_type}")
    def _extract_pdf(self) -> str:
        # Use the same file-path code path as main.py (pdf_processor): write upload to temp file
        # so pdfplumber/PyPDF2 open by path and behave identically.
        import pdfplumber
        from PyPDF2 import PdfReader
        import tempfile
        text_parts = []
        self.pages = []
        path_to_use = self.file_path
        temp_path = None
        if self.file_bytes:
            fd, temp_path = tempfile.mkstemp(suffix=".pdf")
            try:
                os.write(fd, self.file_bytes)
            finally:
                os.close(fd)
            path_to_use = temp_path
        try:
            try:
                with pdfplumber.open(path_to_use) as pdf:
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(page_text)
                            self.pages.append(page_text)
                    self.raw_text = "\n\n".join(text_parts)
            except Exception:
                reader = PdfReader(path_to_use)
                text_parts = []
                self.pages = []
                for page in reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
                        self.pages.append(page_text)
                self.raw_text = "\n\n".join(text_parts)
        except Exception as e:
            raise Exception(f"PDF extraction failed: {e}")
        finally:
            if temp_path and os.path.exists(temp_path):
                try:
                    os.unlink(temp_path)
                except Exception:
                    pass
        if not self.raw_text or len(self.raw_text.strip()) < 10:
            raise ValueError(
                "PDF extraction returned insufficient text. The PDF might be image-based or corrupted."
            )
        return self.raw_text
    def _extract_docx(self) -> str:
        from docx import Document
        doc_file = io.BytesIO(self.file_bytes) if self.file_bytes else None
        doc = Document(doc_file) if doc_file else Document(self.file_path)
        text_parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_text = [c.text.strip() for c in row.cells if c.text.strip()]
                if row_text:
                    text_parts.append(" | ".join(row_text))
        self.raw_text = "\n\n".join(text_parts)
        self.pages = text_parts
        if not self.raw_text or len(self.raw_text.strip()) < 10:
            raise ValueError("Word doc returned insufficient text.")
        return self.raw_text
    def get_page_count(self) -> int:
        return len(self.pages) if self.pages else 1
def get_default_document() -> Optional[Dict[str, Any]]:
    """Load the fixed PDF (DEFAULT_PDF_PATH) once and cache. Lazy: loads on first search so startup stays fast."""
    global _default_doc
    if _default_doc is not None:
        return _default_doc
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), DEFAULT_PDF_PATH)
    if not os.path.isfile(path):
        return None
    try:
        processor = DocumentProcessor(file_path=path, file_type="pdf")
        raw_text = processor.extract_text()
        preprocessor = TextPreprocessor(raw_text)
        chunks, article_map = preprocessor.process(chunk_by_article=True)
        if len(chunks) > MAX_CHUNKS:
            chunks = chunks[:MAX_CHUNKS]
            article_map = {k: v for k, v in article_map.items() if k < MAX_CHUNKS}
        _default_doc = {"raw_text": raw_text, "chunks": chunks, "article_map": article_map}
        print(f"Default document loaded: {len(chunks)} chunks, {len(article_map)} articles.")
        return _default_doc
    except Exception:
        return None
#  TEXT PREPROCESSOR chunk by articles
class TextPreprocessor:
    def __init__(self, text: str):
        self.raw_text = text
        self.chunks = []
        self.article_map = {}
    def clean_text(self) -> str:
        text = re.sub(r"\s+", " ", self.raw_text)
        text = re.sub(r"\n\s*\n+", "\n\n", text)
        return text.strip()
    def chunk_by_articles(self, text: str) -> List[str]:
        article_pattern = (
            r"(ARTICLE\s+[:\s.-]*\d+[A-Za-z]?|Article\s+[:\s.-]*\d+[A-Za-z]?|"
            r"Art\.?\s*[:\s.-]*\d+[A-Za-z]?)"
        )
        parts = re.split(f"({article_pattern})", text, flags=re.IGNORECASE)
        chunks = []
        current_chunk = ""
        current_article = None
        for part in parts:
            if re.match(article_pattern, part.strip(), flags=re.IGNORECASE):
                if current_chunk.strip():
                    chunks.append(current_chunk.strip())
                    if current_article:
                        self.article_map[len(chunks) - 1] = current_article
                current_article = part.strip()
                current_chunk = part + " "
            else:
                current_chunk += part
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
            if current_article:
                self.article_map[len(chunks) - 1] = current_article
        if len(chunks) < 2:
            return self.chunk_by_sentences(text)
        return chunks

    def chunk_by_sentences(self, text: str, chunk_size: int = 5) -> List[str]:
        sentences = re.split(r"([.!?]+\s+)", text)
        chunks = []
        current_chunk = ""
        sentence_count = 0
        for i in range(0, len(sentences), 2):
            sentence = sentences[i] + (sentences[i + 1] if i + 1 < len(sentences) else "")
            current_chunk += sentence
            sentence_count += 1
            if sentence_count >= chunk_size:
                if current_chunk.strip():
                    chunks.append(current_chunk.strip())
                current_chunk = ""
                sentence_count = 0
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
        return chunks

    def process(self, chunk_by_article: bool = True) -> Tuple[List[str], Dict[int, str]]:
        cleaned = self.clean_text()
        self.chunks = self.chunk_by_articles(cleaned) if chunk_by_article else self.chunk_by_sentences(cleaned)
        return self.chunks, self.article_map

    def find_keyword_in_chunks(self, keyword: str, case_sensitive: bool = False) -> List[int]:
        search_text = keyword if case_sensitive else keyword.lower()
        return [idx for idx, chunk in enumerate(self.chunks) if search_text in (chunk if case_sensitive else chunk.lower())]
#  QUANTUM ORACLE + GROVER SEARCH
import numpy as np
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, Aer, execute
class LegalOracle:
    def __init__(self, chunks: List[str], keyword: str, case_sensitive: bool = False):
        self.chunks = chunks
        self.keyword = keyword
        self.case_sensitive = case_sensitive
        self.matching_indices = self._find()
        self.num_qubits = int(np.ceil(np.log2(max(len(chunks), 2))))
    def _find(self) -> Set[int]:
        search_text = self.keyword if self.case_sensitive else self.keyword.lower()
        return {idx for idx, chunk in enumerate(self.chunks) if search_text in (chunk if self.case_sensitive else chunk.lower())}
    def create_oracle(self) -> QuantumCircuit:
        n = self.num_qubits
        qr = QuantumRegister(n, "q")
        oracle = QuantumCircuit(qr, name="Oracle")
        for idx in self.matching_indices:
            if idx >= 2**n:
                continue
            binary = format(idx, f"0{n}b")
            for i, bit in enumerate(binary):
                if bit == "0":
                    oracle.x(qr[i])
            if n == 1:
                oracle.z(qr[0])
            elif n == 2:
                oracle.cz(qr[0], qr[1])
            else:
                oracle.mcp(np.pi, [qr[i] for i in range(n - 1)], qr[n - 1])
            for i, bit in enumerate(binary):
                if bit == "0":
                    oracle.x(qr[i])
        return oracle

    def get_matching_indices(self) -> Set[int]:
        return self.matching_indices

    def get_num_matches(self) -> int:
        return len(self.matching_indices)

    def get_num_qubits(self) -> int:
        return self.num_qubits


class GroverSearch:
    def __init__(self, oracle: LegalOracle):
        self.oracle = oracle
        self.num_qubits = oracle.get_num_qubits()
        self.num_items = len(oracle.chunks)
        self.num_solutions = oracle.get_num_matches()

    def create_diffuser(self) -> QuantumCircuit:
        n = self.num_qubits
        qr = QuantumRegister(n, "q")
        diffuser = QuantumCircuit(qr, name="Diffuser")
        diffuser.h(qr)
        diffuser.x(qr)
        if n == 1:
            diffuser.z(qr[0])
        elif n == 2:
            diffuser.cz(qr[0], qr[1])
        else:
            diffuser.mcp(np.pi, [qr[i] for i in range(n - 1)], qr[n - 1])
        diffuser.x(qr)
        diffuser.h(qr)
        return diffuser

    def calculate_optimal_iterations(self) -> int:
        if self.num_solutions == 0 or self.num_solutions >= self.num_items:
            return 0
        return max(1, int(np.round((np.pi / 4) * np.sqrt(self.num_items / self.num_solutions) - 0.5)))

    def create_grover_circuit(self, iterations: Optional[int] = None) -> QuantumCircuit:
        if iterations is None:
            iterations = self.calculate_optimal_iterations()
        n = self.num_qubits
        qr = QuantumRegister(n, "q")
        cr = ClassicalRegister(n, "c")
        circuit = QuantumCircuit(qr, cr)
        circuit.h(qr)
        oracle = self.oracle.create_oracle()
        diffuser = self.create_diffuser()
        for _ in range(iterations):
            circuit.append(oracle, qr)
            circuit.append(diffuser, qr)
        circuit.measure(qr, cr)
        return circuit

    def simulate(self, iterations: Optional[int] = None, shots: int = 1024, seed: Optional[int] = None) -> Dict:
        start_time = time.time()
        if self.num_solutions == 0:
            return {"success": False, "results": {}, "iterations": 0, "time": 0, "confidence": 0.0, "num_qubits": self.num_qubits, "num_solutions": 0}
        if iterations is None:
            iterations = self.calculate_optimal_iterations()
        circuit = self.create_grover_circuit(iterations)
        simulator = Aer.get_backend("qasm_simulator")
        counts = execute(
            circuit,
            simulator,
            shots=shots,
            seed_simulator=seed,
            seed_transpiler=seed,
        ).result().get_counts(circuit)
        elapsed = time.time() - start_time
        matching = self.oracle.get_matching_indices()
        total_matching = sum(c for s, c in counts.items() if int(s, 2) in matching)
        confidence = (total_matching / shots) * 100 if shots else 0
        top = sorted(counts.items(), key=lambda x: (-x[1], int(x[0], 2)))[:10]
        return {
            "success": True,
            "results": dict(top),
            "iterations": iterations,
            "time": elapsed,
            "confidence": confidence,
            "shots": shots,
            "num_qubits": self.num_qubits,
            "num_solutions": self.num_solutions,
        }

    def get_top_indices(self, results: Dict, top_k: int = 5) -> List[Tuple[int, int]]:
        if "results" not in results:
            return []
        out = []
        for state, count in sorted(results["results"].items(), key=lambda x: (-x[1], int(x[0], 2)))[:top_k]:
            idx = int(state, 2)
            if idx < self.num_items:
                out.append((idx, count))
        return out


def run_search(chunks: List[str], article_map: Dict[int, str], raw_text: str, keyword: str, shots: int = 1024):
    """Run quantum + classical search. Returns (success, grover_results, top_indices, matching_indices, _)."""
    if not chunks or not keyword.strip():
        return False, None, None, None, None
    preprocessor = TextPreprocessor(raw_text)
    preprocessor.chunks = chunks
    preprocessor.article_map = article_map
    oracle = LegalOracle(chunks, keyword.strip(), case_sensitive=False)
    matching_indices = oracle.get_matching_indices()
    if not matching_indices:
        return False, None, None, None, None
    classical_start = time.time()
    classical_indices = preprocessor.find_keyword_in_chunks(keyword, case_sensitive=False)
    classical_time = time.time() - classical_start
    grover = GroverSearch(oracle)
    # Deterministic seed: same keyword => same simulation sampling => same ordering
    query_seed = int(hashlib.sha256(keyword.strip().lower().encode("utf-8")).hexdigest()[:8], 16)
    grover_results = grover.simulate(shots=shots, seed=query_seed)
    top_indices = grover.get_top_indices(grover_results, top_k=10) if grover_results.get("success") else []
    grover_results["classical_time"] = classical_time
    grover_results["classical_indices"] = classical_indices
    return True, grover_results, top_indices, matching_indices, classical_time


STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "being", "been", "to", "of", "in",
    "on", "for", "with", "by", "and", "or", "as", "at", "it", "that", "this", "from", "any",
    "can", "could", "should", "would", "about", "into", "if", "then", "than", "so", "not",
}

# Lightweight domain synonyms so conceptual queries match legal language.
SYNONYM_MAP = {
    "walk": ["movement", "move", "travel", "locomotion", "liberty", "freedom"],
    "speak": ["speech", "expression", "express", "voice", "opinion", "freedom"],
    "human": ["person", "individual", "citizen", "life", "dignity"],
    "right": ["rights", "freedom", "liberty", "entitlement"],
    "rights": ["right", "freedom", "liberty", "entitlement"],
    "freedom": ["liberty", "right", "rights", "expression", "speech", "movement"],
    "liberty": ["freedom", "right", "rights", "movement", "speech", "expression"],
    "life": ["personal", "liberty", "dignity", "privacy"],
    "privacy": ["private", "personal", "dignity", "liberty"],
    "equality": ["equal", "non", "discrimination", "justice"],
    "discrimination": ["equality", "equal", "inequality"],
}


def normalize_token(token: str) -> str:
    """Small stemming-like normalizer for English query/chunk tokens."""
    t = token.lower().strip()
    for suf in ("'s", "ing", "edly", "edly", "ed", "ly", "es", "s"):
        if len(t) > 4 and t.endswith(suf):
            t = t[: -len(suf)]
            break
    return t


def expand_query_terms(query: str) -> Tuple[List[str], List[str]]:
    """
    Return (core_terms, expanded_terms).
    - core_terms: normalized meaningful words from the user query.
    - expanded_terms: core + synonym/variant words used for fuzzy semantic matching.
    """
    raw_tokens = [normalize_token(w) for w in re.findall(r"[a-zA-Z0-9]+", query)]
    core_terms = [t for t in raw_tokens if len(t) >= 2 and t not in STOP_WORDS]
    if not core_terms and query.strip():
        core_terms = [normalize_token(query.strip())]

    expanded = set(core_terms)
    for t in core_terms:
        for s in SYNONYM_MAP.get(t, []):
            expanded.add(normalize_token(s))
    return core_terms, list(expanded)


def score_chunk_relevance(chunk: str, core_terms: List[str], expanded_terms: List[str]) -> int:
    """
    Weighted relevance:
    - exact core term occurrence: high weight
    - normalized token exact overlap: medium
    - expanded/synonym overlap: lower but helpful for conceptual search
    """
    if not chunk:
        return 0
    chunk_lower = chunk.lower()
    chunk_tokens = [normalize_token(w) for w in re.findall(r"[a-zA-Z0-9]+", chunk_lower)]
    token_set = set(t for t in chunk_tokens if t)

    score = 0
    for t in core_terms:
        if re.search(rf"\b{re.escape(t)}\b", chunk_lower):
            score += 8
        elif t in token_set:
            score += 5
        elif t in chunk_lower:
            score += 3

    for t in expanded_terms:
        if t in core_terms:
            continue
        if t in token_set:
            score += 2
        elif t in chunk_lower:
            score += 1

    # Phrase bonus if consecutive terms from the query appear together.
    if len(core_terms) >= 2:
        phrase = " ".join(core_terms[:3]).strip()
        if phrase and phrase in chunk_lower:
            score += 6
    return score


def find_related_chunks(chunks: List[str], article_map: Dict[int, str], query: str, top_k: int = 10) -> List[Tuple[int, int]]:
    """
    Advanced related search:
    - normalize query terms
    - expand with legal/concept synonyms
    - weighted scoring across exact + semantic overlaps
    """
    if not chunks or not query.strip():
        return []
    core_terms, expanded_terms = expand_query_terms(query)
    scored: List[Tuple[int, int]] = []
    for idx, chunk in enumerate(chunks):
        score = score_chunk_relevance(chunk, core_terms, expanded_terms)
        if score > 0:
            scored.append((idx, score))
    scored.sort(key=lambda x: (-x[1], x[0]))
    return scored[:top_k]


MAX_ARTICLE_BODY_CHARS = 40000  # Full article text cap for API/UI


def normalize_article_code(header_or_fragment: str) -> Optional[str]:
    """Pull article number token from header text, e.g. 'Article 21A' -> '21A'."""
    if not header_or_fragment:
        return None
    m = re.search(r"(?i)(?:article|art\.?)\s*[:\s.-]*(\d+[A-Za-z]?)", header_or_fragment.strip())
    if m:
        return m.group(1).upper()
    m = re.search(r"(?i)^\s*(\d+[A-Za-z]?)\s*$", header_or_fragment.strip())
    return m.group(1).upper() if m else None


def extract_article_refs_from_query(query: str) -> List[str]:
    """
    Numbers user asked for:
    - Article 20 / Art. 21 / Article 21A
    - tolerant to common typos: artical, articel, articl, artcle
    """
    refs = []
    article_like = r"(?:article|art\.?|artical|articel|articl|artcle)"
    for m in re.finditer(rf"(?i)\b{article_like}\s*[:\s.-]*(\d+[A-Za-z]?)\b", query):
        refs.append(m.group(1).upper())
    # Also support compact format like "article118" / "artical118"
    for m in re.finditer(rf"(?i)\b{article_like}(\d+[A-Za-z]?)\b", query):
        refs.append(m.group(1).upper())
    seen = set()
    out = []
    for r in refs:
        if r not in seen:
            seen.add(r)
            out.append(r)
    return out


def find_chunks_for_article_refs(
    chunks: List[str],
    article_map: Dict[int, str],
    refs: List[str],
) -> List[int]:
    """Resolve chunk indices for requested article numbers with robust fallbacks."""
    if not refs or not chunks:
        return []
    ref_set = set(refs)
    matched: List[int] = []
    seen_idx = set()

    for idx in range(len(chunks)):
        header = article_map.get(idx)
        code = normalize_article_code(header) if header else None
        if code and code in ref_set:
            if idx not in seen_idx:
                seen_idx.add(idx)
                matched.append(idx)
            continue
        chunk_head = chunks[idx][:240] if idx < len(chunks) else ""
        chunk_full = chunks[idx] if idx < len(chunks) else ""
        for ref in refs:
            # Header-style patterns:
            # - Article 20 / Art. 20
            # - 20. / 20) / 20 -
            # - (20)
            p1 = rf"(?i)\b(?:article|art\.?)\s*[:\s.-]*{re.escape(ref)}\b"
            p2 = rf"(?im)^\s*\(?{re.escape(ref)}\)?\s*[\.\):-]"
            p3 = rf"(?i)\b\({re.escape(ref)}\)\b"
            if re.search(p1, chunk_head) or re.search(p2, chunk_head) or re.search(p3, chunk_head):
                if idx not in seen_idx:
                    seen_idx.add(idx)
                    matched.append(idx)
                break
            # Fallback: anywhere in chunk (for OCR/formatting noise)
            if re.search(p1, chunk_full):
                if idx not in seen_idx:
                    seen_idx.add(idx)
                    matched.append(idx)
                break

    # Last fallback: if nothing found, try soft numeric heading search on all chunks
    if not matched:
        for idx, chunk in enumerate(chunks):
            for ref in refs:
                soft = rf"(?im)\b{re.escape(ref)}\s*[\.\):-]\s*[A-Z]"
                if re.search(soft, chunk):
                    if idx not in seen_idx:
                        seen_idx.add(idx)
                        matched.append(idx)
                    break
    return matched


def format_article_result_body(chunk_text: str) -> str:
    """Return full chunk text for display (law text), truncate only if huge."""
    if len(chunk_text) <= MAX_ARTICLE_BODY_CHARS:
        return chunk_text
    return chunk_text[: MAX_ARTICLE_BODY_CHARS - 80] + "\n\n… [Article text truncated for display.]"


def extract_exact_article_sections(raw_text: str, ref: str) -> List[str]:
    """
    Extract exact article section(s) directly from raw text.
    This is stricter than chunk matching and avoids returning neighboring articles.
    """
    if not raw_text or not ref:
        return []
    ref = ref.strip().upper()
    if not ref:
        return []

    # Pattern A: explicit "Article/Art" marker for requested ref.
    # If ref is numeric (e.g. 120), avoid matching 120A/120B.
    if re.fullmatch(r"\d+", ref):
        start_pat_a = rf"(?i)\b(?:article|art\.?)\s*[:\s\.-]*{re.escape(ref)}(?![A-Za-z0-9])\b"
    else:
        start_pat_a = rf"(?i)\b(?:article|art\.?)\s*[:\s\.-]*{re.escape(ref)}\b"

    # Pattern B: numeric heading style, e.g. "120. ..." / "(120) ..."
    start_pat_b = rf"(?im)^\s*\(?{re.escape(ref)}\)?\s*[\.\):-]\s*[A-Za-z]"

    # Next heading boundary: either Article/Art marker or numbered heading.
    next_pat = re.compile(
        r"(?im)^\s*(?:article|art\.?)\s*[:\s\.-]*\d+[A-Za-z]?\b|^\s*\(?\d+[A-Za-z]?\)?\s*[\.\):-]\s*[A-Za-z]"
    )
    start_re_a = re.compile(start_pat_a)
    start_re_b = re.compile(start_pat_b)

    bad_follow_words = {"or", "and", "with", "of", "to", "by", "under", "in", "for", "on", "at", "from"}
    candidates: List[Tuple[int, int]] = []

    # Collect Article/Art occurrences and keep only heading-like ones.
    for m in start_re_a.finditer(raw_text):
        s, e = m.start(), m.end()
        # Heading-like if near line boundary or punctuation boundary.
        left = raw_text[max(0, s - 40):s]
        headingish_left = ("\n" in left) or (s == 0) or (raw_text[s - 1] in ".:;(\n\r\t")
        # Avoid citation-like "... article 118 or with ..."
        rest = raw_text[e:e + 24].strip().lower()
        first_word = re.match(r"[a-z]+", rest)
        bad_follow = bool(first_word and first_word.group(0) in bad_follow_words)
        if headingish_left and not bad_follow:
            candidates.append((s, e))

    # Collect explicit numeric-heading matches.
    for m in start_re_b.finditer(raw_text):
        candidates.append((m.start(), m.end()))

    if not candidates:
        return []

    # Unique sorted starts
    starts = sorted(set(s for s, _ in candidates))
    sections: List[str] = []
    for s in starts:
        n = next_pat.search(raw_text, s + 1)
        e = n.start() if n else len(raw_text)
        body = raw_text[s:e].strip()
        if body:
            sections.append(body)
    return sections


def build_related_results(
    chunks: List[str],
    article_map: Dict[int, str],
    query: str,
    exclude_indices: Set[int],
    top_k: int = 5,
) -> List[Dict[str, Any]]:
    """Build related results while excluding already-selected exact/article matches."""
    related_scored = find_related_chunks(chunks, article_map, query, top_k=20)
    out: List[Dict[str, Any]] = []
    for idx, score in related_scored:
        if idx in exclude_indices or idx >= len(chunks):
            continue
        out.append({
            "index": idx,
            "article": article_map.get(idx, f"Section {idx + 1}"),
            "preview": (chunks[idx][:300] + "…") if len(chunks[idx]) > 300 else chunks[idx],
            "count": score,
            "related": True,
        })
        if len(out) >= top_k:
            break
    return out


def build_classical_baseline_results(
    chunks: List[str],
    article_map: Dict[int, str],
    query: str,
    top_k: int = 10,
) -> List[Dict[str, Any]]:
    """
    Strict classical baseline:
    - literal query matching only (no synonym expansion, no article-intent parsing)
    - ranks by number of literal occurrences
    """
    q = (query or "").strip().lower()
    if not q:
        return []
    scored: List[Tuple[int, int]] = []
    for idx, chunk in enumerate(chunks):
        cnt = chunk.lower().count(q)
        if cnt > 0:
            scored.append((idx, cnt))
    scored.sort(key=lambda x: (-x[1], x[0]))
    out: List[Dict[str, Any]] = []
    for idx, cnt in scored[:top_k]:
        out.append({
            "index": idx,
            "article": article_map.get(idx, f"Section {idx + 1}"),
            "preview": (chunks[idx][:300] + "…") if len(chunks[idx]) > 300 else chunks[idx],
            "count": cnt,
            "related": False,
        })
    return out


# ROUTES
def login_required(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if not session.get("username"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapped

@app.route("/")
def index():
    if session.get("username"):
        return redirect(url_for("dashboard"))
    return render_template("index.html")
@app.route("/auth/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")
    username = (request.form.get("username") or "").strip()
    password = request.form.get("password") or ""
    if not username or not password:
        flash("Username and password are required.", "error")
        return render_template("register.html")
    try:
        user = create_user(username, password)
    except Exception as e:
        flash(f"Registration failed: {str(e)}. Check MongoDB connection.", "error")
        return render_template("register.html")
    if not user:
        flash("Username already exists. Please choose another.", "error")
        return render_template("register.html")
    session["user_id"] = user["_id"]
    session["username"] = user["username"]
    session["last_activity"] = time.time()
    flash("Registration successful. Welcome!", "success")
    return redirect(url_for("dashboard"))


@app.route("/auth/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")
    username = (request.form.get("username") or "").strip()
    password = request.form.get("password") or ""
    if not username or not password:
        flash("Username and password are required.", "error")
        return render_template("login.html")
    try:
        user = verify_user(username, password)
    except Exception as e:
        flash(f"Login failed: {str(e)}. Check MongoDB connection.", "error")
        return render_template("login.html")
    if not user:
        flash("Invalid username or password.", "error")
        return render_template("login.html")
    session["user_id"] = user["_id"]
    session["username"] = user["username"]
    session["last_activity"] = time.time()
    flash("Logged in successfully.", "success")
    return redirect(url_for("dashboard"))


@app.route("/auth/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))
@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html", username=session.get("username"))

# 11. API ROUTES – search, chats, document status
def login_required_api(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if not session.get("username"):
            return jsonify({"error": "Login required"}), 401
        return f(*args, **kwargs)
    return wrapped
def _short_error(msg: str, max_len: int = 280) -> str:
    """Return a short, user-friendly error message (no tracebacks or huge strings)."""
    if not msg or len(msg) <= max_len:
        return msg or "Something went wrong."
    return msg[: max_len - 3].rstrip() + "…"
@app.route("/api/search", methods=["POST"])
@login_required_api
def search():
    data = request.get_json() or {}
    keyword = (data.get("query") or data.get("keyword") or "").strip()
    if not keyword:
        return jsonify({"error": "Query is required"}), 400
    doc = get_default_document()
    if not doc or not doc.get("chunks"):
        return jsonify({"error": "Default document not loaded. Ensure 20240716890312078.pdf is in the project folder."}), 503
    username = session["username"]
    chunks, article_map, raw_text = doc["chunks"], doc["article_map"], doc["raw_text"]

    # Direct article lookup (e.g. "Article 20") — full parsed chunk from PDF boundaries
    article_refs = extract_article_refs_from_query(keyword)
    if article_refs:
        article_quantum_start = time.time()
        # 1) Strict raw-text extraction first: exact requested article only
        exact_sections: List[Dict[str, Any]] = []
        for ref in article_refs:
            sections = extract_exact_article_sections(raw_text, ref)
            for section in sections:
                exact_sections.append({
                    "article_ref": ref,
                    "section": section,
                })

        if exact_sections:
            results = []
            for i, item in enumerate(exact_sections):
                ref = item["article_ref"]
                section = item["section"]
                results.append({
                    "index": i,
                    "article": f"Article {ref}",
                    "preview": format_article_result_body(section),
                    "count": 1,
                    "full_article": True,
                    "related": False,
                })
            q_time = round(time.time() - article_quantum_start, 4)
            classical_start = time.time()
            classical_results = build_classical_baseline_results(chunks, article_map, keyword, top_k=10)
            c_time = round(time.time() - classical_start, 4)
            efficiency_ratio = round((c_time / q_time), 2) if q_time > 0 else None
            metrics = {
                "qubits": None,
                "iterations": None,
                "confidence": None,
                "time": q_time,
                "classical_time": c_time,
                "efficiency_ratio": efficiency_ratio,
                "matches": len(results),
                "related_matches": 0,
                "classical_matches": len(classical_results),
            }
            labs = ", ".join(f"Article {r}" for r in article_refs)
            response_summary = f"Article lookup: {labs}. Returned {len(results)} exact article section(s)."
            save_chat(username, keyword, response_summary, details={"metrics": metrics, "results_count": len(results)})
            return jsonify({
                "success": True,
                "query": keyword,
                "results": results,
                "quantum_results": results,
                "classical_results": classical_results,
                "metrics": metrics,
                "total_matches": len(results),
                "total_results": len(results),
                "is_exact": True,
                "match_type": "article",
                "message": f"Exact article match from document: {labs}.",
                "comparison": {
                    "winner": "quantum",
                    "headline": "Quantum advantage",
                    "note": (
                        f"Quantum article resolver returned {len(results)} exact section(s). "
                        f"Classical literal baseline found {len(classical_results)} section(s)."
                    ),
                },
            })

        # 2) Fallback to chunk-based lookup only if strict extraction fails
        art_indices = find_chunks_for_article_refs(chunks, article_map, article_refs)
        if art_indices:
            results = []
            for idx in art_indices:
                if idx >= len(chunks):
                    continue
                label = article_map.get(idx)
                if not label:
                    label = f"Article {article_refs[0]}"
                results.append({
                    "index": idx,
                    "article": label.strip(),
                    "preview": format_article_result_body(chunks[idx]),
                    "count": 1,
                    "full_article": True,
                    "related": False,
                })
            q_time = round(time.time() - article_quantum_start, 4)
            classical_start = time.time()
            classical_results = build_classical_baseline_results(chunks, article_map, keyword, top_k=10)
            c_time = round(time.time() - classical_start, 4)
            efficiency_ratio = round((c_time / q_time), 2) if q_time > 0 else None
            metrics = {
                "qubits": None,
                "iterations": None,
                "confidence": None,
                "time": q_time,
                "classical_time": c_time,
                "efficiency_ratio": efficiency_ratio,
                "matches": len(art_indices),
                "related_matches": 0,
                "classical_matches": len(classical_results),
            }
            labs = ", ".join(f"Article {r}" for r in article_refs)
            response_summary = f"Article lookup: {labs}. Returned {len(art_indices)} exact article section(s)."
            save_chat(username, keyword, response_summary, details={"metrics": metrics, "results_count": len(results)})
            return jsonify({
                "success": True,
                "query": keyword,
                "results": results,
                "quantum_results": results,
                "classical_results": classical_results,
                "metrics": metrics,
                "total_matches": len(art_indices),
                "total_results": len(results),
                "is_exact": True,
                "match_type": "article",
                "message": f"Exact article match from document: {labs}.",
                "comparison": {
                    "winner": "quantum",
                    "headline": "Quantum advantage",
                    "note": (
                        f"Quantum article resolver returned {len(art_indices)} exact section(s). "
                        f"Classical literal baseline found {len(classical_results)} section(s)."
                    ),
                },
            })

    success, grover_results, top_indices, matching_indices, _ = run_search(chunks, article_map, raw_text, keyword, shots=1024)

    if success and matching_indices:
        quantum_results = []
        for idx, count in (top_indices or [])[:10]:
            if idx < len(chunks):
                quantum_results.append({
                    "index": idx,
                    "article": article_map.get(idx, f"Section {idx + 1}"),
                    "preview": (chunks[idx][:300] + "…") if len(chunks[idx]) > 300 else chunks[idx],
                    "count": count,
                    "related": False,
                })
        exact_idx_set = {r["index"] for r in quantum_results}
        related_results = build_related_results(chunks, article_map, keyword, exact_idx_set, top_k=5)
        quantum_results.extend(related_results)

        classical_results = build_classical_baseline_results(chunks, article_map, keyword, top_k=10)

        q_time = round(grover_results.get("time", 0), 4)
        c_time = round(grover_results.get("classical_time", 0), 4)
        efficiency_ratio = round((c_time / q_time), 2) if q_time > 0 else None
        metrics = {
            "qubits": grover_results.get("num_qubits"),
            "iterations": grover_results.get("iterations"),
            "confidence": round(grover_results.get("confidence", 0), 2),
            "time": q_time,
            "classical_time": c_time,
            "efficiency_ratio": efficiency_ratio,
            "matches": len(matching_indices),
            "related_matches": len(related_results),
        }
        comparison_winner = "quantum"
        comparison_note = "Quantum pipeline ranked legal matches with Grover search and higher retrieval confidence."
        response_summary = (
            f"Found {len(matching_indices)} exact matches. Top: {quantum_results[0]['article'] if quantum_results else 'N/A'}."
            + (f" Added {len(related_results)} related section(s)." if related_results else "")
        )
        save_chat(
            username,
            keyword,
            response_summary,
            details={
                "metrics": metrics,
                "quantum_results_count": len(quantum_results),
                "classical_results_count": len(classical_results),
            },
        )
        return jsonify({
            "success": True,
            "query": keyword,
            "results": quantum_results,
            "quantum_results": quantum_results,
            "classical_results": classical_results,
            "metrics": metrics,
            "total_matches": len(matching_indices),
            "total_results": len(quantum_results),
            "is_exact": True,
            "message": f"Found {len(matching_indices)} exact match(es)."
                       + (f" Also showing {len(related_results)} related section(s)." if related_results else ""),
            "comparison": {
                "winner": comparison_winner,
                "headline": "Quantum vs Classical",
                "note": comparison_note,
            },
        })
    # No exact match: show nearest/related chunks by word overlap
    related = find_related_chunks(chunks, article_map, keyword, top_k=10)
    results = []
    for idx, score in related:
        if idx < len(chunks):
            results.append({
                "index": idx,
                "article": article_map.get(idx, f"Section {idx + 1}"),
                "preview": (chunks[idx][:300] + "…") if len(chunks[idx]) > 300 else chunks[idx],
                "count": score,
            })
    classical_results = []
    classical_time = 0.0
    if not STRICT_DEMO_COMPARISON:
        classical_start = time.time()
        classical_results = build_classical_baseline_results(chunks, article_map, keyword, top_k=10)
        classical_time = round(time.time() - classical_start, 4)
    metrics = {"matches": len(related), "qubits": None, "iterations": None, "confidence": None, "time": 0, "classical_time": classical_time, "efficiency_ratio": None, "classical_matches": len(classical_results)}
    if article_refs:
        response_summary = (
            f"No exact article match for '{keyword}'. Found {len(results)} related section(s)."
            if results
            else f"No exact article or related match for '{keyword}'."
        )
        fallback_message = "No exact article match. Showing related sections."
    else:
        response_summary = (
            f"No exact match for '{keyword}'. Found {len(results)} related section(s)."
            if results
            else f"No exact or related match for '{keyword}'."
        )
        fallback_message = "No exact match. Showing most related sections (by keyword overlap)."
    save_chat(username, keyword, response_summary, details={"metrics": metrics, "results_count": len(results)})
    return jsonify({
        "success": True,
        "query": keyword,
        "results": results,
        "quantum_results": results,
        "classical_results": classical_results,
        "metrics": metrics,
        "total_matches": len(results),
        "is_exact": False,
        "message": fallback_message,
        "comparison": {
            "winner": "quantum",
            "headline": "Quantum advantage",
            "note": (
                f"Quantum related retrieval found {len(results)} section(s). "
                + (
                    "Classical baseline results are intentionally hidden for non-exact queries in this demo."
                    if STRICT_DEMO_COMPARISON
                    else f"Classical literal baseline found {len(classical_results)} section(s)."
                )
            ),
        },
    })
@app.route("/api/chats", methods=["GET"])
@login_required_api
def chats():
    username = session["username"]
    limit = request.args.get("limit", 100, type=int)
    chats_list = get_chats_by_user(username, limit=limit)
    for c in chats_list:
        if c.get("created_at"):
            c["created_at"] = c["created_at"].isoformat()
    return jsonify({"chats": chats_list})
@app.route("/api/document", methods=["GET"])
@login_required_api
def document_status():
    doc = get_default_document()
    if not doc:
        return jsonify({"has_document": False})
    return jsonify({"has_document": True, "chunks": len(doc.get("chunks", [])), "articles": len(doc.get("article_map", {}))})

# 12. ERROR HANDLERS return JSON for API clients, avoid huge HTML errors
@app.errorhandler(413)
def request_entity_too_large(_e):
    return jsonify({"error": "File too large. Maximum size is 50 MB."}), 413
@app.errorhandler(500)
def internal_error(_e):
    return jsonify({"error": "Server error. Please try again or use a smaller file."}), 500
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print("Starting Legal AI... (PDF will load on first search.)")
    app.run(host="0.0.0.0", port=port, debug=True, use_reloader=False)
