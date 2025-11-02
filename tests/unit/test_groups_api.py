"""TDD Test cases for Groups API functionality."""

import pytest
import responses
from typing import Dict, Any, List

from gitlab import GitLabClient
from gitlab.exceptions import NotFoundError, ValidationError


class TestGroupsAPI:
    """Test Groups API methods."""
    
    @pytest.fixture
    def client(self, mock_gitlab_config):
        """Create GitLab client instance."""
        return GitLabClient(
            mock_gitlab_config["url"],
            mock_gitlab_config["token"], 
            mock_gitlab_config["project_id"]
        )
    
    @responses.activate
    def test_list_groups_success(self, client):
        """Test successful group listing."""
        mock_groups = [
            {"id": 1, "name": "Group 1", "path": "group-1", "full_path": "group-1"},
            {"id": 2, "name": "Group 2", "path": "group-2", "full_path": "group-2"}
        ]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/groups",
            json=mock_groups,
            status=200
        )
        
        groups = client.list_groups()
        
        assert len(groups) == 2
        assert groups[0]["name"] == "Group 1"
        assert groups[1]["name"] == "Group 2"
    
    @responses.activate  
    def test_list_groups_with_search(self, client):
        """Test group listing with search parameter."""
        mock_groups = [{"id": 1, "name": "Test Group", "path": "test-group"}]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/groups",
            json=mock_groups,
            status=200
        )
        
        groups = client.list_groups(search="test")
        
        assert len(groups) == 1
        assert groups[0]["name"] == "Test Group"
        
        # Verify search parameter was sent
        request = responses.calls[0].request
        assert "search=test" in request.url
    
    @responses.activate
    def test_list_groups_with_filters(self, client):
        """Test group listing with various filters."""
        mock_groups = [{"id": 1, "name": "Public Group", "visibility": "public"}]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/groups",
            json=mock_groups,
            status=200
        )
        
        groups = client.list_groups(
            visibility="public",
            order_by="name",
            sort="asc",
            statistics=True
        )
        
        assert len(groups) == 1
        
        # Verify parameters were sent
        request = responses.calls[0].request
        assert "visibility=public" in request.url
        assert "order_by=name" in request.url
        assert "sort=asc" in request.url
        assert "statistics=true" in request.url
    
    @responses.activate
    def test_get_group_success(self, client):
        """Test successful group retrieval."""
        mock_group = {
            "id": 123,
            "name": "Test Group",
            "path": "test-group",
            "full_path": "test-group",
            "description": "A test group",
            "visibility": "private"
        }
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/groups/123",
            json=mock_group,
            status=200
        )
        
        group = client.get_group(123)
        
        assert group["id"] == 123
        assert group["name"] == "Test Group"
        assert group["path"] == "test-group"
        assert group["description"] == "A test group"
    
    @responses.activate
    def test_get_group_by_path(self, client):
        """Test group retrieval by path."""
        mock_group = {
            "id": 123,
            "name": "Test Group",
            "path": "test-group",
            "full_path": "test-group"
        }
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/groups/test-group",
            json=mock_group,
            status=200
        )
        
        group = client.get_group("test-group")
        
        assert group["id"] == 123
        assert group["name"] == "Test Group"
    
    @responses.activate
    def test_get_group_not_found(self, client):
        """Test group retrieval with non-existent group."""
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/groups/999",
            status=404
        )
        
        with pytest.raises(NotFoundError):
            client.get_group(999)
    
    @responses.activate
    def test_create_group_success(self, client):
        """Test successful group creation."""
        mock_group = {
            "id": 456,
            "name": "New Group",
            "path": "new-group",
            "full_path": "new-group",
            "visibility": "private"
        }
        
        responses.add(
            responses.POST,
            "https://gitlab.example.com/api/v4/groups",
            json=mock_group,
            status=201
        )
        
        group = client.create_group("New Group", "new-group")
        
        assert group["id"] == 456
        assert group["name"] == "New Group"
        assert group["path"] == "new-group"
        
        # Verify request payload
        request = responses.calls[0].request
        import json
        payload = json.loads(request.body)
        assert payload["name"] == "New Group"
        assert payload["path"] == "new-group"
    
    @responses.activate
    def test_create_group_with_options(self, client):
        """Test group creation with additional options."""
        mock_group = {
            "id": 456,
            "name": "New Group",
            "path": "new-group",
            "description": "Test description",
            "visibility": "public"
        }
        
        responses.add(
            responses.POST,
            "https://gitlab.example.com/api/v4/groups",
            json=mock_group,
            status=201
        )
        
        group = client.create_group(
            "New Group",
            "new-group",
            description="Test description",
            visibility="public"
        )
        
        assert group["description"] == "Test description"
        assert group["visibility"] == "public"
    
    @responses.activate
    def test_create_group_validation_error(self, client):
        """Test group creation with validation error."""
        responses.add(
            responses.POST,
            "https://gitlab.example.com/api/v4/groups",
            json={"message": {"path": ["has already been taken"]}},
            status=400
        )
        
        with pytest.raises(ValidationError):
            client.create_group("New Group", "existing-path")
    
    @responses.activate
    def test_update_group_success(self, client):
        """Test successful group update."""
        mock_group = {
            "id": 123,
            "name": "Updated Group",
            "path": "test-group",
            "description": "Updated description"
        }
        
        responses.add(
            responses.PUT,
            "https://gitlab.example.com/api/v4/groups/123",
            json=mock_group,
            status=200
        )
        
        group = client.update_group(
            123,
            name="Updated Group",
            description="Updated description"
        )
        
        assert group["name"] == "Updated Group"
        assert group["description"] == "Updated description"
        
        # Verify request payload
        request = responses.calls[0].request
        import json
        payload = json.loads(request.body)
        assert payload["name"] == "Updated Group"
        assert payload["description"] == "Updated description"
    
    @responses.activate
    def test_update_group_by_path(self, client):
        """Test group update by path."""
        mock_group = {"id": 123, "name": "Updated Group"}
        
        responses.add(
            responses.PUT,
            "https://gitlab.example.com/api/v4/groups/test-group",
            json=mock_group,
            status=200
        )
        
        group = client.update_group("test-group", name="Updated Group")
        
        assert group["name"] == "Updated Group"
    
    @responses.activate
    def test_update_group_not_found(self, client):
        """Test group update with non-existent group."""
        responses.add(
            responses.PUT,
            "https://gitlab.example.com/api/v4/groups/999",
            status=404
        )
        
        with pytest.raises(NotFoundError):
            client.update_group(999, name="Updated Group")
    
    @responses.activate
    def test_delete_group_success(self, client):
        """Test successful group deletion."""
        responses.add(
            responses.DELETE,
            "https://gitlab.example.com/api/v4/groups/123",
            status=202  # GitLab returns 202 for deletion
        )
        
        result = client.delete_group(123)
        
        assert result is True
    
    @responses.activate
    def test_delete_group_by_path(self, client):
        """Test group deletion by path."""
        responses.add(
            responses.DELETE,
            "https://gitlab.example.com/api/v4/groups/test-group",
            status=202
        )
        
        result = client.delete_group("test-group")
        
        assert result is True
    
    @responses.activate
    def test_delete_group_not_found(self, client):
        """Test group deletion with non-existent group."""
        responses.add(
            responses.DELETE,
            "https://gitlab.example.com/api/v4/groups/999",
            status=404
        )
        
        with pytest.raises(NotFoundError):
            client.delete_group(999)
    
    @responses.activate
    def test_search_groups(self, client):
        """Test group search functionality."""
        mock_groups = [
            {"id": 1, "name": "DevOps Team", "path": "devops-team"}
        ]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/groups",
            json=mock_groups,
            status=200
        )
        
        groups = client.search_groups("devops")
        
        assert len(groups) == 1
        assert groups[0]["name"] == "DevOps Team"
        
        # Verify search parameter was sent
        request = responses.calls[0].request
        assert "search=devops" in request.url