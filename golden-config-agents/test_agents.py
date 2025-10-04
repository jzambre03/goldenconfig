#!/usr/bin/env python3
"""
Test All Agents
Runs from project root so imports work correctly.
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

print("=" * 70)
print("🤖 TESTING ALL AGENTS")
print("=" * 70)
print()

# ============================================================================
# TEST CONFIG COLLECTOR
# ============================================================================

print("1️⃣  Testing Config Collector Agent...")
try:
    from agents.workers.config_collector import create_config_collector_agent
    from config.settings import settings
    
    agent = create_config_collector_agent()
    print(f"   ✅ Agent: {agent.name}")
    print(f"   ✅ Model: {settings.worker_model_id}")
    print(f"   ✅ Tools: {len(agent.tool_registry.registry)}")
    
    for tool_name in list(agent.tool_registry.registry.keys())[:5]:
        print(f"      - {tool_name}")
    
except Exception as e:
    print(f"   ❌ Error: {e}")
print()

# ============================================================================
# TEST GUARDRAILS
# ============================================================================

print("2️⃣  Testing Guardrails Agent...")
try:
    from agents.workers.guardrails import create_guardrails_agent
    
    agent = create_guardrails_agent()
    print(f"   ✅ Agent: {agent.name}")
    print(f"   ✅ Tools: {len(agent.tool_registry.registry)}")
    
    # Test secret detection
    from agents.workers.guardrails import scan_for_secrets
    
    test_content = "api_key: AKIAIOSFODNN7EXAMPLE, password: secret123"
    result = scan_for_secrets(test_content)
    print(f"   ✅ Secret detection: {result['data']['total']} found")
    
except Exception as e:
    print(f"   ❌ Error: {e}")
print()

# ============================================================================
# TEST DIFF ENGINE
# ============================================================================

print("3️⃣  Testing Diff Engine Agent...")
try:
    from agents.workers.diff_engine import create_diff_engine_agent
    
    agent = create_diff_engine_agent()
    print(f"   ✅ Agent: {agent.name}")
    print(f"   ✅ Tools: {len(agent.tool_registry.registry)}")
    
except Exception as e:
    print(f"   ❌ Error: {e}")
print()

# ============================================================================
# TEST SUPERVISOR
# ============================================================================

print("4️⃣  Testing Supervisor Agent...")
try:
    from agents.supervisor.supervisor import create_supervisor_agent
    
    agent = create_supervisor_agent()
    print(f"   ✅ Agent: {agent.name}")
    print(f"   ✅ Tools: {len(agent.tool_registry.registry)}")
    
except Exception as e:
    print(f"   ❌ Error: {e}")
print()

# ============================================================================
# TEST WORKFLOW
# ============================================================================

print("5️⃣  Testing Workflow Graph...")
try:
    from orchestration.workflow import build_validation_graph
    
    graph = build_validation_graph()
    print(f"   ✅ Graph created")
    print(f"   ✅ Nodes: {len(graph.nodes)}")
    print(f"   ✅ Edges: {len(graph.edges)}")
    
    for node_id in graph.nodes.keys():
        print(f"      - {node_id}")
    
except Exception as e:
    print(f"   ❌ Error: {e}")
print()

# ============================================================================
# TEST STORAGE
# ============================================================================

print("6️⃣  Testing Storage System...")
try:
    from shared.output_manager import OutputManager
    
    mgr = OutputManager()
    run_id = mgr.create_run("test/repo", "999", "feature", "main")
    print(f"   ✅ Created run: {run_id}")
    
    # Save test data
    mgr.save_output(run_id, "test", {"status": "success"})
    print(f"   ✅ Saved output")
    
    # Load it back
    data = mgr.load_output(run_id, "test")
    print(f"   ✅ Loaded output")
    
    # List runs
    runs = mgr.list_runs()
    print(f"   ✅ Total runs: {len(runs)}")
    
except Exception as e:
    print(f"   ❌ Error: {e}")
print()

# ============================================================================
# SUMMARY
# ============================================================================

print("=" * 70)
print("✅ ALL AGENT TESTS COMPLETE!")
print("=" * 70)
print()
print("🎯 Next steps:")
print("   1. Configure AWS: aws configure")
print("   2. Edit .env with real GitLab token")
print("   3. Run server: python run.py")
print()

