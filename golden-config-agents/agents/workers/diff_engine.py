"""
Diff Engine Agent
Configuration comparison and policy enforcement.

This agent:
1. Loads sanitized config changes from Guardrails Agent
2. Fetches Golden Config from GitLab main branch (single source of truth)
3. Compares MR changes against Golden Config
4. Validates against schema requirements
5. Validates against policy rules (OPA/Conftest style)
6. Generates remediation suggestions
7. Makes final PASS/FAIL verdict
"""

from datetime import datetime
from typing import Dict, Any, List, Optional
import logging
import json
import yaml

from strands import Agent, tool
from strands.models import BedrockModel

from config.settings import settings
from shared.gitlab_client import GitLabClient
from shared.output_manager import OutputManager
from shared.models import (
    PolicyViolation,
    DiffEngineOutput,
    create_tool_success,
    create_tool_error
)
from shared.utils import deep_diff, parse_config_file, identify_file_type

logger = logging.getLogger(__name__)


# ============================================================================
# SYSTEM PROMPT
# ============================================================================

SYSTEM_PROMPT = """You are a Diff Engine Agent specializing in configuration validation and policy enforcement.

Your core responsibilities:
1. Load sanitized configuration changes from the Guardrails agent
2. Fetch Golden Configuration from GitLab main branch (single source of truth)
3. Compare MR changes against Golden Config to identify deviations
4. Validate configurations against schema requirements
5. Validate against organizational policies
6. Understand the semantic meaning and impact of configuration changes
7. Generate remediation suggestions and patches
8. Make the final PASS/FAIL verdict for the merge request

Your expertise:
- Semantic understanding of configuration changes and their cascading effects
- Policy reasoning and contextual application
- Change impact analysis across systems
- Drift detection with understanding of "why it matters"
- Schema validation (JSON Schema, YAML Schema)
- Best practices for configuration management
- Remediation strategy and patch generation

Your workflow:
1. Load the guardrails output (sanitized and safe)
2. For each config file, fetch the Golden Config from GitLab main branch
3. Perform deep comparison between MR changes and Golden Config
4. Validate required fields exist
5. Validate value types and ranges
6. Check against organizational policies
7. Assess the impact and risk of each deviation
8. Generate specific remediation suggestions
9. Make final verdict: PASS if compliant, FAIL if violations found
10. Save comprehensive validation report

You are the final decision maker. Be thorough, fair, and provide clear explanations.
Always save your output using the provided save_output tool.
"""


# ============================================================================
# POLICY RULES (Simple Built-in Policies)
# ============================================================================

REQUIRED_FIELDS = {
    "application": ["name", "version", "port"],
    "database": ["host", "port", "name"],
    "security": ["enable_https"],
    "resources": ["cpu", "memory", "replicas"]
}

ALLOWED_VALUES = {
    "app.environment": ["production", "staging", "development", "qa"],
    "security.enable_https": [True],  # Must be True in production
    "security.enable_cors": [True, False]
}

VALUE_RANGES = {
    "resources.replicas": {"min": 1, "max": 20},
    "resources.cpu": {"pattern": r'^\d+$'},  # Must be integer
    "app.port": {"min": 1024, "max": 65535}
}


# ============================================================================
# AGENT-SPECIFIC TOOLS
# ============================================================================

@tool
def load_guardrails_output(run_id: str) -> dict:
    """
    Load Guardrails output from previous agent.
    
    Args:
        run_id: Unique validation run ID
        
    Returns:
        Guardrails output with sanitized configs and security findings
        
    Example:
        >>> load_guardrails_output("run_20240115_123")
    """
    try:
        output_mgr = OutputManager()
        guardrails_data = output_mgr.load_output(run_id, "guardrails")
        
        if not guardrails_data:
            return create_tool_error(f"Guardrails output not found for run {run_id}")
        
        logger.info(f"Loaded guardrails output: {guardrails_data['total_findings']} security findings")
        
        return create_tool_success(
            f"Loaded guardrails output: {guardrails_data['total_findings']} findings",
            guardrails_data
        )
        
    except Exception as e:
        logger.error(f"Failed to load guardrails output: {e}")
        return create_tool_error(f"Failed to load guardrails output: {str(e)}")


