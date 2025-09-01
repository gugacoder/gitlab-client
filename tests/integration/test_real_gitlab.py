"""Integration tests with real GitLab instance."""

import pytest
import os
from gitlab import GitLabClient
from gitlab.exceptions import AuthenticationError


@pytest.mark.integration
class TestRealGitLabIntegration:
    """Integration tests using real GitLab API."""
    
    @pytest.fixture
    def gitlab_config(self):
        """Load GitLab configuration from credentials file."""
        config = {}
        try:
            with open('PRPs/exemplos/credencias.txt', 'r') as f:
                for line in f:
                    if line.strip() and not line.startswith('#'):
                        if ':' in line:
                            key, value = line.strip().split(':', 1)
                            key = key.strip('- ').lower()
                            value = value.strip()
                            config[key] = value
            return config
        except FileNotFoundError:
            pytest.skip("Credentials file not found")
    
    @pytest.fixture
    def client(self, gitlab_config):
        """Create GitLab client with real credentials."""
        if not all(k in gitlab_config for k in ['url_base', 'token', 'project_id']):
            pytest.skip("Missing required credentials")
            
        return GitLabClient(
            url=gitlab_config['url_base'],
            token=gitlab_config['token'],
            project_id=gitlab_config['project_id']
        )
    
    def test_authentication_and_connection(self, client):
        """Test authentication and connection to real GitLab."""
        # This should not raise any exceptions
        result = client.connect()
        assert result is True
        assert client.project_path is not None
    
    def test_get_current_user(self, client):
        """Test getting current user information."""
        client.connect()  # Ensure connection
        user = client.get_current_user()
        
        assert 'id' in user
        assert 'username' in user
        assert isinstance(user['id'], int)
        assert isinstance(user['username'], str)
    
    def test_get_project_info(self, client):
        """Test getting project information."""
        client.connect()
        project = client.get_project(client.project_id)
        
        assert 'id' in project
        assert 'name' in project
        assert 'path_with_namespace' in project
    
    def test_list_repository_tree(self, client):
        """Test listing repository tree."""
        client.connect()
        tree = client.list_repository_tree()
        
        assert isinstance(tree, list)
        # Should have at least some files/directories
        if tree:
            item = tree[0]
            assert 'id' in item
            assert 'name' in item  
            assert 'type' in item
            assert item['type'] in ['blob', 'tree']