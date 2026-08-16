"""
Text Preprocessing Module
Handles cleaning, chunking, and organizing text by articles/sections
"""

import re
from typing import List, Dict, Tuple
import numpy as np


class TextPreprocessor:
    """Preprocesses and chunks legal text"""
    
    def __init__(self, text: str):
        """
        Initialize preprocessor
        
        Args:
            text: Raw text from PDF
        """
        self.raw_text = text
        self.chunks = []
        self.chunk_indices = []
        self.article_map = {}  # Maps chunk index to article number
        
    def clean_text(self) -> str:
        """
        Clean the text: remove extra whitespace, normalize line breaks
        
        Returns:
            Cleaned text
        """
        text = re.sub(r'\s+', ' ', self.raw_text)
        text = re.sub(r'\n\s*\n+', '\n\n', text)
        text = text.strip()
        return text
    
    def chunk_by_articles(self, text: str) -> List[str]:
        """
        Split text into chunks by articles (Article X, ART. X, etc.)
        
        Args:
            text: Cleaned text
            
        Returns:
            List of text chunks
        """

        article_pattern = r'(?i)(ARTICLE\s+\d+|ART\.\s*\d+|Article\s+\d+|Art\.\s*\d+)'
        
        parts = re.split(f'({article_pattern})', text)
        
        chunks = []
        current_chunk = ""
        current_article = None
        
        for i, part in enumerate(parts):
            if re.match(article_pattern, part.strip()):
                if current_chunk.strip():
                    chunks.append(current_chunk.strip())
                    if current_article:
                        self.article_map[len(chunks) - 1] = current_article
                
                current_article = part.strip()
                current_chunk = part + " "
            else:
                current_chunk += part
        
        # the  final chunk help in mapping
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
            if current_article:
                self.article_map[len(chunks) - 1] = current_article
        
        # If no articles found, chunk by sentences to avoid errors
        if len(chunks) < 2:
            return self.chunk_by_sentences(text)
        
        return chunks
    
    def chunk_by_sentences(self, text: str, chunk_size: int = 5) -> List[str]:
        """
        Split text into chunks by sentences
        
        Args:
            text: Cleaned text
            chunk_size: Number of sentences per chunk
            
        Returns:
            List of text chunks
        """
        # Split by sentences
        sentences = re.split(r'([.!?]+\s+)', text)
        
        # Group sentences into chunks
        chunks = []
        current_chunk = ""
        sentence_count = 0
        
        for i in range(0, len(sentences), 2):
            if i < len(sentences):
                sentence = sentences[i]
                if i + 1 < len(sentences):
                    sentence += sentences[i + 1]
                
                current_chunk += sentence
                sentence_count += 1
                
                if sentence_count >= chunk_size:
                    if current_chunk.strip():
                        chunks.append(current_chunk.strip())
                    current_chunk = ""
                    sentence_count = 0
        
        # Add remaining chunk
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def process(self, chunk_by_article: bool = True) -> Tuple[List[str], Dict[int, str]]:
        """
        Main processing function
        
        Args:
            chunk_by_article: If True, chunk by articles; else by sentences
            
        Returns:
            Tuple of (chunks list, article_map dictionary)
        """
        cleaned_text = self.clean_text()
        
        if chunk_by_article:
            self.chunks = self.chunk_by_articles(cleaned_text)
        else:
            self.chunks = self.chunk_by_sentences(cleaned_text)
        
        self.chunk_indices = list(range(len(self.chunks)))
        
        return self.chunks, self.article_map
    
    def get_chunks(self) -> List[str]:
        """Get processed chunks"""
        return self.chunks
    
    def get_chunk_count(self) -> int:
        """Get number of chunks"""
        return len(self.chunks)
    
    def get_chunk(self, index: int) -> str:
        """Get chunk at specific index"""
        if 0 <= index < len(self.chunks):
            return self.chunks[index]
        return None
    
    def find_keyword_in_chunks(self, keyword: str, case_sensitive: bool = False) -> List[int]:
        """
        Find chunks containing the keyword (classical search for comparison)
        
        Args:
            keyword: Search keyword
            case_sensitive: Whether search is case sensitive
            
        Returns:
            List of chunk indices containing the keyword
        """
        matching_indices = []
        search_text = keyword if case_sensitive else keyword.lower()
        
        for idx, chunk in enumerate(self.chunks):
            chunk_text = chunk if case_sensitive else chunk.lower()
            if search_text in chunk_text:
                matching_indices.append(idx)
        
        return matching_indices

