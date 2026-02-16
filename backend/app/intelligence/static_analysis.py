"""
Static code analysis module
Analyzes code for issues, complexity, and security vulnerabilities
"""
from typing import List, Dict, Any
from pathlib import Path
import subprocess
import json

from ..core.logging import logger


class StaticAnalyzer:
    """Static code analyzer using multiple tools"""
    
    def __init__(self):
        """Initialize analyzer"""
        self.supported_languages = {
            'python': ['.py'],
            'javascript': ['.js', '.jsx'],
            'typescript': ['.ts', '.tsx'],
            'java': ['.java'],
            'cpp': ['.cpp', '.cc', '.cxx', '.c', '.h', '.hpp']
        }
    
    def detect_language(self, file_path: str) -> str:
        """
        Detect programming language from file extension
        
        Args:
            file_path: Path to file
            
        Returns:
            Language name
        """
        ext = Path(file_path).suffix.lower()
        
        for lang, extensions in self.supported_languages.items():
            if ext in extensions:
                return lang
        
        return "unknown"
    
    async def analyze_python(self, file_path: str) -> Dict[str, Any]:
        """
        Analyze Python file
        
        Args:
            file_path: Path to Python file
            
        Returns:
            Analysis results dict
        """
        results = {
            "language": "python",
            "file": file_path,
            "issues": [],
            "metrics": {}
        }
        
        try:
            # Run Bandit for security issues
            bandit_issues = await self._run_bandit(file_path)
            results["issues"].extend(bandit_issues)
            
            # Calculate complexity with Radon
            metrics = await self._run_radon(file_path)
            results["metrics"] = metrics
            
        except Exception as e:
            logger.error(f"Error analyzing Python file {file_path}: {str(e)}")
        
        return results
    
    async def _run_bandit(self, file_path: str) -> List[Dict[str, Any]]:
        """Run Bandit security scanner"""
        issues = []
        
        try:
            # Run bandit
            result = subprocess.run(
                ['bandit', '-f', 'json', file_path],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.stdout:
                data = json.loads(result.stdout)
                for issue in data.get('results', []):
                    issues.append({
                        "type": "security",
                        "severity": issue.get('issue_severity', 'UNKNOWN'),
                        "confidence": issue.get('issue_confidence', 'UNKNOWN'),
                        "message": issue.get('issue_text', ''),
                        "line": issue.get('line_number', 0),
                        "tool": "bandit"
                    })
        
        except subprocess.TimeoutExpired:
            logger.warning(f"Bandit timeout for {file_path}")
        except Exception as e:
            logger.warning(f"Bandit error for {file_path}: {str(e)}")
        
        return issues
    
    async def _run_radon(self, file_path: str) -> Dict[str, Any]:
        """Run Radon complexity analyzer"""
        metrics = {
            "complexity": 0,
            "maintainability": 0,
            "loc": 0
        }
        
        try:
            # Cyclomatic complexity
            result = subprocess.run(
                ['radon', 'cc', '-j', file_path],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.stdout:
                data = json.loads(result.stdout)
                if data:
                    file_data = list(data.values())[0]
                    if file_data:
                        avg_complexity = sum(f.get('complexity', 0) for f in file_data) / len(file_data)
                        metrics["complexity"] = round(avg_complexity, 2)
            
            # Maintainability index
            result = subprocess.run(
                ['radon', 'mi', '-j', file_path],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.stdout:
                data = json.loads(result.stdout)
                if data:
                    file_data = list(data.values())[0]
                    metrics["maintainability"] = round(file_data.get('mi', 0), 2)
            
            # Lines of code
            result = subprocess.run(
                ['radon', 'raw', '-j', file_path],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.stdout:
                data = json.loads(result.stdout)
                if data:
                    file_data = list(data.values())[0]
                    metrics["loc"] = file_data.get('loc', 0)
        
        except Exception as e:
            logger.warning(f"Radon error for {file_path}: {str(e)}")
        
        return metrics
    
    async def analyze_file(self, file_path: str) -> Dict[str, Any]:
        """
        Analyze any supported file
        
        Args:
            file_path: Path to file
            
        Returns:
            Analysis results
        """
        language = self.detect_language(file_path)
        
        if language == "python":
            return await self.analyze_python(file_path)
        else:
            # For other languages, return basic structure
            return {
                "language": language,
                "file": file_path,
                "issues": [],
                "metrics": {},
                "note": f"Full analysis not yet implemented for {language}"
            }
    
    async def analyze_repository(self, repo_path: str, files: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Analyze all files in repository
        
        Args:
            repo_path: Path to repository
            files: List of file info dicts
            
        Returns:
            List of analysis results
        """
        results = []
        
        for file_info in files:
            if file_info.get("type") == "code":
                try:
                    analysis = await self.analyze_file(file_info["absolute_path"])
                    analysis["relative_path"] = file_info["path"]
                    results.append(analysis)
                except Exception as e:
                    logger.error(f"Error analyzing {file_info['path']}: {str(e)}")
        
        logger.info(f"Analyzed {len(results)} files")
        return results


# Global analyzer instance
static_analyzer = StaticAnalyzer()
