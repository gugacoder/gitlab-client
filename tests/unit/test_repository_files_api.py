"""TDD Test cases for Repository Files API functionality."""

import pytest
import responses
import base64
from typing import Dict, Any, List

from gitlab import GitLabClient
from gitlab.exceptions import NotFoundError, ValidationError


class TestRepositoryFilesAPI:
    """Test Repository Files API methods."""
    
    @pytest.fixture
    def client(self, mock_gitlab_config):
        """Create GitLab client instance."""
        return GitLabClient(
            mock_gitlab_config["url"],
            mock_gitlab_config["token"],
            mock_gitlab_config["project_id"]
        )
    
    @responses.activate
    def test_list_repository_tree_success(self, client):
        """Test successful repository tree listing."""
        mock_tree = [
            {
                "id": "123abc",
                "name": "file1.txt",
                "type": "blob",
                "path": "dir/file1.txt",
                "mode": "100644"
            },
            {
                "id": "456def", 
                "name": "subdir",
                "type": "tree",
                "path": "dir/subdir",
                "mode": "040000"
            }
        ]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/123/repository/tree",
            json=mock_tree,
            status=200
        )
        
        tree = client.list_repository_tree()
        
        assert len(tree) == 2
        assert tree[0]["name"] == "file1.txt"
        assert tree[0]["type"] == "blob"
        assert tree[1]["name"] == "subdir"
        assert tree[1]["type"] == "tree"
    
    @responses.activate
    def test_list_repository_tree_with_path(self, client):
        """Test repository tree listing with specific path."""
        mock_tree = [{"id": "123", "name": "file.txt", "type": "blob"}]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/123/repository/tree",
            json=mock_tree,
            status=200
        )
        
        tree = client.list_repository_tree(path="src/components")
        
        # Verify path parameter was sent  
        assert "path=src%2Fcomponents" in responses.calls[0].request.url
        assert len(tree) == 1
    
    @responses.activate
    def test_list_repository_tree_recursive(self, client):
        """Test recursive repository tree listing."""
        mock_tree = [{"id": "123", "name": "file.txt", "type": "blob"}]
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/123/repository/tree",
            json=mock_tree,
            status=200
        )
        
        tree = client.list_repository_tree(recursive=True)
        
        # Verify recursive parameter was sent
        assert "recursive=true" in responses.calls[0].request.url
    
    @responses.activate  
    def test_get_file_content_success(self, client):
        """Test successful file content retrieval."""
        file_content = "Hello, World!"
        encoded_content = base64.b64encode(file_content.encode()).decode()
        
        mock_file = {
            "file_name": "test.txt",
            "file_path": "path/to/test.txt", 
            "size": len(file_content),
            "encoding": "base64",
            "content": encoded_content
        }
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/123/repository/files/path%2Fto%2Ftest.txt",
            json=mock_file,
            status=200
        )
        
        file_data = client.get_file_content("path/to/test.txt")
        
        assert file_data["file_name"] == "test.txt"
        assert file_data["content"] == encoded_content
        # Verify URL encoding of file path
        assert "path%2Fto%2Ftest.txt" in responses.calls[0].request.url
    
    @responses.activate
    def test_get_file_raw_content(self, client):
        """Test raw file content retrieval."""
        file_content = "Hello, World!"
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/123/repository/files/test.txt/raw",
            body=file_content,
            status=200
        )
        
        raw_content = client.get_file_raw("test.txt")
        
        assert raw_content == file_content.encode()
    
    @responses.activate
    def test_get_file_not_found(self, client):
        """Test file not found error."""
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/123/repository/files/missing.txt",
            json={"message": "404 File Not Found"},
            status=404
        )
        
        with pytest.raises(NotFoundError):
            client.get_file_content("missing.txt")
    
    @responses.activate
    def test_create_file_success(self, client):
        """Test successful file creation."""
        file_content = "New file content"
        
        mock_created_file = {
            "file_path": "new_file.txt",
            "branch": "main"
        }
        
        responses.add(
            responses.POST,
            "https://gitlab.example.com/api/v4/projects/123/repository/files/new_file.txt",
            json=mock_created_file,
            status=201
        )
        
        result = client.create_file(
            file_path="new_file.txt",
            content=file_content,
            commit_message="Add new file",
            branch="main"
        )
        
        assert result["file_path"] == "new_file.txt"
        assert result["branch"] == "main"
    
    @responses.activate
    def test_create_file_validation_error(self, client):
        """Test file creation with validation errors."""
        responses.add(
            responses.POST,
            "https://gitlab.example.com/api/v4/projects/123/repository/files/invalid.txt",
            json={"message": {"commit_message": ["can't be blank"]}},
            status=400
        )
        
        with pytest.raises(ValidationError):
            client.create_file(
                file_path="invalid.txt",
                content="content",
                commit_message=""  # Invalid: empty commit message
            )
    
    @responses.activate
    def test_update_file_success(self, client):
        """Test successful file update."""
        updated_content = "Updated file content"
        
        mock_updated_file = {
            "file_path": "existing_file.txt",
            "branch": "main"
        }
        
        responses.add(
            responses.PUT,
            "https://gitlab.example.com/api/v4/projects/123/repository/files/existing_file.txt",
            json=mock_updated_file,
            status=200
        )
        
        result = client.update_file(
            file_path="existing_file.txt",
            content=updated_content,
            commit_message="Update file",
            branch="main"
        )
        
        assert result["file_path"] == "existing_file.txt"
    
    @responses.activate
    def test_delete_file_success(self, client):
        """Test successful file deletion."""
        mock_deleted_file = {
            "file_path": "to_delete.txt",
            "branch": "main"
        }
        
        responses.add(
            responses.DELETE,
            "https://gitlab.example.com/api/v4/projects/123/repository/files/to_delete.txt",
            json=mock_deleted_file,
            status=200
        )
        
        result = client.delete_file(
            file_path="to_delete.txt",
            commit_message="Delete file",
            branch="main"
        )
        
        assert result["file_path"] == "to_delete.txt"
    
    @responses.activate
    def test_file_operations_with_branch(self, client):
        """Test file operations on specific branch."""
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/123/repository/files/test.txt",
            json={"file_name": "test.txt", "content": "dGVzdA=="},
            status=200
        )
        
        client.get_file_content("test.txt", ref="develop")
        
        # Verify branch/ref parameter
        assert "ref=develop" in responses.calls[0].request.url


