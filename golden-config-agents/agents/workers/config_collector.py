"""
Config Collector Agent
Fetches and structures configuration diffs from GitLab merge requests.

This agent:
1. Fetches MR details and diffs from GitLab
2. Identifies configuration files
3. Parses YAML, JSON, HCL configs
4. Extracts key-value changes
5. Saves structured output for downstream agents
"""

from datetime import datetime
from typing import Dict, Any, List
import logging

from strands import Agent, tool
from strands.models import BedrockModel

from config.settings import settings
from shared.gitlab_client import GitLabClient
from shared.output_manager import OutputManager
from shared.models import (
    FileChange,
    CollectorOutput,
    create_tool_success,
    create_tool_error
)
from shared.utils import (
    identify_file_type,
    is_config_file,
    parse_config_file,
    deep_diff
)

logger = logging.getLogger(__name__)


# ============================================================================
# SYSTEM PROMPT
# ============================================================================

SYSTEM_PROMPT = """You are a Config Collector Agent specializing in repository operations and configuration analysis.

Your core responsibilities:
1. Fetch merge request diffs from GitLab API
2. Identify configuration files (YAML, JSON, HCL, properties, env)
3. Parse and structure configuration changes
4. Extract key-value level changes for validation
5. Provide clear, structured output for downstream security and policy agents

Your expertise:
- Deep knowledge of GitLab API and workflows
- Understanding of configuration file formats (YAML, JSON, HCL, properties)
- Diff parsing and analysis
- Repository branching strategies
- Configuration file conventions

Your workflow:
1. Start by fetching MR details to understand source and target branches
2. Get the complete diff of changed files
3. Filter for configuration files only
4. Parse each config file and extract meaningful changes
5. Structure the output clearly with file paths, change types, and values

Be thorough and precise. Downstream agents depend on your accurate analysis.
Always save your output using the provided save_output tool.
"""


# ============================================================================
# AGENT-SPECIFIC TOOLS
# ============================================================================

@tool
def fetch_mr_details(project_id: str, mr_iid: str) -> dict:
    """
    Fetch merge request details from GitLab.
    
    Args:
        project_id: GitLab project ID or path (e.g., "myorg/myrepo")
        mr_iid: Merge request IID (internal ID)
        
    Returns:
        MR details including source/target branches, author, title
        
    Example:
        >>> fetch_mr_details("myorg/myrepo", "123")
    """
    try:
        gitlab = GitLabClient()
        mr_data = gitlab.get_merge_request(project_id, mr_iid)
        
        result = {
            "source_branch": mr_data.get("source_branch"),
            "target_branch": mr_data.get("target_branch"),
            "title": mr_data.get("title"),
            "author": mr_data.get("author", {}).get("username"),
            "state": mr_data.get("state"),
            "web_url": mr_data.get("web_url")
        }
        
        logger.info(f"Fetched MR {mr_iid}: {result['source_branch']} → {result['target_branch']}")
        
        return create_tool_success(
            f"Fetched MR details: {result['source_branch']} → {result['target_branch']}",
            result
        )
        
    except Exception as e:
        logger.error(f"Failed to fetch MR details: {e}")
        return create_tool_error(f"Failed to fetch MR details: {str(e)}")


@tool
def fetch_mr_diff(project_id: str, mr_iid: str) -> dict:
    """
    Fetch complete diff from GitLab merge request.
    
    Args:
        project_id: GitLab project ID
        mr_iid: Merge request IID
        
    Returns:
        Complete diff with all file changes
        
    Example:
        >>> fetch_mr_diff("myorg/myrepo", "123")
    """
    try:
        gitlab = GitLabClient()
        changes_data = gitlab.get_merge_request_changes(project_id, mr_iid)
        
        changes = changes_data.get("changes", [])
        
        # Structure file changes
        file_changes = []
        for change in changes:
            file_changes.append({
                "new_path": change.get("new_path"),
                "old_path": change.get("old_path"),
                "new_file": change.get("new_file", False),
                "deleted_file": change.get("deleted_file", False),
                "renamed_file": change.get("renamed_file", False),
                "diff": change.get("diff", "")
            })
        
        logger.info(f"Fetched {len(file_changes)} file changes for MR {mr_iid}")
        
        return create_tool_success(
            f"Fetched diff with {len(file_changes)} file changes",
            {"files_changed": len(file_changes), "changes": file_changes}
        )
        
    except Exception as e:
        logger.error(f"Failed to fetch MR diff: {e}")
        return create_tool_error(f"Failed to fetch MR diff: {str(e)}")


