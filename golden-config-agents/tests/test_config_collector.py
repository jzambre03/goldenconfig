"""
Test Config Collector Agent
Unit tests for the Config Collector worker agent.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from agents.workers.config_collector import (
    create_config_collector_agent,
    fetch_mr_details,
    fetch_mr_diff,
    identify_config_files,
    parse_config_diff,
    save_collector_output
)


class TestConfigCollectorAgent:
    """Test suite for Config Collector Agent."""
    
    def test_agent_creation(self):
        """Test that agent can be created successfully."""
        agent = create_config_collector_agent()
        
        assert agent is not None
        assert agent.name == "config_collector"
        assert len(agent.tool_registry.registry) == 5
        
        # Verify tools are present
        tool_names = list(agent.tool_registry.registry.keys())
        assert "fetch_mr_details" in tool_names
        assert "fetch_mr_diff" in tool_names
        assert "identify_config_files" in tool_names
        assert "parse_config_diff" in tool_names
        assert "save_collector_output" in tool_names
    
    @patch('agents.workers.config_collector.GitLabClient')
    def test_fetch_mr_details(self, mock_gitlab):
        """Test fetching MR details."""
        # Mock GitLab response
        mock_client = Mock()
        mock_client.get_merge_request.return_value = {
            "source_branch": "feature-branch",
            "target_branch": "main",
            "title": "Test MR",
            "author": {"username": "testuser"},
            "state": "opened",
            "web_url": "https://gitlab.com/test/mr/123"
        }
        mock_gitlab.return_value = mock_client
        
        # Call tool
        result = fetch_mr_details("test/project", "123")
        
        # Verify
        assert result["status"] == "success"
        assert result["data"]["source_branch"] == "feature-branch"
        assert result["data"]["target_branch"] == "main"
        mock_client.get_merge_request.assert_called_once_with("test/project", "123")
    
    @patch('agents.workers.config_collector.GitLabClient')
    def test_fetch_mr_diff(self, mock_gitlab):
        """Test fetching MR diff."""
        # Mock GitLab response
        mock_client = Mock()
        mock_client.get_merge_request_changes.return_value = {
            "changes": [
                {
                    "new_path": "config.yaml",
                    "old_path": "config.yaml",
                    "new_file": False,
                    "deleted_file": False,
                    "renamed_file": False,
                    "diff": "some diff content"
                }
            ]
        }
        mock_gitlab.return_value = mock_client
        
        # Call tool
        result = fetch_mr_diff("test/project", "123")
        
        # Verify
        assert result["status"] == "success"
        assert result["data"]["files_changed"] == 1
        assert len(result["data"]["changes"]) == 1
    
    def test_identify_config_files(self):
        """Test identifying config files from changes."""
        # Test data
        file_changes = [
            {"new_path": "config/app.yaml"},
            {"new_path": "src/main.py"},
            {"new_path": "settings.json"},
            {"new_path": "README.md"}
        ]
        
        # Call tool
        result = identify_config_files(file_changes)
        
        # Verify
        assert result["status"] == "success"
        assert result["data"]["total_configs"] == 2  # yaml and json
        
        config_paths = [f["new_path"] for f in result["data"]["config_files"]]
        assert "config/app.yaml" in config_paths
        assert "settings.json" in config_paths
        assert "src/main.py" not in config_paths
    
    @patch('agents.workers.config_collector.GitLabClient')
    def test_parse_config_diff_yaml(self, mock_gitlab):
        """Test parsing YAML config diff."""
        # Mock GitLab responses
        mock_client = Mock()
        mock_client.get_file_content.side_effect = [
            "app:\n  name: myapp\n  port: 8080",  # source branch
            "app:\n  name: myapp\n  port: 80"     # target branch
        ]
        mock_gitlab.return_value = mock_client
        
        # Call tool
        result = parse_config_diff(
            "test/project",
            "config/app.yaml",
            "feature",
            "main",
            "yaml"
        )
        
        # Verify
        assert result["status"] == "success"
        assert result["data"]["file_path"] == "config/app.yaml"
        assert result["data"]["total_changes"] > 0
        
        # Verify GitLab calls
        assert mock_client.get_file_content.call_count == 2
    
    @patch('agents.workers.config_collector.OutputManager')
    def test_save_collector_output(self, mock_output_mgr):
        """Test saving collector output."""
        # Mock output manager
        mock_mgr = Mock()
        mock_output_mgr.return_value = mock_mgr
        
        # Call tool
        result = save_collector_output(
            run_id="run_test_123",
            project_id="test/project",
            mr_iid="123",
            source_branch="feature",
            target_branch="main",
            config_files=["config.yaml"],
            all_changes=[{"type": "modified", "path": "app.port"}],
            files_changed=1
        )
        
        # Verify
        assert result["status"] == "success"
        assert result["data"]["output_saved"] is True
        mock_mgr.save_output.assert_called_once()
    
    def test_error_handling(self):
        """Test error handling in tools."""
        # Test with invalid data
        with patch('agents.workers.config_collector.GitLabClient') as mock_gitlab:
            mock_client = Mock()
            mock_client.get_merge_request.side_effect = Exception("API Error")
            mock_gitlab.return_value = mock_client
            
            result = fetch_mr_details("test/project", "123")
            
            assert result["status"] == "error"
            assert "API Error" in result["content"][0]["text"]


class TestConfigCollectorIntegration:
    """Integration tests for Config Collector workflow."""
    
    @patch('agents.workers.config_collector.GitLabClient')
    @patch('agents.workers.config_collector.OutputManager')
    def test_full_collection_workflow(self, mock_output_mgr, mock_gitlab):
        """Test complete collection workflow (mocked)."""
        # This would test the full workflow with mocked external dependencies
        # For now, just verify imports work
        from agents.workers.config_collector import collect_config_changes
        
        assert collect_config_changes is not None


if __name__ == "__main__":
    """Run tests."""
    pytest.main([__file__, "-v"])

