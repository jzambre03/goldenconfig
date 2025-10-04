"""
Utility Functions
Helper functions used across the application.
"""

import hashlib
import json
import logging
import re
import yaml
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

logger = logging.getLogger(__name__)


# ============================================================================
# Configuration Parsing
# ============================================================================

def parse_config_file(content: str, file_type: str) -> Dict[str, Any]:
    """
    Parse configuration file content.
    
    Args:
        content: File content as string
        file_type: File type (yaml, json, properties, env)
        
    Returns:
        Parsed configuration as dictionary
        
    Raises:
        ValueError: If parsing fails
    """
    try:
        if file_type in ["yaml", "yml"]:
            return yaml.safe_load(content) or {}
        
        elif file_type == "json":
            return json.loads(content)
        
        elif file_type == "properties":
            return parse_properties(content)
        
        elif file_type == "env":
            return parse_env_file(content)
        
        else:
            return {"raw": content}
            
    except Exception as e:
        raise ValueError(f"Failed to parse {file_type} config: {str(e)}")


def parse_properties(content: str) -> Dict[str, str]:
    """
    Parse Java properties file.
    
    Args:
        content: Properties file content
        
    Returns:
        Dictionary of key-value pairs
    """
    props = {}
    for line in content.split('\n'):
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            props[key.strip()] = value.strip()
    return props


def parse_env_file(content: str) -> Dict[str, str]:
    """
    Parse .env file.
    
    Args:
        content: .env file content
        
    Returns:
        Dictionary of environment variables
    """
    env_vars = {}
    for line in content.split('\n'):
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            # Remove quotes if present
            value = value.strip().strip('"').strip("'")
            env_vars[key.strip()] = value
    return env_vars


def identify_file_type(file_path: str) -> str:
    """
    Identify configuration file type from path.
    
    Args:
        file_path: Path to file
        
    Returns:
        File type (yaml, json, hcl, properties, env, unknown)
    """
    path = Path(file_path)
    suffix = path.suffix.lower()
    
    type_mapping = {
        '.yaml': 'yaml',
        '.yml': 'yaml',
        '.json': 'json',
        '.tf': 'hcl',
        '.hcl': 'hcl',
        '.properties': 'properties',
        '.env': 'env'
    }
    
    return type_mapping.get(suffix, 'unknown')


# ============================================================================
# Configuration Comparison
# ============================================================================

def deep_diff(
    old_config: Dict[str, Any],
    new_config: Dict[str, Any],
    path: str = ""
) -> List[Dict[str, Any]]:
    """
    Perform deep diff between two configurations.
    
    Args:
        old_config: Original configuration
        new_config: New configuration
        path: Current path in nested structure
        
    Returns:
        List of changes with paths
    """
    changes = []
    
    # Get all keys from both configs
    all_keys = set(old_config.keys()) | set(new_config.keys())
    
    for key in all_keys:
        current_path = f"{path}.{key}" if path else key
        
        old_value = old_config.get(key)
        new_value = new_config.get(key)
        
        # Key removed
        if key not in new_config:
            changes.append({
                "type": "removed",
                "path": current_path,
                "old_value": old_value
            })
        
        # Key added
        elif key not in old_config:
            changes.append({
                "type": "added",
                "path": current_path,
                "new_value": new_value
            })
        
        # Value changed
        elif old_value != new_value:
            # Recursively diff nested dicts
            if isinstance(old_value, dict) and isinstance(new_value, dict):
                changes.extend(deep_diff(old_value, new_value, current_path))
            else:
                changes.append({
                    "type": "modified",
                    "path": current_path,
                    "old_value": old_value,
                    "new_value": new_value
                })
    
    return changes


# ============================================================================
# Secret Detection
# ============================================================================

def detect_secrets(text: str) -> List[Dict[str, Any]]:
    """
    Detect potential secrets in text.
    
    Args:
        text: Text to scan
        
    Returns:
        List of detected secrets with type and location
    """
    secrets = []
    
    # Patterns for common secrets
    patterns = {
        "AWS Access Key": r'AKIA[0-9A-Z]{16}',
        "AWS Secret Key": r'[0-9a-zA-Z/+=]{40}',
        "GitLab Token": r'glpat-[0-9a-zA-Z_\-]{20}',
        "GitHub Token": r'ghp_[0-9a-zA-Z]{36}',
        "Generic API Key": r'api[_-]?key["\']?\s*[:=]\s*["\']?([0-9a-zA-Z_\-]{20,})',
        "Password": r'password["\']?\s*[:=]\s*["\']?([^"\'\s]{6,})',
        "Private Key": r'-----BEGIN.*PRIVATE KEY-----'
    }
    
    for secret_type, pattern in patterns.items():
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            secrets.append({
                "type": secret_type,
                "value": match.group(0),
                "start": match.start(),
                "end": match.end()
            })
    
    return secrets


