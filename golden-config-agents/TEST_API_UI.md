# 🌐 Testing the API UI (FastAPI Documentation)

## 📖 What "UI" Exists?

This is a **backend API system** - there's no traditional web UI. However, **FastAPI provides interactive API documentation** that acts as a UI for testing!

---

## 🚀 **Step 1: Start the Server**

```bash
cd "/Users/jayeshzambre/Downloads/AI Project/AI_Agents/golden-config-agents"
source venv/bin/activate
python run.py
```

**Wait for:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

---

## 🎯 **Step 2: Access the Interactive UI**

### **Swagger UI** (Recommended for Testing)

Open in your browser:
```
http://localhost:8000/docs
```

**What you'll see:**
- 📋 All API endpoints listed
- ▶️ "Try it out" buttons to test each endpoint
- 📝 Request/response examples
- 🔧 Interactive testing interface

**Screenshot-like view:**
```
┌─────────────────────────────────────────┐
│  Golden Config Multi-Agent Validation   │
├─────────────────────────────────────────┤
│                                         │
│  GET  /                                 │
│  GET  /health                          │
│  GET  /health/ready                    │
│                                         │
│  webhooks                               │
│  POST /webhooks/gitlab/mr              │
│  POST /webhooks/validate               │
│  GET  /webhooks/status/{run_id}        │
│                                         │
└─────────────────────────────────────────┘
```

### **ReDoc** (Alternative Documentation)

Open in your browser:
```
http://localhost:8000/redoc
```

**What you'll see:**
- 📚 Beautiful, readable API documentation
- 📊 Schema definitions
- 🔍 Search functionality
- 📖 Three-column layout (menu, content, examples)

---

## 🧪 **Step 3: Test Endpoints in Swagger UI**

### **Test 1: Health Check** (Simplest)

1. Click on `GET /health`
2. Click "Try it out"
3. Click "Execute"
4. See response:
   ```json
   {
     "status": "healthy",
     "timestamp": "..."
   }
   ```

### **Test 2: Readiness Check**

1. Click on `GET /health/ready`
2. Click "Try it out"
3. Click "Execute"
4. See response:
   ```json
   {
     "status": "ready",
     "components": {
       "output_manager": "ok",
       "gitlab_client": "ok",
       "agents": "ok"
     }
   }
   ```

### **Test 3: Manual Validation** (Main Feature)

1. Click on `POST /webhooks/validate`
2. Click "Try it out"
3. Fill in parameters:
   - `project_id`: `your-username/test-repo`
   - `mr_iid`: `1`
4. Click "Execute"
5. See response:
   ```json
   {
     "status": "accepted",
     "message": "Validation started for MR 1",
     "mr_iid": "1",
     "project_id": "your-username/test-repo"
   }
   ```

### **Test 4: Check Validation Status**

1. Click on `GET /webhooks/status/{run_id}`
2. Click "Try it out"
3. Enter `run_id`: `run_20240115_143022_123`
4. Click "Execute"
5. See validation status

---

## 🖥️ **Step 4: Test with cURL (Command Line)**

### **Health Check**
```bash
curl http://localhost:8000/health
```

### **Readiness Check**
```bash
curl http://localhost:8000/health/ready
```

### **Trigger Validation**
```bash
curl -X POST "http://localhost:8000/webhooks/validate?project_id=myorg/myrepo&mr_iid=123"
```

### **Check Status**
```bash
curl http://localhost:8000/webhooks/status/run_20240115_143022_123
```

### **Pretty Print with jq**
```bash
curl http://localhost:8000/health | jq .
curl http://localhost:8000/health/ready | jq .
```

---

## 🌐 **Step 5: Test with Postman/Insomnia (Optional)**

### **Import into Postman**

1. Open Postman
2. Import → Link
3. Enter: `http://localhost:8000/openapi.json`
4. FastAPI endpoints will be imported!

### **Test Endpoints**

Create requests for:
- GET `http://localhost:8000/health`
- POST `http://localhost:8000/webhooks/validate`
- GET `http://localhost:8000/webhooks/status/{run_id}`

---

## 📱 **Step 6: Test GitLab Webhook (Real Integration)**

### **Setup ngrok for Public URL**

```bash
# Install ngrok
brew install ngrok

# Start tunnel
ngrok http 8000
```

Copy the HTTPS URL (e.g., `https://abc123.ngrok.io`)

### **Configure GitLab Webhook**

1. Go to: GitLab Project → Settings → Webhooks
2. URL: `https://abc123.ngrok.io/webhooks/gitlab/mr`
3. Secret: (from .env)
4. Trigger: ✅ Merge request events
5. Click "Add webhook"

### **Test Webhook**

1. Click "Test" → "Merge request events"
2. Should see: 200 response
3. Check your terminal for logs:
   ```
   INFO | Received GitLab webhook: merge_request
   INFO | Background validation started for MR ...
   ```

