# ⚡ START HERE - Golden Config Multi-Agent System

## 🎯 **Quick Start (10 Minutes)**

### **Step 1: Install**

```bash
cd "/Users/jayeshzambre/Downloads/AI Project/AI_Agents/golden-config-agents"

# Create virtual environment
python3.11 -m venv venv
source venv/bin/activate

# Upgrade pip
pip install --upgrade pip

# Install Strands from local folder
export SETUPTOOLS_SCM_PRETEND_VERSION_FOR_STRANDS=1.0.0
pip install -e "/Users/jayeshzambre/Downloads/AI Project/Strands-agent/sdk-python-main"

export SETUPTOOLS_SCM_PRETEND_VERSION_FOR_STRANDS_TOOLS=1.0.0
pip install -e "/Users/jayeshzambre/Downloads/AI Project/Strands-agent/tools-main"

# Install dependencies
pip install fastapi uvicorn pydantic pydantic-settings requests httpx boto3 botocore pyyaml python-multipart python-dotenv python-dateutil pytest pytest-asyncio pytest-cov
```

### **Step 2: Configure**

```bash
# Create .env
cp env.example .env

# Edit with your tokens
nano .env
```

**Set in .env:**
- `GITLAB_TOKEN=your_token`
- AWS credentials (for Bedrock)

### **Step 3: Test**

```bash
python test_agents.py
```

### **Step 4: Run**

```bash
python run.py
```

Visit: http://localhost:8000/docs

---

## 📚 **Documentation**

- **README.md** - Project overview
- **QUICKSTART.md** - Detailed quick start
- **INSTALL_STRANDS.md** - Strands installation guide
- **TESTING_GUIDE.md** - Complete testing guide
- **TEST_API_UI.md** - API UI testing
- **DEPLOYMENT.md** - Production deployment
- **FINAL_SUMMARY.md** - Complete system overview

---

## 🤖 **What This Does**

Validates GitLab config changes using AI agents:

```
GitLab MR → Webhook → 3 AI Agents → Validation Report
```

**Agents:**
1. Config Collector - Fetches diffs
2. Guardrails - Security scan
3. Diff Engine - Policy validation

**Result:** Automated MR comment with PASS/FAIL

---

## 🚀 **Quick Commands**

```bash
# Install (one-liner)
./INSTALL_PYTHON311.sh

# Test
python test_agents.py

# Run server
python run.py

# Test API
curl http://localhost:8000/health
```

---

**Need help?** See `QUICKSTART.md` or `FINAL_SUMMARY.md`