class TestRepositoryBinaryFiles:
    """Test binary file handling."""
    
    @pytest.fixture  
    def client(self, mock_gitlab_config):
        """Create GitLab client instance."""
        return GitLabClient(
            mock_gitlab_config["url"],
            mock_gitlab_config["token"],
            mock_gitlab_config["project_id"]
        )
    
    @responses.activate
    def test_binary_file_content(self, client):
        """Test handling of binary file content."""
        # Simulate PNG file binary content
        binary_content = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00'
        encoded_content = base64.b64encode(binary_content).decode()
        
        mock_file = {
            "file_name": "image.png",
            "encoding": "base64",
            "content": encoded_content,
            "size": len(binary_content)
        }
        
        responses.add(
            responses.GET,
            "https://gitlab.example.com/api/v4/projects/123/repository/files/image.png",
            json=mock_file,
            status=200
        )
        
        file_data = client.get_file_content("image.png")
        
        assert file_data["file_name"] == "image.png"
        assert file_data["encoding"] == "base64"
        # Content should be base64 encoded
        assert base64.b64decode(file_data["content"]) == binary_content
    
    @responses.activate
    def test_create_binary_file(self, client):
        """Test creating binary file."""
        binary_content = b'\x89PNG\r\n\x1a\n'
        
        responses.add(
            responses.POST,
            "https://gitlab.example.com/api/v4/projects/123/repository/files/binary.png",
            json={"file_path": "binary.png", "branch": "main"},
            status=201
        )
        
        result = client.create_file(
            file_path="binary.png",
            content=binary_content,
            commit_message="Add binary file",
            encoding="base64"
        )
        
        assert result["file_path"] == "binary.png"