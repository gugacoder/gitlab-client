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
            
            # Store last response for pagination headers access
            self._session.last_response = response
            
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
    
    # Groups API Methods
    
    def list_groups(self, **params) -> List[Dict[str, Any]]:
        """List groups accessible by the authenticated user.
        
        Args:
            **params: Additional query parameters (search, visibility, order_by, sort, etc.)
            
        Returns:
            List of group dictionaries
        """
        endpoint = '/api/v4/groups'
        
        # Convert boolean parameters to strings
        for key, value in params.items():
            if isinstance(value, bool):
                params[key] = 'true' if value else 'false'
        
        return self._make_request('GET', endpoint, params=params)
    
    def get_group(self, group_id) -> Dict[str, Any]:
        """Get a specific group by ID or path.
        
        Args:
            group_id: Group ID (numeric) or path
            
        Returns:
            Group dictionary
            
        Raises:
            NotFoundError: Group not found
        """
        if str(group_id).isdigit():
            endpoint = f'/api/v4/groups/{group_id}'
        else:
            encoded_path = quote(str(group_id), safe='')
            endpoint = f'/api/v4/groups/{encoded_path}'
            
        return self._make_request('GET', endpoint)
    
    def create_group(self, name: str, path: str, description: Optional[str] = None,
                    visibility: str = 'private', **kwargs) -> Dict[str, Any]:
        """Create a new group.
        
        Args:
            name: Group name
            path: Group path
            description: Group description
            visibility: Group visibility ('private', 'internal', 'public')
            **kwargs: Additional group parameters
            
        Returns:
            Created group dictionary
            
        Raises:
            ValidationError: Invalid parameters
        """
        endpoint = '/api/v4/groups'
        
        data = {
            'name': name,
            'path': path,
            'visibility': visibility
        }
        
        if description is not None:
            data['description'] = description
            
        data.update(kwargs)
        
        return self._make_request('POST', endpoint, json=data)
    
    def update_group(self, group_id, **kwargs) -> Dict[str, Any]:
        """Update an existing group.
        
        Args:
            group_id: Group ID (numeric) or path
            **kwargs: Group fields to update
            
        Returns:
            Updated group dictionary
            
        Raises:
            NotFoundError: Group not found
            ValidationError: Invalid parameters
        """
        if str(group_id).isdigit():
            endpoint = f'/api/v4/groups/{group_id}'
        else:
            encoded_path = quote(str(group_id), safe='')
            endpoint = f'/api/v4/groups/{encoded_path}'
            
        return self._make_request('PUT', endpoint, json=kwargs)
    
    def delete_group(self, group_id) -> bool:
        """Delete a group.
        
        Args:
            group_id: Group ID (numeric) or path
            
        Returns:
            True if deletion successful
            
        Raises:
            NotFoundError: Group not found
        """
        if str(group_id).isdigit():
            endpoint = f'/api/v4/groups/{group_id}'
        else:
            encoded_path = quote(str(group_id), safe='')
            endpoint = f'/api/v4/groups/{encoded_path}'
            
        self._make_request('DELETE', endpoint)
        return True
    
    def search_groups(self, search_term: str, **params) -> List[Dict[str, Any]]:
        """Search for groups by name or path.
        
        Args:
            search_term: Search term for group name/path
            **params: Additional search parameters
            
        Returns:
            List of matching group dictionaries
        """
        return self.list_groups(search=search_term, **params)
    
    # Issues API Methods
    
    def list_project_issues(self, project_id, **params) -> List[Dict[str, Any]]:
        """List issues for a specific project.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            **params: Additional query parameters (state, assignee_id, labels, etc.)
            
        Returns:
            List of issue dictionaries
        """
        if str(project_id).isdigit():
            endpoint = f'/api/v4/projects/{project_id}/issues'
        else:
            encoded_path = quote(str(project_id), safe='')
            endpoint = f'/api/v4/projects/{encoded_path}/issues'
        
        # Convert labels list to comma-separated string
        if 'labels' in params and isinstance(params['labels'], list):
            params['labels'] = ','.join(params['labels'])
        
        # Convert boolean parameters to strings
        for key, value in params.items():
            if isinstance(value, bool):
                params[key] = 'true' if value else 'false'
        
        return self._make_request('GET', endpoint, params=params)
    
    def list_all_issues(self, **params) -> List[Dict[str, Any]]:
        """List all issues accessible by the authenticated user.
        
        Args:
            **params: Additional query parameters (state, assignee_id, labels, etc.)
            
        Returns:
            List of issue dictionaries
        """
        endpoint = '/api/v4/issues'
        
        # Convert labels list to comma-separated string
        if 'labels' in params and isinstance(params['labels'], list):
            params['labels'] = ','.join(params['labels'])
        
        # Convert boolean parameters to strings
        for key, value in params.items():
            if isinstance(value, bool):
                params[key] = 'true' if value else 'false'
        
        return self._make_request('GET', endpoint, params=params)
    
    def get_issue(self, project_id, issue_iid: int) -> Dict[str, Any]:
        """Get a specific issue by project and issue IID.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            issue_iid: Issue internal ID (IID)
            
        Returns:
            Issue dictionary
            
        Raises:
            NotFoundError: Issue not found
        """
        if str(project_id).isdigit():
            endpoint = f'/api/v4/projects/{project_id}/issues/{issue_iid}'
        else:
            encoded_path = quote(str(project_id), safe='')
            endpoint = f'/api/v4/projects/{encoded_path}/issues/{issue_iid}'
            
        return self._make_request('GET', endpoint)
    
    def create_issue(self, project_id, title: str, description: Optional[str] = None,
                    labels: Optional[List[str]] = None, assignee_ids: Optional[List[int]] = None,
                    milestone_id: Optional[int] = None, **kwargs) -> Dict[str, Any]:
        """Create a new issue in a project.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            title: Issue title
            description: Issue description
            labels: List of label names
            assignee_ids: List of user IDs to assign to issue
            milestone_id: Milestone ID
            **kwargs: Additional issue parameters
            
        Returns:
            Created issue dictionary
            
        Raises:
            ValidationError: Invalid parameters
        """
        if str(project_id).isdigit():
            endpoint = f'/api/v4/projects/{project_id}/issues'
        else:
            encoded_path = quote(str(project_id), safe='')
            endpoint = f'/api/v4/projects/{encoded_path}/issues'
        
        data = {'title': title}
        
        if description is not None:
            data['description'] = description
        if labels is not None:
            data['labels'] = ','.join(labels)
        if assignee_ids is not None:
            data['assignee_ids'] = assignee_ids
        if milestone_id is not None:
            data['milestone_id'] = milestone_id
            
        data.update(kwargs)
        
        return self._make_request('POST', endpoint, json=data)
    
    def update_issue(self, project_id, issue_iid: int, title: Optional[str] = None,
                    description: Optional[str] = None, state_event: Optional[str] = None,
                    labels: Optional[List[str]] = None, assignee_ids: Optional[List[int]] = None,
                    **kwargs) -> Dict[str, Any]:
        """Update an existing issue.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            issue_iid: Issue internal ID (IID)
            title: New issue title
            description: New issue description
            state_event: State event ('close' or 'reopen')
            labels: List of label names
            assignee_ids: List of user IDs to assign to issue
            **kwargs: Additional issue fields to update
            
        Returns:
            Updated issue dictionary
            
        Raises:
            NotFoundError: Issue not found
            ValidationError: Invalid parameters
        """
        if str(project_id).isdigit():
            endpoint = f'/api/v4/projects/{project_id}/issues/{issue_iid}'
        else:
            encoded_path = quote(str(project_id), safe='')
            endpoint = f'/api/v4/projects/{encoded_path}/issues/{issue_iid}'
        
        data = {}
        
        if title is not None:
            data['title'] = title
        if description is not None:
            data['description'] = description
        if state_event is not None:
            data['state_event'] = state_event
        if labels is not None:
            data['labels'] = ','.join(labels)
        if assignee_ids is not None:
            data['assignee_ids'] = assignee_ids
            
        data.update(kwargs)
        
        return self._make_request('PUT', endpoint, json=data)
    
    def delete_issue(self, project_id, issue_iid: int) -> bool:
        """Delete an issue.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            issue_iid: Issue internal ID (IID)
            
        Returns:
            True if deletion successful
            
        Raises:
            NotFoundError: Issue not found
        """
        if str(project_id).isdigit():
            endpoint = f'/api/v4/projects/{project_id}/issues/{issue_iid}'
        else:
            encoded_path = quote(str(project_id), safe='')
            endpoint = f'/api/v4/projects/{encoded_path}/issues/{issue_iid}'
            
        self._make_request('DELETE', endpoint)
        return True
    
    def close_issue(self, project_id, issue_iid: int, **kwargs) -> Dict[str, Any]:
        """Close an issue.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            issue_iid: Issue internal ID (IID)
            **kwargs: Additional parameters
            
        Returns:
            Updated issue dictionary
        """
        return self.update_issue(project_id, issue_iid, state_event='close', **kwargs)
    
    def reopen_issue(self, project_id, issue_iid: int, **kwargs) -> Dict[str, Any]:
        """Reopen an issue.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            issue_iid: Issue internal ID (IID)
            **kwargs: Additional parameters
            
        Returns:
            Updated issue dictionary
        """
        return self.update_issue(project_id, issue_iid, state_event='reopen', **kwargs)
    
    def search_issues(self, project_id, search_term: str, **params) -> List[Dict[str, Any]]:
        """Search for issues in a project.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            search_term: Search term for issue title/description
            **params: Additional search parameters
            
        Returns:
            List of matching issue dictionaries
        """
        return self.list_project_issues(project_id, search=search_term, **params)
    
    # Merge Requests API Methods
    
    def list_project_merge_requests(self, project_id, **params) -> List[Dict[str, Any]]:
        """List merge requests for a specific project.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            **params: Additional query parameters (state, assignee_id, labels, etc.)
            
        Returns:
            List of merge request dictionaries
        """
        if str(project_id).isdigit():
            endpoint = f'/api/v4/projects/{project_id}/merge_requests'
        else:
            encoded_path = quote(str(project_id), safe='')
            endpoint = f'/api/v4/projects/{encoded_path}/merge_requests'
        
        # Convert labels list to comma-separated string
        if 'labels' in params and isinstance(params['labels'], list):
            params['labels'] = ','.join(params['labels'])
        
        return self._make_request('GET', endpoint, params=params)
    
    def get_merge_request(self, project_id, merge_request_iid: int) -> Dict[str, Any]:
        """Get a specific merge request by project and merge request IID.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            merge_request_iid: Merge request internal ID (IID)
            
        Returns:
            Merge request dictionary
            
        Raises:
            NotFoundError: Merge request not found
        """
        if str(project_id).isdigit():
            endpoint = f'/api/v4/projects/{project_id}/merge_requests/{merge_request_iid}'
        else:
            encoded_path = quote(str(project_id), safe='')
            endpoint = f'/api/v4/projects/{encoded_path}/merge_requests/{merge_request_iid}'
            
        return self._make_request('GET', endpoint)
    
    def create_merge_request(self, project_id, source_branch: str, target_branch: str,
                            title: str, description: Optional[str] = None,
                            assignee_ids: Optional[List[int]] = None,
                            labels: Optional[List[str]] = None, **kwargs) -> Dict[str, Any]:
        """Create a new merge request in a project.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            source_branch: Source branch name
            target_branch: Target branch name
            title: Merge request title
            description: Merge request description
            assignee_ids: List of user IDs to assign
            labels: List of label names
            **kwargs: Additional merge request parameters
            
        Returns:
            Created merge request dictionary
            
        Raises:
            ValidationError: Invalid parameters
        """
        if str(project_id).isdigit():
            endpoint = f'/api/v4/projects/{project_id}/merge_requests'
        else:
            encoded_path = quote(str(project_id), safe='')
            endpoint = f'/api/v4/projects/{encoded_path}/merge_requests'
        
        data = {
            'source_branch': source_branch,
            'target_branch': target_branch,
            'title': title
        }
        
        if description is not None:
            data['description'] = description
        if assignee_ids is not None:
            data['assignee_ids'] = assignee_ids
        if labels is not None:
            data['labels'] = ','.join(labels)
            
        data.update(kwargs)
        
        return self._make_request('POST', endpoint, json=data)
    
    def update_merge_request(self, project_id, merge_request_iid: int,
                            title: Optional[str] = None, description: Optional[str] = None,
                            state_event: Optional[str] = None, **kwargs) -> Dict[str, Any]:
        """Update an existing merge request.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            merge_request_iid: Merge request internal ID (IID)
            title: New merge request title
            description: New merge request description
            state_event: State event ('close' or 'reopen')
            **kwargs: Additional merge request fields to update
            
        Returns:
            Updated merge request dictionary
            
        Raises:
            NotFoundError: Merge request not found
        """
        if str(project_id).isdigit():
            endpoint = f'/api/v4/projects/{project_id}/merge_requests/{merge_request_iid}'
        else:
            encoded_path = quote(str(project_id), safe='')
            endpoint = f'/api/v4/projects/{encoded_path}/merge_requests/{merge_request_iid}'
        
        data = {}
        
        if title is not None:
            data['title'] = title
        if description is not None:
            data['description'] = description
        if state_event is not None:
            data['state_event'] = state_event
            
        data.update(kwargs)
        
        return self._make_request('PUT', endpoint, json=data)
    
    def merge_merge_request(self, project_id, merge_request_iid: int,
                           merge_commit_message: Optional[str] = None,
                           should_remove_source_branch: bool = False,
                           **kwargs) -> Dict[str, Any]:
        """Merge a merge request.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            merge_request_iid: Merge request internal ID (IID)
            merge_commit_message: Custom merge commit message
            should_remove_source_branch: Remove source branch after merge
            **kwargs: Additional parameters
            
        Returns:
            Merge result dictionary
        """
        if str(project_id).isdigit():
            endpoint = f'/api/v4/projects/{project_id}/merge_requests/{merge_request_iid}/merge'
        else:
            encoded_path = quote(str(project_id), safe='')
            endpoint = f'/api/v4/projects/{encoded_path}/merge_requests/{merge_request_iid}/merge'
        
        data = {}
        
        if merge_commit_message is not None:
            data['merge_commit_message'] = merge_commit_message
        if should_remove_source_branch:
            data['should_remove_source_branch'] = True
            
        data.update(kwargs)
        
        return self._make_request('PUT', endpoint, json=data)
    
    # Pipelines API Methods
    
    def list_project_pipelines(self, project_id, **params) -> List[Dict[str, Any]]:
        """List pipelines for a specific project.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            **params: Additional query parameters (status, ref, etc.)
            
        Returns:
            List of pipeline dictionaries
        """
        if str(project_id).isdigit():
            endpoint = f'/api/v4/projects/{project_id}/pipelines'
        else:
            encoded_path = quote(str(project_id), safe='')
            endpoint = f'/api/v4/projects/{encoded_path}/pipelines'
        
        return self._make_request('GET', endpoint, params=params)
    
    def get_pipeline(self, project_id, pipeline_id: int) -> Dict[str, Any]:
        """Get a specific pipeline by project and pipeline ID.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            pipeline_id: Pipeline ID
            
        Returns:
            Pipeline dictionary
            
        Raises:
            NotFoundError: Pipeline not found
        """
        if str(project_id).isdigit():
            endpoint = f'/api/v4/projects/{project_id}/pipelines/{pipeline_id}'
        else:
            encoded_path = quote(str(project_id), safe='')
            endpoint = f'/api/v4/projects/{encoded_path}/pipelines/{pipeline_id}'
            
        return self._make_request('GET', endpoint)
    
    def create_pipeline(self, project_id, ref: str, variables: Optional[Dict[str, str]] = None,
                       **kwargs) -> Dict[str, Any]:
        """Create/trigger a new pipeline in a project.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            ref: Branch or tag name to run pipeline on
            variables: Pipeline variables as key-value pairs
            **kwargs: Additional pipeline parameters
            
        Returns:
            Created pipeline dictionary
        """
        if str(project_id).isdigit():
            endpoint = f'/api/v4/projects/{project_id}/pipeline'
        else:
            encoded_path = quote(str(project_id), safe='')
            endpoint = f'/api/v4/projects/{encoded_path}/pipeline'
        
        data = {'ref': ref}
        
        if variables is not None:
            data['variables'] = [{'key': k, 'value': v} for k, v in variables.items()]
            
        data.update(kwargs)
        
        return self._make_request('POST', endpoint, json=data)
    
    def cancel_pipeline(self, project_id, pipeline_id: int) -> Dict[str, Any]:
        """Cancel a pipeline.
        
        Args:
            project_id: Project ID (numeric) or path (group/project)
            pipeline_id: Pipeline ID
            
        Returns:
            Cancelled pipeline dictionary
        """
        if str(project_id).isdigit():
            endpoint = f'/api/v4/projects/{project_id}/pipelines/{pipeline_id}/cancel'
        else:
            encoded_path = quote(str(project_id), safe='')
            endpoint = f'/api/v4/projects/{encoded_path}/pipelines/{pipeline_id}/cancel'
            
        return self._make_request('POST', endpoint)
    
    # Pagination Methods
    
    def paginate_all(self, endpoint: str, pagination: str = 'offset', 
                    max_items: Optional[int] = None, **params) -> List[Dict[str, Any]]:
        """Fetch all items from a paginated endpoint.
        
        Args:
            endpoint: API endpoint to paginate
            pagination: Pagination type ('offset' or 'keyset')
            max_items: Maximum number of items to fetch
            **params: Additional query parameters
            
        Returns:
            List of all items from all pages
            
        Raises:
            ValidationError: Invalid pagination parameters
        """
        if pagination == 'keyset':
            if 'order_by' not in params or 'sort' not in params:
                raise ValidationError(
                    "Keyset pagination requires 'order_by' and 'sort' parameters"
                )
        
        all_items = []
        items_fetched = 0
        
        if pagination == 'offset':
            # Offset-based pagination
            page = params.get('page', 1)
            while True:
                params_copy = params.copy()
                params_copy['page'] = page
                
                response = self._make_request('GET', endpoint, params=params_copy)
                
                if not response or len(response) == 0:
                    break
                
                all_items.extend(response)
                items_fetched += len(response)
                
                # Check if there's a next page via headers
                last_response = getattr(self._session, 'last_response', None)
                if (last_response and 
                    'x-next-page' not in last_response.headers):
                    break
                
                # Check max_items limit before next iteration
                if max_items and items_fetched >= max_items:
                    break
                
                page += 1
        
        elif pagination == 'keyset':
            # Keyset-based pagination
            params_copy = params.copy()
            params_copy['pagination'] = 'keyset'
            
            while True:
                response = self._make_request('GET', endpoint, params=params_copy)
                
                if not response or len(response) == 0:
                    break
                
                all_items.extend(response)
                items_fetched += len(response)
                
                # Check max_items limit
                if max_items and items_fetched >= max_items:
                    break
                
                # Parse Link header for next page URL
                last_response = getattr(self._session, 'last_response', None)
                if not last_response or 'Link' not in last_response.headers:
                    break
                
                link_header = last_response.headers['Link']
                next_url = self._parse_link_header(link_header, 'next')
                if not next_url:
                    break
                
                # Update params for next request from URL
                from urllib.parse import urlparse, parse_qs
                parsed_url = urlparse(next_url)
                query_params = parse_qs(parsed_url.query)
                
                # Update params with next page values
                for key, value_list in query_params.items():
                    if value_list:
                        params_copy[key] = value_list[0]
        
        # Limit results if max_items specified
        if max_items and len(all_items) > max_items:
            all_items = all_items[:max_items]
        
        return all_items
    
    def paginate_iterator(self, endpoint: str, pagination: str = 'offset',
                         **params):
        """Iterator for paginated endpoints - yields one page at a time.
        
        Args:
            endpoint: API endpoint to paginate
            pagination: Pagination type ('offset' or 'keyset')
            **params: Additional query parameters
            
        Yields:
            List of items for each page
            
        Raises:
            ValidationError: Invalid pagination parameters
        """
        if pagination == 'keyset':
            if 'order_by' not in params or 'sort' not in params:
                raise ValidationError(
                    "Keyset pagination requires 'order_by' and 'sort' parameters"
                )
        
        if pagination == 'offset':
            # Offset-based pagination
            page = params.get('page', 1)
            while True:
                params_copy = params.copy()
                params_copy['page'] = page
                
                response = self._make_request('GET', endpoint, params=params_copy)
                
                if not response or len(response) == 0:
                    break
                
                yield response
                
                # Check if there's a next page via headers
                last_response = getattr(self._session, 'last_response', None)
                if (last_response and 
                    'x-next-page' not in last_response.headers):
                    break
                
                page += 1
        
        elif pagination == 'keyset':
            # Keyset-based pagination
            params_copy = params.copy()
            params_copy['pagination'] = 'keyset'
            
            while True:
                response = self._make_request('GET', endpoint, params=params_copy)
                
                if not response or len(response) == 0:
                    break
                
                yield response
                
                # Parse Link header for next page URL
                last_response = getattr(self._session, 'last_response', None)
                if not last_response or 'Link' not in last_response.headers:
                    break
                
                link_header = last_response.headers['Link']
                next_url = self._parse_link_header(link_header, 'next')
                if not next_url:
                    break
                
                # Update params for next request from URL
                from urllib.parse import urlparse, parse_qs
                parsed_url = urlparse(next_url)
                query_params = parse_qs(parsed_url.query)
                
                # Update params with next page values
                for key, value_list in query_params.items():
                    if value_list:
                        params_copy[key] = value_list[0]
    
    def _parse_link_header(self, link_header: str, rel: str) -> Optional[str]:
        """Parse Link header to extract URL for specific relation.
        
        Args:
            link_header: Link header value
            rel: Relation type ('next', 'prev', 'first', 'last')
            
        Returns:
            URL for the specified relation or None if not found
        """
        links = link_header.split(',')
        for link in links:
            parts = link.strip().split(';')
            if len(parts) >= 2:
                url = parts[0].strip('<>')
                rel_part = parts[1].strip()
                if f'rel="{rel}"' in rel_part:
                    return url
        return None