# ⚡ Quick Start - Golden Config Multi-Agent System

**Get up and running in 10 minutes!**

---

## 🚀 **3-Step Quick Start**

### **Step 1: Install** (2 minutes)

```bash
cd "/Users/jayeshzambre/Downloads/AI Project/AI_Agents/golden-config-agents"

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### **Step 2: Configure** (3 minutes)

```bash
# Copy environment template
cp env.example .env

# Edit .env file - set these required values:
# GITLAB_TOKEN=your_gitlab_token_here
# AWS credentials for Bedrock
```

**Get GitLab Token:**
- GitLab → Settings → Access Tokens
- Scopes: `api`, `read_repository`, `write_repository`

**AWS Credentials:**
```bash
aws configure  # Set your AWS credentials
```

### **Step 3: Run** (1 minute)

```bash
python run.py
```

**That's it!** Server is running on http://localhost:8000

---

## 🧪 **Test It** (5 minutes)

### **Health Check**

```bash
curl http://localhost:8000/health
```

Expected: `{"status": "healthy"}`

### **Manual Validation**

```bash
curl -X POST "http://localhost:8000/webhooks/validate?project_id=YOUR_PROJECT&mr_iid=YOUR_MR_NUMBER"
```

### **Check Results**

```bash
# Find latest run
ls -lt config_data/runs/ | head -2

# View verdict
cat config_data/runs/run_*/diff_engine_output.json | grep verdict
```

---

## 🔗 **Connect to GitLab** (2 minutes)

1. Go to: **GitLab Project → Settings → Webhooks**
2. Add webhook:
   - URL: `http://your-server:8000/webhooks/gitlab/mr`
   - Secret: (from .env)
   - Trigger: ✅ Merge request events
3. Click **Add webhook**
4. Test it!

---

## 📖 **API Documentation**

Once running, visit:
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

---

## 🎯 **What It Does**

```
Developer creates MR
    ↓
Webhook triggers validation
    ↓
Multi-agent pipeline:
  1. Config Collector → Fetches diffs
  2. Guardrails → Scans secrets/PII
  3. Diff Engine → Validates policies
    ↓
Supervisor posts comment to MR
    ↓
Developer sees PASS/FAIL + remediation
```

---

## 🎮 **Available Endpoints**

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/health` | GET | Health check |
| `/webhooks/gitlab/mr` | POST | GitLab webhook (auto) |
| `/webhooks/validate` | POST | Manual validation |
| `/webhooks/status/{run_id}` | GET | Check run status |

---

## 🐛 **Troubleshooting**

### **Import Error?**
```bash
# Ensure venv is activated
source venv/bin/activate
```

### **GitLab Error?**
```bash
# Test token
curl -H "PRIVATE-TOKEN: your_token" https://gitlab.com/api/v4/user
```

### **Bedrock Error?**
```bash
# Test AWS credentials
aws sts get-caller-identity

# Check Bedrock access
aws bedrock list-foundation-models --region us-east-1
```

---

## 📚 **Full Documentation**

For detailed information, see:

- **SETUP.md** - Complete setup guide
- **DEPLOYMENT.md** - Production deployment
- **FINAL_SUMMARY.md** - Complete system overview
- **README.md** - Project documentation

---

## ✅ **You're Ready!**

System is running and ready to validate GitLab config changes!

**Create a test MR and watch the AI agents validate it!** 🎉

---

For help: Check `TROUBLESHOOTING.md` or review session documentation.

