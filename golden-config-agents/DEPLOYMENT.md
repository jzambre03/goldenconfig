# 🚀 Deployment Guide - Golden Config Multi-Agent System

## 📋 Prerequisites

- Python 3.10+
- GitLab account with API access
- AWS account with Bedrock access (Claude models)
- Server/VM for hosting (or local for testing)

---

## 🔧 Installation

### 1. Clone/Setup Project

```bash
cd "/Users/jayeshzambre/Downloads/AI Project/AI Agents/golden-config-agents"
```

### 2. Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

## ⚙️ Configuration

### 1. Environment Variables

```bash
# Copy template
cp env.example .env

# Edit .env
nano .env
```

**Required Variables:**

```bash
# GitLab
GITLAB_URL=https://gitlab.com  # or your GitLab instance
GITLAB_TOKEN=glpat-your_token_here
GITLAB_WEBHOOK_SECRET=your_webhook_secret_here  # Optional but recommended

# AWS (for Bedrock)
AWS_REGION=us-east-1
AWS_PROFILE=default

# Bedrock
BEDROCK_REGION=us-east-1
SUPERVISOR_MODEL_ID=anthropic.claude-3-5-sonnet-20240307-v1:0
WORKER_MODEL_ID=anthropic.claude-3-haiku-20240307-v1:0

# API
API_HOST=0.0.0.0
API_PORT=8000

# Storage
CONFIG_DATA_PATH=config_data

# Logging
LOG_LEVEL=INFO
```

### 2. GitLab Personal Access Token

Create in GitLab:
1. Go to: Settings → Access Tokens
2. Name: `golden-config-validation`
3. Scopes:
   - ✅ `api` (read/write repository, MRs)
   - ✅ `read_repository`
   - ✅ `write_repository`
4. Copy token to `.env`

### 3. AWS Credentials

```bash
# Option A: AWS CLI
aws configure --profile default

# Option B: Environment variables in .env
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
```

### 4. Bedrock Model Access

1. Go to AWS Console → Bedrock → Model access
2. Request access to:
   - ✅ Claude 3.5 Sonnet
   - ✅ Claude 3 Haiku
3. Wait for approval (usually instant)

---

## 🚀 Running the Server

### Local Development

```bash
# Activate virtual environment
source venv/bin/activate

# Run server with auto-reload
python run.py
```

Server starts on: `http://localhost:8000`

### Production

```bash
# Using uvicorn directly
uvicorn api.main:app --host 0.0.0.0 --port 8000 --workers 4

# Or using gunicorn + uvicorn
gunicorn api.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

---

## 🔗 GitLab Webhook Configuration

### 1. Navigate to GitLab Project

Go to: **Settings → Webhooks**

### 2. Add Webhook

```
URL: http://your-server:8000/webhooks/gitlab/mr
Secret Token: (same as GITLAB_WEBHOOK_SECRET in .env)

Trigger: 
✅ Merge request events

SSL verification: ✅ Enable (recommended)
```

### 3. Test Webhook

Click "Test" → "Merge request events"

Should see:
```json
{
  "status": "accepted",
  "message": "Validation started for MR xxx"
}
```

---

## 🧪 Testing

### 1. Health Check

```bash
curl http://localhost:8000/health
```

Expected:
```json
{
  "status": "healthy",
  "timestamp": "..."
}
```

### 2. Readiness Check

```bash
curl http://localhost:8000/health/ready
```

Expected:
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

### 3. Manual Validation

```bash
curl -X POST "http://localhost:8000/webhooks/validate?project_id=myorg/myrepo&mr_iid=123"
```

Expected:
```json
{
  "status": "accepted",
  "message": "Validation started for MR 123",
  "mr_iid": "123"
}
```

### 4. Check Status

```bash
curl http://localhost:8000/webhooks/status/run_20240115_143022_123
```

---

## 🐳 Docker Deployment

### 1. Create Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Create config_data directory
RUN mkdir -p config_data/runs

# Environment
ENV PYTHONUNBUFFERED=1

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 2. Create docker-compose.yml

```yaml
version: '3.8'

services:
  golden-config-api:
    build: .
    ports:
      - "8000:8000"
    env_file:
      - .env
    volumes:
      - ./config_data:/app/config_data
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
```

### 3. Build and Run

```bash
# Build
docker-compose build

# Run
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

---

## ☸️ Kubernetes Deployment

### 1. Create Deployment

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: golden-config-agents
spec:
  replicas: 2
  selector:
    matchLabels:
      app: golden-config-agents
  template:
    metadata:
      labels:
        app: golden-config-agents
    spec:
      containers:
      - name: api
        image: your-registry/golden-config-agents:latest
        ports:
        - containerPort: 8000
        env:
        - name: API_HOST
          value: "0.0.0.0"
        - name: API_PORT
          value: "8000"
        envFrom:
        - secretRef:
            name: golden-config-secrets
        volumeMounts:
        - name: config-data
          mountPath: /app/config_data
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "2000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /health/ready
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 10
      volumes:
      - name: config-data
        persistentVolumeClaim:
          claimName: config-data-pvc
```

### 2. Create Service

```yaml
# k8s/service.yaml
apiVersion: v1
kind: Service
metadata:
  name: golden-config-agents
spec:
  selector:
    app: golden-config-agents
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: LoadBalancer
```

### 3. Create Secrets

```yaml
# k8s/secrets.yaml
apiVersion: v1
kind: Secret
metadata:
  name: golden-config-secrets
