"""
Link classifier module for routing different types of inputs
"""
from typing import Dict, Any, Literal
from urllib.parse import urlparse
import re

from ..core.logging import logger


SourceType = Literal["github", "website", "file", "unknown"]

class LinkClassifier:
    """Classifier for determining input source type"""
    
    def __init__(self):
        """Initialize classifier with patterns"""
        self.github_patterns = [
            r'github\.com',
            r'gitlab\.com',
            r'bitbucket\.org'
        ]
        
        self.file_extensions = {
            '.py', '.js', '.ts', '.java', '.cpp', '.c', '.h',
            '.txt', '.md', '.pdf', '.docx', '.doc', '.csv',
            '.json', '.yaml', '.yml', '.xml', '.html', '.css'
        }
    
    def classify(self, input_str: str) -> Dict[str, Any]:
        """
        Classify input string as github, website, file, or unknown
        
        Args:
            input_str: Input string to classify
            
        Returns:
            Dict with source_type and parsed information
        """
        input_str = input_str.strip()
        
        # Check if it's a URL
        if self._is_url(input_str):
            if self._is_github_url(input_str):
                return self._parse_github(input_str)
            else:
                return self._parse_website(input_str)
        
        # Check if it's a file path or name
        elif self._is_file(input_str):
            return self._parse_file(input_str)
        
        # Unknown type
        else:
            logger.warning(f"Could not classify input: {input_str}")
            return {
                "source_type": "unknown",
                "raw_input": input_str
            }
    
    def _is_url(self, text: str) -> bool:
        """Check if text is a URL"""
        try:
            result = urlparse(text)
            return all([result.scheme, result.netloc])
        except:
            return False
    
    def _is_github_url(self, url: str) -> bool:
        """Check if URL is a GitHub/GitLab/Bitbucket repository"""
        return any(re.search(pattern, url, re.IGNORECASE) for pattern in self.github_patterns)
    
    def _is_file(self, text: str) -> bool:
        """Check if text represents a file"""
        # Check for file extension
        return any(text.lower().endswith(ext) for ext in self.file_extensions)
    
    def _parse_github(self, url: str) -> Dict[str, Any]:
        """
        Parse GitHub repository URL
        
        Args:
            url: GitHub repository URL
            
        Returns:
            Dict with parsed GitHub information
        """
        parsed = urlparse(url)
        path_parts = parsed.path.strip('/').split('/')
        
        result = {
            "source_type": "github",
            "url": url,
            "platform": "github"
        }
        
        # Detect platform
        if "gitlab" in parsed.netloc:
            result["platform"] = "gitlab"
        elif "bitbucket" in parsed.netloc:
            result["platform"] = "bitbucket"
        
        # Extract owner and repo
        if len(path_parts) >= 2:
            result["owner"] = path_parts[0]
            result["repo"] = path_parts[1]
            result["full_name"] = f"{path_parts[0]}/{path_parts[1]}"
        
        # Extract branch if present
        if len(path_parts) >= 4 and path_parts[2] == "tree":
            result["branch"] = path_parts[3]
        else:
            result["branch"] = "main"  # Default branch
        
        logger.info(f"Classified as GitHub repo: {result.get('full_name', url)}")
        return result
    
    def _parse_website(self, url: str) -> Dict[str, Any]:
        """
        Parse website URL
        
        Args:
            url: Website URL
            
        Returns:
            Dict with parsed website information
        """
        parsed = urlparse(url)
        
        result = {
            "source_type": "website",
            "url": url,
            "domain": parsed.netloc,
            "path": parsed.path,
            "scheme": parsed.scheme
        }
        
        logger.info(f"Classified as website: {parsed.netloc}")
        return result
    
    def _parse_file(self, file_path: str) -> Dict[str, Any]:
        """
        Parse file path/name
        
        Args:
            file_path: File path or name
            
        Returns:
            Dict with parsed file information
        """
        import os
        
        file_name = os.path.basename(file_path)
        file_ext = os.path.splitext(file_name)[1]
        
        result = {
            "source_type": "file",
            "path": file_path,
            "name": file_name,
            "extension": file_ext
        }
        
        # Determine file type category
        code_extensions = {'.py', '.js', '.ts', '.java', '.cpp', '.c', '.h', '.go', '.rs'}
        doc_extensions = {'.txt', '.md', '.pdf', '.docx', '.doc'}
        data_extensions = {'.csv', '.json', '.yaml', '.yml', '.xml'}
        
        if file_ext in code_extensions:
            result["category"] = "code"
        elif file_ext in doc_extensions:
            result["category"] = "document"
        elif file_ext in data_extensions:
            result["category"] = "data"
        else:
            result["category"] = "other"
        
        logger.info(f"Classified as file: {file_name} ({result['category']})")
        return result


# Global classifier instance
link_classifier = LinkClassifier()
