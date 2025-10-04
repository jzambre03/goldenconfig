# Golden Config Multi-Agent Validation System

Validates GitLab config changes against Golden Config (main branch) using Strands multi-agent orchestration with Amazon Bedrock.

## 🎯 Purpose

- Validate every GitLab MR against Golden Config (single source of truth in main branch)
- Block risky changes automatically
- Generate remediation suggestions
- Detect production drift

## 🏗️ Architecture

```
GitLab Webhook → FastAPI → Supervisor Agent
                              ↓
                    Strands Graph Orchestration
                              ↓
         ┌──────────────┬────────────┬──────────────┐
         ↓              ↓            ↓              ↓
   Config Collector  Guardrails  Diff Engine   (Future)
   
   Each agent saves output to config_data/runs/
   Supervisor aggregates and posts MR comment
```

## 📁 Project Structure

```
golden-config-agents/
├── agents/
│   ├── supervisor/
│   │   └── supervisor.py              # Orchestrator (Claude Sonnet)
│   └── workers/
│       ├── config_collector.py        # Fetch diffs (Claude Haiku)
│       ├── guardrails.py              # Security scan (Claude Haiku)
│       └── diff_engine.py             # Policy validation (Claude Haiku)
│
├── config_data/                       # Agent outputs (NOT golden configs)
│   └── runs/                          # Each validation run
│
├── shared/
│   ├── gitlab_client.py               # GitLab API wrapper
│   ├── output_manager.py              # Agent output storage
│   ├── models.py                      # Pydantic models
│   └── utils.py                       # Utilities
│
├── orchestration/
│   └── workflow.py                    # Strands Graph definition
│
├── api/
│   ├── main.py                        # FastAPI app
│   └── webhooks.py                    # GitLab webhook endpoint
│
├── config/
│   └── settings.py                    # Configuration
│
└── tests/
    ├── test_agents.py
    └── test_api.py
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your settings:
# - GITLAB_URL and GITLAB_TOKEN
# - AWS credentials for Bedrock
```

### 3. Run the Server

```bash
python run.py
```

The API will start on `http://localhost:8000`

### 4. Configure GitLab Webhook

1. Go to your GitLab project → Settings → Webhooks
2. URL: `http://your-server:8000/webhooks/gitlab/mr`
3. Trigger: Merge request events
4. Secret Token: (optional but recommended)

## 🔄 How It Works

### Golden Config Source

Golden configurations are stored in **GitLab main branch** (single source of truth).

### Validation Flow

```
1. MR opened/updated
   ↓
2. GitLab webhook → FastAPI
   ↓
3. Supervisor creates validation run
   ↓
4. Config Collector Agent
   - Fetches MR diff (feature_branch vs main)
   - Saves to config_data/runs/{run_id}/collector_output.json
   ↓
5. Guardrails Agent
   - Reads collector output
   - Scans for secrets, PII, security issues
   - Saves to config_data/runs/{run_id}/guardrails_output.json
   ↓
6. Diff Engine Agent
   - Reads guardrails output
   - Fetches golden config from GitLab main branch
   - Validates against policies
   - Saves to config_data/runs/{run_id}/diff_engine_output.json
   ↓
7. Supervisor Agent
   - Reads all outputs
   - Makes PASS/FAIL decision
   - Posts comment on GitLab MR
```

## 🤖 Agents

### Supervisor Agent (Claude 3.5 Sonnet)
- Orchestrates workflow
- Coordinates worker agents
- Aggregates results
- Posts MR comments

### Config Collector Agent (Claude 3 Haiku)
- Fetches MR diffs from GitLab
- Parses YAML/JSON/HCL configs
- Structures data for validation

### Guardrails Agent (Claude 3 Haiku)
- Scans for secrets and PII
- Uses Bedrock Guardrails
- Sanitizes sensitive data

### Diff Engine Agent (Claude 3 Haiku)
- Loads golden config from GitLab main branch
- Compares against MR changes
- Validates with OPA policies
- Generates remediation patches

## 📊 Example MR Comment

```markdown
## 🔍 Golden Config Validation

**Status:** ❌ FAIL

### Summary
Found 3 violations against Golden Config from main branch

### Violations
1. **Critical**: Database password exposed in config
2. **High**: Missing required field `replicas`
3. **Medium**: Port differs from Golden (8080 vs 80)

### Remediation
Apply this patch to align with golden config:
[patch content]

---
*Validated by Golden Config Agent • Run ID: run_20240115_143022_mr456*
```

## 🔧 Configuration

See `.env.example` for all configuration options.

Key settings:
- `GITLAB_URL` - GitLab instance URL
- `GITLAB_TOKEN` - GitLab API token (with repo access)
- `BEDROCK_REGION` - AWS region for Bedrock
- `SUPERVISOR_MODEL_ID` - Model for supervisor (default: Claude 3.5 Sonnet)
- `WORKER_MODEL_ID` - Model for workers (default: Claude 3 Haiku)

## 🧪 Testing

```bash
# Run all tests
pytest tests/

# Run specific test
pytest tests/test_agents.py

# With coverage
pytest tests/ --cov=agents --cov=shared
```

## 📝 Development

### Adding a New Worker Agent

1. Create `agents/workers/new_agent.py`
2. Define tools with `@tool` decorator
3. Create agent with `create_new_agent()` function
4. Add to workflow in `orchestration/workflow.py`

### Agent File Structure

```python
# System prompt
SYSTEM_PROMPT = """..."""

# Agent-specific tools
@tool
def tool_name(...) -> dict:
    """Tool description."""
    pass

# Agent creation
def create_agent_name() -> Agent:
    return Agent(...)
```

## 🔐 Security

- GitLab token should have minimal required permissions (read repo, comment on MRs)
- AWS credentials for Bedrock should follow least privilege
- Secrets in configs are detected and redacted
- All outputs are logged to config_data/ for audit trail

## 📖 Documentation

- Architecture details: `docs/architecture.md` (coming soon)
- API reference: `docs/api_reference.md` (coming soon)
- Development guide: `docs/development.md` (coming soon)

## 🚧 Phase 1 Status

**Current:** Basic validation pipeline
- ✅ Config Collector
- ✅ Guardrails
- ✅ Diff Engine
- ✅ Supervisor orchestration

**Phase 2:** (Future)
- ⏳ Triage & Routing Agent
- ⏳ Learning AI Agent
- ⏳ Message bus for async processing
- ⏳ Advanced state management

## 🤝 Contributing

1. Create feature branch
2. Make changes
3. Add tests
4. Submit MR

## 📄 License

[Your License]

---

Built with [Strands](https://github.com/strands-agents/sdk-python) and [Amazon Bedrock](https://aws.amazon.com/bedrock/)

