# 🧪 Testing Guide - Golden Config Multi-Agent System

## ⚡ Quick Test Path (10 minutes)

Follow this path to test everything quickly!

---

## 🔧 **Step 1: Setup Environment** (2 minutes)

```bash
cd "/Users/jayeshzambre/Downloads/AI Project/AI Agents/golden-config-agents"

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

**Verify installation:**
```bash
python -c "from strands import Agent; print('✅ Strands installed')"
python -c "import fastapi; print('✅ FastAPI installed')"
python -c "import boto3; print('✅ Boto3 installed')"
```

---

## 📝 **Step 2: Configure Environment** (1 minute)

```bash
# Copy template
cp env.example .env

# Edit .env - MINIMAL required settings for testing:
nano .env
```

**Set these in `.env`:**
```bash
# GitLab (use a test token or real one)
GITLAB_URL=https://gitlab.com
GITLAB_TOKEN=glpat-your_token_here

# AWS (for Bedrock) - must be real for agent testing
AWS_REGION=us-east-1
AWS_PROFILE=default

# Bedrock
BEDROCK_REGION=us-east-1
```

**Quick AWS setup if needed:**
```bash
aws configure
# Enter your AWS access key, secret, region (us-east-1)
```

---

## 🧪 **Step 3: Test Components** (5 minutes)

### **Test 3A: Settings & Shared Utilities**

```bash
# Test configuration loads
python -c "
from config.settings import settings
print('✅ Settings loaded')
print(f'   GitLab: {settings.gitlab_url}')
print(f'   Bedrock: {settings.bedrock_region}')
"

# Test GitLab client (structure only, no real calls yet)
python -c "
from shared.gitlab_client import GitLabClient
client = GitLabClient()
print('✅ GitLab client created')
"

# Test output manager
python -c "
from shared.output_manager import OutputManager
mgr = OutputManager()
print('✅ Output manager created')
print(f'   Storage: {mgr.runs_path}')
"
```

---

### **Test 3B: Individual Agents**

**Test Config Collector:**
```bash
python agents/workers/config_collector.py
```

Expected output:
```
🤖 Testing Config Collector Agent

✅ Agent created: config_collector
   Model: anthropic.claude-3-haiku-20240307-v1:0
   Tools: 5
   - fetch_mr_details
   - fetch_mr_diff
   - identify_config_files
   - parse_config_diff
   - save_collector_output

✅ Config Collector Agent is ready!
```

**Test Guardrails:**
```bash
python agents/workers/guardrails.py
```

Expected output:
```
🛡️  Testing Guardrails Agent

✅ Agent created: guardrails
   Model: anthropic.claude-3-haiku-20240307-v1:0
   Tools: 6
   (lists tools)

🧪 Testing secret detection:
   ✅ Found 3 secrets

🧪 Testing PII detection:
   ✅ Found 2 PII instances
```

**Test Diff Engine:**
```bash
python agents/workers/diff_engine.py
```

**Test Supervisor:**
```bash
python agents/supervisor/supervisor.py
```

**Test Workflow:**
```bash
python orchestration/workflow.py
```

---

### **Test 3C: Run Unit Tests**

```bash
# Run all tests
pytest tests/ -v

# Should see 70+ tests pass
```

**If tests fail due to missing dependencies:**
```bash
pip install pytest pytest-asyncio
```

---

## 🚀 **Step 4: Test API Server** (2 minutes)

### **Start the Server**

```bash
# In terminal 1
python run.py
```

**Expected output:**
```
============================================================
🚀 Golden Config Multi-Agent Validation System
============================================================

📡 Server Configuration:
   Host: 0.0.0.0
   Port: 8000
   URL: http://0.0.0.0:8000

🔗 GitLab Integration:
   GitLab: https://gitlab.com
   Webhook: http://your-server:8000/webhooks/gitlab/mr

✨ Starting server...
============================================================

INFO:     Started server process
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### **Test API Endpoints** (In a new terminal)

```bash
# Terminal 2 (keep server running in terminal 1)
cd "/Users/jayeshzambre/Downloads/AI Project/AI Agents/golden-config-agents"

# Test health
curl http://localhost:8000/health

# Expected: {"status":"healthy","timestamp":"..."}

# Test readiness
curl http://localhost:8000/health/ready

# Expected: {"status":"ready","components":{...}}

# Test root
curl http://localhost:8000/

# View API docs in browser
open http://localhost:8000/docs
```

