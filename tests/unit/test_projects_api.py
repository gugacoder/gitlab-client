"""TDD Test cases for Projects API functionality."""

import pytest
import responses
from typing import Dict, Any, List

from gitlab import GitLabClient
from gitlab.exceptions import NotFoundError, ValidationError


class TestProjectsAPI:
    """Test Projects API methods."""
    
    @pytest.fixture
    def client(self, mock_gitlab_config):
        """Create GitLab client instance."""
        return GitLabClient(
            mock_gitlab_config["url"],
            mock_gitlab_config["token"], 
            mock_gitlab_config["project_id"]
        )
    
    @responses.activate
    def test_list_projects_success(self, client):
        """Test successful project listing."""
        mock_projects = [
            {"id": 1, "name": "Project 1", "path": "project-1"},
            {"id": 2, "name": "Project 2", "path": "project-2"}
        ]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects",
            json=mock_projects,
            status=200
        )
        
        projects = client.list_projects()
        
        assert len(projects) == 2
        assert projects[0]["name"] == "Project 1"
        assert projects[1]["name"] == "Project 2"
    
    @responses.activate  
    def test_list_projects_with_pagination(self, client):
        """Test project listing with pagination parameters."""
        mock_projects = [{"id": 1, "name": "Project 1"}]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects",
            json=mock_projects,
            status=200
        )
        
        projects = client.list_projects(page=2, per_page=50)
        
        assert len(projects) == 1
        # Verify pagination parameters were sent
        assert "page=2" in responses.calls[0].request.url
        assert "per_page=50" in responses.calls[0].request.url
    
    @responses.activate
    def test_get_project_by_id_success(self, client):
        """Test successful project retrieval by ID."""
        mock_project = {
            "id": 123,
            "name": "Test Project",
            "path": "test-project",
            "description": "A test project"
        }
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/123",
            json=mock_project,
            status=200
        )
        
        project = client.get_project(123)
        
        assert project["id"] == 123
        assert project["name"] == "Test Project"
        assert project["path"] == "test-project"
    
    @responses.activate
    def test_get_project_by_path_success(self, client):
        """Test successful project retrieval by path."""
        mock_project = {
            "id": 123,
            "name": "Test Project", 
            "path": "test-project"
        }
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/group%2Ftest-project",
            json=mock_project,
            status=200
        )
        
        project = client.get_project("group/test-project")
        
        assert project["id"] == 123
        # Verify URL encoding
        assert "group%2Ftest-project" in responses.calls[0].request.url
    
    @responses.activate
    def test_get_project_not_found(self, client):
        """Test project not found error."""
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/999",
            json={"message": "404 Project Not Found"},
            status=404
        )
        
        with pytest.raises(NotFoundError):
            client.get_project(999)
    
    @responses.activate
    def test_create_project_success(self, client):
        """Test successful project creation."""
        project_data = {
            "name": "New Project",
            "path": "new-project",
            "description": "A new test project",
            "visibility": "private"
        }
        
        mock_created_project = {
            "id": 456,
            **project_data
        }
        
        responses.add(
            responses.POST,
            "https://gitlab.example.com/api/v4/projects",
            json=mock_created_project,
            status=201
        )
        
        project = client.create_project(
            name="New Project",
            path="new-project",
            description="A new test project",
            visibility="private"
        )
        
        assert project["id"] == 456
        assert project["name"] == "New Project"
        assert project["path"] == "new-project"
    
    @responses.activate
    def test_create_project_validation_error(self, client):
        """Test project creation with validation errors."""
        responses.add(
            responses.POST,
            "https://gitlab.example.com/api/v4/projects",
            json={"message": {"name": ["can't be blank"]}},
            status=400
        )
        
        with pytest.raises(ValidationError):
            client.create_project(name="", path="invalid-project")
    
    @responses.activate
    def test_update_project_success(self, client):
        """Test successful project update."""
        updated_data = {
            "name": "Updated Project Name",
            "description": "Updated description"
        }
        
        mock_updated_project = {
            "id": 123,
            "name": "Updated Project Name", 
            "description": "Updated description",
            "path": "test-project"
        }
        
        responses.add(
            responses.PUT,
            "https://gitlab.example.com/api/v4/projects/123",
            json=mock_updated_project,
            status=200
        )
        
        project = client.update_project(123, **updated_data)
        
        assert project["name"] == "Updated Project Name"
        assert project["description"] == "Updated description"
    
    @responses.activate
    def test_delete_project_success(self, client):
        """Test successful project deletion."""
        responses.add(
            responses.DELETE,
            "https://gitlab.example.com/api/v4/projects/123",
            status=202  # Accepted - deletion is async
        )
        
        result = client.delete_project(123)
        
        assert result is True
    
    @responses.activate
    def test_delete_project_not_found(self, client):
        """Test project deletion when project not found."""
        responses.add(
            responses.DELETE,
            "https://gitlab.example.com/api/v4/projects/999",
            json={"message": "404 Project Not Found"},
            status=404
        )
        
        with pytest.raises(NotFoundError):
            client.delete_project(999)


class TestProjectSearchAndFilter:
    """Test project search and filtering functionality."""
    
    @pytest.fixture
    def client(self, mock_gitlab_config):
        """Create GitLab client instance."""
        return GitLabClient(
            mock_gitlab_config["url"],
            mock_gitlab_config["token"],
            mock_gitlab_config["project_id"]
        )
    
    @responses.activate
    def test_search_projects_by_name(self, client):
        """Test project search by name."""
        mock_projects = [
            {"id": 1, "name": "Test Project 1"},
            {"id": 2, "name": "Test Project 2"}
        ]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects",
            json=mock_projects,
            status=200
        )
        
        projects = client.search_projects("Test")
        
        assert len(projects) == 2
        # Verify search parameter
        assert "search=Test" in responses.calls[0].request.url
    
    @responses.activate
    def test_list_user_projects(self, client):
        """Test listing user's own projects."""
        mock_projects = [{"id": 1, "name": "My Project"}]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects",
            json=mock_projects,
            status=200
        )
        
        projects = client.list_user_projects()
        
        assert len(projects) == 1
        # Verify owned parameter
        assert "owned=true" in responses.calls[0].request.url