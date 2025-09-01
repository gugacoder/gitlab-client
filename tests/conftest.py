"""Pytest configuration and shared fixtures."""

import pytest
from typing import Dict, Any


@pytest.fixture
def mock_gitlab_config() -> Dict[str, str]:
    """Fixture providing mock GitLab configuration."""
    return {
        "url": "https://gitlab.example.com",
        "token": "test-token-12345",
        "project_id": "123"
    }


@pytest.fixture  
def mock_user_response() -> Dict[str, Any]:
    """Fixture providing mock user API response."""
    return {
        "id": 1,
        "username": "test_user",
        "name": "Test User",
        "email": "test@example.com"
    }


@pytest.fixture
def mock_project_response() -> Dict[str, Any]:
    """Fixture providing mock project API response."""
    return {
        "id": 123,
        "name": "Test Project",
        "path": "test-project",
        "path_with_namespace": "group/test-project",
        "description": "Test project description",
        "default_branch": "main"
    }