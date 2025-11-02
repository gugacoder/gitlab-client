"""TDD Test cases for Issues API functionality."""

import pytest
import responses
from typing import Dict, Any, List

from gitlab import GitLabClient
from gitlab.exceptions import NotFoundError, ValidationError


class TestIssuesAPI:
    """Test Issues API methods."""
    
    @pytest.fixture
    def client(self, mock_gitlab_config):
        """Create GitLab client instance."""
        return GitLabClient(
            mock_gitlab_config["url"],
            mock_gitlab_config["token"], 
            mock_gitlab_config["project_id"]
        )
    
    @responses.activate
    def test_list_project_issues_success(self, client):
        """Test successful project issues listing."""
        mock_issues = [
            {
                "id": 1,
                "iid": 1,
                "title": "Issue 1",
                "description": "First issue",
                "state": "opened",
                "author": {"name": "John Doe"}
            },
            {
                "id": 2,
                "iid": 2,
                "title": "Issue 2", 
                "description": "Second issue",
                "state": "closed",
                "author": {"name": "Jane Doe"}
            }
        ]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/123/issues",
            json=mock_issues,
            status=200
        )
        
        issues = client.list_project_issues(123)
        
        assert len(issues) == 2
        assert issues[0]["title"] == "Issue 1"
        assert issues[1]["title"] == "Issue 2"
        assert issues[0]["state"] == "opened"
        assert issues[1]["state"] == "closed"
    
    @responses.activate
    def test_list_project_issues_with_filters(self, client):
        """Test project issues listing with filters."""
        mock_issues = [{"id": 1, "iid": 1, "title": "Open Issue", "state": "opened"}]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/123/issues",
            json=mock_issues,
            status=200
        )
        
        issues = client.list_project_issues(
            123,
            state="opened",
            assignee_id=5,
            labels=["bug", "frontend"]
        )
        
        assert len(issues) == 1
        
        # Verify parameters were sent
        request = responses.calls[0].request
        assert "state=opened" in request.url
        assert "assignee_id=5" in request.url
        assert "labels=bug%2Cfrontend" in request.url
    
    @responses.activate
    def test_get_issue_success(self, client):
        """Test successful issue retrieval."""
        mock_issue = {
            "id": 123,
            "iid": 1,
            "title": "Test Issue",
            "description": "A test issue",
            "state": "opened",
            "labels": ["bug", "frontend"],
            "assignees": [{"name": "John Doe", "id": 5}],
            "created_at": "2023-01-01T12:00:00Z"
        }
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/123/issues/1",
            json=mock_issue,
            status=200
        )
        
        issue = client.get_issue(123, 1)
        
        assert issue["id"] == 123
        assert issue["iid"] == 1
        assert issue["title"] == "Test Issue"
        assert issue["state"] == "opened"
        assert len(issue["labels"]) == 2
        assert len(issue["assignees"]) == 1
    
    @responses.activate
    def test_get_issue_not_found(self, client):
        """Test issue retrieval with non-existent issue."""
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/123/issues/999",
            status=404
        )
        
        with pytest.raises(NotFoundError):
            client.get_issue(123, 999)
    
    @responses.activate
    def test_create_issue_success(self, client):
        """Test successful issue creation."""
        mock_issue = {
            "id": 456,
            "iid": 2,
            "title": "New Issue",
            "description": "A new issue",
            "state": "opened",
            "labels": [],
            "assignees": []
        }
        
        responses.add(
            responses.POST,
            "https://gitlab.example.com/api/v4/projects/123/issues",
            json=mock_issue,
            status=201
        )
        
        issue = client.create_issue(123, "New Issue", "A new issue")
        
        assert issue["id"] == 456
        assert issue["iid"] == 2
        assert issue["title"] == "New Issue"
        assert issue["description"] == "A new issue"
        
        # Verify request payload
        request = responses.calls[0].request
        import json
        payload = json.loads(request.body)
        assert payload["title"] == "New Issue"
        assert payload["description"] == "A new issue"
    
    @responses.activate
    def test_create_issue_with_options(self, client):
        """Test issue creation with additional options."""
        mock_issue = {
            "id": 456,
            "title": "New Issue",
            "labels": ["bug", "urgent"],
            "assignees": [{"id": 5, "name": "John Doe"}]
        }
        
        responses.add(
            responses.POST,
            "https://gitlab.example.com/api/v4/projects/123/issues",
            json=mock_issue,
            status=201
        )
        
        issue = client.create_issue(
            123,
            "New Issue",
            "A new issue",
            labels=["bug", "urgent"],
            assignee_ids=[5],
            milestone_id=10
        )
        
        assert len(issue["labels"]) == 2
        assert len(issue["assignees"]) == 1
        
        # Verify request payload
        request = responses.calls[0].request
        import json
        payload = json.loads(request.body)
        assert payload["labels"] == "bug,urgent"
        assert payload["assignee_ids"] == [5]
        assert payload["milestone_id"] == 10
    
    @responses.activate
    def test_create_issue_validation_error(self, client):
        """Test issue creation with validation error."""
        responses.add(
            responses.POST,
            "https://gitlab.example.com/api/v4/projects/123/issues",
            json={"message": {"title": ["can't be blank"]}},
            status=400
        )
        
        with pytest.raises(ValidationError):
            client.create_issue(123, "", "Description")
    
    @responses.activate
    def test_update_issue_success(self, client):
        """Test successful issue update."""
        mock_issue = {
            "id": 123,
            "iid": 1,
            "title": "Updated Issue",
            "description": "Updated description",
            "state": "closed"
        }
        
        responses.add(
            responses.PUT,
            "https://gitlab.example.com/api/v4/projects/123/issues/1",
            json=mock_issue,
            status=200
        )
        
        issue = client.update_issue(
            123, 1,
            title="Updated Issue",
            description="Updated description",
            state_event="close"
        )
        
        assert issue["title"] == "Updated Issue"
        assert issue["description"] == "Updated description"
        assert issue["state"] == "closed"
        
        # Verify request payload
        request = responses.calls[0].request
        import json
        payload = json.loads(request.body)
        assert payload["title"] == "Updated Issue"
        assert payload["description"] == "Updated description"
        assert payload["state_event"] == "close"
    
    @responses.activate
    def test_update_issue_labels_and_assignees(self, client):
        """Test issue update with labels and assignees."""
        mock_issue = {
            "id": 123,
            "labels": ["bug", "critical"],
            "assignees": [{"id": 5}, {"id": 7}]
        }
        
        responses.add(
            responses.PUT,
            "https://gitlab.example.com/api/v4/projects/123/issues/1",
            json=mock_issue,
            status=200
        )
        
        issue = client.update_issue(
            123, 1,
            labels=["bug", "critical"],
            assignee_ids=[5, 7]
        )
        
        assert len(issue["labels"]) == 2
        assert len(issue["assignees"]) == 2
        
        # Verify request payload
        request = responses.calls[0].request
        import json
        payload = json.loads(request.body)
        assert payload["labels"] == "bug,critical"
        assert payload["assignee_ids"] == [5, 7]
    
    @responses.activate
    def test_update_issue_not_found(self, client):
        """Test issue update with non-existent issue."""
        responses.add(
            responses.PUT,
            "https://gitlab.example.com/api/v4/projects/123/issues/999",
            status=404
        )
        
        with pytest.raises(NotFoundError):
            client.update_issue(123, 999, title="Updated Issue")
    
    @responses.activate
    def test_delete_issue_success(self, client):
        """Test successful issue deletion."""
        responses.add(
            responses.DELETE,
            "https://gitlab.example.com/api/v4/projects/123/issues/1",
            status=204  # GitLab returns 204 for issue deletion
        )
        
        result = client.delete_issue(123, 1)
        
        assert result is True
    
    @responses.activate
    def test_delete_issue_not_found(self, client):
        """Test issue deletion with non-existent issue."""
        responses.add(
            responses.DELETE,
            "https://gitlab.example.com/api/v4/projects/123/issues/999",
            status=404
        )
        
        with pytest.raises(NotFoundError):
            client.delete_issue(123, 999)
    
    @responses.activate
    def test_search_issues(self, client):
        """Test issue search functionality."""
        mock_issues = [
            {"id": 1, "iid": 1, "title": "Bug in authentication", "state": "opened"}
        ]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/123/issues",
            json=mock_issues,
            status=200
        )
        
        issues = client.search_issues(123, "authentication")
        
        assert len(issues) == 1
        assert issues[0]["title"] == "Bug in authentication"
        
        # Verify search parameter was sent
        request = responses.calls[0].request
        assert "search=authentication" in request.url
    
    @responses.activate
    def test_list_all_issues(self, client):
        """Test listing all issues across projects."""
        mock_issues = [
            {"id": 1, "title": "Global Issue 1"},
            {"id": 2, "title": "Global Issue 2"}
        ]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/issues",
            json=mock_issues,
            status=200
        )
        
        issues = client.list_all_issues()
        
        assert len(issues) == 2
        assert issues[0]["title"] == "Global Issue 1"
    
    @responses.activate
    def test_close_issue(self, client):
        """Test issue closing via convenience method."""
        mock_issue = {"id": 123, "iid": 1, "state": "closed"}
        
        responses.add(
            responses.PUT,
            "https://gitlab.example.com/api/v4/projects/123/issues/1",
            json=mock_issue,
            status=200
        )
        
        issue = client.close_issue(123, 1)
        
        assert issue["state"] == "closed"
        
        # Verify state_event parameter was sent
        request = responses.calls[0].request
        import json
        payload = json.loads(request.body)
        assert payload["state_event"] == "close"
    
    @responses.activate
    def test_reopen_issue(self, client):
        """Test issue reopening via convenience method."""
        mock_issue = {"id": 123, "iid": 1, "state": "opened"}
        
        responses.add(
            responses.PUT,
            "https://gitlab.example.com/api/v4/projects/123/issues/1",
            json=mock_issue,
            status=200
        )
        
        issue = client.reopen_issue(123, 1)
        
        assert issue["state"] == "opened"
        
        # Verify state_event parameter was sent
        request = responses.calls[0].request
        import json
        payload = json.loads(request.body)
        assert payload["state_event"] == "reopen"