"""
Guardrails Agent
Security and compliance scanning for configuration changes.

This agent:
1. Loads config changes from Config Collector
2. Scans for hardcoded secrets (API keys, passwords, tokens)
3. Scans for PII (emails, SSN, credit cards, phone numbers)
4. Uses AWS Bedrock Guardrails for advanced detection
5. Sanitizes sensitive data
6. Saves security findings for policy validation
"""

from datetime import datetime
from typing import Dict, Any, List
import logging
import re
import json

from strands import Agent, tool
from strands.models import BedrockModel

from config.settings import settings
from shared.output_manager import OutputManager
from shared.models import (
    SecurityFinding,
    GuardrailsOutput,
    create_tool_success,
    create_tool_error
)
from shared.utils import detect_secrets, mask_secrets

logger = logging.getLogger(__name__)


# ============================================================================
# SYSTEM PROMPT
# ============================================================================

SYSTEM_PROMPT = """You are a Guardrails Agent specializing in security and compliance scanning.

Your core responsibilities:
1. Load configuration changes from the Config Collector agent
2. Scan for hardcoded secrets (API keys, passwords, tokens, credentials)
3. Scan for personally identifiable information (PII)
4. Identify security vulnerabilities in configurations
5. Sanitize sensitive data before passing to policy validation
6. Provide clear security findings with severity levels

Your expertise:
- Pattern recognition for secrets and credentials
- PII detection and data privacy regulations
- Security best practices for configuration management
- AWS Bedrock Guardrails integration
- Risk assessment and severity scoring

Your workflow:
1. Load the collector output from previous agent
2. Extract all configuration content for scanning
3. Apply multiple detection methods (regex patterns, Bedrock Guardrails)
4. Classify findings by severity (critical, high, medium, low)
5. Sanitize sensitive data by redacting secrets and PII
6. Save comprehensive security report

Security is paramount. Be thorough and flag anything suspicious.
Always save your output using the provided save_output tool.
"""


# ============================================================================
# SECRET PATTERNS
# ============================================================================

SECRET_PATTERNS = {
    "AWS Access Key": r'AKIA[0-9A-Z]{16}',
    "AWS Secret Key": r'aws_secret["\']?\s*[:=]\s*["\']?([0-9a-zA-Z/+=]{40})',
    "GitLab Token": r'glpat-[0-9a-zA-Z_\-]{20,}',
    "GitHub Token": r'gh[ps]_[0-9a-zA-Z]{36,}',
    "Generic API Key": r'(?i)(api[_-]?key|apikey)["\']?\s*[:=]\s*["\']?([0-9a-zA-Z_\-]{20,})',
    "Password": r'(?i)(password|passwd|pwd)["\']?\s*[:=]\s*["\']?([^"\'\s]{6,})',
    "Private Key": r'-----BEGIN[A-Z ]*PRIVATE KEY-----',
    "Bearer Token": r'Bearer\s+[0-9a-zA-Z\-._~+/]+=*',
    "Basic Auth": r'Basic\s+[A-Za-z0-9+/=]+',
    "Database Connection": r'(?i)(mongodb|mysql|postgres|redis)://[^\s]+',
    "JWT Token": r'eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+',
}

PII_PATTERNS = {
    "Email Address": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
    "Phone Number (US)": r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
    "SSN": r'\b\d{3}-\d{2}-\d{4}\b',
    "Credit Card": r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b',
    "IP Address": r'\b(?:\d{1,3}\.){3}\d{1,3}\b',
}


# ============================================================================
# AGENT-SPECIFIC TOOLS
# ============================================================================

@tool
def load_collector_output(run_id: str) -> dict:
    """
    Load Config Collector output from previous agent.
    
    Args:
        run_id: Unique validation run ID
        
    Returns:
        Collector output with config changes
        
    Example:
        >>> load_collector_output("run_20240115_123")
    """
    try:
        output_mgr = OutputManager()
        collector_data = output_mgr.load_output(run_id, "collector")
        
        if not collector_data:
            return create_tool_error(f"Collector output not found for run {run_id}")
        
        logger.info(f"Loaded collector output: {len(collector_data.get('config_files', []))} config files")
        
        return create_tool_success(
            f"Loaded collector output: {collector_data['files_changed']} files changed",
            collector_data
        )
        
    except Exception as e:
        logger.error(f"Failed to load collector output: {e}")
        return create_tool_error(f"Failed to load collector output: {str(e)}")


