"""
Supervisor Agent
Orchestrates the validation workflow and coordinates worker agents.

This agent:
1. Receives validation requests (project_id, mr_iid)
2. Creates validation run
3. Orchestrates worker agents via Strands Graph
4. Aggregates results from all agents
5. Formats comprehensive MR comment
6. Makes final business decision
7. Maintains audit trail
"""

from datetime import datetime
from typing import Dict, Any
import logging

from strands import Agent, tool
from strands.models import BedrockModel
from strands.multiagent.base import Status

from config.settings import settings
from shared.output_manager import OutputManager
from shared.gitlab_client import GitLabClient
from shared.models import ValidationResult, create_tool_success, create_tool_error
from shared.utils import format_mr_comment
from orchestration.workflow import execute_validation

logger = logging.getLogger(__name__)


# ============================================================================
# SYSTEM PROMPT
# ============================================================================

SYSTEM_PROMPT = """You are the Supervisor Agent - the orchestration brain for Golden Config validation.

Your core responsibilities:
1. Coordinate the validation workflow across specialized worker agents
2. Create validation runs with unique identifiers
3. Execute the multi-agent workflow using Strands orchestration
4. Aggregate results from all worker agents
5. Make final business decisions on merge request approval
6. Format comprehensive, actionable MR comments
7. Post validation results to GitLab
8. Maintain audit trail of all decisions

Your expertise:
- Workflow orchestration and coordination
- Multi-agent system management
- Business rule application for PASS/FAIL decisions
- Clear communication and reporting
- Error handling and recovery
- GitLab integration and MR management

Your workflow:
1. Start by creating a unique validation run ID
2. Execute the worker agent pipeline (Collector → Guardrails → Diff Engine)
3. Load and review outputs from all agents
4. Aggregate security findings and policy violations
5. Apply business logic for final approval decision
6. Format a clear, professional MR comment with:
   - Verdict (PASS/FAIL)
   - Summary of findings
   - Detailed violations (grouped by severity)
   - Remediation suggestions
   - Run metadata
7. Post the comment to GitLab MR
8. Return comprehensive validation result

You are the final authority. Be thorough, fair, and communicative.
Always maintain the complete audit trail.
"""


# ============================================================================
# AGENT-SPECIFIC TOOLS
# ============================================================================

@tool
def create_validation_run(
    project_id: str,
    mr_iid: str,
    source_branch: str,
    target_branch: str
) -> dict:
    """
    Create a new validation run.
    
    Args:
        project_id: GitLab project ID
        mr_iid: Merge request IID
        source_branch: Source branch name
        target_branch: Target branch name
        
    Returns:
        Unique run ID for this validation
        
    Example:
        >>> create_validation_run("myorg/myrepo", "123", "feature", "main")
    """
    try:
        output_mgr = OutputManager()
        run_id = output_mgr.create_run(
            project_id=project_id,
            mr_iid=mr_iid,
            source_branch=source_branch,
            target_branch=target_branch
        )
        
        logger.info(f"Created validation run: {run_id}")
        
        return create_tool_success(
            f"Created validation run: {run_id}",
            {"run_id": run_id}
        )
        
    except Exception as e:
        logger.error(f"Failed to create validation run: {e}")
        return create_tool_error(f"Failed to create validation run: {str(e)}")


@tool
def execute_worker_pipeline(
    project_id: str,
    mr_iid: str,
    run_id: str
) -> dict:
    """
    Execute the complete worker agent pipeline.
    
    This orchestrates all three worker agents using Strands Graph:
    1. Config Collector
    2. Guardrails
    3. Diff Engine
    
    Args:
        project_id: GitLab project ID
        mr_iid: Merge request IID
        run_id: Validation run ID
        
    Returns:
        Workflow execution result
        
    Example:
        >>> execute_worker_pipeline("myorg/myrepo", "123", "run_xyz")
    """
    try:
        logger.info(f"Starting worker pipeline for run {run_id}")
        
        # Execute the Strands Graph workflow
        result = execute_validation(project_id, mr_iid, run_id)
        
        # Check execution status
        if result.status == Status.COMPLETED:
            logger.info(f"Worker pipeline completed successfully")
            
            return create_tool_success(
                f"Pipeline completed: {result.completed_nodes}/{result.total_nodes} agents succeeded",
                {
                    "status": result.status.value,
                    "completed_nodes": result.completed_nodes,
                    "failed_nodes": result.failed_nodes,
                    "execution_time_ms": result.execution_time,
                    "execution_order": [n.node_id for n in result.execution_order]
                }
            )
        else:
            logger.error(f"Worker pipeline failed: {result.status}")
            
            return create_tool_error(
                f"Pipeline failed: {result.failed_nodes} agents failed. "
                f"Status: {result.status.value}"
            )
        
    except Exception as e:
        logger.exception(f"Worker pipeline execution failed: {e}")
        return create_tool_error(f"Pipeline execution failed: {str(e)}")


