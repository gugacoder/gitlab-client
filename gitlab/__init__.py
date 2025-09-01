"""GitLab Python Client Library

A comprehensive Python client for GitLab's REST API v4.
"""

from .gitlab_client import GitLabClient
from .exceptions import (
    GitLabError,
    AuthenticationError,
    NotFoundError,
    RateLimitError,
    TimeoutError
)

__version__ = "1.0.0"
__all__ = [
    "GitLabClient",
    "GitLabError", 
    "AuthenticationError",
    "NotFoundError",
    "RateLimitError",
    "TimeoutError"
]