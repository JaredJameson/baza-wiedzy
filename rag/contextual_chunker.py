"""
Contextual Chunker.

Splits documents into chunks with context preservation.
"""

import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field


@dataclass
class Chunk:
    """A document chunk with metadata."""
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    context: Optional[str] = None  # Surrounding context
    
    @property
    def full_content(self) -> str:
        """Content with context prefix if available."""
        if self.context:
            return f"{self.context}\n\n{self.content}"
        return self.content


class ContextualChunker:
    """
    Chunks documents while preserving context.
    
    Features:
    - Markdown-aware splitting (headers, code blocks)
    - Overlap for context continuity
    - Metadata extraction from structure
    - Context prefix generation
    """
    
    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        min_chunk_size: int = 100,
        separators: Optional[List[str]] = None
    ):
        """
        Initialize chunker.
        
        Args:
            chunk_size: Target chunk size in characters
            chunk_overlap: Overlap between chunks
            min_chunk_size: Minimum chunk size
            separators: Custom separators (default: markdown-aware)
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size
        
        self.separators = separators or [
            "\n## ",      # H2 headers
            "\n### ",     # H3 headers  
            "\n#### ",    # H4 headers
            "\n```",      # Code blocks
            "\n\n",       # Paragraphs
            "\n",         # Lines
            ". ",         # Sentences
            " ",          # Words
        ]
    
    def chunk(
        self,
        content: str,
        source: str = "unknown",
        doc_type: str = "document"
    ) -> List[Chunk]:
        """
        Split content into chunks.
        
        Args:
            content: Document content
            source: Source identifier
            doc_type: Document type for metadata
        
        Returns:
            List of Chunk objects
        """
        
        if not content or len(content) < self.min_chunk_size:
            return [Chunk(
                content=content,
                metadata={"source": source, "type": doc_type}
            )] if content else []
        
        # Extract document title/context
        doc_context = self._extract_document_context(content)
        
        # Split into sections first (by headers)
        sections = self._split_by_headers(content)
        
        chunks = []
        
        for section_title, section_content in sections:
            # Build section context
            section_context = doc_context
            if section_title:
                section_context = f"{doc_context}\n\nSekcja: {section_title}" if doc_context else f"Sekcja: {section_title}"
            
            # Split section into chunks
            section_chunks = self._recursive_split(
                section_content,
                self.separators
            )
            
            for i, chunk_text in enumerate(section_chunks):
                if len(chunk_text.strip()) < self.min_chunk_size:
                    continue
                
                chunks.append(Chunk(
                    content=chunk_text.strip(),
                    metadata={
                        "source": source,
                        "type": doc_type,
                        "section": section_title,
                        "chunk_index": len(chunks),
                        "has_context": bool(section_context)
                    },
                    context=section_context
                ))
        
        return chunks
    
    def _extract_document_context(self, content: str) -> str:
        """Extract document title and summary for context."""
        
        lines = content.split("\n")[:10]
        
        # Look for H1 title
        for line in lines:
            if line.startswith("# "):
                return line[2:].strip()
        
        # Look for first non-empty line
        for line in lines:
            line = line.strip()
            if line and not line.startswith("#") and len(line) > 10:
                return line[:100] + "..." if len(line) > 100 else line
        
        return ""
    
    def _split_by_headers(self, content: str) -> List[tuple]:
        """
        Split content by markdown headers.
        
        Returns list of (header_title, content) tuples.
        """
        
        # Pattern for H2, H3, H4 headers
        header_pattern = r'^(#{2,4})\s+(.+)$'
        
        sections = []
        current_title = None
        current_content = []
        
        for line in content.split("\n"):
            match = re.match(header_pattern, line)
            
            if match:
                # Save previous section
                if current_content:
                    sections.append((
                        current_title,
                        "\n".join(current_content)
                    ))
                
                current_title = match.group(2).strip()
                current_content = [line]
            else:
                current_content.append(line)
        
        # Save last section
        if current_content:
            sections.append((
                current_title,
                "\n".join(current_content)
            ))
        
        return sections if sections else [(None, content)]
    
    def _recursive_split(
        self,
        text: str,
        separators: List[str]
    ) -> List[str]:
        """
        Recursively split text using separators.
        """
        
        if len(text) <= self.chunk_size:
            return [text]
        
        if not separators:
            # No more separators, force split
            return self._force_split(text)
        
        separator = separators[0]
        remaining_separators = separators[1:]
        
        # Split by current separator
        parts = text.split(separator)
        
        if len(parts) == 1:
            # Separator not found, try next
            return self._recursive_split(text, remaining_separators)
        
        # Merge parts to target chunk size
        chunks = []
        current_chunk = ""
        
        for i, part in enumerate(parts):
            # Add separator back (except for first part)
            if i > 0 and separator.strip():
                part = separator + part
            
            if len(current_chunk) + len(part) <= self.chunk_size:
                current_chunk += part
            else:
                # Save current chunk
                if current_chunk:
                    chunks.append(current_chunk)
                
                # Handle parts larger than chunk_size
                if len(part) > self.chunk_size:
                    sub_chunks = self._recursive_split(part, remaining_separators)
                    chunks.extend(sub_chunks[:-1])
                    current_chunk = sub_chunks[-1] if sub_chunks else ""
                else:
                    current_chunk = part
        
        if current_chunk:
            chunks.append(current_chunk)
        
        # Add overlap
        chunks = self._add_overlap(chunks)
        
        return chunks
    
    def _force_split(self, text: str) -> List[str]:
        """Force split text when no separators work."""
        
        chunks = []
        
        for i in range(0, len(text), self.chunk_size - self.chunk_overlap):
            chunk = text[i:i + self.chunk_size]
            chunks.append(chunk)
        
        return chunks
    
    def _add_overlap(self, chunks: List[str]) -> List[str]:
        """Add overlap between chunks."""
        
        if len(chunks) <= 1 or self.chunk_overlap == 0:
            return chunks
        
        result = []
        
        for i, chunk in enumerate(chunks):
            if i > 0:
                # Add end of previous chunk as prefix
                prev_overlap = chunks[i-1][-self.chunk_overlap:]
                
                # Find clean break point
                break_point = prev_overlap.find(". ")
                if break_point > 0:
                    prev_overlap = prev_overlap[break_point + 2:]
                
                chunk = prev_overlap + chunk
            
            result.append(chunk)
        
        return result


# Convenience function
def chunk_document(
    content: str,
    source: str = "unknown",
    doc_type: str = "document",
    chunk_size: int = 1000,
    chunk_overlap: int = 200
) -> List[Chunk]:
    """
    Chunk a document with default settings.
    
    Args:
        content: Document content
        source: Source identifier
        doc_type: Document type
        chunk_size: Target chunk size
        chunk_overlap: Overlap between chunks
    
    Returns:
        List of Chunk objects
    """
    
    chunker = ContextualChunker(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )
    
    return chunker.chunk(content, source, doc_type)


def chunk_markdown(content: str, source: str = "unknown") -> List[Chunk]:
    """Chunk markdown document with markdown-aware settings."""
    
    chunker = ContextualChunker(
        chunk_size=1200,
        chunk_overlap=200,
        separators=[
            "\n## ",
            "\n### ",
            "\n#### ",
            "\n```",
            "\n\n",
            "\n- ",  # List items
            "\n",
            ". ",
        ]
    )
    
    return chunker.chunk(content, source, "markdown")


def chunk_code(content: str, source: str = "unknown") -> List[Chunk]:
    """Chunk code/Python files."""
    
    chunker = ContextualChunker(
        chunk_size=800,
        chunk_overlap=100,
        separators=[
            "\nclass ",
            "\ndef ",
            "\n\n",
            "\n",
        ]
    )
    
    return chunker.chunk(content, source, "code")
