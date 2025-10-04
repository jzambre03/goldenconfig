"""
Test Guardrails Agent
Unit tests for the Guardrails worker agent.
"""

import pytest
from unittest.mock import Mock, patch
from datetime import datetime

from agents.workers.guardrails import (
    create_guardrails_agent,
    load_collector_output,
    scan_for_secrets,
    scan_for_pii,
    analyze_security_risks,
    sanitize_sensitive_data,
    save_guardrails_output
)


class TestGuardrailsAgent:
    """Test suite for Guardrails Agent."""
    
    def test_agent_creation(self):
        """Test that agent can be created successfully."""
        agent = create_guardrails_agent()
        
        assert agent is not None
        assert agent.name == "guardrails"
        assert len(agent.tool_registry.registry) == 6
        
        # Verify tools are present
        tool_names = list(agent.tool_registry.registry.keys())
        assert "load_collector_output" in tool_names
        assert "scan_for_secrets" in tool_names
        assert "scan_for_pii" in tool_names
        assert "analyze_security_risks" in tool_names
        assert "sanitize_sensitive_data" in tool_names
        assert "save_guardrails_output" in tool_names
    
    @patch('agents.workers.guardrails.OutputManager')
    def test_load_collector_output(self, mock_output_mgr):
        """Test loading collector output."""
        # Mock output manager
        mock_mgr = Mock()
        mock_mgr.load_output.return_value = {
            "files_changed": 3,
            "config_files": ["config.yaml"],
            "changes": []
        }
        mock_output_mgr.return_value = mock_mgr
        
        # Call tool
        result = load_collector_output("run_123")
        
        # Verify
        assert result["status"] == "success"
        assert result["data"]["files_changed"] == 3
        mock_mgr.load_output.assert_called_once_with("run_123", "collector")
    
    def test_scan_for_secrets_aws_keys(self):
        """Test secret detection for AWS keys."""
        content = """
        aws_access_key: AKIAIOSFODNN7EXAMPLE
        aws_secret_key: wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY
        """
        
        result = scan_for_secrets(content, "config.yaml")
        
        assert result["status"] == "success"
        assert result["data"]["total"] >= 1  # At least AWS access key
        
        # Check finding details
        findings = result["data"]["findings"]
        assert any("AWS" in f["type"] for f in findings)
        assert any(f["severity"] in ["critical", "high"] for f in findings)
    
    def test_scan_for_secrets_api_keys(self):
        """Test secret detection for API keys."""
        content = """
        api_key: "sk_live_1234567890abcdefghijklmnopqrstuvwxyz"
        gitlab_token: glpat-AbCdEfGhIjKlMnOpQrSt
        """
        
        result = scan_for_secrets(content)
        
        assert result["status"] == "success"
        assert result["data"]["total"] >= 1
    
    def test_scan_for_secrets_passwords(self):
        """Test secret detection for passwords."""
        content = """
        database:
          password: mysecretpassword123
          user: admin
        """
        
        result = scan_for_secrets(content, "database.yaml")
        
        assert result["status"] == "success"
        findings = result["data"]["findings"]
        
        # Should detect password
        assert any("password" in f["type"].lower() for f in findings)
    
    def test_scan_for_pii_email(self):
        """Test PII detection for email addresses."""
        content = """
        contact:
          email: john.doe@company.com
          support: support@myapp.com
        """
        
        result = scan_for_pii(content, "config.yaml")
        
        assert result["status"] == "success"
        findings = result["data"]["findings"]
        
        # Should detect emails (excluding example.com)
        assert len(findings) >= 1
        assert any("Email" in f["type"] for f in findings)
    
    def test_scan_for_pii_phone(self):
        """Test PII detection for phone numbers."""
        content = "phone: 555-123-4567"
        
        result = scan_for_pii(content)
        
        assert result["status"] == "success"
        assert result["data"]["total"] >= 1
    
    def test_analyze_security_risks(self):
        """Test security risk analysis."""
        changes = [
            {
                "type": "modified",
                "path": "app.debug",
                "new_value": True
            },
            {
                "type": "added",
                "path": "security.allow_all",
                "new_value": True
            },
            {
                "type": "modified",
                "path": "server.host",
                "new_value": "0.0.0.0"
            }
        ]
        
        result = analyze_security_risks(changes)
        
        assert result["status"] == "success"
        risks = result["data"]["risks"]
        
        # Should detect multiple risks
        assert len(risks) >= 2
        assert any(r["severity"] in ["high", "medium"] for r in risks)
    
    def test_sanitize_sensitive_data(self):
        """Test data sanitization."""
        data = {
            "api_key": "secret123",
            "email": "user@example.com",
            "config": {"value": "normal"}
        }
        
        secret_findings = [
            {"matched_text": "secret123", "type": "API Key", "file_path": "config.yaml"}
        ]
        
        pii_findings = [
            {"matched_text": "user@example.com", "type": "Email", "file_path": "config.yaml"}
        ]
        
        result = sanitize_sensitive_data(data, secret_findings, pii_findings)
        
        assert result["status"] == "success"
        sanitized = result["data"]["sanitized_data"]
        
        # Sensitive data should be redacted
        assert "***REDACTED_SECRET***" in json.dumps(sanitized)
        assert result["data"]["redactions"]
    
    @patch('agents.workers.guardrails.OutputManager')
    def test_save_guardrails_output(self, mock_output_mgr):
        """Test saving guardrails output."""
        # Mock output manager
        mock_mgr = Mock()
        mock_output_mgr.return_value = mock_mgr
        
        findings = [
            {"type": "Secret: API Key", "severity": "critical", "message": "test"},
            {"type": "PII: Email", "severity": "medium", "message": "test"}
        ]
        
        # Call tool
        result = save_guardrails_output(
            run_id="run_test_123",
            all_findings=findings,
            sanitized_configs={},
            redactions=["api_key"]
        )
        
        # Verify
        assert result["status"] == "success"
        assert result["data"]["output_saved"] is True
        mock_mgr.save_output.assert_called_once()
        
        # Verify counts in saved data
        saved_data = mock_mgr.save_output.call_args[0][2]
        assert saved_data["total_findings"] == 2
        assert saved_data["critical_count"] == 1
    
    def test_no_secrets_found(self):
        """Test scanning content with no secrets."""
        clean_content = """
        app:
          name: myapp
          port: 8080
        """
        
        result = scan_for_secrets(clean_content)
        
        assert result["status"] == "success"
        assert result["data"]["total"] == 0
    
    def test_error_handling(self):
        """Test error handling in tools."""
        # Test with invalid run_id
        with patch('agents.workers.guardrails.OutputManager') as mock_mgr:
            mock_instance = Mock()
            mock_instance.load_output.return_value = None
            mock_mgr.return_value = mock_instance
            
            result = load_collector_output("invalid_run")
            
            assert result["status"] == "error"