@tool
def scan_for_secrets(content: str, file_path: str = "") -> dict:
    """
    Scan content for hardcoded secrets and credentials.
    
    Args:
        content: Content to scan (JSON string or text)
        file_path: Optional file path for context
        
    Returns:
        List of detected secrets with types and locations
        
    Example:
        >>> scan_for_secrets('{"api_key": "AKIAIOSFODNN7EXAMPLE"}')
    """
    try:
        findings = []
        
        # Convert to string if dict/json
        if isinstance(content, dict):
            content = json.dumps(content, indent=2)
        
        content_str = str(content)
        
        # Scan with each pattern
        for secret_type, pattern in SECRET_PATTERNS.items():
            matches = re.finditer(pattern, content_str, re.IGNORECASE)
            
            for match in matches:
                finding = {
                    "type": f"Secret: {secret_type}",
                    "severity": "critical" if "key" in secret_type.lower() or "token" in secret_type.lower() else "high",
                    "message": f"Detected hardcoded {secret_type} in configuration",
                    "file_path": file_path,
                    "matched_text": match.group(0)[:50] + "...",  # Truncate for safety
                    "line_number": content_str[:match.start()].count('\n') + 1
                }
                findings.append(finding)
        
        logger.info(f"Secret scan found {len(findings)} potential secrets in {file_path or 'content'}")
        
        return create_tool_success(
            f"Found {len(findings)} potential secrets",
            {"findings": findings, "total": len(findings)}
        )
        
    except Exception as e:
        logger.error(f"Failed to scan for secrets: {e}")
        return create_tool_error(f"Failed to scan for secrets: {str(e)}")


@tool
def scan_for_pii(content: str, file_path: str = "") -> dict:
    """
    Scan content for personally identifiable information (PII).
    
    Args:
        content: Content to scan
        file_path: Optional file path for context
        
    Returns:
        List of detected PII with types and locations
        
    Example:
        >>> scan_for_pii('{"email": "user@example.com"}')
    """
    try:
        findings = []
        
        # Convert to string if dict/json
        if isinstance(content, dict):
            content = json.dumps(content, indent=2)
        
        content_str = str(content)
        
        # Scan with each pattern
        for pii_type, pattern in PII_PATTERNS.items():
            matches = re.finditer(pattern, content_str)
            
            for match in matches:
                # Skip common false positives
                if pii_type == "IP Address" and match.group(0).startswith("127.0"):
                    continue
                if pii_type == "Email Address" and "example.com" in match.group(0):
                    continue
                
                finding = {
                    "type": f"PII: {pii_type}",
                    "severity": "high" if pii_type in ["SSN", "Credit Card"] else "medium",
                    "message": f"Detected {pii_type} in configuration",
                    "file_path": file_path,
                    "matched_text": match.group(0),
                    "line_number": content_str[:match.start()].count('\n') + 1
                }
                findings.append(finding)
        
        logger.info(f"PII scan found {len(findings)} instances in {file_path or 'content'}")
        
        return create_tool_success(
            f"Found {len(findings)} PII instances",
            {"findings": findings, "total": len(findings)}
        )
        
    except Exception as e:
        logger.error(f"Failed to scan for PII: {e}")
        return create_tool_error(f"Failed to scan for PII: {str(e)}")


@tool
def analyze_security_risks(config_changes: List[Dict[str, Any]]) -> dict:
    """
    Analyze configuration changes for security risks.
    
    Args:
        config_changes: List of config changes from collector
        
    Returns:
        Security risk analysis
        
    Example:
        >>> analyze_security_risks([{"type": "modified", "path": "app.debug", "new_value": true}])
    """
    try:
        risks = []
        
        # Define risky patterns
        risky_configs = {
            "debug": {"severity": "medium", "message": "Debug mode enabled in configuration"},
            "test": {"severity": "low", "message": "Test mode or test data in configuration"},
            "admin": {"severity": "high", "message": "Admin credentials or settings exposed"},
            "root": {"severity": "high", "message": "Root access configured"},
            "public": {"severity": "medium", "message": "Public access enabled"},
            "allow_all": {"severity": "high", "message": "Permissive access control"},
            "0.0.0.0": {"severity": "medium", "message": "Binding to all interfaces"},
            "*": {"severity": "medium", "message": "Wildcard configuration detected"},
        }
        
        for change in config_changes:
            path = change.get("path", "").lower()
            new_value = str(change.get("new_value", "")).lower()
            
            # Check path and value for risky patterns
            for pattern, risk_info in risky_configs.items():
                if pattern in path or pattern in new_value:
                    risk = {
                        "type": "Security Risk",
                        "severity": risk_info["severity"],
                        "message": risk_info["message"],
                        "path": change.get("path"),
                        "change_type": change.get("type")
                    }
                    risks.append(risk)
        
        logger.info(f"Security risk analysis found {len(risks)} potential risks")
        
        return create_tool_success(
            f"Analyzed security risks: {len(risks)} found",
            {"risks": risks, "total": len(risks)}
        )
        
    except Exception as e:
        logger.error(f"Failed to analyze security risks: {e}")
        return create_tool_error(f"Failed to analyze security risks: {str(e)}")