@tool
def identify_config_files(file_changes: List[Dict[str, Any]]) -> dict:
    """
    Identify configuration files from list of changed files.
    
    Args:
        file_changes: List of file changes from diff
        
    Returns:
        Filtered list containing only config files
        
    Example:
        >>> identify_config_files([{"new_path": "config.yaml"}, {"new_path": "main.py"}])
    """
    try:
        config_files = []
        
        for file_change in file_changes:
            file_path = file_change.get("new_path", "")
            
            if is_config_file(file_path):
                file_type = identify_file_type(file_path)
                config_files.append({
                    **file_change,
                    "file_type": file_type,
                    "is_config": True
                })
        
        logger.info(f"Identified {len(config_files)} config files out of {len(file_changes)} total changes")
        
        return create_tool_success(
            f"Identified {len(config_files)} configuration files",
            {"config_files": config_files, "total_configs": len(config_files)}
        )
        
    except Exception as e:
        logger.error(f"Failed to identify config files: {e}")
        return create_tool_error(f"Failed to identify config files: {str(e)}")


@tool
def parse_config_diff(
    project_id: str,
    file_path: str,
    source_branch: str,
    target_branch: str,
    file_type: str
) -> dict:
    """
    Parse configuration file from both branches and extract changes.
    
    Args:
        project_id: GitLab project ID
        file_path: Path to config file
        source_branch: Source branch (feature branch)
        target_branch: Target branch (usually main)
        file_type: Type of config file (yaml, json, etc.)
        
    Returns:
        Parsed configs and extracted changes
        
    Example:
        >>> parse_config_diff("myorg/myrepo", "config/app.yaml", "feature", "main", "yaml")
    """
    try:
        gitlab = GitLabClient()
        
        # Fetch file content from both branches
        source_content = gitlab.get_file_content(project_id, file_path, ref=source_branch)
        target_content = gitlab.get_file_content(project_id, file_path, ref=target_branch)
        
        # Handle new files (no target content)
        if target_content is None:
            target_content = ""
            target_config = {}
        else:
            target_config = parse_config_file(target_content, file_type) if target_content else {}
        
        # Handle deleted files (no source content)
        if source_content is None:
            source_content = ""
            source_config = {}
        else:
            source_config = parse_config_file(source_content, file_type) if source_content else {}
        
        # Extract changes
        changes = deep_diff(target_config, source_config)
        
        result = {
            "file_path": file_path,
            "file_type": file_type,
            "source_branch": source_branch,
            "target_branch": target_branch,
            "changes": changes,
            "total_changes": len(changes),
            "source_config": source_config,
            "target_config": target_config
        }
        
        logger.info(f"Parsed {file_path}: found {len(changes)} changes")
        
        return create_tool_success(
            f"Parsed {file_path}: {len(changes)} changes detected",
            result
        )
        
    except Exception as e:
        logger.error(f"Failed to parse config diff for {file_path}: {e}")
        return create_tool_error(f"Failed to parse config: {str(e)}")


@tool
def save_collector_output(
    run_id: str,
    project_id: str,
    mr_iid: str,
    source_branch: str,
    target_branch: str,
    config_files: List[str],
    all_changes: List[Dict[str, Any]],
    files_changed: int
) -> dict:
    """
    Save Config Collector output to storage.
    
    Args:
        run_id: Unique validation run ID
        project_id: GitLab project ID
        mr_iid: MR IID
        source_branch: Source branch
        target_branch: Target branch
        config_files: List of config file paths
        all_changes: All extracted changes
        files_changed: Total files changed
        
    Returns:
        Confirmation of save
        
    Example:
        >>> save_collector_output("run_123", "myorg/myrepo", "123", ...)
    """
    try:
        output_mgr = OutputManager()
        
        # Structure the output
        output_data = {
            "project_id": project_id,
            "mr_iid": mr_iid,
            "source_branch": source_branch,
            "target_branch": target_branch,
            "files_changed": files_changed,
            "config_files": config_files,
            "changes": all_changes,
            "timestamp": datetime.now().isoformat()
        }
        
        # Save to config_data
        output_mgr.save_output(run_id, "collector", output_data)
        
        logger.info(f"Saved collector output for run {run_id}")
        
        return create_tool_success(
            f"Saved output: {len(config_files)} config files, {files_changed} total changes",
            {"run_id": run_id, "output_saved": True}
        )
        
    except Exception as e:
        logger.error(f"Failed to save collector output: {e}")
        return create_tool_error(f"Failed to save output: {str(e)}")