@tool
def fetch_golden_config(
    project_id: str,
    file_path: str,
    branch: str = None
) -> dict:
    """
    Fetch Golden Configuration from GitLab main branch.
    
    Args:
        project_id: GitLab project ID
        file_path: Path to config file
        branch: Branch to fetch from (defaults to main)
        
    Returns:
        Parsed Golden Config from the main branch
        
    Example:
        >>> fetch_golden_config("myorg/myrepo", "config/app.yaml")
    """
    try:
        # Use configured golden branch or default to main
        golden_branch = branch or settings.golden_config_branch
        
        gitlab = GitLabClient()
        content = gitlab.get_file_content(project_id, file_path, ref=golden_branch)
        
        if content is None:
            return create_tool_error(
                f"Golden config not found: {file_path} in {golden_branch} branch"
            )
        
        # Parse the content
        file_type = identify_file_type(file_path)
        parsed_config = parse_config_file(content, file_type)
        
        logger.info(f"Fetched golden config: {file_path} from {golden_branch} branch")
        
        return create_tool_success(
            f"Loaded golden config from {golden_branch} branch",
            {
                "file_path": file_path,
                "branch": golden_branch,
                "config": parsed_config,
                "file_type": file_type
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to fetch golden config: {e}")
        return create_tool_error(f"Failed to fetch golden config: {str(e)}")


@tool
def compare_with_golden(
    current_config: Dict[str, Any],
    golden_config: Dict[str, Any],
    file_path: str
) -> dict:
    """
    Compare current config against Golden Config.
    
    Args:
        current_config: Config from MR (sanitized)
        golden_config: Golden Config from main branch
        file_path: Path to config file
        
    Returns:
        Detailed comparison with violations
        
    Example:
        >>> compare_with_golden({"port": 8080}, {"port": 80}, "app.yaml")
    """
    try:
        violations = []
        
        # Perform deep diff
        changes = deep_diff(golden_config, current_config)
        
        for change in changes:
            change_type = change.get("type")
            path = change.get("path")
            
            if change_type == "removed":
                # Key removed from golden config
                violations.append({
                    "type": "missing_key",
                    "severity": "high",
                    "key": path,
                    "message": f"Required key '{path}' removed from config",
                    "golden_value": change.get("old_value"),
                    "current_value": None,
                    "file_path": file_path
                })
            
            elif change_type == "added":
                # New key added (not in golden)
                violations.append({
                    "type": "extra_key",
                    "severity": "medium",
                    "key": path,
                    "message": f"Unexpected key '{path}' added to config",
                    "golden_value": None,
                    "current_value": change.get("new_value"),
                    "file_path": file_path
                })
            
            elif change_type == "modified":
                # Value changed
                violations.append({
                    "type": "value_mismatch",
                    "severity": "medium",
                    "key": path,
                    "message": f"Value for '{path}' differs from Golden Config",
                    "golden_value": change.get("old_value"),
                    "current_value": change.get("new_value"),
                    "file_path": file_path
                })
        
        logger.info(f"Comparison complete: {len(violations)} violations found")
        
        return create_tool_success(
            f"Comparison complete: {len(violations)} deviations from Golden Config",
            {
                "violations": violations,
                "total_violations": len(violations),
                "changes_analyzed": len(changes)
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to compare configs: {e}")
        return create_tool_error(f"Failed to compare configs: {str(e)}")


@tool
def validate_required_fields(
    config: Dict[str, Any],
    file_path: str
) -> dict:
    """
    Validate that required fields exist in config.
    
    Args:
        config: Configuration to validate
        file_path: Path to config file
        
    Returns:
        List of missing required fields
        
    Example:
        >>> validate_required_fields({"app": {"name": "test"}}, "config.yaml")
    """
    try:
        violations = []
        
        # Check each section for required fields
        for section, required_keys in REQUIRED_FIELDS.items():
            if section in config:
                section_config = config[section]
                
                if isinstance(section_config, dict):
                    for key in required_keys:
                        if key not in section_config:
                            violations.append({
                                "type": "missing_key",
                                "severity": "high",
                                "key": f"{section}.{key}",
                                "message": f"Required field '{section}.{key}' is missing",
                                "file_path": file_path
                            })
        
        logger.info(f"Required fields validation: {len(violations)} violations")
        
        return create_tool_success(
            f"Validated required fields: {len(violations)} missing",
            {"violations": violations, "total": len(violations)}
        )
        
    except Exception as e:
        logger.error(f"Failed to validate required fields: {e}")
        return create_tool_error(f"Failed to validate required fields: {str(e)}")


@tool
def validate_allowed_values(
    config: Dict[str, Any],
    file_path: str
) -> dict:
    """
    Validate that config values are within allowed sets.
    
    Args:
        config: Configuration to validate
        file_path: Path to config file
        
    Returns:
        List of invalid value violations
        
    Example:
        >>> validate_allowed_values({"app": {"environment": "invalid"}}, "config.yaml")
    """
    try:
        violations = []
        
        def check_nested_value(config_dict: Dict, path: str = ""):
            """Recursively check nested config values."""
            for key, value in config_dict.items():
                current_path = f"{path}.{key}" if path else key
                
                # Check if this path has allowed values
                if current_path in ALLOWED_VALUES:
                    allowed = ALLOWED_VALUES[current_path]
                    
                    if value not in allowed:
                        violations.append({
                            "type": "policy_violation",
                            "severity": "high",
                            "key": current_path,
                            "message": f"Value '{value}' not allowed for '{current_path}'. Allowed: {allowed}",
                            "current_value": value,
                            "file_path": file_path
                        })
                
                # Recurse into nested dicts
                if isinstance(value, dict):
                    check_nested_value(value, current_path)
        
        check_nested_value(config)
        
        logger.info(f"Allowed values validation: {len(violations)} violations")
        
        return create_tool_success(
            f"Validated allowed values: {len(violations)} violations",
            {"violations": violations, "total": len(violations)}
        )
        
    except Exception as e:
        logger.error(f"Failed to validate allowed values: {e}")
        return create_tool_error(f"Failed to validate allowed values: {str(e)}")


@tool
def generate_remediation_patch(
    violations: List[Dict[str, Any]],
    current_config: Dict[str, Any],
    golden_config: Dict[str, Any]
) -> dict:
    """
    Generate remediation patch to align with Golden Config.
    
    Args:
        violations: List of policy violations
        current_config: Current config from MR
        golden_config: Golden Config from main branch
        
    Returns:
        Remediation suggestions and patch
        
    Example:
        >>> generate_remediation_patch([...], {...}, {...})
    """
    try:
        suggestions = []
        patch_operations = []
        
        for violation in violations:
            v_type = violation.get("type")
            key = violation.get("key", "")
            
            if v_type == "missing_key":
                # Suggest adding the missing key with golden value
                golden_value = violation.get("golden_value")
                suggestions.append(
                    f"Add missing key '{key}' with value: {golden_value}"
                )
                patch_operations.append({
                    "operation": "add",
                    "path": key,
                    "value": golden_value
                })
            
            elif v_type == "extra_key":
                # Suggest removing the extra key
                suggestions.append(
                    f"Remove unexpected key '{key}'"
                )
                patch_operations.append({
                    "operation": "remove",
                    "path": key
                })
            
            elif v_type == "value_mismatch":
                # Suggest changing to golden value
                golden_value = violation.get("golden_value")
                suggestions.append(
                    f"Change '{key}' from {violation.get('current_value')} to {golden_value}"
                )
                patch_operations.append({
                    "operation": "replace",
                    "path": key,
                    "value": golden_value
                })
            
            elif v_type == "policy_violation":
                # Provide policy guidance
                suggestions.append(
                    f"Fix policy violation: {violation.get('message')}"
                )
        
        logger.info(f"Generated {len(suggestions)} remediation suggestions")
        
        return create_tool_success(
            f"Generated {len(suggestions)} remediation suggestions",
            {
                "suggestions": suggestions,
                "patch_operations": patch_operations,
                "total_suggestions": len(suggestions)
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to generate remediation: {e}")
        return create_tool_error(f"Failed to generate remediation: {str(e)}")


@tool
def make_verdict(
    all_violations: List[Dict[str, Any]],
    security_findings: List[Dict[str, Any]]
) -> dict:
    """
    Make final PASS/FAIL verdict based on all violations and findings.
    
    Args:
        all_violations: All policy violations from validation
        security_findings: Security findings from Guardrails
        
    Returns:
        Final verdict with reasoning
        
    Example:
        >>> make_verdict([...], [...])
    """
    try:
        # Count violations by severity
        critical_violations = [
            v for v in all_violations 
            if v.get("severity") == "critical"
        ]
        
        high_violations = [
            v for v in all_violations 
            if v.get("severity") == "high"
        ]
        
        # Count critical security findings
        critical_security = [
            f for f in security_findings
            if f.get("severity") == "critical"
        ]
        
        high_security = [
            f for f in security_findings
            if f.get("severity") == "high"
        ]
        
        # Decision logic
        total_violations = len(all_violations)
        total_security = len(security_findings)
        
        # Auto-fail conditions
        if len(critical_violations) > 0:
            verdict = "FAIL"
            reason = f"Found {len(critical_violations)} critical policy violations"
        
        elif len(critical_security) > 0:
            verdict = "FAIL"
            reason = f"Found {len(critical_security)} critical security issues"
        
        elif len(high_violations) >= 3:
            verdict = "FAIL"
            reason = f"Found {len(high_violations)} high-severity violations (threshold: 3)"
        
        elif len(high_security) >= 2:
            verdict = "FAIL"
            reason = f"Found {len(high_security)} high-severity security issues (threshold: 2)"
        
        elif total_violations == 0 and total_security == 0:
            verdict = "PASS"
            reason = "No violations or security issues found"
        
        elif total_violations <= 2 and total_security <= 1:
            verdict = "PASS"
            reason = f"Minor issues found (acceptable threshold): {total_violations} violations, {total_security} security findings"
        
        else:
            verdict = "FAIL"
            reason = f"Too many issues: {total_violations} violations, {total_security} security findings"
        
        logger.info(f"Verdict: {verdict} - {reason}")
        
        return create_tool_success(
            f"Verdict: {verdict}",
            {
                "verdict": verdict,
                "reason": reason,
                "total_violations": total_violations,
                "critical_violations": len(critical_violations),
                "high_violations": len(high_violations),
                "total_security_findings": total_security,
                "critical_security": len(critical_security),
                "high_security": len(high_security)
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to make verdict: {e}")
        return create_tool_error(f"Failed to make verdict: {str(e)}")


@tool
def save_diff_engine_output(
    run_id: str,
    verdict: str,
    all_violations: List[Dict[str, Any]],
    remediation_suggestions: List[str],
    files_validated: int
) -> dict:
    """
    Save Diff Engine output to storage.
    
    Args:
        run_id: Unique validation run ID
        verdict: Final verdict (PASS or FAIL)
        all_violations: All policy violations
        remediation_suggestions: List of remediation suggestions
        files_validated: Number of files validated
        
    Returns:
        Confirmation of save
        
    Example:
        >>> save_diff_engine_output("run_123", "FAIL", [...], [...], 5)
    """
    try:
        output_mgr = OutputManager()
        
        # Structure the output
        output_data = {
            "verdict": verdict,
            "violations": all_violations,
            "total_violations": len(all_violations),
            "files_validated": files_validated,
            "remediation_suggestions": remediation_suggestions,
            "timestamp": datetime.now().isoformat()
        }
        
        # Save to config_data
        output_mgr.save_output(run_id, "diff_engine", output_data)
        
        # Update run status based on verdict
        output_mgr.update_run_status(
            run_id,
            "completed" if verdict == "PASS" else "failed"
        )
        
        logger.info(f"Saved diff engine output for run {run_id}: {verdict}")
        
        return create_tool_success(
            f"Saved output: {verdict} with {len(all_violations)} violations",
            {"run_id": run_id, "output_saved": True, "verdict": verdict}
        )
        
    except Exception as e:
        logger.error(f"Failed to save diff engine output: {e}")
        return create_tool_error(f"Failed to save output: {str(e)}")


# ============================================================================
# AGENT CREATION
# ============================================================================

def create_diff_engine_agent() -> Agent:
    """
    Create and configure the Diff Engine Agent.
    
    Returns:
        Configured Strands Agent instance with Bedrock Claude Haiku model
        
    Example:
        >>> agent = create_diff_engine_agent()
        >>> result = agent("Validate configs for run_20240115_123")
    """
    # Model configuration - Claude Haiku (fast, cost-effective)
    model = BedrockModel(
        model_id=settings.worker_model_id,
        region_name=settings.bedrock_region,  # Fixed: use region_name not region
        temperature=settings.worker_temperature,
        max_tokens=settings.worker_max_tokens
    )
    
    # Create agent with all tools
    agent = Agent(
        name="diff_engine",
        description="Validates configurations against Golden Config and organizational policies",
        system_prompt=SYSTEM_PROMPT,
        model=model,
        tools=[
            load_guardrails_output,
            fetch_golden_config,
            compare_with_golden,
            validate_required_fields,
            validate_allowed_values,
            generate_remediation_patch,
            make_verdict,
            save_diff_engine_output
        ]
    )
    
    logger.info("Diff Engine Agent created")
    return agent


# ============================================================================
# HIGH-LEVEL API
# ============================================================================

def validate_against_golden(
    run_id: str,
    project_id: str
) -> DiffEngineOutput:
    """
    High-level function to validate configs against Golden Config.
    
    This is a convenience function that creates the agent and runs validation.
    
    Args:
        run_id: Validation run ID
        project_id: GitLab project ID
        
    Returns:
        DiffEngineOutput with verdict and violations
        
    Example:
        >>> output = validate_against_golden("run_20240115_123", "myorg/myrepo")
        >>> print(f"Verdict: {output.verdict}")
        
    Raises:
        Exception: If validation fails
    """
    logger.info(f"Starting policy validation for run {run_id}")
    
    # Create agent
    agent = create_diff_engine_agent()
    
    # Instruction for the agent
    instruction = f"""
    Please perform comprehensive policy validation for run {run_id} in project {project_id}.
    
    Workflow:
    1. Load the guardrails output (sanitized configs and security findings)
    2. For each config file:
       a. Fetch the Golden Config from GitLab main branch
       b. Compare the MR config against Golden Config
       c. Validate required fields exist
       d. Validate values are allowed
    3. Aggregate all violations from comparison and validation
    4. Generate remediation suggestions for each violation
    5. Make final PASS/FAIL verdict based on:
       - Critical violations = automatic FAIL
       - High violations (>= 3) = FAIL
       - Otherwise consider severity and count
    6. Save the complete validation report
    
    Be thorough and fair. Consider the impact of each change.
    Use run_id: {run_id} and project_id: {project_id} for all operations.
    """
    
    # Execute agent
    result = agent(instruction)
    
    logger.info(f"Policy validation completed for run {run_id}")
    
    # Load the saved output
    output_mgr = OutputManager()
    saved_output = output_mgr.load_output(run_id, "diff_engine")
    
    if not saved_output:
        raise Exception("Failed to load saved diff engine output")
    
    # Convert to DiffEngineOutput model
    diff_output = DiffEngineOutput(
        verdict=saved_output["verdict"],
        violations=[PolicyViolation(**v) for v in saved_output["violations"]],
        total_violations=saved_output["total_violations"],
        files_validated=saved_output["files_validated"],
        remediation_suggestions=saved_output["remediation_suggestions"],
        timestamp=datetime.fromisoformat(saved_output["timestamp"])
    )
    
    return diff_output


# ============================================================================
# TESTING / DEBUG
# ============================================================================

if __name__ == "__main__":
    """Quick test of the Diff Engine Agent."""
    import sys
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(levelname)s | %(name)s | %(message)s'
    )
    
    # Test agent creation
    print("🔧 Testing Diff Engine Agent\n")
    
    agent = create_diff_engine_agent()
    print(f"✅ Agent created: {agent.name}")
    print(f"   Model: {settings.worker_model_id}")
    print(f"   Tools: {len(agent.tool_registry.registry)}")
    
    for tool_name in agent.tool_registry.registry.keys():
        print(f"   - {tool_name}")
    
    # Test comparison logic
    print("\n🧪 Testing config comparison:")
    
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
            "port": 8080,  # Changed!
            "replicas": 3,
            "debug": True   # Added!
        }
    }
    
    result = compare_with_golden(current, golden, "app.yaml")
    if result["status"] == "success":
        violations = result["data"]["violations"]
        print(f"   ✅ Found {len(violations)} violations")
        for v in violations:
            print(f"      - {v['type']}: {v['key']}")
    
    # Test required fields
    print("\n🧪 Testing required fields:")
    test_config = {
        "application": {
            "name": "test"
            # Missing: version, port
        }
    }
    
    result = validate_required_fields(test_config, "config.yaml")
    if result["status"] == "success":
        print(f"   ✅ Found {result['data']['total']} missing required fields")
    
    # Test verdict
    print("\n🧪 Testing verdict logic:")
    test_violations = [
        {"severity": "critical", "type": "missing_key", "key": "app.port"}
    ]
    test_security = []
    
    result = make_verdict(test_violations, test_security)
    if result["status"] == "success":
        print(f"   ✅ Verdict: {result['data']['verdict']}")
        print(f"      Reason: {result['data']['reason']}")
    
    print("\n✅ Diff Engine Agent is ready!")
    print("\nTo use:")
    print("  from agents.workers.diff_engine import validate_against_golden")
    print("  output = validate_against_golden('run_xyz', 'myorg/myrepo')")