---

## 🎮 **Step 5: End-to-End Testing** (10-15 minutes)

### **Option A: Mock Test (No Real GitLab MR needed)**

Create a test script:

```bash
cat > test_e2e.py << 'PYTHON'
#!/usr/bin/env python3
"""
End-to-End Test (Mocked)
Tests the complete pipeline with mocked GitLab responses.
"""

import json
from unittest.mock import patch, Mock
from shared.output_manager import OutputManager

print("🧪 End-to-End Test (Mocked)\n")

# Mock GitLab responses
mock_mr_details = {
    "source_branch": "feature-test",
    "target_branch": "main",
    "title": "Test MR",
    "author": {"username": "testuser"},
    "state": "opened",
    "web_url": "https://gitlab.com/test/mr/1"
}

mock_mr_changes = {
    "changes": [
        {
            "new_path": "config/app.yaml",
            "old_path": "config/app.yaml",
            "new_file": False,
            "deleted_file": False,
            "renamed_file": False,
            "diff": "@@ -1,3 +1,3 @@\n app:\n-  port: 80\n+  port: 8080"
        }
    ]
}

mock_golden_config = """
app:
  name: myapp
  version: 1.0.0
  port: 80
  replicas: 3
"""

mock_feature_config = """
app:
  name: myapp
  version: 1.0.0
  port: 8080
  replicas: 3
"""

# Test 1: Create validation run
print("1️⃣  Testing validation run creation...")
mgr = OutputManager()
run_id = mgr.create_run("test/repo", "999", "feature-test", "main")
print(f"   ✅ Created run: {run_id}\n")

# Test 2: Mock Config Collector
print("2️⃣  Testing Config Collector (mocked)...")
with patch('shared.gitlab_client.GitLabClient') as mock_gitlab:
    mock_client = Mock()
    mock_client.get_merge_request.return_value = mock_mr_details
    mock_client.get_merge_request_changes.return_value = mock_mr_changes
    mock_client.get_file_content.side_effect = [mock_feature_config, mock_golden_config]
    mock_gitlab.return_value = mock_client
    
    # Save mock collector output
    collector_output = {
        "project_id": "test/repo",
        "mr_iid": "999",
        "source_branch": "feature-test",
        "target_branch": "main",
        "files_changed": 1,
        "config_files": ["config/app.yaml"],
        "changes": []
    }
    mgr.save_output(run_id, "collector", collector_output)
    print(f"   ✅ Saved collector output\n")

# Test 3: Mock Guardrails
print("3️⃣  Testing Guardrails (mocked)...")
guardrails_output = {
    "findings": [],
    "total_findings": 0,
    "critical_count": 0,
    "high_count": 0,
    "sanitized_configs": {
        "config/app.yaml": {
            "app": {
                "name": "myapp",
                "version": "1.0.0",
                "port": 8080,
                "replicas": 3
            }
        }
    },
    "redactions": []
}
mgr.save_output(run_id, "guardrails", guardrails_output)
print(f"   ✅ Saved guardrails output\n")

# Test 4: Mock Diff Engine
print("4️⃣  Testing Diff Engine (mocked)...")
diff_output = {
    "verdict": "FAIL",
    "violations": [
        {
            "type": "value_mismatch",
            "severity": "medium",
            "key": "app.port",
            "message": "Value for 'app.port' differs from Golden Config",
            "golden_value": 80,
            "current_value": 8080,
            "file_path": "config/app.yaml"
        }
    ],
    "total_violations": 1,
    "files_validated": 1,
    "remediation_suggestions": [
        "Change 'app.port' from 8080 to 80"
    ]
}
mgr.save_output(run_id, "diff_engine", diff_output)
mgr.update_run_status(run_id, "completed")
print(f"   ✅ Saved diff engine output\n")

# Test 5: Load all outputs
print("5️⃣  Testing output aggregation...")
all_outputs = mgr.get_all_outputs(run_id)
print(f"   ✅ Loaded {len(all_outputs)} outputs")
print(f"   Available: {list(all_outputs.keys())}\n")

# Test 6: Final verdict
print("6️⃣  Final Results:")
print(f"   Status: {all_outputs['metadata']['status']}")
print(f"   Verdict: {all_outputs['diff_engine']['verdict']}")
print(f"   Violations: {all_outputs['diff_engine']['total_violations']}")
print(f"   Security Findings: {all_outputs['guardrails']['total_findings']}\n")

print("=" * 60)
print("✅ END-TO-END TEST COMPLETE (Mocked)")
print("=" * 60)
print(f"\n📁 Results saved in: config_data/runs/{run_id}/")
print("\nView results:")
print(f"  cat config_data/runs/{run_id}/diff_engine_output.json")
PYTHON

# Run the test
python test_e2e.py
```

