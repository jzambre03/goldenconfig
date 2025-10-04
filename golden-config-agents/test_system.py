#!/usr/bin/env python3
"""
Quick System Test
Test the Golden Config system without external dependencies.
"""

import sys
import os

print("=" * 70)
print("🧪 GOLDEN CONFIG MULTI-AGENT SYSTEM - QUICK TEST")
print("=" * 70)
print()

# ============================================================================
# TEST 1: Python Version
# ============================================================================

print("1️⃣  Checking Python version...")
version = sys.version_info
if version.major >= 3 and version.minor >= 10:
    print(f"   ✅ Python {version.major}.{version.minor}.{version.micro}")
else:
    print(f"   ❌ Python {version.major}.{version.minor} (need 3.10+)")
    sys.exit(1)
print()

# ============================================================================
# TEST 2: Dependencies
# ============================================================================

print("2️⃣  Checking dependencies...")

dependencies = {
    "strands": "Strands framework",
    "fastapi": "FastAPI",
    "uvicorn": "Uvicorn server",
    "pydantic": "Pydantic",
    "boto3": "AWS SDK",
    "requests": "Requests",
    "yaml": "PyYAML"
}

missing = []
for module, name in dependencies.items():
    try:
        __import__(module)
        print(f"   ✅ {name}")
    except ImportError:
        print(f"   ❌ {name} - NOT INSTALLED")
        missing.append(module)

if missing:
    print(f"\n   ⚠️  Missing dependencies: {', '.join(missing)}")
    print("   Run: pip install -r requirements.txt")
    print()
else:
    print()

# ============================================================================
# TEST 3: Configuration
# ============================================================================

print("3️⃣  Checking configuration...")

try:
    from config.settings import settings
    print(f"   ✅ Settings loaded")
    print(f"      GitLab URL: {settings.gitlab_url}")
    print(f"      Bedrock Region: {settings.bedrock_region}")
    print(f"      API Port: {settings.api_port}")
except Exception as e:
    print(f"   ❌ Settings error: {e}")
    print("   Create .env file: cp env.example .env")
print()

# ============================================================================
# TEST 4: Shared Components
# ============================================================================

print("4️⃣  Checking shared components...")

try:
    from shared.gitlab_client import GitLabClient
    print("   ✅ GitLab client")
except Exception as e:
    print(f"   ❌ GitLab client: {e}")

try:
    from shared.output_manager import OutputManager
    mgr = OutputManager()
    print(f"   ✅ Output manager (storage: {mgr.runs_path})")
except Exception as e:
    print(f"   ❌ Output manager: {e}")

try:
    from shared.models import ValidationResult, create_tool_success
    print("   ✅ Data models")
except Exception as e:
    print(f"   ❌ Data models: {e}")

try:
    from shared.utils import identify_file_type
    ft = identify_file_type("config.yaml")
    print(f"   ✅ Utilities (test: {ft})")
except Exception as e:
    print(f"   ❌ Utilities: {e}")
print()

# ============================================================================
# TEST 5: Agents (Requires AWS Bedrock)
# ============================================================================

print("5️⃣  Checking agents...")

try:
    from agents.workers.config_collector import create_config_collector_agent
    agent = create_config_collector_agent()
    print(f"   ✅ Config Collector ({len(agent.tool_registry.registry)} tools)")
except Exception as e:
    print(f"   ⚠️  Config Collector: {e}")
    print("      (Requires AWS Bedrock access)")

try:
    from agents.workers.guardrails import create_guardrails_agent
    agent = create_guardrails_agent()
    print(f"   ✅ Guardrails ({len(agent.tool_registry.registry)} tools)")
except Exception as e:
    print(f"   ⚠️  Guardrails: {e}")

try:
    from agents.workers.diff_engine import create_diff_engine_agent
    agent = create_diff_engine_agent()
    print(f"   ✅ Diff Engine ({len(agent.tool_registry.registry)} tools)")
except Exception as e:
    print(f"   ⚠️  Diff Engine: {e}")

try:
    from agents.supervisor.supervisor import create_supervisor_agent
    agent = create_supervisor_agent()
    print(f"   ✅ Supervisor ({len(agent.tool_registry.registry)} tools)")
except Exception as e:
    print(f"   ⚠️  Supervisor: {e}")
print()

# ============================================================================
# TEST 6: Orchestration
# ============================================================================

print("6️⃣  Checking orchestration...")

try:
    from orchestration.workflow import build_validation_graph
    graph = build_validation_graph()
    print(f"   ✅ Workflow graph ({len(graph.nodes)} nodes, {len(graph.edges)} edges)")
except Exception as e:
    print(f"   ⚠️  Workflow: {e}")
print()

# ============================================================================
# TEST 7: API
# ============================================================================

print("7️⃣  Checking API...")

try:
    from api.main import app
    print("   ✅ FastAPI application")
except Exception as e:
    print(f"   ❌ FastAPI: {e}")

try:
    from api.webhooks import router
    print("   ✅ Webhook routes")
except Exception as e:
    print(f"   ❌ Webhooks: {e}")
print()

# ============================================================================
# TEST 8: Output Storage
# ============================================================================

print("8️⃣  Testing output storage...")

try:
    from shared.output_manager import OutputManager
    
    mgr = OutputManager()
    
    # Create test run
    run_id = mgr.create_run(
        project_id="test/system-check",
        mr_iid="999",
        source_branch="test",
        target_branch="main"
    )
    
    print(f"   ✅ Created test run: {run_id}")
    
    # Save test data
    test_data = {
        "test": "data",
        "status": "success"
    }
    mgr.save_output(run_id, "test", test_data)
    print("   ✅ Saved test output")
    
    # Load test data
    loaded = mgr.load_output(run_id, "test")
    if loaded and loaded.get("test") == "data":
        print("   ✅ Loaded test output")
    else:
        print("   ❌ Failed to load output")
    
    # List runs
    runs = mgr.list_runs()
    print(f"   ✅ Found {len(runs)} validation runs")
    
except Exception as e:
    print(f"   ❌ Output storage test failed: {e}")
print()

# ============================================================================
# SUMMARY
# ============================================================================

print("=" * 70)
print("📊 TEST SUMMARY")
print("=" * 70)
print()
print("✅ = Working")
print("⚠️  = Requires AWS Bedrock (agents need valid credentials)")
print("❌ = Error (needs attention)")
print()
print("If you see ⚠️  for agents:")
print("  - Ensure AWS credentials are configured: aws configure")
print("  - Ensure Bedrock model access is enabled in AWS Console")
print()
print("To run full test suite:")
print("  pytest tests/ -v")
print()
print("To start the server:")
print("  python run.py")
print()
print("=" * 70)

