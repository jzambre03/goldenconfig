"""
Test API Endpoints
Tests for FastAPI application and webhooks.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock

from api.main import app

client = TestClient(app)


class TestHealthEndpoints:
    """Test health check endpoints."""
    
    def test_root_endpoint(self):
        """Test root endpoint."""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "running"
        assert "version" in data
    
    def test_health_check(self):
        """Test health endpoint."""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_readiness_check(self):
        """Test readiness endpoint."""
        response = client.get("/health/ready")
        
        assert response.status_code in [200, 503]
        data = response.json()
        assert "status" in data


class TestWebhookEndpoints:
    """Test webhook endpoints."""
    
    @patch('api.webhooks.validate_mr_background')
    def test_gitlab_webhook_mr_opened(self, mock_validate):
        """Test GitLab webhook for opened MR."""
        # Mock GitLab webhook payload
        payload = {
            "object_kind": "merge_request",
            "event_type": "merge_request",
            "project": {
                "id": 123,
                "path_with_namespace": "myorg/myrepo"
            },
            "object_attributes": {
                "iid": 456,
                "source_branch": "feature-branch",
                "target_branch": "main",
                "action": "open",
                "state": "opened"
            }
        }
        
        response = client.post("/webhooks/gitlab/mr", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "accepted"
        assert data["mr_iid"] == "456"
    
    @patch('api.webhooks.validate_mr_background')
    def test_gitlab_webhook_mr_updated(self, mock_validate):
        """Test GitLab webhook for updated MR."""
        payload = {
            "object_kind": "merge_request",
            "event_type": "merge_request",
            "project": {
                "id": 123,
                "path_with_namespace": "myorg/myrepo"
            },
            "object_attributes": {
                "iid": 456,
                "source_branch": "feature-branch",
                "target_branch": "main",
                "action": "update",
                "state": "opened"
            }
        }
        
        response = client.post("/webhooks/gitlab/mr", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "accepted"
    
    def test_gitlab_webhook_non_mr_event(self):
        """Test GitLab webhook for non-MR event."""
        payload = {
            "object_kind": "push",
            "event_type": "push"
        }
        
        response = client.post("/webhooks/gitlab/mr", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ignored"
    
    def test_gitlab_webhook_mr_merged(self):
        """Test GitLab webhook for merged MR (should ignore)."""
        payload = {
            "object_kind": "merge_request",
            "project": {"id": 123, "path_with_namespace": "myorg/myrepo"},
            "object_attributes": {
                "iid": 456,
                "source_branch": "feature",
                "target_branch": "main",
                "action": "merge",
                "state": "merged"
            }
        }
        
        response = client.post("/webhooks/gitlab/mr", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ignored"


class TestManualValidation:
    """Test manual validation endpoint."""
    
    @patch('api.webhooks.GitLabClient')
    @patch('api.webhooks.validate_mr_background')
    def test_manual_validation_trigger(self, mock_validate, mock_gitlab):
        """Test manual validation trigger."""
        # Mock GitLab MR details
        mock_client = Mock()
        mock_client.get_merge_request.return_value = {
            "source_branch": "feature",
            "target_branch": "main"
        }
        mock_gitlab.return_value = mock_client
        
        response = client.post(
            "/webhooks/validate",
            params={
                "project_id": "myorg/myrepo",
                "mr_iid": "123"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "accepted"
        assert data["mr_iid"] == "123"


class TestStatusEndpoint:
    """Test validation status endpoint."""
    
    @patch('api.webhooks.OutputManager')
    def test_get_status_existing_run(self, mock_output_mgr):
        """Test getting status for existing run."""
        # Mock output manager
        mock_mgr = Mock()
        mock_mgr.run_exists.return_value = True
        mock_mgr.get_all_outputs.return_value = {
            "metadata": {
                "status": "completed",
                "created_at": "2024-01-15T14:30:00",
                "project_id": "myorg/myrepo",
                "mr_iid": "123"
            },
            "diff_engine": {
                "verdict": "PASS"
            }
        }
        mock_output_mgr.return_value = mock_mgr
        
        response = client.get("/webhooks/status/run_test_123")
        
        assert response.status_code == 200
        data = response.json()
        assert data["run_id"] == "run_test_123"
        assert data["verdict"] == "PASS"
    
    @patch('api.webhooks.OutputManager')
    def test_get_status_nonexistent_run(self, mock_output_mgr):
        """Test getting status for non-existent run."""
        # Mock output manager
        mock_mgr = Mock()
        mock_mgr.run_exists.return_value = False
        mock_output_mgr.return_value = mock_mgr
        
        response = client.get("/webhooks/status/nonexistent_run")
        
        assert response.status_code == 404


if __name__ == "__main__":
    """Run tests."""
    pytest.main([__file__, "-v"])