class TestSecretPatterns:
    """Test secret detection patterns."""
    
    def test_detect_aws_access_key(self):
        """Test AWS access key detection."""
        content = "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE"
        result = scan_for_secrets(content)
        
        assert result["data"]["total"] >= 1
        assert any("AWS Access Key" in f["type"] for f in result["data"]["findings"])
    
    def test_detect_gitlab_token(self):
        """Test GitLab token detection."""
        content = "GITLAB_TOKEN=glpat-1234567890abcdefghij"
        result = scan_for_secrets(content)
        
        assert result["data"]["total"] >= 1
        assert any("GitLab Token" in f["type"] for f in result["data"]["findings"])
    
    def test_detect_github_token(self):
        """Test GitHub token detection."""
        content = "GITHUB_TOKEN=ghp_1234567890123456789012345678901234"
        result = scan_for_secrets(content)
        
        assert result["data"]["total"] >= 1


class TestPIIPatterns:
    """Test PII detection patterns."""
    
    def test_detect_email(self):
        """Test email detection."""
        content = "admin_email: admin@mycompany.com"
        result = scan_for_pii(content)
        
        assert result["data"]["total"] >= 1
        assert any("Email" in f["type"] for f in result["data"]["findings"])
    
    def test_skip_example_emails(self):
        """Test that example.com emails are skipped."""
        content = "email: test@example.com"
        result = scan_for_pii(content)
        
        # Should skip example.com
        assert result["data"]["total"] == 0
    
    def test_detect_phone(self):
        """Test phone number detection."""
        content = "support_phone: 555-867-5309"
        result = scan_for_pii(content)
        
        assert result["data"]["total"] >= 1
        assert any("Phone" in f["type"] for f in result["data"]["findings"])


if __name__ == "__main__":
    """Run tests."""
    pytest.main([__file__, "-v"])

