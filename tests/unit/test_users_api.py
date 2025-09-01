"""TDD Test cases for Users API functionality."""

import pytest
import responses
from typing import Dict, Any, List

from gitlab import GitLabClient
from gitlab.exceptions import NotFoundError


class TestUsersAPI:
    """Test Users API methods."""
    
    @pytest.fixture
    def client(self, mock_gitlab_config):
        """Create GitLab client instance."""
        return GitLabClient(
            mock_gitlab_config["url"],
            mock_gitlab_config["token"],
            mock_gitlab_config["project_id"]
        )
    
    @responses.activate
    def test_list_users_success(self, client):
        """Test successful users listing."""
        mock_users = [
            {"id": 1, "username": "user1", "name": "User One"},
            {"id": 2, "username": "user2", "name": "User Two"}
        ]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/users",
            json=mock_users,
            status=200
        )
        
        users = client.list_users()
        
        assert len(users) == 2
        assert users[0]["username"] == "user1"
        assert users[1]["username"] == "user2"
    
    @responses.activate
    def test_get_user_by_id_success(self, client):
        """Test successful user retrieval by ID."""
        mock_user = {
            "id": 1,
            "username": "testuser",
            "name": "Test User",
            "email": "test@example.com"
        }
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/users/1",
            json=mock_user,
            status=200
        )
        
        user = client.get_user(1)
        
        assert user["id"] == 1
        assert user["username"] == "testuser"
        assert user["email"] == "test@example.com"
    
    @responses.activate
    def test_get_current_user_success(self, client):
        """Test get current authenticated user."""
        mock_user = {
            "id": 1,
            "username": "current_user",
            "name": "Current User"
        }
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/user",
            json=mock_user,
            status=200
        )
        
        user = client.get_current_user()
        
        assert user["username"] == "current_user"
    
    @responses.activate
    def test_get_user_not_found(self, client):
        """Test user not found error."""
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/users/999",
            json={"message": "404 User Not Found"},
            status=404
        )
        
        with pytest.raises(NotFoundError):
            client.get_user(999)