### **Create Real MR**

1. Create MR in GitLab
2. Watch your terminal logs
3. After ~60-90 seconds, check the MR for a comment!

---

## 🎬 **Complete Testing Demo Script**

```bash
# Terminal 1: Start server
cd "/Users/jayeshzambre/Downloads/AI Project/AI_Agents/golden-config-agents"
source venv/bin/activate
python run.py

# Terminal 2: Test endpoints
cd "/Users/jayeshzambre/Downloads/AI Project/AI_Agents/golden-config-agents"
source venv/bin/activate

echo "Testing API endpoints..."

# 1. Health
echo "1. Health check:"
curl http://localhost:8000/health | jq .

# 2. Ready
echo ""
echo "2. Readiness:"
curl http://localhost:8000/health/ready | jq .

# 3. Root
echo ""
echo "3. Root:"
curl http://localhost:8000/ | jq .

# 4. Docs (open in browser)
echo ""
echo "4. Opening Swagger UI..."
open http://localhost:8000/docs

# 5. Trigger validation
echo ""
echo "5. Triggering test validation..."
curl -X POST "http://localhost:8000/webhooks/validate?project_id=test/repo&mr_iid=1" | jq .

# 6. Wait a bit
echo ""
echo "6. Waiting 5 seconds..."
sleep 5

# 7. Check status
echo ""
echo "7. Checking validation runs:"
ls -la config_data/runs/
```

---

## 📊 **Swagger UI Features**

When you open `http://localhost:8000/docs`:

### **1. Expandable Endpoints**
Click any endpoint to see:
- Parameters
- Request body schema
- Response schema
- Example values

### **2. Try It Out Button**
Test endpoints directly in the browser:
- No Postman needed!
- Fill in parameters
- Click Execute
- See real responses

### **3. Schemas Section**
See all Pydantic models:
- GitLabMREvent
- ValidationResult
- SecurityFinding
- PolicyViolation

### **4. Download OpenAPI Spec**
Download JSON spec for import to other tools

---

## 🎨 **What Each Endpoint Does**

| Endpoint | Method | UI Test | What It Does |
|----------|--------|---------|--------------|
| `/` | GET | Click → Execute | Shows API info |
| `/health` | GET | Click → Execute | Health check |
| `/health/ready` | GET | Click → Execute | Readiness check |
| `/webhooks/gitlab/mr` | POST | Send webhook JSON | Receives GitLab webhooks |
| `/webhooks/validate` | POST | Enter project_id & mr_iid | Manually trigger validation |
| `/webhooks/status/{run_id}` | GET | Enter run_id | Check validation status |

---

## 🧪 **Interactive Testing Flow**

### **Scenario: Test a Validation**

**1. Open Swagger UI:**
```
http://localhost:8000/docs
```

**2. Click on POST /webhooks/validate**

**3. Click "Try it out"**

**4. Fill in:**
```
project_id: myusername/test-repo
mr_iid: 1
```

**5. Click "Execute"**

**6. See Response:**
```json
{
  "status": "accepted",
  "message": "Validation started for MR 1",
  "mr_iid": "1"
}
```

**7. Wait 60-90 seconds**

**8. Check results in terminal or files:**
```bash
ls -la config_data/runs/
cat config_data/runs/run_*/diff_engine_output.json
```

---

## 📸 **Visual Testing Checklist**

Open these URLs in your browser while server is running:

- [ ] `http://localhost:8000` - API info
- [ ] `http://localhost:8000/docs` - Swagger UI (interactive)
- [ ] `http://localhost:8000/redoc` - ReDoc (documentation)
- [ ] `http://localhost:8000/health` - Health status
- [ ] `http://localhost:8000/health/ready` - Readiness status

---

## 🎯 **Quick UI Test Commands**

```bash
# Start server
cd "/Users/jayeshzambre/Downloads/AI Project/AI_Agents/golden-config-agents"
source venv/bin/activate
python run.py

# In another terminal or browser:
# 1. Open Swagger UI
open http://localhost:8000/docs

# 2. Test with cURL
curl http://localhost:8000/health

# 3. Test validation
curl -X POST "http://localhost:8000/webhooks/validate?project_id=test/repo&mr_iid=1"
```

---

## 🎉 **You Have:**

✅ **Interactive API Documentation** - Swagger UI at /docs  
✅ **Alternative Documentation** - ReDoc at /redoc  
✅ **Health Endpoints** - /health and /health/ready  
✅ **Webhook Endpoint** - /webhooks/gitlab/mr  
✅ **Manual Validation** - /webhooks/validate  
✅ **Status Checking** - /webhooks/status/{run_id}  

**No traditional UI needed - the API documentation IS your testing UI!** 🚀

---

**Start the server and open http://localhost:8000/docs to see it!**