type: Opaque
stringData:
  GITLAB_URL: "https://gitlab.com"
  GITLAB_TOKEN: "glpat-your_token"
  GITLAB_WEBHOOK_SECRET: "your_secret"
  AWS_REGION: "us-east-1"
  BEDROCK_REGION: "us-east-1"
```

### 4. Deploy

```bash
# Create secrets
kubectl apply -f k8s/secrets.yaml

# Deploy application
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml

# Check status
kubectl get pods
kubectl logs -f deployment/golden-config-agents

# Get service URL
kubectl get service golden-config-agents
```

---

## 📊 Monitoring

### Logs

```bash
# View logs
tail -f logs/application.log

# Docker
docker-compose logs -f

# Kubernetes
kubectl logs -f deployment/golden-config-agents
```

### Metrics

```bash
# Check validation runs
ls -la config_data/runs/

# Count recent validations
find config_data/runs -type d -mtime -1 | wc -l

# Check for failures
grep "FAIL" config_data/runs/*/diff_engine_output.json
```

---

## 🔐 Security Best Practices

### 1. GitLab Token

- Use minimal permissions (read repo, comment on MRs)
- Rotate regularly
- Store in secrets manager (K8s secrets, AWS Secrets Manager)
- Never commit to Git

### 2. Webhook Secret

- Use strong random secret
- Verify on all webhook requests
- Rotate periodically

### 3. AWS Credentials

- Use IAM roles (for EC2/ECS/EKS)
- Or use least-privilege IAM user
- Enable MFA
- Audit CloudTrail logs

### 4. Network Security

- Use HTTPS (TLS certificates)
- Firewall rules (allow only GitLab IP ranges)
- VPC for AWS resources
- Rate limiting on API endpoints

---

## 🐛 Troubleshooting

### Issue: Validation not triggered

**Check:**
```bash
# 1. Webhook configured in GitLab?
# 2. Server reachable from GitLab?
curl http://your-server:8000/health

# 3. Check logs
tail -f logs/application.log
```

### Issue: Agent timeout

**Solution:**
Increase timeouts in `.env`:
```bash
AGENT_TIMEOUT=180  # 3 minutes per agent
VALIDATION_TIMEOUT=900  # 15 minutes total
```

### Issue: GitLab API errors

**Check:**
```bash
# Test GitLab token
curl -H "PRIVATE-TOKEN: your_token" https://gitlab.com/api/v4/user

# Check token permissions
```

### Issue: Bedrock errors

**Check:**
```bash
# Test AWS credentials
aws sts get-caller-identity

# Test Bedrock access
aws bedrock list-foundation-models --region us-east-1

# Verify model access
aws bedrock get-foundation-model --model-identifier anthropic.claude-3-haiku-20240307-v1:0 --region us-east-1
```

---

## 📈 Scaling

### Horizontal Scaling

```yaml
# k8s/deployment.yaml
spec:
  replicas: 5  # Increase replicas
```

### Resource Tuning

```yaml
resources:
  requests:
    memory: "1Gi"    # Increase for larger MRs
    cpu: "1000m"
  limits:
    memory: "4Gi"
    cpu: "4000m"
```

### Caching (Future Enhancement)

- Cache GitLab responses
- Cache Golden Configs
- Shared validation results

---

## 🔄 Maintenance

### Cleanup Old Runs

```python
from shared.output_manager import OutputManager

mgr = OutputManager()
deleted = mgr.cleanup_old_runs(days=7)
print(f"Deleted {deleted} old runs")
```

### Cron Job

```bash
# Add to crontab
0 2 * * * cd /path/to/golden-config-agents && python -c "from shared.output_manager import OutputManager; OutputManager().cleanup_old_runs(7)"
```

---

## 📊 Monitoring Dashboard (Future)

Potential metrics to track:
- Validations per day
- PASS/FAIL ratio
- Average execution time
- Most common violations
- Security findings trends

---

## 🔄 Update Procedure

```bash
# 1. Pull latest code
git pull origin main

# 2. Activate venv
source venv/bin/activate

# 3. Update dependencies
pip install -r requirements.txt --upgrade

# 4. Run tests
pytest tests/

# 5. Restart server
# Docker
docker-compose restart

# Kubernetes
kubectl rollout restart deployment/golden-config-agents

# Manual
# Stop server, then:
python run.py
```

---

## 📖 API Documentation

Once running, visit:
- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

---

## 🎯 Production Checklist

- [ ] Environment variables configured
- [ ] GitLab token with correct permissions
- [ ] AWS credentials configured
- [ ] Bedrock model access granted
- [ ] Webhook secret configured
- [ ] GitLab webhook added to projects
- [ ] Server accessible from GitLab
- [ ] HTTPS/TLS configured
- [ ] Firewall rules configured
- [ ] Monitoring set up
- [ ] Log rotation configured
- [ ] Backup strategy for config_data
- [ ] Disaster recovery plan
- [ ] Documentation updated

---

## 📞 Support

**Logs Location:**
- Application: `logs/application.log`
- Validation runs: `config_data/runs/*/`

**Common Commands:**
```bash
# View recent runs
ls -lt config_data/runs/ | head -10

# Check last validation
cat config_data/runs/$(ls -t config_data/runs/ | head -1)/diff_engine_output.json

# Restart server
docker-compose restart  # or kubectl rollout restart
```

---

Ready to deploy! 🚀

