"""TDD Test cases for authentication and connection functionality."""

import pytest
import requests
import responses
from unittest.mock import Mock, patch

from gitlab import GitLabClient
from gitlab.exceptions import (
    AuthenticationError, 
    NotFoundError, 
    TimeoutError,
    ServerError
)


class TestGitLabClientInitialization:
    """Test GitLab client initialization."""
    
    def test_client_init_with_valid_params(self):
        """Test client initialization with valid parameters."""
        client = GitLabClient(
            url="https://gitlab.example.com", 
            token="test-token", 
            project_id="123"
        )
        assert client.url == "https://gitlab.example.com"
        assert client.token == "test-token"
        assert client.project_id == "123"
    
    def test_client_init_strips_trailing_slash(self):
        """Test client strips trailing slash from URL."""
        client = GitLabClient(
            url="https://gitlab.example.com/", 
            token="test-token", 
            project_id="123"
        )
        assert client.url == "https://gitlab.example.com"
    
    def test_client_creates_session_with_auth_header(self):
        """Test client creates HTTP session with authentication header."""
        client = GitLabClient(
            url="https://gitlab.example.com", 
            token="test-token", 
            project_id="123"
        )
        assert hasattr(client, '_session')
        assert client._session.headers['PRIVATE-TOKEN'] == "test-token"


class TestGitLabClientAuthentication:
    """Test GitLab client authentication functionality."""
    
    @responses.activate
    def test_connect_success_with_valid_credentials(self):
        """Test successful connection with valid credentials."""
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/user",
            json={"id": 1, "username": "test_user"},
            status=200
        )
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/123",
            json={
                "id": 123, 
                "name": "Test Project",
                "path_with_namespace": "group/test-project"
            },
            status=200
        )
        
        client = GitLabClient("https://gitlab.example.com", "valid-token", "123")
        result = client.connect()
        
        assert result is True
        assert client.project_path == "group/test-project"
    
    @responses.activate
    def test_connect_fails_with_invalid_token(self):
        """Test connection fails with invalid token."""
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/user",
            json={"message": "401 Unauthorized"},
            status=401
        )
        
        client = GitLabClient("https://gitlab.example.com", "invalid-token", "123")
        
        with pytest.raises(AuthenticationError):
            client.connect()
    
    @responses.activate
    def test_connect_handles_network_timeout(self):
        """Test connection handles network timeout."""
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/user",
            body=requests.exceptions.Timeout("Request timed out")
        )
        
        client = GitLabClient("https://gitlab.example.com", "test-token", "123")
        
        with pytest.raises(TimeoutError):
            client.connect()
    
    @responses.activate
    def test_connect_handles_project_not_found(self):
        """Test connection handles project not found."""
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/user",
            json={"id": 1, "username": "test_user"},
            status=200
        )
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/999",
            json={"message": "404 Project Not Found"},
            status=404
        )
        
        client = GitLabClient("https://gitlab.example.com", "valid-token", "999")
        
        with pytest.raises(NotFoundError):
            client.connect()


class TestGitLabClientProjectHandling:
    """Test project ID and path handling."""
    
    @responses.activate
    def test_numeric_project_id_handling(self):
        """Test handling of numeric project ID."""
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/user",
            json={"id": 1, "username": "test_user"},
            status=200
        )
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/123",
            json={"id": 123, "name": "Test Project"},
            status=200
        )
        
        client = GitLabClient("https://gitlab.example.com", "test-token", "123")
        client.connect()
        
        # Should use direct project ID endpoint
        assert len(responses.calls) == 2
        assert "/projects/123" in responses.calls[1].request.url
    
    @responses.activate
    def test_project_path_encoding(self):
        """Test proper URL encoding of project path."""
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/user",
            json={"id": 1, "username": "test_user"},
            status=200
        )
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/group%2Fproject-name",
            json={"id": 123, "name": "Test Project"},
            status=200
        )
        
        client = GitLabClient("https://gitlab.example.com", "test-token", "group/project-name")
        client.connect()
        
        # Should URL-encode the project path
        assert "group%2Fproject-name" in responses.calls[1].request.url


class TestErrorHandling:
    """Test comprehensive error handling."""
    
    @responses.activate
    def test_server_error_handling(self):
        """Test handling of 5xx server errors."""
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/user",
            json={"message": "Internal Server Error"},
            status=500
        )
        
        client = GitLabClient("https://gitlab.example.com", "test-token", "123")
        
        with pytest.raises(ServerError):
            client.connect()
    
    def test_invalid_url_handling(self):
        """Test handling of invalid URL."""
        client = GitLabClient("invalid-url", "test-token", "123")
        
        with pytest.raises(Exception):  # Should raise connection error
            client.connect()