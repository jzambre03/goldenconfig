"""
Test Diff Engine Agent
Unit tests for the Diff Engine worker agent.
"""

import pytest
from unittest.mock import Mock, patch
from datetime import datetime

from agents.workers.diff_engine import (
    create_diff_engine_agent,
    load_guardrails_output,
    fetch_golden_config,
    compare_with_golden,
    validate_required_fields,
    validate_allowed_values,
    generate_remediation_patch,
    make_verdict,
    save_diff_engine_output
)


class TestDiffEngineAgent:
    """Test suite for Diff Engine Agent."""
    
    def test_agent_creation(self):
        """Test that agent can be created successfully."""
        agent = create_diff_engine_agent()
        
        assert agent is not None
        assert agent.name == "diff_engine"
        assert len(agent.tool_registry.registry) == 8
        
        # Verify tools are present
        tool_names = list(agent.tool_registry.registry.keys())
        assert "load_guardrails_output" in tool_names
        assert "fetch_golden_config" in tool_names
        assert "compare_with_golden" in tool_names
        assert "validate_required_fields" in tool_names
        assert "validate_allowed_values" in tool_names
        assert "generate_remediation_patch" in tool_names
        assert "make_verdict" in tool_names
        assert "save_diff_engine_output" in tool_names
    
    @patch('agents.workers.diff_engine.OutputManager')
    def test_load_guardrails_output(self, mock_output_mgr):
        """Test loading guardrails output."""
        # Mock output manager
        mock_mgr = Mock()
        mock_mgr.load_output.return_value = {
            "total_findings": 2,
            "sanitized_configs": {},
            "findings": []
        }
        mock_output_mgr.return_value = mock_mgr
        
        # Call tool
        result = load_guardrails_output("run_123")
        
        # Verify
        assert result["status"] == "success"
        assert result["data"]["total_findings"] == 2
    
    @patch('agents.workers.diff_engine.GitLabClient')
    def test_fetch_golden_config(self, mock_gitlab):
        """Test fetching golden config from GitLab."""
        # Mock GitLab response
        mock_client = Mock()
        mock_client.get_file_content.return_value = """
app:
  name: myapp
  port: 80
  replicas: 3
"""
        mock_gitlab.return_value = mock_client
        
        # Call tool
        result = fetch_golden_config("test/project", "config/app.yaml")
        
        # Verify
        assert result["status"] == "success"
        assert "config" in result["data"]
        assert result["data"]["config"]["app"]["port"] == 80
        mock_client.get_file_content.assert_called_once()
    
    def test_compare_with_golden_value_mismatch(self):
        """Test comparing configs with value differences."""
        golden = {
            "app": {
                "port": 80,
                "replicas": 3
            }
        }
        
        current = {
            "app": {
                "port": 8080,  # Changed
                "replicas": 3
            }
        }
        
        result = compare_with_golden(current, golden, "app.yaml")
        
        assert result["status"] == "success"
        violations = result["data"]["violations"]
        
        # Should detect port change
        assert len(violations) == 1
        assert violations[0]["type"] == "value_mismatch"
        assert "port" in violations[0]["key"]
    
    def test_compare_with_golden_missing_key(self):
        """Test comparing configs with missing keys."""
        golden = {
            "app": {
                "name": "myapp",
                "port": 80,
                "replicas": 3
            }
        }
        
        current = {
            "app": {
                "name": "myapp",
                "port": 80
                # Missing: replicas
            }
        }
        
        result = compare_with_golden(current, golden, "app.yaml")
        
        violations = result["data"]["violations"]
        
        # Should detect missing replicas
        assert any(v["type"] == "missing_key" for v in violations)
        assert any("replicas" in v["key"] for v in violations)
    
    def test_compare_with_golden_extra_key(self):
        """Test comparing configs with extra keys."""
        golden = {
            "app": {
                "name": "myapp",
                "port": 80
            }
        }
        
        current = {
            "app": {
                "name": "myapp",
                "port": 80,
                "debug": True  # Not in golden
            }
        }
        
        result = compare_with_golden(current, golden, "app.yaml")
        
        violations = result["data"]["violations"]
        
        # Should detect extra debug key
        assert any(v["type"] == "extra_key" for v in violations)
        assert any("debug" in v["key"] for v in violations)
    
    def test_validate_required_fields(self):
        """Test required fields validation."""
        # Config missing required fields
        config = {
            "application": {
                "name": "myapp"
                # Missing: version, port
            },
            "database": {
                "host": "localhost"
                # Missing: port, name
            }
        }
        
        result = validate_required_fields(config, "config.yaml")
        
        assert result["status"] == "success"
        violations = result["data"]["violations"]
        
        # Should find missing fields
        assert len(violations) >= 2
        assert all(v["type"] == "missing_key" for v in violations)
        assert all(v["severity"] == "high" for v in violations)
    
    def test_validate_allowed_values(self):
        """Test allowed values validation."""
        # Config with invalid values
        config = {
            "app": {
                "environment": "invalid_env"  # Not in allowed list
            },
            "security": {
                "enable_https": False  # Should be True
            }
        }
        
        result = validate_allowed_values(config, "config.yaml")
        
        assert result["status"] == "success"
        violations = result["data"]["violations"]
        
        # Should find policy violations
        assert len(violations) >= 1
        assert all(v["type"] == "policy_violation" for v in violations)
    
    def test_generate_remediation_patch(self):
        """Test remediation patch generation."""
        violations = [
            {
                "type": "missing_key",
                "key": "app.replicas",
                "golden_value": 3
            },
            {
                "type": "value_mismatch",
                "key": "app.port",
                "golden_value": 80,
                "current_value": 8080
            },
            {
                "type": "extra_key",
                "key": "app.debug"
            }
        ]
        
        current = {"app": {"port": 8080, "debug": True}}
        golden = {"app": {"port": 80, "replicas": 3}}
        
        result = generate_remediation_patch(violations, current, golden)
        
        assert result["status"] == "success"
        suggestions = result["data"]["suggestions"]
        
        # Should have suggestions for all violations
        assert len(suggestions) == 3
        assert any("Add missing key" in s for s in suggestions)
        assert any("Change" in s for s in suggestions)
        assert any("Remove" in s for s in suggestions)
    
    def test_make_verdict_pass(self):
        """Test verdict with no violations."""
        result = make_verdict([], [])
        
        assert result["status"] == "success"
        assert result["data"]["verdict"] == "PASS"
        assert "No violations" in result["data"]["reason"]
    
    def test_make_verdict_fail_critical(self):
        """Test verdict with critical violations."""
        violations = [
            {"severity": "critical", "type": "missing_key"}
        ]
        
        result = make_verdict(violations, [])
        
        assert result["status"] == "success"
        assert result["data"]["verdict"] == "FAIL"
        assert "critical" in result["data"]["reason"].lower()
    
    def test_make_verdict_fail_high_threshold(self):
        """Test verdict with many high severity violations."""
        violations = [
            {"severity": "high", "type": "missing_key"},
            {"severity": "high", "type": "value_mismatch"},
            {"severity": "high", "type": "missing_key"}
        ]
        
        result = make_verdict(violations, [])
        
        assert result["status"] == "success"
        assert result["data"]["verdict"] == "FAIL"
        assert result["data"]["high_violations"] == 3
    
    def test_make_verdict_pass_minor_issues(self):
        """Test verdict with acceptable minor issues."""
        violations = [
            {"severity": "medium", "type": "value_mismatch"},
            {"severity": "low", "type": "extra_key"}
        ]
        
        security_findings = []
        
        result = make_verdict(violations, security_findings)
        
        assert result["status"] == "success"
        assert result["data"]["verdict"] == "PASS"
        assert "Minor issues" in result["data"]["reason"]
    
    @patch('agents.workers.diff_engine.OutputManager')
    def test_save_diff_engine_output(self, mock_output_mgr):
        """Test saving diff engine output."""
        # Mock output manager
        mock_mgr = Mock()
        mock_output_mgr.return_value = mock_mgr
        
        violations = [
            {"type": "value_mismatch", "severity": "medium", "key": "app.port"}
        ]
        
        # Call tool
        result = save_diff_engine_output(
            run_id="run_test_123",
            verdict="FAIL",
            all_violations=violations,
            remediation_suggestions=["Change app.port to 80"],
            files_validated=2
        )
        
        # Verify
        assert result["status"] == "success"
        assert result["data"]["verdict"] == "FAIL"
        mock_mgr.save_output.assert_called_once()
        mock_mgr.update_run_status.assert_called_once()