def mask_secrets(text: str, secrets: List[Dict[str, Any]]) -> str:
    """
    Mask detected secrets in text.
    
    Args:
        text: Original text
        secrets: List of secrets from detect_secrets()
        
    Returns:
        Text with secrets masked
    """
    # Sort secrets by position (reverse to maintain indices)
    sorted_secrets = sorted(secrets, key=lambda x: x['start'], reverse=True)
    
    masked_text = text
    for secret in sorted_secrets:
        start = secret['start']
        end = secret['end']
        masked_text = masked_text[:start] + "***REDACTED***" + masked_text[end:]
    
    return masked_text


# ============================================================================
# Formatting
# ============================================================================

def format_mr_comment(
    verdict: str,
    summary: str,
    violations: List[Dict[str, Any]],
    run_id: str
) -> str:
    """
    Format validation results as GitLab MR comment.
    
    Args:
        verdict: PASS or FAIL
        summary: Summary message
        violations: List of violations
        run_id: Validation run ID
        
    Returns:
        Formatted markdown comment
    """
    # Status emoji
    status_emoji = "✅" if verdict == "PASS" else "❌"
    
    comment = f"""## 🔍 Golden Config Validation

**Status:** {status_emoji} {verdict}

### Summary
{summary}
"""
    
    if violations:
        # Group by severity
        critical = [v for v in violations if v.get('severity') == 'critical']
        high = [v for v in violations if v.get('severity') == 'high']
        medium = [v for v in violations if v.get('severity') == 'medium']
        low = [v for v in violations if v.get('severity') == 'low']
        
        comment += "\n### Violations\n\n"
        
        if critical:
            comment += "#### 🔴 Critical\n"
            for v in critical:
                comment += f"- **{v.get('message')}**\n"
                if v.get('key'):
                    comment += f"  - Key: `{v['key']}`\n"
            comment += "\n"
        
        if high:
            comment += "#### 🟠 High\n"
            for v in high:
                comment += f"- {v.get('message')}\n"
            comment += "\n"
        
        if medium:
            comment += "#### 🟡 Medium\n"
            for v in medium:
                comment += f"- {v.get('message')}\n"
            comment += "\n"
        
        if low:
            comment += "#### 🔵 Low\n"
            for v in low:
                comment += f"- {v.get('message')}\n"
            comment += "\n"
    
    comment += f"""
---
*Validated by Golden Config Multi-Agent System*  
*Run ID: `{run_id}`*
"""
    
    return comment


def truncate_text(text: str, max_length: int = 1000) -> str:
    """
    Truncate text to maximum length.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        
    Returns:
        Truncated text with ellipsis if needed
    """
    if len(text) <= max_length:
        return text
    
    return text[:max_length - 3] + "..."


# ============================================================================
# Hashing
# ============================================================================

def calculate_file_hash(content: str) -> str:
    """
    Calculate SHA256 hash of file content.
    
    Args:
        content: File content
        
    Returns:
        Hex digest of hash
    """
    return hashlib.sha256(content.encode('utf-8')).hexdigest()


def generate_run_id(project_id: str, mr_iid: str) -> str:
    """
    Generate a unique run ID.
    
    Args:
        project_id: GitLab project ID
        mr_iid: Merge request IID
        
    Returns:
        Unique run identifier
    """
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"run_{timestamp}_{mr_iid}"


# ============================================================================
# Validation
# ============================================================================

def is_config_file(file_path: str) -> bool:
    """
    Check if file is a configuration file.
    
    Args:
        file_path: Path to file
        
    Returns:
        True if it's a config file
    """
    file_type = identify_file_type(file_path)
    return file_type in ['yaml', 'json', 'hcl', 'properties', 'env']


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename for safe filesystem operations.
    
    Args:
        filename: Original filename
        
    Returns:
        Sanitized filename
    """
    # Remove or replace unsafe characters
    sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
    return sanitized