@tool
def aggregate_validation_results(run_id: str) -> dict:
    """
    Aggregate results from all worker agents.
    
    Args:
        run_id: Validation run ID
        
    Returns:
        Aggregated results from all agents
        
    Example:
        >>> aggregate_validation_results("run_xyz")
    """
    try:
        output_mgr = OutputManager()
        
        # Load all outputs
        all_outputs = output_mgr.get_all_outputs(run_id)
        
        if not all_outputs:
            return create_tool_error(f"No outputs found for run {run_id}")
        
        # Extract key information
        collector = all_outputs.get("collector", {})
        guardrails = all_outputs.get("guardrails", {})
        diff_engine = all_outputs.get("diff_engine", {})
        
        # Aggregate
        aggregated = {
            "run_id": run_id,
            "files_analyzed": collector.get("files_changed", 0),
            "security_findings": guardrails.get("total_findings", 0),
            "critical_security": guardrails.get("critical_count", 0),
            "policy_violations": diff_engine.get("total_violations", 0),
            "verdict": diff_engine.get("verdict", "UNKNOWN"),
            "all_outputs": all_outputs
        }
        
        logger.info(f"Aggregated results for run {run_id}: {aggregated['verdict']}")
        
        return create_tool_success(
            f"Aggregated results: {aggregated['verdict']}",
            aggregated
        )
        
    except Exception as e:
        logger.error(f"Failed to aggregate results: {e}")
        return create_tool_error(f"Failed to aggregate results: {str(e)}")


@tool
def format_validation_comment(
    run_id: str,
    verdict: str,
    security_findings: int,
    critical_security: int,
    policy_violations: int,
    violations_list: list,
    remediation_suggestions: list
) -> dict:
    """
    Format comprehensive MR comment.
    
    Args:
        run_id: Validation run ID
        verdict: PASS or FAIL
        security_findings: Total security findings
        critical_security: Critical security count
        policy_violations: Total policy violations
        violations_list: List of all violations
        remediation_suggestions: List of fix suggestions
        
    Returns:
        Formatted markdown comment
        
    Example:
        >>> format_validation_comment("run_xyz", "FAIL", 2, 1, 3, [...], [...])
    """
    try:
        # Status emoji
        status_emoji = "✅" if verdict == "PASS" else "❌"
        
        # Build summary
        if verdict == "PASS":
            summary = f"Configuration changes validated successfully against Golden Config."
        else:
            issues = []
            if critical_security > 0:
                issues.append(f"{critical_security} critical security issue(s)")
            if security_findings > 0:
                issues.append(f"{security_findings} total security finding(s)")
            if policy_violations > 0:
                issues.append(f"{policy_violations} policy violation(s)")
            
            summary = f"Found " + ", ".join(issues)
        
        # Format using utility function
        comment = format_mr_comment(
            verdict=verdict,
            summary=summary,
            violations=violations_list,
            run_id=run_id
        )
        
        # Add remediation section if suggestions exist
        if remediation_suggestions and verdict == "FAIL":
            comment += "\n### 🔧 Remediation Suggestions\n\n"
            for i, suggestion in enumerate(remediation_suggestions, 1):
                comment += f"{i}. {suggestion}\n"
            comment += "\n"
        
        # Add execution details
        comment += "### 📊 Validation Pipeline\n\n"
        comment += "```\n"
        comment += "Config Collector → Guardrails → Diff Engine\n"
        comment += "```\n\n"
        
        logger.info(f"Formatted MR comment for run {run_id}")
        
        return create_tool_success(
            "MR comment formatted",
            {"comment": comment}
        )
        
    except Exception as e:
        logger.error(f"Failed to format comment: {e}")
        return create_tool_error(f"Failed to format comment: {str(e)}")


@tool
def post_mr_comment(
    project_id: str,
    mr_iid: str,
    comment: str
) -> dict:
    """
    Post validation comment to GitLab MR.
    
    Args:
        project_id: GitLab project ID
        mr_iid: Merge request IID
        comment: Formatted comment text
        
    Returns:
        Confirmation of post
        
    Example:
        >>> post_mr_comment("myorg/myrepo", "123", "## Validation Report...")
    """
    try:
        gitlab = GitLabClient()
        result = gitlab.post_merge_request_comment(
            project_id=project_id,
            mr_iid=mr_iid,
            comment=comment
        )
        
        logger.info(f"Posted comment to MR {mr_iid}")
        
        return create_tool_success(
            f"Comment posted to MR {mr_iid}",
            {"note_id": result.get("id"), "web_url": result.get("web_url")}
        )
        
    except Exception as e:
        logger.error(f"Failed to post MR comment: {e}")
        return create_tool_error(f"Failed to post MR comment: {str(e)}")


