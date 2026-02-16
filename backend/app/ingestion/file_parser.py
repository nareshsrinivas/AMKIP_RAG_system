"""
File parser module for extracting text from different file formats
"""
import os
from typing import Optional, List
import io
from pathlib import Path
from pypdf import PdfReader
from docx import Document
try:
    import google.generativeai as genai
    from PIL import Image
    HAS_GEMINI_VISION = True
except ImportError:
    HAS_GEMINI_VISION = False

from ..core.logging import logger
from ..core.config import settings

class FileParser:
    """Class to handle text extraction from various file formats"""
    
    @staticmethod
    def _configure_gemini():
        if settings.GEMINI_API_KEY and HAS_GEMINI_VISION:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            return True
        return False

    @staticmethod
    def _transcribe_images_with_gemini(images: List[Image.Image]) -> str:
        """Use Gemini Vision to transcribe images"""
        try:
            if not FileParser._configure_gemini():
                return ""
            
            # Use gemini-1.5-flash for speed and vision capabilities
            model = genai.GenerativeModel('gemini-1.5-flash')
            transcription = ""
            
            logger.info(f"Sending {len(images)} images to Gemini for transcription...")
            
            for i, img in enumerate(images):
                try:
                    response = model.generate_content([
                        "You are a helpful assistant. Please transcribe the text in this document image exactly as it appears. If there are charts or graphs, describe them in detail. Ignore page numbers or headers if irrelevant.",
                        img
                    ])
                    transcription += f"\n[Page {i+1} Transcription]:\n{response.text}\n"
                except Exception as e:
                     logger.warning(f"Failed to transcribe page {i+1}: {e}")
                
            return transcription
        except Exception as e:
            logger.error(f"Error transcribing with Gemini: {e}")
            return ""

    @staticmethod
    def _extract_images_from_pdf(file_path: Path) -> List[Image.Image]:
        """Extract images from PDF pages as PIL Images"""
        images = []
        try:
            reader = PdfReader(str(file_path))
            for page in reader.pages:
                try:
                    for image_file_object in page.images:
                        try:
                            images.append(Image.open(io.BytesIO(image_file_object.data)))
                        except Exception as e:
                            logger.warning(f"Failed to process an image in PDF: {e}")
                except Exception as e:
                     # Some pages might not have images or error on access
                     pass
        except Exception as e:
            logger.error(f"Error extracting images from PDF: {e}")
        return images

    @staticmethod
    def extract_text(file_path: Path) -> str:
        """
        Extract text from file based on extension
        
        Args:
            file_path: Path to the file
            
        Returns:
            Extracted text content
        """
        ext = file_path.suffix.lower()
        
        try:
            if ext == '.pdf':
                return FileParser._parse_pdf(file_path)
            elif ext in ['.docx', '.doc']:
                return FileParser._parse_docx(file_path)
            else:
                # Default to text parsing for code/text files
                return FileParser._parse_text(file_path)
        except Exception as e:
            logger.error(f"Error parsing file {file_path}: {str(e)}")
            # Fallback to text parsing (might produce garbage for binary, but safer)
            return ""

    @staticmethod
    def _is_garbage_text(text: str) -> bool:
        """
        Check if text seems to be binary garbage/encoding errors
        Heuristic: Ratio of valid chars (alphanumeric + common punctuation)
        """
        if not text:
            return False
            
        valid_chars = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,;:'\"()[]{}!?-/@#$%^&*_=+\\|<>\n\r\t ")
        count = sum(1 for c in text if c in valid_chars)
        ratio = count / len(text)
        
        # If less than 80% valid chars, it's likely garbage
        return ratio < 0.8

    @staticmethod
    def _parse_pdf(file_path: Path) -> str:
        """Extract text from PDF"""
        text = ""
        try:
            reader = PdfReader(str(file_path))
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
            
            is_garbage = FileParser._is_garbage_text(text)
            
            if not text.strip() or is_garbage:
                reason = "empty text" if not text.strip() else "garbage/encoding errors"
                logger.warning(f"PDF {file_path} extraction failed ({reason}). Checking for images...")
                
                if HAS_GEMINI_VISION and settings.GEMINI_API_KEY:
                    logger.info("Attempting Smart Parsing with Gemini Vision...")
                    images = FileParser._extract_images_from_pdf(file_path)
                    if images:
                        transcribed_text = FileParser._transcribe_images_with_gemini(images)
                        if transcribed_text:
                             logger.info(f"Successfully transcribed {len(transcribed_text)} chars using Gemini Vision")
                             return f"[SMART PARSING: This document was transcribed from images]\n{transcribed_text}"
                
                return "Error: This document appears to be a scanned PDF or contains no text. Please upload a searchable PDF or ensure Gemini API is configured for image transcription."

            logger.info(f"Extracted {len(text)} characters from PDF")
            return text
        except Exception as e:
            logger.error(f"PDF parsing error: {str(e)}")
            raise

    @staticmethod
    def _parse_docx(file_path: Path) -> str:
        """Extract text from DOCX"""
        text = ""
        try:
            doc = Document(str(file_path))
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            logger.info(f"Extracted {len(text)} characters from DOCX")
            return text
        except Exception as e:
            logger.error(f"DOCX parsing error: {str(e)}")
            raise

    @staticmethod
    def _parse_text(file_path: Path) -> str:
        """Extract text from plain text files"""
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
        except Exception as e:
            logger.error(f"Text parsing error: {str(e)}")
            raise

file_parser = FileParser()
