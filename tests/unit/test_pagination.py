"""TDD Test cases for pagination functionality."""

import pytest
import responses
from typing import Dict, Any, List

from gitlab import GitLabClient
from gitlab.exceptions import ValidationError


class TestPagination:
    """Test pagination system for offset-based and keyset-based approaches."""
    
    @pytest.fixture
    def client(self, mock_gitlab_config):
        """Create GitLab client instance."""
        return GitLabClient(
            mock_gitlab_config["url"],
            mock_gitlab_config["token"], 
            mock_gitlab_config["project_id"]
        )
    
    @responses.activate
    def test_paginate_all_offset_single_page(self, client):
        """Test paginate_all with offset pagination - single page."""
        mock_projects = [
            {"id": 1, "name": "Project 1"},
            {"id": 2, "name": "Project 2"}
        ]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects",
            json=mock_projects,
            status=200,
            headers={
                'x-page': '1',
                'x-per-page': '20',
                'x-total': '2',
                'x-total-pages': '1'
            }
        )
        
        all_projects = client.paginate_all('/api/v4/projects')
        
        assert len(all_projects) == 2
        assert all_projects[0]["name"] == "Project 1"
        assert all_projects[1]["name"] == "Project 2"
    
    @responses.activate
    def test_paginate_all_offset_multiple_pages(self, client):
        """Test paginate_all with offset pagination - multiple pages."""
        # First page
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects",
            json=[{"id": 1, "name": "Project 1"}, {"id": 2, "name": "Project 2"}],
            status=200,
            headers={
                'x-page': '1',
                'x-per-page': '2', 
                'x-total': '4',
                'x-total-pages': '2',
                'x-next-page': '2'
            }
        )
        
        # Second page
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects",
            json=[{"id": 3, "name": "Project 3"}, {"id": 4, "name": "Project 4"}],
            status=200,
            headers={
                'x-page': '2',
                'x-per-page': '2',
                'x-total': '4', 
                'x-total-pages': '2'
            }
        )
        
        all_projects = client.paginate_all('/api/v4/projects', per_page=2)
        
        assert len(all_projects) == 4
        assert all_projects[0]["name"] == "Project 1"
        assert all_projects[3]["name"] == "Project 4"
        assert len(responses.calls) == 2
    
    @responses.activate
    def test_paginate_all_keyset_single_page(self, client):
        """Test paginate_all with keyset pagination - single page."""
        mock_projects = [
            {"id": 1, "name": "Project 1"},
            {"id": 2, "name": "Project 2"}
        ]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects",
            json=mock_projects,
            status=200,
            headers={
                'x-per-page': '20'
            }
        )
        
        all_projects = client.paginate_all(
            '/api/v4/projects',
            pagination='keyset',
            order_by='id', 
            sort='asc'
        )
        
        assert len(all_projects) == 2
        assert all_projects[0]["name"] == "Project 1"
        
        # Verify keyset parameters were sent
        request = responses.calls[0].request
        assert 'pagination=keyset' in request.url
        assert 'order_by=id' in request.url
        assert 'sort=asc' in request.url
    
    @responses.activate
    def test_paginate_all_keyset_multiple_pages(self, client):
        """Test paginate_all with keyset pagination - multiple pages."""
        # First page
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects",
            json=[{"id": 1, "name": "Project 1"}, {"id": 2, "name": "Project 2"}],
            status=200,
            headers={
                'x-per-page': '2',
                'Link': '<https://gitlab.example.com/api/v4/projects?pagination=keyset&per_page=2&order_by=id&sort=asc&id_after=2>; rel="next"'
            }
        )
        
        # Second page
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects",
            json=[{"id": 3, "name": "Project 3"}, {"id": 4, "name": "Project 4"}],
            status=200,
            headers={
                'x-per-page': '2'
            }
        )
        
        all_projects = client.paginate_all(
            '/api/v4/projects',
            pagination='keyset',
            order_by='id',
            sort='asc',
            per_page=2
        )
        
        assert len(all_projects) == 4
        assert all_projects[0]["name"] == "Project 1"
        assert all_projects[3]["name"] == "Project 4"
        assert len(responses.calls) == 2
    
    @responses.activate
    def test_paginate_iterator_offset(self, client):
        """Test paginate_iterator with offset pagination."""
        # First page
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects",
            json=[{"id": 1, "name": "Project 1"}],
            status=200,
            headers={
                'x-page': '1',
                'x-per-page': '1',
                'x-total': '2',
                'x-total-pages': '2',
                'x-next-page': '2'
            }
        )
        
        # Second page
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects",
            json=[{"id": 2, "name": "Project 2"}],
            status=200,
            headers={
                'x-page': '2',
                'x-per-page': '1',
                'x-total': '2',
                'x-total-pages': '2'
            }
        )
        
        pages = list(client.paginate_iterator('/api/v4/projects', per_page=1))
        
        assert len(pages) == 2
        assert pages[0][0]["name"] == "Project 1"
        assert pages[1][0]["name"] == "Project 2"
    
    def test_paginate_all_invalid_keyset_params(self, client):
        """Test that keyset pagination requires order_by and sort parameters."""
        with pytest.raises(ValidationError) as exc_info:
            client.paginate_all('/api/v4/projects', pagination='keyset')
        
        assert "order_by" in str(exc_info.value)
        assert "sort" in str(exc_info.value)
    
    @responses.activate
    def test_paginate_all_max_items_limit(self, client):
        """Test paginate_all respects max_items parameter."""
        # First page - returns 2 items
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects",
            json=[{"id": 1, "name": "Project 1"}, {"id": 2, "name": "Project 2"}],
            status=200,
            headers={
                'x-page': '1',
                'x-per-page': '2',
                'x-total': '10',
                'x-total-pages': '5',
                'x-next-page': '2'
            }
        )
        
        # Second page - returns 2 more items
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects",
            json=[{"id": 3, "name": "Project 3"}, {"id": 4, "name": "Project 4"}],
            status=200,
            headers={
                'x-page': '2',
                'x-per-page': '2',
                'x-total': '10',
                'x-total-pages': '5',
                'x-next-page': '3'
            }
        )
        
        # Should fetch pages until reaching max_items=3
        all_projects = client.paginate_all('/api/v4/projects', per_page=2, max_items=3)
        
        assert len(all_projects) == 3  # Limited to max_items
        assert all_projects[0]["name"] == "Project 1"
        assert all_projects[1]["name"] == "Project 2" 
        assert all_projects[2]["name"] == "Project 3"
    
    @responses.activate
    def test_paginate_all_empty_response(self, client):
        """Test paginate_all handles empty responses correctly."""
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects",
            json=[],
            status=200,
            headers={
                'x-page': '1',
                'x-per-page': '20',
                'x-total': '0',
                'x-total-pages': '0'
            }
        )
        
        all_projects = client.paginate_all('/api/v4/projects')
        
        assert len(all_projects) == 0
        assert len(responses.calls) == 1