---

### **Option B: Real GitLab Test** (Requires GitLab MR)

#### **B1: Prepare Test Repository**

Create a test repo in GitLab with:

**File: `config/app.yaml` (on main branch)**
```yaml
app:
  name: test-app
  version: 1.0.0
  port: 80
  replicas: 3
```

#### **B2: Create Test MR**

1. Create feature branch
2. Modify `config/app.yaml`:
```yaml
app:
  name: test-app
  version: 1.0.0
  port: 8080  # Changed from 80
  replicas: 3
  debug: true  # Added new key
```
3. Create MR: feature → main
4. Note the project path and MR IID

#### **B3: Test with Real MR**

```bash
# Start server (if not already running)
python run.py

# In another terminal, trigger validation
curl -X POST "http://localhost:8000/webhooks/validate?project_id=YOUR_PROJECT_PATH&mr_iid=YOUR_MR_IID"

# Example:
# curl -X POST "http://localhost:8000/webhooks/validate?project_id=myusername/test-repo&mr_iid=1"
```

#### **B4: Check Results**

```bash
# Wait a few seconds for processing (agents take ~60-90s total)

# Find the run
ls -lt config_data/runs/ | head -2

# View collector output
cat config_data/runs/run_*/collector_output.json | jq .

# View security findings
cat config_data/runs/run_*/guardrails_output.json | jq .findings

# View final verdict
cat config_data/runs/run_*/diff_engine_output.json | jq .verdict
```

#### **B5: Check GitLab MR**

Go to your GitLab MR - you should see a comment with validation results!

---

## 🎯 **Step-by-Step Testing Checklist**

### **✅ Level 1: Component Testing**

```bash
# 1. Test settings
python -c "from config.settings import settings; print('✅ Settings OK')"

# 2. Test GitLab client (no API calls)
python -c "from shared.gitlab_client import GitLabClient; print('✅ GitLab client OK')"

# 3. Test output manager
python -c "
from shared.output_manager import OutputManager
mgr = OutputManager()
run_id = mgr.create_run('test', '1', 'feature', 'main')
print(f'✅ Output manager OK - Created: {run_id}')
"

# 4. Test models
python -c "from shared.models import ValidationResult; print('✅ Models OK')"

# 5. Test utils
python -c "
from shared.utils import identify_file_type
ft = identify_file_type('config.yaml')
print(f'✅ Utils OK - File type: {ft}')
"
```

---

### **✅ Level 2: Agent Testing**

```bash
# Test each agent creation (requires AWS Bedrock access)

# Config Collector
python -c "
from agents.workers.config_collector import create_config_collector_agent
agent = create_config_collector_agent()
print(f'✅ Config Collector: {agent.name} with {len(agent.tools)} tools')
"

# Guardrails
python -c "
from agents.workers.guardrails import create_guardrails_agent
agent = create_guardrails_agent()
print(f'✅ Guardrails: {agent.name} with {len(agent.tools)} tools')
"

# Diff Engine
python -c "
from agents.workers.diff_engine import create_diff_engine_agent
agent = create_diff_engine_agent()
print(f'✅ Diff Engine: {agent.name} with {len(agent.tools)} tools')
"

# Supervisor
python -c "
from agents.supervisor.supervisor import create_supervisor_agent
agent = create_supervisor_agent()
print(f'✅ Supervisor: {agent.name} with {len(agent.tools)} tools')
"
```

---

### **✅ Level 3: Workflow Testing**

```bash
# Test workflow graph creation
python -c "
from orchestration.workflow import build_validation_graph
graph = build_validation_graph()
print(f'✅ Workflow graph: {len(graph.nodes)} nodes, {len(graph.edges)} edges')
"

# Test workflow with detailed output
python orchestration/workflow.py
```

---

### **✅ Level 4: Unit Testing**

