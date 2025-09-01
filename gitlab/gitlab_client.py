"""GitLab Python Client for REST API v4."""

import logging
import requests
import base64
from typing import Optional, Dict, Any, List, Union
from urllib.parse import quote

from .exceptions import (
    AuthenticationError,
    NotFoundError, 
    RateLimitError,
    TimeoutError,
    ServerError,
    ValidationError
)


class GitLabClient:
    """Comprehensive GitLab REST API v4 client with full endpoint coverage."""
    
    def __init__(self, url: str, token: str, project_id: str):
        """Initialize GitLab client.
        
        Args:
            url: Base GitLab URL
            token: Private access token for authentication
            project_id: Project ID (numeric) or path (group/project)
        """
        self.url = url.rstrip('/')
        self.token = token
        self.project_id = project_id
        self.project_path: Optional[str] = None
        self._session = self._create_session()
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
    
    def _create_session(self) -> requests.Session:
        """Create configured HTTP session with authentication."""
        session = requests.Session()
        session.headers.update({
            'PRIVATE-TOKEN': self.token,
            'User-Agent': 'GitLab-Python-Client/1.0.0'
        })
        return session
    
    def connect(self) -> bool:
        """Connect to GitLab and validate credentials.
        
        Returns:
            True if connection successful
            
        Raises:
            AuthenticationError: Invalid credentials
            NotFoundError: Project not found
            TimeoutError: Connection timeout
            ServerError: Server error (5xx)
        """
        try:
            # Validate authentication
            user_info = self._get_current_user()
            if not user_info:
                raise AuthenticationError("Failed to authenticate with provided token")
            
            # Get project information
            project_info = self._get_project_info()
            if not project_info:
                raise NotFoundError(f"Project '{self.project_id}' not found")
                
            self.project_path = project_info.get('path_with_namespace', self.project_id)
            project_name = project_info.get('name', 'Unknown')
            
            self.logger.info(f"Connected to GitLab - Project: {project_name}")
            return True
            
        except requests.exceptions.Timeout as e:
            raise TimeoutError(f"Connection timeout: {e}")
        except requests.exceptions.ConnectionError as e:
            raise TimeoutError(f"Connection error: {e}")
        except (AuthenticationError, NotFoundError, TimeoutError, ServerError):
            # Re-raise our custom exceptions
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error connecting to GitLab: {e}")
            raise
    
    def _get_current_user(self) -> Optional[Dict[str, Any]]:
        """Get current user information to validate authentication."""
        try:
            response = self._make_request('GET', '/api/v4/user')
            return response
        except AuthenticationError:
            return None
    
    def _get_project_info(self) -> Optional[Dict[str, Any]]:
        """Get project information."""
        try:
            if self.project_id.isdigit():
                # Numeric project ID
                endpoint = f'/api/v4/projects/{self.project_id}'
            else:
                # Project path - needs URL encoding
                encoded_path = quote(self.project_id, safe='')
                endpoint = f'/api/v4/projects/{encoded_path}'
                
            response = self._make_request('GET', endpoint)
            return response
            
        except NotFoundError:
            return None
    
    def _make_request(self, method: str, endpoint: str, **kwargs) -> Any:
        """Make HTTP request with error handling.
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE)
            endpoint: API endpoint path
            **kwargs: Additional arguments for requests
            
        Returns:
            Response JSON data
            
        Raises:
            AuthenticationError: 401 status
            NotFoundError: 404 status  
            RateLimitError: 429 status
            ServerError: 5xx status
            ValidationError: 400, 422 status
        """
        url = f"{self.url}{endpoint}"
        
        # Set default timeout
        kwargs.setdefault('timeout', 30)
        
        try:
            response = self._session.request(method, url, **kwargs)
            
            # Handle different status codes
            if response.status_code == 401:
                raise AuthenticationError("Authentication failed - invalid token")
            elif response.status_code == 404:
                raise NotFoundError(f"Resource not found: {endpoint}")
            elif response.status_code == 429:
                retry_after = response.headers.get('Retry-After')
                raise RateLimitError(
                    "Rate limit exceeded", 
                    retry_after=int(retry_after) if retry_after else None,
                    status_code=429
                )
            elif response.status_code in (400, 422):
                raise ValidationError(
                    f"Validation error: {response.text}",
                    status_code=response.status_code
                )
            elif 500 <= response.status_code < 600:
                raise ServerError(
                    f"Server error: {response.text}",
                    status_code=response.status_code
                )
            
            # Raise for other HTTP errors
            response.raise_for_status()
            
            # Return JSON if possible, otherwise text
            try:
                return response.json()
            except ValueError:
                return response.text
                
        except requests.exceptions.Timeout as e:
            raise TimeoutError(f"Request timeout: {e}")
        except requests.exceptions.ConnectionError as e:
            raise TimeoutError(f"Connection error: {e}")
        except (AuthenticationError, NotFoundError, RateLimitError, 
                ValidationError, ServerError, TimeoutError):
            # Re-raise our custom exceptions
            raise
        except Exception as e:
            self.logger.error(f"Unexpected error in request: {e}")
            raise
    
    # Projects API Methods
    
    def list_projects(self, page: Optional[int] = None, per_page: Optional[int] = None,
                     owned: Optional[bool] = None, membership: Optional[bool] = None,
                     search: Optional[str] = None, **params) -> List[Dict[str, Any]]:
        """List projects accessible by the authenticated user.
        
        Args:
            page: Page number for pagination
            per_page: Number of items per page (max 100)
            owned: Limit to owned projects only
            membership: Limit to projects where user is a member
            search: Search string for project name/path
            **params: Additional query parameters
            
        Returns:
            List of project dictionaries
        """
        endpoint = '/api/v4/projects'
        query_params = {}
        
        if page is not None:
            query_params['page'] = page
        if per_page is not None:
            query_params['per_page'] = per_page
        if owned is not None:
            query_params['owned'] = 'true' if owned else 'false'
        if membership is not None:
            query_params['membership'] = 'true' if membership else 'false'
        if search is not None:
            query_params['search'] = search
            
        query_params.update(params)
        
        return self._make_request('GET', endpoint, params=query_params)
    
    def get_project(self, project_id) -> Dict[str, Any]:
        """Get a specific project by ID or path.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            
        Returns:
            Project dictionary
            
        Raises:
            NotFoundError: Project not found
        """
        if str(project_id).isdigit():
            endpoint = f'/api/v4/projects/{project_id}'
        else:
            encoded_path = quote(str(project_id), safe='')
            endpoint = f'/api/v4/projects/{encoded_path}'
            
        return self._make_request('GET', endpoint)
    
    def create_project(self, name: str, path: Optional[str] = None,
                      description: Optional[str] = None,
                      visibility: str = 'private', **kwargs) -> Dict[str, Any]:
        """Create a new project.
        
        Args:
            name: Project name
            path: Project path (defaults to name if not provided)
            description: Project description
            visibility: Project visibility ('private', 'internal', 'public')
            **kwargs: Additional project parameters
            
        Returns:
            Created project dictionary
            
        Raises:
            ValidationError: Invalid parameters
        """
        endpoint = '/api/v4/projects'
        
        data = {
            'name': name,
            'visibility': visibility
        }
        
        if path is not None:
            data['path'] = path
        if description is not None:
            data['description'] = description
            
        data.update(kwargs)
        
        return self._make_request('POST', endpoint, json=data)
    
    def update_project(self, project_id, **kwargs) -> Dict[str, Any]:
        """Update an existing project.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            **kwargs: Project fields to update
            
        Returns:
            Updated project dictionary
            
        Raises:
            NotFoundError: Project not found
            ValidationError: Invalid parameters
        """
        if str(project_id).isdigit():
            endpoint = f'/api/v4/projects/{project_id}'
        else:
            encoded_path = quote(str(project_id), safe='')
            endpoint = f'/api/v4/projects/{encoded_path}'
            
        return self._make_request('PUT', endpoint, json=kwargs)
    
    def delete_project(self, project_id) -> bool:
        """Delete a project.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            
        Returns:
            True if deletion successful
            
        Raises:
            NotFoundError: Project not found
        """
        if str(project_id).isdigit():
            endpoint = f'/api/v4/projects/{project_id}'
        else:
            encoded_path = quote(str(project_id), safe='')
            endpoint = f'/api/v4/projects/{encoded_path}'
            
        self._make_request('DELETE', endpoint)
        return True
    
    def search_projects(self, search_term: str, **params) -> List[Dict[str, Any]]:
        """Search for projects by name or path.
        
        Args:
            search_term: Search term for project name/path
            **params: Additional search parameters
            
        Returns:
            List of matching project dictionaries
        """
        return self.list_projects(search=search_term, **params)
    
    def list_user_projects(self, **params) -> List[Dict[str, Any]]:
        """List projects owned by the authenticated user.
        
        Args:
            **params: Additional query parameters
            
        Returns:
            List of owned project dictionaries
        """
        return self.list_projects(owned=True, **params)
    
    # Repository Files API Methods
    
    def list_repository_tree(self, path: Optional[str] = None, ref: str = "main",
                           recursive: bool = False, **params) -> List[Dict[str, Any]]:
        """List repository tree (files and directories).
        
        Args:
            path: Path inside repository (root if None)
            ref: Branch/tag/commit reference
            recursive: Get tree recursively
            **params: Additional query parameters
            
        Returns:
            List of file/directory dictionaries
        """
        endpoint = f'/api/v4/projects/{self.project_id}/repository/tree'
        query_params = {'ref': ref}
        
        if path is not None:
            query_params['path'] = path
        if recursive:
            query_params['recursive'] = 'true'
            
        query_params.update(params)
        
        return self._make_request('GET', endpoint, params=query_params)
    
    def get_file_content(self, file_path: str, ref: str = "main") -> Dict[str, Any]:
        """Get file content and metadata.
        
        Args:
            file_path: Path to file in repository
            ref: Branch/tag/commit reference
            
        Returns:
            File dictionary with content and metadata
            
        Raises:
            NotFoundError: File not found
        """
        encoded_path = quote(file_path, safe='')
        endpoint = f'/api/v4/projects/{self.project_id}/repository/files/{encoded_path}'
        query_params = {'ref': ref}
        
        return self._make_request('GET', endpoint, params=query_params)
    
    def get_file_raw(self, file_path: str, ref: str = "main") -> bytes:
        """Get raw file content as bytes.
        
        Args:
            file_path: Path to file in repository
            ref: Branch/tag/commit reference
            
        Returns:
            Raw file content as bytes
            
        Raises:
            NotFoundError: File not found
        """
        encoded_path = quote(file_path, safe='')
        endpoint = f'/api/v4/projects/{self.project_id}/repository/files/{encoded_path}/raw'
        query_params = {'ref': ref}
        
        # Override default JSON parsing for raw content
        url = f"{self.url}{endpoint}"
        kwargs = {'params': query_params, 'timeout': 30}
        
        try:
            response = self._session.request('GET', url, **kwargs)
            
            # Handle errors using same logic as _make_request
            if response.status_code == 401:
                raise AuthenticationError("Authentication failed - invalid token")
            elif response.status_code == 404:
                raise NotFoundError(f"File not found: {file_path}")
            elif response.status_code == 429:
                retry_after = response.headers.get('Retry-After')
                raise RateLimitError(
                    "Rate limit exceeded",
                    retry_after=int(retry_after) if retry_after else None
                )
            elif 500 <= response.status_code < 600:
                raise ServerError(f"Server error: {response.text}")
                
            response.raise_for_status()
            return response.content
            
        except requests.exceptions.Timeout as e:
            raise TimeoutError(f"Request timeout: {e}")
        except requests.exceptions.ConnectionError as e:
            raise TimeoutError(f"Connection error: {e}")
    
    def create_file(self, file_path: str, content: Union[str, bytes],
                   commit_message: str, branch: str = "main",
                   encoding: str = "text", author_email: Optional[str] = None,
                   author_name: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """Create a new file in repository.
        
        Args:
            file_path: Path for new file in repository
            content: File content (string or bytes)
            commit_message: Commit message
            branch: Target branch
            encoding: Content encoding ('text' or 'base64')
            author_email: Author email (optional)
            author_name: Author name (optional)
            **kwargs: Additional parameters
            
        Returns:
            Created file information
            
        Raises:
            ValidationError: Invalid parameters
        """
        encoded_path = quote(file_path, safe='')
        endpoint = f'/api/v4/projects/{self.project_id}/repository/files/{encoded_path}'
        
        # Handle content encoding
        if isinstance(content, bytes):
            if encoding == "text":
                content = content.decode('utf-8')
            else:  # base64
                content = base64.b64encode(content).decode('ascii')
        elif encoding == "base64" and isinstance(content, str):
            # If string content but base64 encoding requested
            content = base64.b64encode(content.encode('utf-8')).decode('ascii')
            
        data = {
            'branch': branch,
            'commit_message': commit_message,
            'content': content,
            'encoding': encoding
        }
        
        if author_email:
            data['author_email'] = author_email
        if author_name:
            data['author_name'] = author_name
            
        data.update(kwargs)
        
        return self._make_request('POST', endpoint, json=data)
    
    def update_file(self, file_path: str, content: Union[str, bytes],
                   commit_message: str, branch: str = "main", 
                   encoding: str = "text", last_commit_id: Optional[str] = None,
                   **kwargs) -> Dict[str, Any]:
        """Update existing file in repository.
        
        Args:
            file_path: Path to file in repository
            content: Updated file content
            commit_message: Commit message
            branch: Target branch  
            encoding: Content encoding ('text' or 'base64')
            last_commit_id: Last commit ID for conflict detection
            **kwargs: Additional parameters
            
        Returns:
            Updated file information
            
        Raises:
            NotFoundError: File not found
            ValidationError: Invalid parameters
        """
        encoded_path = quote(file_path, safe='')
        endpoint = f'/api/v4/projects/{self.project_id}/repository/files/{encoded_path}'
        
        # Handle content encoding
        if isinstance(content, bytes):
            if encoding == "text":
                content = content.decode('utf-8') 
            else:  # base64
                content = base64.b64encode(content).decode('ascii')
        elif encoding == "base64" and isinstance(content, str):
            content = base64.b64encode(content.encode('utf-8')).decode('ascii')
            
        data = {
            'branch': branch,
            'commit_message': commit_message,
            'content': content,
            'encoding': encoding
        }
        
        if last_commit_id:
            data['last_commit_id'] = last_commit_id
            
        data.update(kwargs)
        
        return self._make_request('PUT', endpoint, json=data)
    
    def delete_file(self, file_path: str, commit_message: str, 
                   branch: str = "main", last_commit_id: Optional[str] = None,
                   **kwargs) -> Dict[str, Any]:
        """Delete file from repository.
        
        Args:
            file_path: Path to file in repository
            commit_message: Commit message
            branch: Target branch
            last_commit_id: Last commit ID for conflict detection
            **kwargs: Additional parameters
            
        Returns:
            Delete operation information
            
        Raises:
            NotFoundError: File not found
        """
        encoded_path = quote(file_path, safe='')
        endpoint = f'/api/v4/projects/{self.project_id}/repository/files/{encoded_path}'
        
        data = {
            'branch': branch,
            'commit_message': commit_message
        }
        
        if last_commit_id:
            data['last_commit_id'] = last_commit_id
            
        data.update(kwargs)
        
        return self._make_request('DELETE', endpoint, json=data)
    
    # Users API Methods
    
    def list_users(self, **params) -> List[Dict[str, Any]]:
        """List users.
        
        Args:
            **params: Additional query parameters (page, per_page, search, etc.)
            
        Returns:
            List of user dictionaries
        """
        endpoint = '/api/v4/users'
        return self._make_request('GET', endpoint, params=params)
    
    def get_user(self, user_id: int) -> Dict[str, Any]:
        """Get a specific user by ID.
        
        Args:
            user_id: User ID
            
        Returns:
            User dictionary
            
        Raises:
            NotFoundError: User not found
        """
        endpoint = f'/api/v4/users/{user_id}'
        return self._make_request('GET', endpoint)
    
    def get_current_user(self) -> Dict[str, Any]:
        """Get current authenticated user information.
        
        Returns:
            Current user dictionary
        """
        endpoint = '/api/v4/user'
        return self._make_request('GET', endpoint)