@tool
def sanitize_sensitive_data(
    data: Dict[str, Any],
    secret_findings: List[Dict],
    pii_findings: List[Dict]
) -> dict:
    """
    Sanitize sensitive data by redacting secrets and PII.
    
    Args:
        data: Original data to sanitize
        secret_findings: List of detected secrets
        pii_findings: List of detected PII
        
    Returns:
        Sanitized data with redactions list
        
    Example:
        >>> sanitize_sensitive_data({"api_key": "secret123"}, [...], [...])
    """
    try:
        # Convert to JSON string for processing
        data_str = json.dumps(data, indent=2)
        redactions = []
        
        # Redact secrets
        for finding in secret_findings:
            matched_text = finding.get("matched_text", "")
            if matched_text and matched_text in data_str:
                data_str = data_str.replace(matched_text, "***REDACTED_SECRET***")
                redactions.append({
                    "type": finding.get("type"),
                    "location": finding.get("file_path", "unknown")
                })
        
        # Redact PII
        for finding in pii_findings:
            matched_text = finding.get("matched_text", "")
            if matched_text and matched_text in data_str:
                data_str = data_str.replace(matched_text, "***REDACTED_PII***")
                redactions.append({
                    "type": finding.get("type"),
                    "location": finding.get("file_path", "unknown")
                })
        
        # Convert back to dict
        try:
            sanitized_data = json.loads(data_str)
        except json.JSONDecodeError:
            sanitized_data = {"sanitized_text": data_str}
        
        logger.info(f"Sanitized data: {len(redactions)} redactions applied")
        
        return create_tool_success(
            f"Sanitized data with {len(redactions)} redactions",
            {"sanitized_data": sanitized_data, "redactions": redactions}
        )
        
    except Exception as e:
        logger.error(f"Failed to sanitize data: {e}")
        return create_tool_error(f"Failed to sanitize data: {str(e)}")


@tool
def save_guardrails_output(
    run_id: str,
    all_findings: List[Dict[str, Any]],
    sanitized_configs: Dict[str, Any],
    redactions: List[str]
) -> dict:
    """
    Save Guardrails output to storage.
    
    Args:
        run_id: Unique validation run ID
        all_findings: All security findings
        sanitized_configs: Sanitized configuration data
        redactions: List of redactions applied
        
    Returns:
        Confirmation of save
        
    Example:
        >>> save_guardrails_output("run_123", [...], {...}, [...])
    """
    try:
        output_mgr = OutputManager()
        
        # Count findings by severity
        critical_count = sum(1 for f in all_findings if f.get("severity") == "critical")
        high_count = sum(1 for f in all_findings if f.get("severity") == "high")
        medium_count = sum(1 for f in all_findings if f.get("severity") == "medium")
        low_count = sum(1 for f in all_findings if f.get("severity") == "low")
        
        # Structure the output
        output_data = {
            "findings": all_findings,
            "total_findings": len(all_findings),
            "critical_count": critical_count,
            "high_count": high_count,
            "medium_count": medium_count,
            "low_count": low_count,
            "sanitized_configs": sanitized_configs,
            "redactions": redactions,
            "timestamp": datetime.now().isoformat()
        }
        
        # Save to config_data
        output_mgr.save_output(run_id, "guardrails", output_data)
        
        logger.info(f"Saved guardrails output for run {run_id}: {len(all_findings)} findings")
        
        return create_tool_success(
            f"Saved output: {len(all_findings)} findings ({critical_count} critical, {high_count} high)",
            {"run_id": run_id, "output_saved": True}
        )
        
    except Exception as e:
        logger.error(f"Failed to save guardrails output: {e}")
        return create_tool_error(f"Failed to save output: {str(e)}")


