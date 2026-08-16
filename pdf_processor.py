"""
Document Processing Module
Handles loading and extraction of text from PDF and Word documents
"""

import pdfplumber
from PyPDF2 import PdfReader
from typing import List, Optional
import os


class DocumentProcessor:
    """Processes PDF and Word files and extracts text content"""
    
    def __init__(self, file_path: str = None, file_bytes: bytes = None, file_type: str = None):
        """
        Initialize document processor
        
        Args:
            file_path: Path to the document file (for local files)
            file_bytes: File bytes (for uploaded files)
            file_type: Type of file ('pdf' or 'docx')
        """
        self.file_path = file_path
        self.file_bytes = file_bytes
        self.file_type = file_type or self._detect_file_type()
        self.raw_text = ""
        self.pages = []
        
    def _detect_file_type(self) -> str:
        """Detect file type from path or bytes"""
        if self.file_path:
            ext = os.path.splitext(self.file_path)[1].lower()
            if ext == '.pdf':
                return 'pdf'
            elif ext in ['.doc', '.docx']:
                return 'docx'
        
        # Try to detect from bytes (magic numbers)
        if self.file_bytes:
            if self.file_bytes[:4] == b'%PDF':
                return 'pdf'
            elif self.file_bytes[:2] == b'PK':  # docx is a zip file
                return 'docx'
        
        return 'pdf'  # Default to PDF
    
    def extract_text(self) -> str:
        """
        Extract text from document (PDF or Word)
        
        Returns:
            Extracted text as string
        """
        if self.file_type == 'pdf':
            return self._extract_pdf_text()
        elif self.file_type == 'docx':
            return self._extract_docx_text()
        else:
            raise ValueError(f"Unsupported file type: {self.file_type}")
    
    def _extract_pdf_text(self) -> str:
        """Extract text from PDF"""
        try:
            # If we have file bytes, write to temp file or use BytesIO
            if self.file_bytes:
                import io
                pdf_file = io.BytesIO(self.file_bytes)
                
                # Try pdfplumber first
                try:
                    with pdfplumber.open(pdf_file) as pdf:
                        text_parts = []
                        for page in pdf.pages:
                            page_text = page.extract_text()
                            if page_text:
                                text_parts.append(page_text)
                                self.pages.append(page_text)
                        self.raw_text = "\n\n".join(text_parts)
                except Exception as e:
                    # Fallback to PyPDF2
                    pdf_file.seek(0)
                    reader = PdfReader(pdf_file)
                    text_parts = []
                    for page in reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(page_text)
                            self.pages.append(page_text)
                    self.raw_text = "\n\n".join(text_parts)
            else:
                # Use file path
                try:
                    with pdfplumber.open(self.file_path) as pdf:
                        text_parts = []
                        for page in pdf.pages:
                            page_text = page.extract_text()
                            if page_text:
                                text_parts.append(page_text)
                                self.pages.append(page_text)
                        self.raw_text = "\n\n".join(text_parts)
                except Exception as e:
                    reader = PdfReader(self.file_path)
                    text_parts = []
                    for page in reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(page_text)
                            self.pages.append(page_text)
                    self.raw_text = "\n\n".join(text_parts)
        except Exception as e:
            raise Exception(f"PDF extraction failed: {e}")
        
        if not self.raw_text or len(self.raw_text.strip()) < 10:
            raise ValueError("PDF extraction returned insufficient text. The PDF might be image-based or corrupted.")
        
        return self.raw_text
    
    def _extract_docx_text(self) -> str:
        """Extract text from Word document"""
        try:
            from docx import Document
            import io
            
            if self.file_bytes:
                doc_file = io.BytesIO(self.file_bytes)
                doc = Document(doc_file)
            else:
                doc = Document(self.file_path)
            
            text_parts = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text_parts.append(paragraph.text)
                    self.pages.append(paragraph.text)
            
            # Also extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text.strip())
                    if row_text:
                        text_parts.append(" | ".join(row_text))
            
            self.raw_text = "\n\n".join(text_parts)
            
        except ImportError:
            raise ImportError("python-docx is required for Word document processing. Install it with: pip install python-docx")
        except Exception as e:
            raise Exception(f"Word document extraction failed: {e}")
        
        if not self.raw_text or len(self.raw_text.strip()) < 10:
            raise ValueError("Word document extraction returned insufficient text.")
        
        return self.raw_text
    
    def get_page_count(self) -> int:
        """Get the number of pages/sections in the document"""
        return len(self.pages) if self.pages else 1
    
    def get_text(self) -> str:
        """Get the extracted text"""
        if not self.raw_text:
            self.extract_text()
        return self.raw_text


# Keep backward compatibility
class PDFProcessor(DocumentProcessor):
    """Backward compatibility alias"""
    pass

