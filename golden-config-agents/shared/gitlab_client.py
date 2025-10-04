"""
GitLab API Client
Low-level wrapper for GitLab API operations.
"""

import base64
import logging
from typing import Dict, Any, Optional, List
import urllib.parse

import requests
from requests.exceptions import RequestException

from config.settings import settings

logger = logging.getLogger(__name__)


class GitLabAPIError(Exception):
    """GitLab API error."""
    pass


class GitLabClient:
    """
    Low-level GitLab API client.
    
    Provides raw API access for:
    - Fetching merge request details
    - Getting file contents from branches
    - Posting comments
    - Fetching diffs
    """
    
    def __init__(
        self, 
        url: Optional[str] = None, 
        token: Optional[str] = None
    ):
        """
        Initialize GitLab client.
        
        Args:
            url: GitLab instance URL (defaults to settings)
            token: GitLab API token (defaults to settings)
        """
        self.url = (url or settings.gitlab_url).rstrip('/')
        self.token = token or settings.gitlab_token
        self.headers = {
            "PRIVATE-TOKEN": self.token,
            "Content-Type": "application/json"
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
    
    def _encode_project_id(self, project_id: str) -> str:
        """
        URL-encode project ID.
        
        Args:
            project_id: Project ID or path (e.g., "group/project")
            
        Returns:
            Encoded project ID
        """
        return urllib.parse.quote(project_id, safe='')
    
    def _make_request(
        self,
        method: str,
        endpoint: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Make API request with error handling.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint
            **kwargs: Additional request parameters
            
        Returns:
            Response JSON
            
        Raises:
            GitLabAPIError: On API errors
        """
        url = f"{self.url}/api/v4/{endpoint}"
        
        try:
            response = self.session.request(method, url, **kwargs)
            response.raise_for_status()
            return response.json()
            
        except RequestException as e:
            logger.error(f"GitLab API error: {e}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response: {e.response.text}")
            raise GitLabAPIError(f"GitLab API request failed: {str(e)}")
    
    # ========================================================================
    # Merge Request Operations
    # ========================================================================
    
    def get_merge_request(
        self, 
        project_id: str, 
        mr_iid: str
    ) -> Dict[str, Any]:
        """
        Get merge request details.
        
        Args:
            project_id: GitLab project ID or path
            mr_iid: Merge request IID (internal ID)
            
        Returns:
            MR details including source/target branches, author, etc.
            
        Example:
            >>> client = GitLabClient()
            >>> mr = client.get_merge_request("mygroup/myproject", "123")
            >>> print(mr["source_branch"])
        """
        encoded_project = self._encode_project_id(project_id)
        endpoint = f"projects/{encoded_project}/merge_requests/{mr_iid}"
        
        logger.info(f"Fetching MR {mr_iid} from project {project_id}")
        return self._make_request("GET", endpoint)
    
    def get_merge_request_changes(
        self, 
        project_id: str, 
        mr_iid: str
    ) -> Dict[str, Any]:
        """
        Get merge request changes (diffs).
        
        Args:
            project_id: GitLab project ID
            mr_iid: Merge request IID
            
        Returns:
            MR changes including file diffs
        """
        encoded_project = self._encode_project_id(project_id)
        endpoint = f"projects/{encoded_project}/merge_requests/{mr_iid}/changes"
        
        logger.info(f"Fetching changes for MR {mr_iid}")
        return self._make_request("GET", endpoint)
    
    def post_merge_request_comment(
        self,
        project_id: str,
        mr_iid: str,
        comment: str
    ) -> Dict[str, Any]:
        """
        Post a comment on a merge request.
        
        Args:
            project_id: GitLab project ID
            mr_iid: Merge request IID
            comment: Comment text (markdown supported)
            
        Returns:
            Created note/comment details
        """
        encoded_project = self._encode_project_id(project_id)
        endpoint = f"projects/{encoded_project}/merge_requests/{mr_iid}/notes"
        
        data = {"body": comment}
        
        logger.info(f"Posting comment on MR {mr_iid}")
        return self._make_request("POST", endpoint, json=data)
    
    # ========================================================================
    # Repository File Operations
    # ========================================================================
    
    def get_file_content(
        self, 
        project_id: str, 
        file_path: str, 
        ref: str = "main"
    ) -> Optional[str]:
        """
        Get file content from a specific branch/ref.
        
        Args:
            project_id: GitLab project ID or path
            file_path: Path to file in repository
            ref: Branch/tag/commit ref (default: "main")
            
        Returns:
            File content as string, or None if file not found
            
        Example:
            >>> client = GitLabClient()
            >>> content = client.get_file_content(
            ...     "mygroup/myproject",
            ...     "config/app.yaml",
            ...     ref="main"
            ... )
        """
        encoded_project = self._encode_project_id(project_id)
        encoded_path = urllib.parse.quote(file_path, safe='')
        endpoint = f"projects/{encoded_project}/repository/files/{encoded_path}"
        
        params = {"ref": ref}
        
        try:
            logger.info(f"Fetching file {file_path} from {ref} branch")
            response = self._make_request("GET", endpoint, params=params)
            
            # Decode base64 content
            content = response.get("content", "")
            return base64.b64decode(content).decode('utf-8')
            
        except GitLabAPIError as e:
            if "404" in str(e):
                logger.warning(f"File not found: {file_path} in {ref}")
                return None
            raise
    
    def list_repository_tree(
        self,
        project_id: str,
        path: str = "",
        ref: str = "main",
        recursive: bool = False
    ) -> List[Dict[str, Any]]:
        """
        List repository tree (files and directories).
        
        Args:
            project_id: GitLab project ID
            path: Path in repository (empty for root)
            ref: Branch/tag/commit ref
            recursive: Whether to list recursively
            
        Returns:
            List of files and directories
        """
        encoded_project = self._encode_project_id(project_id)
        endpoint = f"projects/{encoded_project}/repository/tree"
        
        params = {
            "ref": ref,
            "path": path,
            "recursive": recursive
        }
        
        logger.info(f"Listing repository tree at {path} (ref: {ref})")
        return self._make_request("GET", endpoint, params=params)
    
    # ========================================================================
    # Comparison Operations
    # ========================================================================
    
    def compare_branches(
        self,
        project_id: str,
        from_branch: str,
        to_branch: str
    ) -> Dict[str, Any]:
        """
        Compare two branches.
        
        Args:
            project_id: GitLab project ID
            from_branch: Source branch
            to_branch: Target branch
            
        Returns:
            Comparison results with diffs
        """
        encoded_project = self._encode_project_id(project_id)
        endpoint = f"projects/{encoded_project}/repository/compare"
        
        params = {
            "from": from_branch,
            "to": to_branch
        }
        
        logger.info(f"Comparing {from_branch} with {to_branch}")
        return self._make_request("GET", endpoint, params=params)


# ============================================================================
# Convenience Functions
# ============================================================================

def get_default_client() -> GitLabClient:
    """
    Get default GitLab client using settings.
    
    Returns:
        Configured GitLabClient instance
    """
    return GitLabClient()

