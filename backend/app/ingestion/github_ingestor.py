"""
GitHub repository ingestor module
Clones and processes GitHub repositories
"""
from typing import List, Dict, Any, Optional
from pathlib import Path
import git
from github import Github
import os
import shutil

from ..core.config import settings
from ..core.logging import logger


class GitHubIngestor:
    """Ingestor for GitHub repositories"""
    
    def __init__(self):
        """Initialize GitHub client"""
        self.github_token = settings.GITHUB_TOKEN
        self.github_client = None
        if self.github_token:
            self.github_client = Github(self.github_token)
        
        self.clone_dir = Path(settings.UPLOAD_DIR) / "repos"
        self.clone_dir.mkdir(parents=True, exist_ok=True)
    
    def get_repo_info(self, owner: str, repo: str) -> Dict[str, Any]:
        """
        Get repository information from GitHub API
        
        Args:
            owner: Repository owner
            repo: Repository name
            
        Returns:
            Dict with repository metadata
        """
        try:
            if self.github_client:
                gh_repo = self.github_client.get_repo(f"{owner}/{repo}")
                
                return {
                    "name": gh_repo.name,
                    "full_name": gh_repo.full_name,
                    "description": gh_repo.description,
                    "language": gh_repo.language,
                    "stars": gh_repo.stargazers_count,
                    "forks": gh_repo.forks_count,
                    "default_branch": gh_repo.default_branch,
                    "topics": gh_repo.get_topics(),
                    "created_at": gh_repo.created_at.isoformat(),
                    "updated_at": gh_repo.updated_at.isoformat()
                }
            else:
                # Basic info without API
                return {
                    "full_name": f"{owner}/{repo}",
                    "default_branch": "main"
                }
        except Exception as e:
            logger.error(f"Error getting repo info: {str(e)}")
            return {"full_name": f"{owner}/{repo}"}
    
    def clone_repository(
        self,
        url: str,
        branch: str = "main",
        owner: str = "",
        repo: str = ""
    ) -> Path:
        """
        Clone GitHub repository
        
        Args:
            url: Repository URL
            branch: Branch to clone
            owner: Repository owner
            repo: Repository name
            
        Returns:
            Path to cloned repository
        """
        try:
            # Create unique directory for this repo
            repo_name = f"{owner}_{repo}" if owner and repo else url.split('/')[-1].replace('.git', '')
            repo_path = self.clone_dir / repo_name
            
            # Define error handler for read-only files (Windows specific)
            def handle_remove_readonly(func, path, exc):
                import errno
                import stat
                
                # Check for Python 3.12 (exc is exception object) or older (exc is exc_info tuple)
                exc_value = exc
                if isinstance(exc, tuple):
                    exc_value = exc[1]
                    
                if func in (os.rmdir, os.remove, os.unlink) and (
                    (isinstance(exc_value, OSError) and exc_value.errno == errno.EACCES) or
                    (isinstance(exc_value, PermissionError))
                ):
                    os.chmod(path, stat.S_IWRITE)
                    func(path)
                else:
                    raise

            # Remove existing directory
            if repo_path.exists():
                shutil.rmtree(repo_path, ignore_errors=False, onexc=handle_remove_readonly)
            
            # Clone repository
            logger.info(f"Cloning repository: {url}")
            git.Repo.clone_from(
                url,
                repo_path,
                branch=branch,
                depth=1  # Shallow clone for efficiency
            )
            
            logger.info(f"Repository cloned to: {repo_path}")
            return repo_path
            
        except Exception as e:
            logger.error(f"Error cloning repository: {str(e)}")
            raise
    
    def get_file_tree(self, repo_path: Path) -> List[Dict[str, Any]]:
        """
        Build file tree structure
        
        Args:
            repo_path: Path to repository
            
        Returns:
            List of file information dicts
        """
        files = []
        
        # Extensions to process
        code_extensions = {
            '.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.cpp', 
            '.c', '.h', '.go', '.rs', '.php', '.rb', '.swift'
        }
        doc_extensions = {'.md', '.txt', '.rst'}
        config_extensions = {'.json', '.yaml', '.yml', '.toml', '.ini'}
        
        # Walk through repository
        for root, dirs, filenames in os.walk(repo_path):
            # Skip common directories
            dirs[:] = [d for d in dirs if d not in {'.git', 'node_modules', '__pycache__', '.venv', 'venv', 'dist', 'build'}]
            
            for filename in filenames:
                file_path = Path(root) / filename
                relative_path = file_path.relative_to(repo_path)
                file_ext = file_path.suffix.lower()
                
                # Only process relevant files
                if file_ext in code_extensions or file_ext in doc_extensions or file_ext in config_extensions:
                    try:
                        # Get file stats
                        stats = file_path.stat()
                        
                        # Determine file type
                        if file_ext in code_extensions:
                            file_type = "code"
                        elif file_ext in doc_extensions:
                            file_type = "documentation"
                        else:
                            file_type = "configuration"
                        
                        files.append({
                            "path": str(relative_path),
                            "absolute_path": str(file_path),
                            "name": filename,
                            "extension": file_ext,
                            "type": file_type,
                            "size": stats.st_size,
                            "modified": stats.st_mtime
                        })
                    except Exception as e:
                        logger.warning(f"Error processing file {file_path}: {str(e)}")
        
        logger.info(f"Found {len(files)} files in repository")
        return files
    
    def read_file_content(self, file_path: Path) -> str:
        """
        Read file content
        
        Args:
            file_path: Path to file
            
        Returns:
            File content as string
        """
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {str(e)}")
            return ""
    
    async def ingest_repository(
        self,
        url: str,
        owner: str,
        repo: str,
        branch: str = "main"
    ) -> Dict[str, Any]:
        """
        Complete repository ingestion pipeline
        
        Args:
            url: Repository URL
            owner: Repository owner
            repo: Repository name
            branch: Branch to clone
            
        Returns:
            Dict with ingested repository data
        """
        try:
            # Get repository metadata
            repo_info = self.get_repo_info(owner, repo)
            
            # Clone repository
            repo_path = self.clone_repository(url, branch, owner, repo)
            
            # Build file tree
            file_tree = self.get_file_tree(repo_path)
            
            # Read file contents
            files_with_content = []
            for file_info in file_tree:
                content = self.read_file_content(Path(file_info["absolute_path"]))
                files_with_content.append({
                    **file_info,
                    "content": content
                })
            
            result = {
                "repository": repo_info,
                "files": files_with_content,
                "total_files": len(files_with_content),
                "repo_path": str(repo_path)
            }
            
            logger.info(f"Successfully ingested repository: {owner}/{repo}")
            return result
            
        except Exception as e:
            logger.error(f"Error ingesting repository: {str(e)}")
            raise


# Global GitHub ingestor instance
github_ingestor = GitHubIngestor()
