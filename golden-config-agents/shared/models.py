"""
Shared Data Models
Pydantic models for type safety and validation.
"""

from datetime import datetime
from typing import Dict, List, Optional, Any, Literal
from pydantic import BaseModel, Field


# ============================================================================
# GitLab Models
# ============================================================================

class GitLabMREvent(BaseModel):
    """GitLab Merge Request webhook event."""
    object_kind: str
    event_type: Optional[str] = None
    project_id: str = Field(..., alias="project", description="Project ID from nested object")
    mr_iid: str = Field(..., alias="object_attributes", description="MR IID from nested object")
    
    class Config:
        populate_by_name = True


class MergeRequestInfo(BaseModel):
    """Merge request information."""
    project_id: str
    mr_iid: str
    source_branch: str
    target_branch: str
    title: str
    author: str
    web_url: str


class FileChange(BaseModel):
    """Represents a single file change in an MR."""
    new_path: str
    old_path: str
    new_file: bool = False
    deleted_file: bool = False
    renamed_file: bool = False
    diff: str


# ============================================================================
# Validation Run Models
# ============================================================================

class ValidationRunMetadata(BaseModel):
    """Metadata for a validation run."""
    run_id: str
    project_id: str
    mr_iid: str
    source_branch: str
    target_branch: str
    created_at: datetime
    status: Literal["in_progress", "completed", "failed"] = "in_progress"


# ============================================================================
# Agent Output Models
# ============================================================================

class CollectorOutput(BaseModel):
    """Output from Config Collector Agent."""
    project_id: str
    mr_iid: str
    source_branch: str
    target_branch: str
    files_changed: int
    config_files: List[str] = []
    changes: List[FileChange] = []
    timestamp: datetime


class SecurityFinding(BaseModel):
    """Security or compliance finding."""
    severity: Literal["critical", "high", "medium", "low", "info"]
    type: str
    message: str
    file_path: Optional[str] = None
    line_number: Optional[int] = None


class GuardrailsOutput(BaseModel):
    """Output from Guardrails Agent."""
    findings: List[SecurityFinding] = []
    total_findings: int = 0
    critical_count: int = 0
    high_count: int = 0
    sanitized_configs: Dict[str, Any] = {}
    redactions: List[str] = []
    timestamp: datetime


class PolicyViolation(BaseModel):
    """Policy violation from Diff Engine."""
    severity: Literal["critical", "high", "medium", "low"]
    type: Literal["missing_key", "extra_key", "value_mismatch", "policy_violation"]
    key: str
    message: str
    golden_value: Optional[Any] = None
    current_value: Optional[Any] = None
    file_path: Optional[str] = None


class DiffEngineOutput(BaseModel):
    """Output from Diff Engine Agent."""
    verdict: Literal["PASS", "FAIL"]
    violations: List[PolicyViolation] = []
    total_violations: int = 0
    files_validated: int = 0
    remediation_suggestions: List[str] = []
    timestamp: datetime


# ============================================================================
# Final Validation Result
# ============================================================================

class ValidationResult(BaseModel):
    """Final validation result."""
    run_id: str
    verdict: Literal["PASS", "FAIL"]
    summary: str
    collector_output: Optional[CollectorOutput] = None
    guardrails_output: Optional[GuardrailsOutput] = None
    diff_engine_output: Optional[DiffEngineOutput] = None
    mr_comment: str
    execution_time_ms: int
    timestamp: datetime


# ============================================================================
# Agent Tool Response
# ============================================================================

class ToolResponse(BaseModel):
    """Standard tool response format."""
    status: Literal["success", "error"]
    content: List[Dict[str, str]]
    data: Optional[Dict[str, Any]] = None


# ============================================================================
# Helper Functions
# ============================================================================

def create_tool_success(message: str, data: Optional[Dict[str, Any]] = None) -> Dict:
    """
    Create a successful tool response.
    
    Args:
        message: Success message
        data: Optional data to include
        
    Returns:
        Tool response dict
    """
    response = {
        "status": "success",
        "content": [{"text": message}]
    }
    if data is not None:
        response["data"] = data
    return response


def create_tool_error(message: str) -> Dict:
    """
    Create an error tool response.
    
    Args:
        message: Error message
        
    Returns:
        Tool response dict
    """
    return {
        "status": "error",
        "content": [{"text": message}]
    }

