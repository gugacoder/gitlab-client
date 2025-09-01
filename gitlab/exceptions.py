"""GitLab client exceptions hierarchy."""

from typing import Optional, Any, Dict


class GitLabError(Exception):
    """Base exception for all GitLab client errors."""
    
    def __init__(self, message: str, status_code: Optional[int] = None, 
                 response_data: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.response_data = response_data or {}


class AuthenticationError(GitLabError):
    """Raised when authentication fails."""
    pass


class NotFoundError(GitLabError):
    """Raised when a resource is not found."""
    pass


class RateLimitError(GitLabError):
    """Raised when rate limit is exceeded."""
    
    def __init__(self, message: str, retry_after: Optional[int] = None, **kwargs):
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


class TimeoutError(GitLabError):
    """Raised when request times out."""
    pass


class ValidationError(GitLabError):
    """Raised when request validation fails."""
    pass


class ServerError(GitLabError):
    """Raised when server returns 5xx status codes."""
    pass