"""
Validation Workflow
Strands Graph orchestration for the Golden Config validation pipeline.

This module defines the multi-agent workflow using Strands Graph pattern:
Config Collector → Guardrails → Diff Engine

The graph ensures:
- Sequential execution with dependencies
- Error handling per agent
- Timeout protection
- Result aggregation
"""

import logging
from typing import Dict, Any

from strands.multiagent import GraphBuilder, GraphResult
from strands.multiagent.base import Status

from agents.workers.config_collector import create_config_collector_agent
from agents.workers.guardrails import create_guardrails_agent
from agents.workers.diff_engine import create_diff_engine_agent
from config.settings import settings

logger = logging.getLogger(__name__)


# ============================================================================
# GRAPH BUILDER
# ============================================================================

def build_validation_graph():
    """
    Build the validation workflow graph.
    
    Creates a Strands Graph with three worker agents:
    1. Config Collector - Fetches and structures diffs
    2. Guardrails - Security scanning
    3. Diff Engine - Policy validation
    
    Returns:
        Configured Graph ready for execution
        
    Example:
        >>> graph = build_validation_graph()
        >>> result = graph("Validate MR 123 in myorg/myrepo, run_id: run_xyz")
    """
    logger.info("Building validation workflow graph")
    
    # Create graph builder
    builder = GraphBuilder()
    
    # Create worker agents
    collector = create_config_collector_agent()
    guardrails = create_guardrails_agent()
    diff_engine = create_diff_engine_agent()
    
    # Add agents as nodes
    collector_node = builder.add_node(collector, "config_collector")
    guardrails_node = builder.add_node(guardrails, "guardrails")
    diff_engine_node = builder.add_node(diff_engine, "diff_engine")
    
    # Define sequential flow
    # Collector → Guardrails → Diff Engine
    builder.add_edge(collector_node, guardrails_node)
    builder.add_edge(guardrails_node, diff_engine_node)
    
    # Configure timeouts and limits
    builder.set_node_timeout(settings.agent_timeout)
    builder.set_execution_timeout(settings.validation_timeout)
    builder.set_max_node_executions(10)  # Safety limit
    
    # Build the graph
    graph = builder.build()
    
    logger.info("Validation workflow graph built successfully")
    logger.info(f"  Nodes: {len(graph.nodes)}")
    logger.info(f"  Edges: {len(graph.edges)}")
    logger.info(f"  Node timeout: {settings.agent_timeout}s")
    logger.info(f"  Execution timeout: {settings.validation_timeout}s")
    
    return graph


# ============================================================================
# WORKFLOW EXECUTOR
# ============================================================================

class ValidationWorkflow:
    """
    Validation workflow executor.
    
    Manages the execution of the Strands Graph workflow and provides
    high-level API for running validations.
    """
    
    def __init__(self):
        """Initialize workflow with graph."""
        self.graph = build_validation_graph()
        logger.info("ValidationWorkflow initialized")
    
    def execute(
        self,
        project_id: str,
        mr_iid: str,
        run_id: str
    ) -> GraphResult:
        """
        Execute the validation workflow.
        
        Args:
            project_id: GitLab project ID
            mr_iid: Merge request IID
            run_id: Validation run ID
            
        Returns:
            GraphResult with execution details
            
        Example:
            >>> workflow = ValidationWorkflow()
            >>> result = workflow.execute("myorg/myrepo", "123", "run_xyz")
        """
        logger.info(f"Executing validation workflow for MR {mr_iid} (run: {run_id})")
        
        # Create instruction for the graph
        instruction = f"""
        Execute complete validation for GitLab merge request.
        
        Project: {project_id}
        MR IID: {mr_iid}
        Run ID: {run_id}
        
        The validation pipeline will:
        1. Config Collector: Fetch and structure config diffs from GitLab
        2. Guardrails: Scan for secrets, PII, and security risks
        3. Diff Engine: Compare against Golden Config and validate policies
        
        Each agent should use the run_id for saving outputs.
        """
        
        try:
            # Execute the graph
            result = self.graph(instruction)
            
            logger.info(f"Workflow execution completed: {result.status}")
            logger.info(f"  Execution time: {result.execution_time}ms")
            logger.info(f"  Nodes executed: {result.completed_nodes}/{result.total_nodes}")
            
            if result.status == Status.FAILED:
                logger.error(f"Workflow failed: {result.failed_nodes} nodes failed")
            
            return result
            
        except Exception as e:
            logger.exception(f"Workflow execution failed: {e}")
            raise
    
    def get_execution_summary(self, result: GraphResult) -> Dict[str, Any]:
        """
        Get human-readable summary of workflow execution.
        
        Args:
            result: GraphResult from workflow execution
            
        Returns:
            Summary dictionary
        """
        return {
            "status": result.status.value,
            "total_nodes": result.total_nodes,
            "completed_nodes": result.completed_nodes,
            "failed_nodes": result.failed_nodes,
            "execution_time_ms": result.execution_time,
            "execution_order": [node.node_id for node in result.execution_order],
            "success": result.status == Status.COMPLETED
        }


# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

def execute_validation(
    project_id: str,
    mr_iid: str,
    run_id: str
) -> GraphResult:
    """
    Execute validation workflow (convenience function).
    
    Args:
        project_id: GitLab project ID
        mr_iid: Merge request IID
        run_id: Validation run ID
        
    Returns:
        GraphResult with execution details
        
    Example:
        >>> result = execute_validation("myorg/myrepo", "123", "run_xyz")
        >>> print(f"Status: {result.status}")
    """
    workflow = ValidationWorkflow()
    return workflow.execute(project_id, mr_iid, run_id)


# ============================================================================
# TESTING / DEBUG
# ============================================================================

if __name__ == "__main__":
    """Test workflow creation."""
    import sys
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(levelname)s | %(name)s | %(message)s'
    )
    
    print("🔄 Testing Validation Workflow\n")
    
    # Build graph
    graph = build_validation_graph()
    
    print(f"✅ Workflow graph created")
    print(f"   Total nodes: {len(graph.nodes)}")
    print(f"   Edges: {len(graph.edges)}")
    print(f"   Entry points: {len(graph.entry_points)}")
    
    print("\n📋 Node details:")
    for node_id, node in graph.nodes.items():
        print(f"   - {node_id}: {node.executor.name}")
    
    print("\n🔗 Edges (dependencies):")
    for from_node, to_node in graph.state.edges:
        print(f"   {from_node.node_id} → {to_node.node_id}")
    
    print("\n⚙️  Configuration:")
    print(f"   Node timeout: {graph.node_timeout}s")
    print(f"   Execution timeout: {graph.execution_timeout}s")
    print(f"   Max executions: {graph.max_node_executions}")
    
    print("\n✅ Validation workflow ready!")
    print("\nTo execute:")
    print("  from orchestration.workflow import execute_validation")
    print("  result = execute_validation('myorg/myrepo', '123', 'run_xyz')")