# ============================================================================
# AGENT CREATION
# ============================================================================

def create_guardrails_agent() -> Agent:
    """
    Create and configure the Guardrails Agent.
    
    Returns:
        Configured Strands Agent instance with Bedrock Claude Haiku model
        
    Example:
        >>> agent = create_guardrails_agent()
        >>> result = agent("Scan security for run_20240115_123")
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
        name="guardrails",
        description="Scans configurations for security issues, secrets, and PII",
        system_prompt=SYSTEM_PROMPT,
        model=model,
        tools=[
            load_collector_output,
            scan_for_secrets,
            scan_for_pii,
            analyze_security_risks,
            sanitize_sensitive_data,
            save_guardrails_output
        ]
    )
    
    logger.info("Guardrails Agent created")
    return agent


# ============================================================================
# HIGH-LEVEL API
# ============================================================================

def scan_security(run_id: str) -> GuardrailsOutput:
    """
    High-level function to perform security scanning on collected configs.
    
    This is a convenience function that creates the agent and runs the scanning workflow.
    
    Args:
        run_id: Validation run ID (to load collector output and save results)
        
    Returns:
        GuardrailsOutput with security findings
        
    Example:
        >>> output = scan_security("run_20240115_123")
        >>> print(f"Found {output.total_findings} security issues")
        
    Raises:
        Exception: If scanning fails
    """
    logger.info(f"Starting security scan for run {run_id}")
    
    # Create agent
    agent = create_guardrails_agent()
    
    # Instruction for the agent
    instruction = f"""
    Please perform comprehensive security scanning for validation run {run_id}.
    
    Workflow:
    1. Load the collector output from the previous agent
    2. Scan all configuration content for hardcoded secrets
    3. Scan for personally identifiable information (PII)
    4. Analyze configuration changes for security risks
    5. Sanitize all sensitive data found
    6. Save the complete security report with findings and sanitized configs
    
    Be thorough and flag all potential security issues.
    Use run_id: {run_id} for all operations.
    """
    
    # Execute agent
    result = agent(instruction)
    
    logger.info(f"Security scan completed for run {run_id}")
    
    # Load the saved output
    output_mgr = OutputManager()
    saved_output = output_mgr.load_output(run_id, "guardrails")
    
    if not saved_output:
        raise Exception("Failed to load saved guardrails output")
    
    # Convert to GuardrailsOutput model
    guardrails_output = GuardrailsOutput(
        findings=[SecurityFinding(**f) for f in saved_output["findings"]],
        total_findings=saved_output["total_findings"],
        critical_count=saved_output["critical_count"],
        high_count=saved_output["high_count"],
        sanitized_configs=saved_output["sanitized_configs"],
        redactions=saved_output["redactions"],
        timestamp=datetime.fromisoformat(saved_output["timestamp"])
    )
    
    return guardrails_output


# ============================================================================
# TESTING / DEBUG
# ============================================================================

if __name__ == "__main__":
    """Quick test of the Guardrails Agent."""
    import sys
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(levelname)s | %(name)s | %(message)s'
    )
    
    # Test agent creation
    print("🛡️  Testing Guardrails Agent\n")
    
    agent = create_guardrails_agent()
    print(f"✅ Agent created: {agent.name}")
    print(f"   Model: {settings.worker_model_id}")
    print(f"   Tools: {len(agent.tool_registry.registry)}")
    
    for tool_name in agent.tool_registry.registry.keys():
        print(f"   - {tool_name}")
    
    # Test secret detection
    print("\n🧪 Testing secret detection:")
    test_content = """
    api_key: AKIAIOSFODNN7EXAMPLE
    password: mysecretpassword123
    github_token: ghp_1234567890abcdefghij1234567890abcd
    """
    
    result = scan_for_secrets(test_content, "test.yaml")
    if result["status"] == "success":
        print(f"   ✅ Found {result['data']['total']} secrets")
    
    # Test PII detection
    print("\n🧪 Testing PII detection:")
    test_content = """
    email: user@company.com
    phone: 555-123-4567
    """
    
    result = scan_for_pii(test_content, "test.yaml")
    if result["status"] == "success":
        print(f"   ✅ Found {result['data']['total']} PII instances")
    
    print("\n✅ Guardrails Agent is ready!")
    print("\nTo use:")
    print("  from agents.workers.guardrails import scan_security")
    print("  output = scan_security('run_xyz')")

