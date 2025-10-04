# Config Data - Agent Output Storage

This directory stores intermediate outputs from each agent during validation runs.

## Purpose

**NOT for Golden Configs** - Golden configs are stored in GitLab (main branch)

**YES for Agent Outputs** - Each validation run creates a new directory with outputs from all agents

## Structure

```
config_data/
└── runs/
    └── run_{timestamp}_{mr_id}/
        ├── metadata.json           # Run metadata (MR ID, project, timestamp)
        ├── collector_output.json   # Config Collector Agent output
        ├── guardrails_output.json  # Guardrails Agent output
        └── diff_engine_output.json # Diff Engine Agent output
```

## Data Flow

1. **Config Collector** → Fetches diff from GitLab → Saves `collector_output.json`
2. **Guardrails** → Reads `collector_output.json` → Scans → Saves `guardrails_output.json`
3. **Diff Engine** → Reads `guardrails_output.json` + Fetches golden from GitLab → Validates → Saves `diff_engine_output.json`
4. **Supervisor** → Reads all outputs → Makes decision → Posts to GitLab

## Example Run Directory

```
runs/run_20240115_143022_mr456/
├── metadata.json
├── collector_output.json
├── guardrails_output.json
└── diff_engine_output.json
```

## Cleanup

Old runs can be cleaned up after a retention period (e.g., 7 days).

## Golden Config Source

Golden configurations are **fetched from GitLab main branch**, not stored locally.
This ensures single source of truth in Git.