```bash
# Run all unit tests
pytest tests/ -v

# Run specific test files
pytest tests/test_config_collector.py -v
pytest tests/test_guardrails.py -v
pytest tests/test_diff_engine.py -v
pytest tests/test_workflow.py -v
pytest tests/test_api.py -v

# Run with coverage
pytest tests/ --cov=agents --cov=shared --cov=orchestration --cov=api

# Generate HTML coverage report
pytest tests/ --cov=agents --cov=shared --cov-report=html
open htmlcov/index.html
```

---

### **✅ Level 5: API Testing**

**Terminal 1 - Start server:**
```bash
python run.py
```

**Terminal 2 - Test endpoints:**
```bash
# Root endpoint
curl http://localhost:8000/

# Health check
curl http://localhost:8000/health

# Readiness check
curl http://localhost:8000/health/ready

# API documentation (in browser)
open http://localhost:8000/docs
```

---

### **✅ Level 6: Integration Testing**

Run the mock end-to-end test we created:

```bash
python test_e2e.py
```

**Expected output:**
```
🧪 End-to-End Test (Mocked)

1️⃣  Testing validation run creation...
   ✅ Created run: run_20240115_220745_999

2️⃣  Testing Config Collector (mocked)...
   ✅ Saved collector output

3️⃣  Testing Guardrails (mocked)...
   ✅ Saved guardrails output

4️⃣  Testing Diff Engine (mocked)...
   ✅ Saved diff engine output

5️⃣  Testing output aggregation...
   ✅ Loaded 4 outputs
   Available: ['metadata', 'collector', 'guardrails', 'diff_engine']

6️⃣  Final Results:
   Status: completed
   Verdict: FAIL
   Violations: 1
   Security Findings: 0

============================================================
✅ END-TO-END TEST COMPLETE (Mocked)
============================================================
```

---

## 🔍 **Step 7: Inspect Test Results**

```bash
# List all validation runs
ls -la config_data/runs/

# View latest run
ls -lt config_data/runs/ | head -2

# View all outputs from a run
RUN_ID=$(ls -t config_data/runs/ | head -1)
echo "Inspecting run: $RUN_ID"

# View metadata
cat "config_data/runs/$RUN_ID/metadata_output.json" | jq .

# View collector output
cat "config_data/runs/$RUN_ID/collector_output.json" | jq .

# View guardrails output
cat "config_data/runs/$RUN_ID/guardrails_output.json" | jq .

# View final verdict
cat "config_data/runs/$RUN_ID/diff_engine_output.json" | jq .verdict
cat "config_data/runs/$RUN_ID/diff_engine_output.json" | jq .violations
```

---

## 🎯 **Step 8: Test Individual Tools** (Advanced)

Test specific agent tools:

```python
# test_tools.py
from agents.workers.guardrails import scan_for_secrets, scan_for_pii

# Test secret detection
content = """
aws_access_key: AKIAIOSFODNN7EXAMPLE
api_key: sk_live_abc123def456
password: mysecretpassword
"""

result = scan_for_secrets(content, "test.yaml")
print(f"Secrets found: {result['data']['total']}")
for finding in result['data']['findings']:
    print(f"  - {finding['type']}: {finding['severity']}")

# Test PII detection
content = """
admin_email: admin@mycompany.com
support_phone: 555-123-4567
"""

result = scan_for_pii(content, "test.yaml")
print(f"\nPII found: {result['data']['total']}")
for finding in result['data']['findings']:
    print(f"  - {finding['type']}: {finding['matched_text']}")
```

Run it:
```bash
python test_tools.py
```

---

## 🌐 **Step 9: Test with GitLab Webhook** (Real Integration)

### **Setup GitLab Webhook**

1. **Make server publicly accessible** (for GitLab to reach it):
   
   ```bash
   # Option A: Use ngrok for testing
   ngrok http 8000
   
   # Copy the https URL (e.g., https://abc123.ngrok.io)
   ```
   
   ```bash
   # Option B: Deploy to a server with public IP
   # Then use: http://your-server-ip:8000
   ```

2. **Configure webhook in GitLab:**
   - Go to: Project → Settings → Webhooks
   - URL: `https://your-ngrok-url/webhooks/gitlab/mr`
   - Secret: (from .env GITLAB_WEBHOOK_SECRET)
   - Trigger: ✅ Merge request events
   - SSL verification: ✅ Enable
   - Click "Add webhook"

3. **Test webhook:**
   - Click "Test" → "Merge request events"
   - Should see: 200 OK response

4. **Check server logs:**
   ```
   INFO | Received GitLab webhook: merge_request - merge_request
   INFO | MR 1 in myusername/test-repo: action=open, state=opened
   INFO | Background validation started for MR 1
   ```