# ============================================================================
# AGENT CREATION
# ============================================================================

def create_supervisor_agent() -> Agent:
    """
    Create and configure the Supervisor Agent.
    
    Returns:
        Configured Strands Agent instance with Bedrock Claude Sonnet model
        
    Example:
        >>> agent = create_supervisor_agent()
        >>> result = agent("Validate MR 123 in myorg/myrepo")
    """
    # Model configuration - Claude 3.5 Sonnet (smarter for orchestration)
    model = BedrockModel(
        model_id=settings.supervisor_model_id,
        region_name=settings.bedrock_region,  # Fixed: use region_name not region
        temperature=settings.supervisor_temperature,
        max_tokens=settings.supervisor_max_tokens
    )
    
    # Create agent with orchestration tools
    agent = Agent(
        name="supervisor",
        description="Orchestrates validation workflow and coordinates worker agents",
        system_prompt=SYSTEM_PROMPT,
        model=model,
        tools=[
            create_validation_run,
            execute_worker_pipeline,
            aggregate_validation_results,
            format_validation_comment,
            post_mr_comment
        ]
    )
    
    logger.info("Supervisor Agent created")
    return agent


# ============================================================================
# HIGH-LEVEL API
# ============================================================================

def run_validation(
    project_id: str,
    mr_iid: str,
    source_branch: str,
    target_branch: str,
    post_comment: bool = True
) -> ValidationResult:
    """
    High-level function to run complete validation.
    
    This is the main entry point for running a complete validation.
    
    Args:
        project_id: GitLab project ID
        mr_iid: Merge request IID
        source_branch: Source branch name
        target_branch: Target branch name
        post_comment: Whether to post comment to MR (default: True)
        
    Returns:
        ValidationResult with complete details
        
    Example:
        >>> result = run_validation("myorg/myrepo", "123", "feature", "main")
        >>> print(f"Verdict: {result.verdict}")
        
    Raises:
        Exception: If validation fails
    """
    start_time = datetime.now()
    logger.info(f"Starting validation for MR {mr_iid} in {project_id}")
    
    # Create supervisor agent
    agent = create_supervisor_agent()
    
    # Instruction for supervisor
    instruction = f"""
    Please orchestrate the complete validation for this merge request:
    
    Project: {project_id}
    MR IID: {mr_iid}
    Source Branch: {source_branch}
    Target Branch: {target_branch}
    
    Complete workflow:
    1. Create a unique validation run ID
    2. Execute the worker pipeline:
       - Config Collector: Fetch and parse config diffs
       - Guardrails: Scan for security issues
       - Diff Engine: Validate against Golden Config
    3. Aggregate all results from the three agents
    4. Format a comprehensive MR comment with:
       - Clear verdict
       - Summary of findings
       - Detailed violations
       - Remediation suggestions
    5. {'Post the comment to the GitLab MR' if post_comment else 'Prepare the comment (do not post)'}
    
    Be thorough and ensure all steps complete successfully.
    """
    
    # Execute supervisor
    result = agent(instruction)
    
    # Calculate execution time
    execution_time = int((datetime.now() - start_time).total_seconds() * 1000)
    
    logger.info(f"Validation completed in {execution_time}ms")
    
    # Load final results (the supervisor should have created these)
    # For now, we'll construct from the agent's work
    # In a real implementation, the supervisor would save a final result
    
    # This is a simplified return - in production you'd parse agent result
    return ValidationResult(
        run_id=f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{mr_iid}",
        verdict="PENDING",  # Would be extracted from agent result
        summary=str(result),
        mr_comment=str(result),
        execution_time_ms=execution_time,
        timestamp=datetime.now()
    )


# ============================================================================
# TESTING / DEBUG
# ============================================================================

if __name__ == "__main__":
    """Quick test of the Supervisor Agent."""
    import sys
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(levelname)s | %(name)s | %(message)s'
    )
    
    # Test agent creation
    print("🎯 Testing Supervisor Agent\n")
    
    agent = create_supervisor_agent()
    print(f"✅ Agent created: {agent.name}")
    print(f"   Model: {settings.supervisor_model_id}")
    print(f"   Tools: {len(agent.tool_registry.registry)}")
    
    for tool_name in agent.tool_registry.registry.keys():
        print(f"   - {tool_name}")
    
    print("\n🔧 Supervisor capabilities:")
    print("   - Create validation runs")
    print("   - Execute worker pipeline (Strands Graph)")
    print("   - Aggregate results from all agents")
    print("   - Format MR comments")
    print("   - Post comments to GitLab")
    
    print("\n✅ Supervisor Agent is ready!")
    print("\nTo use:")
    print("  from agents.supervisor.supervisor import run_validation")
    print("  result = run_validation('myorg/myrepo', '123', 'feature', 'main')")

