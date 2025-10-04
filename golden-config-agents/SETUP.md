# 🚀 Setup Guide - Golden Config Multi-Agent System

## Prerequisites

- Python 3.10 or higher
- GitLab account with API token
- AWS account with Bedrock access (for Claude models)

---

## Step 1: Clone/Navigate to Project

```bash
cd "/Users/jayeshzambre/Downloads/AI Project/AI Agents/golden-config-agents"
```

---

## Step 2: Create Virtual Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # On macOS/Linux
# OR
venv\Scripts\activate     # On Windows
```

---

## Step 3: Install Dependencies

```bash
pip install --upgrade pip

# Install all dependencies
pip install -r requirements.txt
```

**What gets installed:**
- `strands-agents` - Multi-agent framework
- `strands-agents-tools` - Pre-built tools
- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `pydantic` - Data validation
- `boto3` - AWS SDK
- `requests` - HTTP client
- `pyyaml` - YAML parsing
- `pytest` - Testing framework

---

## Step 4: Configure Environment

```bash
# Copy example environment file
cp env.example .env

# Edit .env with your settings
nano .env  # or use your preferred editor
```

**Required settings in `.env`:**

```bash
# GitLab
GITLAB_URL=https://gitlab.com  # or your GitLab instance
GITLAB_TOKEN=glpat-your_token_here  # Get from GitLab → Settings → Access Tokens

# AWS (for Bedrock)
AWS_REGION=us-east-1
AWS_PROFILE=default  # or set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY

# Bedrock
BEDROCK_REGION=us-east-1
SUPERVISOR_MODEL_ID=anthropic.claude-3-5-sonnet-20240307-v1:0
WORKER_MODEL_ID=anthropic.claude-3-haiku-20240307-v1:0
```

---

## Step 5: Set Up AWS Credentials

### Option A: Using AWS Profile (Recommended)

```bash
# Configure AWS CLI
aws configure --profile default

# Enter when prompted:
# - AWS Access Key ID
# - AWS Secret Access Key
# - Default region: us-east-1
# - Default output format: json
```

### Option B: Using Environment Variables

Add to `.env`:
```bash
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
```

---

## Step 6: Verify Setup

### Test 1: Import Check

```bash
python -c "from config.settings import settings; print('✅ Settings loaded')"
python -c "from shared.gitlab_client import GitLabClient; print('✅ GitLab client ready')"
python -c "from agents.workers.config_collector import create_config_collector_agent; print('✅ Agent can be created')"
```

### Test 2: Create Agent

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

### Test 3: Run Tests

```bash
pytest tests/test_config_collector.py -v
```

---

## Step 7: Create a Test GitLab MR (Optional)

For full end-to-end testing:

1. Create a test repository in GitLab
2. Add a config file (e.g., `config.yaml`)
3. Create a branch and modify the config
4. Open a Merge Request
5. Note the project ID and MR IID
6. Test the agent!

```python
from agents.workers.config_collector import collect_config_changes

output = collect_config_changes(
    project_id="your-username/test-repo",
    mr_iid="1",
    run_id="test_run_001"
)

print(output)
```

---

## Step 8: Start the API Server (Coming in Session 5)

```bash
# Will be available after Session 5
python run.py
```

---

## Troubleshooting

### Issue: `ModuleNotFoundError: No module named 'strands'`

**Solution:** Activate virtual environment and install dependencies
```bash
source venv/bin/activate
pip install -r requirements.txt
```

### Issue: `GitLab API authentication failed`

**Solution:** Check your GitLab token
```bash
# Test token manually
curl -H "PRIVATE-TOKEN: your_token" https://gitlab.com/api/v4/user
```

### Issue: `Bedrock model not available`

**Solution:** 
1. Ensure you have Bedrock access in your AWS account
2. Request model access in AWS Console → Bedrock → Model access
3. Wait for approval (usually instant for Claude models)

### Issue: `AWS credentials not found`

**Solution:**
```bash
# Check AWS credentials
aws sts get-caller-identity

# If this fails, reconfigure
aws configure
```

---

## Verify Installation Checklist

- [ ] Python 3.10+ installed
- [ ] Virtual environment created and activated
- [ ] All dependencies installed (`pip list` shows strands-agents)
- [ ] `.env` file created with GitLab token
- [ ] AWS credentials configured
- [ ] Can import config.settings
- [ ] Can import shared modules
- [ ] Can create Config Collector Agent
- [ ] Tests pass

---

## Quick Start After Setup

```python
# 1. Import
from agents.workers.config_collector import create_config_collector_agent

# 2. Create agent
agent = create_config_collector_agent()

# 3. Use agent
result = agent("Collect config for MR 123 in project myorg/myrepo, run_id: test_001")

# 4. Check output
from shared.output_manager import OutputManager
mgr = OutputManager()
output = mgr.load_output("test_001", "collector")
print(output)
```

---

## Next Steps

Once setup is complete:

✅ **Session 1 Complete** - Configuration & Shared utilities  
✅ **Session 2 Complete** - Config Collector Agent  
🚧 **Session 3 Next** - Guardrails Agent (security scanning)  
⏳ **Session 4** - Diff Engine Agent (policy validation)  
⏳ **Session 5** - Supervisor & API integration  

**Say "START SESSION 3" when ready!** 🚀