class TestPolicyRules:
    """Test policy validation rules."""
    
    def test_required_fields_application(self):
        """Test required fields for application section."""
        config = {
            "application": {
                "name": "test"
                # Missing version and port
            }
        }
        
        result = validate_required_fields(config, "config.yaml")
        violations = result["data"]["violations"]
        
        # Should find missing version and port
        assert len(violations) >= 2
        missing_keys = [v["key"] for v in violations]
        assert "application.version" in missing_keys
        assert "application.port" in missing_keys
    
    def test_environment_allowed_values(self):
        """Test environment value validation."""
        config = {
            "app": {
                "environment": "prod"  # Should be "production"
            }
        }
        
        result = validate_allowed_values(config, "config.yaml")
        violations = result["data"]["violations"]
        
        # Should flag invalid environment
        assert len(violations) >= 1


class TestComparison:
    """Test configuration comparison logic."""
    
    def test_no_changes(self):
        """Test comparison when configs are identical."""
        config = {"app": {"name": "test", "port": 80}}
        
        result = compare_with_golden(config, config, "app.yaml")
        
        assert result["status"] == "success"
        assert result["data"]["total_violations"] == 0
    
    def test_nested_changes(self):
        """Test comparison with nested config changes."""
        golden = {
            "app": {
                "database": {
                    "host": "prod-db",
                    "port": 5432
                }
            }
        }
        
        current = {
            "app": {
                "database": {
                    "host": "dev-db",  # Changed
                    "port": 5432
                }
            }
        }
        
        result = compare_with_golden(current, golden, "app.yaml")
        
        violations = result["data"]["violations"]
        assert len(violations) == 1
        assert "database.host" in violations[0]["key"]


if __name__ == "__main__":
    """Run tests."""
    pytest.main([__file__, "-v"])

