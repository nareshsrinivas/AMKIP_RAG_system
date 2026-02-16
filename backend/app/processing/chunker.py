"""
Chunker module for splitting documents into manageable pieces
"""
from typing import List, Dict, Any
import re
from dataclasses import dataclass

from ..core.logging import logger


@dataclass
class Chunk:
    """Data class for document chunks"""
    text: str
    metadata: Dict[str, Any]
    chunk_id: str
    start_index: int
    end_index: int


class DocumentChunker:
    """Intelligent document chunking with overlap"""
    
    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        separator: str = "\n\n"
    ):
        """
        Initialize chunker
        
        Args:
            chunk_size: Target size of each chunk in characters
            chunk_overlap: Number of overlapping characters between chunks
            separator: Primary separator for splitting
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separator = separator
    
    def chunk_text(
        self,
        text: str,
        metadata: Dict[str, Any] = None
    ) -> List[Chunk]:
        """
        Split text into chunks with overlap
        
        Args:
            text: Input text to chunk
            metadata: Additional metadata to attach to chunks
            
        Returns:
            List of Chunk objects
        """
        if metadata is None:
            metadata = {}
        
        chunks = []
        
        # Split by separator first
        sections = text.split(self.separator)
        
        current_chunk = ""
        current_start = 0
        chunk_index = 0
        
        for section in sections:
            # If adding this section exceeds chunk size
            if len(current_chunk) + len(section) > self.chunk_size and current_chunk:
                # Save current chunk
                chunk = Chunk(
                    text=current_chunk.strip(),
                    metadata={**metadata, "chunk_index": chunk_index},
                    chunk_id=f"{metadata.get('source', 'unknown')}_{chunk_index}",
                    start_index=current_start,
                    end_index=current_start + len(current_chunk)
                )
                chunks.append(chunk)
                
                # Start new chunk with overlap
                overlap_text = current_chunk[-self.chunk_overlap:] if len(current_chunk) > self.chunk_overlap else current_chunk
                current_chunk = overlap_text + self.separator + section
                current_start = current_start + len(current_chunk) - len(overlap_text) - len(self.separator)
                chunk_index += 1
            else:
                # Add section to current chunk
                if current_chunk:
                    current_chunk += self.separator + section
                else:
                    current_chunk = section
        
        # Add final chunk
        if current_chunk:
            chunk = Chunk(
                text=current_chunk.strip(),
                metadata={**metadata, "chunk_index": chunk_index},
                chunk_id=f"{metadata.get('source', 'unknown')}_{chunk_index}",
                start_index=current_start,
                end_index=current_start + len(current_chunk)
            )
            chunks.append(chunk)
        
        logger.info(f"Created {len(chunks)} chunks from text of length {len(text)}")
        return chunks
    
    def chunk_code(
        self,
        code: str,
        language: str,
        metadata: Dict[str, Any] = None
    ) -> List[Chunk]:
        """
        Split code into chunks respecting code structure
        
        Args:
            code: Source code to chunk
            language: Programming language
            metadata: Additional metadata
            
        Returns:
            List of Chunk objects
        """
        if metadata is None:
            metadata = {}
        
        metadata["language"] = language
        
        # For code, try to split by functions/classes
        if language in ["python", "py"]:
            return self._chunk_python(code, metadata)
        elif language in ["javascript", "js", "typescript", "ts"]:
            return self._chunk_javascript(code, metadata)
        else:
            # Fall back to regular chunking
            return self.chunk_text(code, metadata)
    
    def _chunk_python(self, code: str, metadata: Dict[str, Any]) -> List[Chunk]:
        """Chunk Python code by functions and classes"""
        chunks = []
        
        # Pattern to match function and class definitions
        pattern = r'^(class|def|async def)\s+\w+'
        
        lines = code.split('\n')
        current_chunk = ""
        current_start = 0
        chunk_index = 0
        line_index = 0
        
        for line in lines:
            # Check if this line starts a new definition
            if re.match(pattern, line.strip()) and len(current_chunk) > 100:
                # Save current chunk
                chunk = Chunk(
                    text=current_chunk.strip(),
                    metadata={**metadata, "chunk_index": chunk_index, "type": "code_block"},
                    chunk_id=f"{metadata.get('source', 'unknown')}_{chunk_index}",
                    start_index=current_start,
                    end_index=line_index
                )
                chunks.append(chunk)
                
                # Start new chunk
                current_chunk = line + '\n'
                current_start = line_index
                chunk_index += 1
            else:
                current_chunk += line + '\n'
            
            line_index += 1
        
        # Add final chunk
        if current_chunk.strip():
            chunk = Chunk(
                text=current_chunk.strip(),
                metadata={**metadata, "chunk_index": chunk_index, "type": "code_block"},
                chunk_id=f"{metadata.get('source', 'unknown')}_{chunk_index}",
                start_index=current_start,
                end_index=line_index
            )
            chunks.append(chunk)
        
        return chunks if chunks else self.chunk_text(code, metadata)
    
    def _chunk_javascript(self, code: str, metadata: Dict[str, Any]) -> List[Chunk]:
        """Chunk JavaScript/TypeScript code by functions"""
        chunks = []
        
        # Pattern to match function definitions
        pattern = r'^(function|const|let|var|class|async function)\s+\w+'
        
        lines = code.split('\n')
        current_chunk = ""
        current_start = 0
        chunk_index = 0
        line_index = 0
        
        for line in lines:
            if re.match(pattern, line.strip()) and len(current_chunk) > 100:
                chunk = Chunk(
                    text=current_chunk.strip(),
                    metadata={**metadata, "chunk_index": chunk_index, "type": "code_block"},
                    chunk_id=f"{metadata.get('source', 'unknown')}_{chunk_index}",
                    start_index=current_start,
                    end_index=line_index
                )
                chunks.append(chunk)
                
                current_chunk = line + '\n'
                current_start = line_index
                chunk_index += 1
            else:
                current_chunk += line + '\n'
            
            line_index += 1
        
        if current_chunk.strip():
            chunk = Chunk(
                text=current_chunk.strip(),
                metadata={**metadata, "chunk_index": chunk_index, "type": "code_block"},
                chunk_id=f"{metadata.get('source', 'unknown')}_{chunk_index}",
                start_index=current_start,
                end_index=line_index
            )
            chunks.append(chunk)
        
        return chunks if chunks else self.chunk_text(code, metadata)


# Global chunker instance
chunker = DocumentChunker()