# ============================================================================
# AGENT CREATION
# ============================================================================

def create_config_collector_agent() -> Agent:
    """
    Create and configure the Config Collector Agent.
    
    Returns:
        Configured Strands Agent instance with Bedrock Claude Haiku model
        
    Example:
        >>> agent = create_config_collector_agent()
        >>> result = agent("Collect config for MR 123 in myorg/myrepo, run_id: run_20240115_123")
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
        name="config_collector",
        description="Fetches and structures configuration diffs from GitLab merge requests",
        system_prompt=SYSTEM_PROMPT,
        model=model,
        tools=[
            fetch_mr_details,
            fetch_mr_diff,
            identify_config_files,
            parse_config_diff,
            save_collector_output
        ]
    )
    
    logger.info("Config Collector Agent created")
    return agent


# ============================================================================
# HIGH-LEVEL API
# ============================================================================

def collect_config_changes(
    project_id: str,
    mr_iid: str,
    run_id: str
) -> CollectorOutput:
    """
    High-level function to collect and structure config changes from an MR.
    
    This is a convenience function that creates the agent and runs the collection workflow.
    
    Args:
        project_id: GitLab project ID or path
        mr_iid: Merge request IID
        run_id: Validation run ID for output storage
        
    Returns:
        CollectorOutput with structured results
        
    Example:
        >>> output = collect_config_changes("myorg/myrepo", "123", "run_20240115_123")
        >>> print(f"Found {output.files_changed} changes")
        
    Raises:
        Exception: If collection fails
    """
    logger.info(f"Starting config collection for MR {mr_iid} (run: {run_id})")
    
    # Create agent
    agent = create_config_collector_agent()
    
    # Instruction for the agent
    instruction = f"""
    Please collect and structure the configuration changes for merge request {mr_iid} 
    in project {project_id}.
    
    Workflow:
    1. Fetch MR details to get source and target branches
    2. Fetch the complete diff of changed files
    3. Identify which files are configuration files
    4. For each config file, parse both versions and extract changes
    5. Save the structured output using run_id: {run_id}
    
    Be thorough and ensure all configuration changes are captured.
    """
    
    # Execute agent
    result = agent(instruction)
    
    logger.info(f"Config collection completed for run {run_id}")
    
    # Load the saved output
    output_mgr = OutputManager()
    saved_output = output_mgr.load_output(run_id, "collector")
    
    if not saved_output:
        raise Exception("Failed to load saved collector output")
    
    # Convert to CollectorOutput model
    collector_output = CollectorOutput(
        project_id=saved_output["project_id"],
        mr_iid=saved_output["mr_iid"],
        source_branch=saved_output["source_branch"],
        target_branch=saved_output["target_branch"],
        files_changed=saved_output["files_changed"],
        config_files=saved_output["config_files"],
        changes=[],  # Full changes are in saved output
        timestamp=datetime.fromisoformat(saved_output["timestamp"])
    )
    
    return collector_output


# ============================================================================
# TESTING / DEBUG
# ============================================================================

if __name__ == "__main__":
    """Quick test of the Config Collector Agent."""
    import sys
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(levelname)s | %(name)s | %(message)s'
    )
    
    # Test agent creation
    print("🤖 Testing Config Collector Agent\n")
    
    agent = create_config_collector_agent()
    print(f"✅ Agent created: {agent.name}")
    print(f"   Model: {settings.worker_model_id}")
    print(f"   Tools: {len(agent.tool_registry.registry)}")
    
    for tool_name in agent.tool_registry.registry.keys():
        print(f"   - {tool_name}")
    
    print("\n✅ Config Collector Agent is ready!")
    print("\nTo use:")
    print("  from agents.workers.config_collector import collect_config_changes")
    print("  output = collect_config_changes('myorg/myrepo', '123', 'run_xyz')")