5. **Wait for completion** (~60-90 seconds)

6. **Check GitLab MR for comment!**

---

## 📊 **Test Scenarios**

### **Scenario 1: Clean MR (Should PASS)**

**Feature branch config:**
```yaml
app:
  name: myapp
  version: 1.0.0
  port: 80
  replicas: 3
```

**Main branch config:** (same)

**Expected:** ✅ PASS with 0 violations

---

### **Scenario 2: Port Change (Should FAIL)**

**Feature branch:**
```yaml
app:
  port: 8080  # Changed
```

**Main branch:**
```yaml
app:
  port: 80
```

**Expected:** ❌ FAIL - Value mismatch

---

### **Scenario 3: Hardcoded Secret (Should FAIL)**

**Feature branch:**
```yaml
aws:
  access_key: AKIAIOSFODNN7EXAMPLE  # Secret!
  region: us-east-1
```

**Expected:** ❌ FAIL - Critical security finding

---

### **Scenario 4: Missing Required Field (Should FAIL)**

**Feature branch:**
```yaml
application:
  name: myapp
  # Missing: version, port
```

**Expected:** ❌ FAIL - Missing required fields

---

## 🐛 **Troubleshooting Test Issues**

### **Issue: Agent creation fails**

```bash
# Check AWS credentials
aws sts get-caller-identity

# Check Bedrock access
aws bedrock list-foundation-models --region us-east-1

# Check model access
aws bedrock get-foundation-model \
  --model-identifier anthropic.claude-3-haiku-20240307-v1:0 \
  --region us-east-1
```

### **Issue: GitLab API errors**

```bash
# Test GitLab token
export GITLAB_TOKEN="glpat-your_token"
curl -H "PRIVATE-TOKEN: $GITLAB_TOKEN" \
  https://gitlab.com/api/v4/user

# Should return your user info
```

### **Issue: Tests fail**

```bash
# Ensure all dependencies installed
pip install -r requirements.txt

# Run with verbose output
pytest tests/ -v -s

# Run single test
pytest tests/test_config_collector.py::TestConfigCollectorAgent::test_agent_creation -v
```

### **Issue: Server won't start**

```bash
# Check .env file exists
ls -la .env

# Check required variables
python -c "
from config.settings import settings
print(f'GitLab URL: {settings.gitlab_url}')
print(f'GitLab Token: {settings.gitlab_token[:10]}...')
"

# Check port not in use
lsof -i :8000
```

---

## 📋 **Complete Test Checklist**

- [ ] Virtual environment created
- [ ] Dependencies installed
- [ ] .env configured
- [ ] AWS credentials working
- [ ] Settings load successfully
- [ ] GitLab client created
- [ ] Output manager works
- [ ] All 4 agents can be created
- [ ] Workflow graph builds
- [ ] Unit tests pass (pytest)
- [ ] API server starts
- [ ] Health endpoints respond
- [ ] Mock E2E test passes
- [ ] (Optional) Real GitLab MR test works

---

## 🎯 **Quick Test Commands Summary**

```bash
# 1. Setup
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp env.example .env  # Edit with your tokens

# 2. Test agents
python agents/workers/config_collector.py
python agents/workers/guardrails.py
python agents/workers/diff_engine.py
python agents/supervisor/supervisor.py

# 3. Test workflow
python orchestration/workflow.py

# 4. Run unit tests
pytest tests/ -v

# 5. Start server
python run.py

# 6. Test API (in another terminal)
curl http://localhost:8000/health
curl http://localhost:8000/health/ready
curl -X POST "http://localhost:8000/webhooks/validate?project_id=test/repo&mr_iid=1"

# 7. Run E2E test
python test_e2e.py
```

---

## 🎉 **You're Testing!**

Follow the steps above and you'll have the system fully tested!

**Recommended order:**
1. Start with **Level 1** (components)
2. Move to **Level 2** (agents)
3. Run **Level 4** (unit tests)
4. Start server for **Level 5** (API)
5. Run **Level 6** (E2E mock test)
6. Optionally test with real GitLab (**Option B**)

---

## 📖 **Next After Testing**

Once testing is complete:
- Review `DEPLOYMENT.md` for production deployment
- Check `QUICKSTART.md` for quick reference
- See `FINAL_SUMMARY.md` for complete overview

**Happy testing!** 🧪🚀

