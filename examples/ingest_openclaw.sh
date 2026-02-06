#!/usr/bin/env bash
# Ingest a single OpenClaw-style event.
BASE="${BASE:-http://localhost:8000}"
curl -s -X POST "${BASE}/ingest/openclaw" \
  -H "Content-Type: application/json" \
  -d "$(cat <<'JSON'
{
  "event_id": "evt-demo-001",
  "actor": { "agent_id": "openclaw-1", "run_id": "run-abc", "user": "operator" },
  "action": {
    "type": "COMMAND_EXEC",
    "verb": "exec",
    "target": "/bin/bash",
    "params": { "cmd": "ls -la" }
  },
  "context": { "trace_id": "trace-001", "content_preview": "ls -la" }
}
JSON
)" | jq .
