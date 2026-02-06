#!/usr/bin/env bash
# Example curl commands to send sample events to ClawBigBrother.
# Ensure the API is running: make up or uvicorn clawbigbrother.main:app --reload

set -e
BASE="${BASE:-http://localhost:8000}"

echo "=== Health ==="
curl -s "${BASE}/health" | jq .

echo ""
echo "=== Ingest OpenClaw webhook ==="
curl -s -X POST "${BASE}/ingest/openclaw" \
  -H "Content-Type: application/json" \
  -d '{
    "actor": {"agent_id": "agent-1", "run_id": "run-1"},
    "action": {"type": "WEB_REQUEST", "verb": "GET", "target": "https://api.example.com/data"},
    "context": {"trace_id": "trace-1"}
  }' | jq .

echo ""
echo "=== Ingest proxy log ==="
curl -s -X POST "${BASE}/ingest/proxy" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://malware.example/bad",
    "method": "GET",
    "domain": "malware.example",
    "path": "/bad",
    "status": 200,
    "bytes": 1024,
    "actor_id": "agent-1"
  }' | jq .

echo ""
echo "=== Gate decision (proxy check) ==="
curl -s "${BASE}/gate/decision?actor_id=agent-1&url=https://api.safe.com/ok&method=GET" | jq .

echo ""
echo "=== Social post (allowed mock) ==="
curl -s -X POST "${BASE}/social/post" \
  -H "Content-Type: application/json" \
  -d '{"platform": "twitter", "text": "Hello world", "actor_id": "agent-1"}' | jq .

echo ""
echo "=== Social post (hold: contains password) ==="
curl -s -X POST "${BASE}/social/post" \
  -H "Content-Type: application/json" \
  -d '{"platform": "twitter", "text": "My password is secret123", "actor_id": "agent-1"}' | jq .

echo ""
echo "=== Review items ==="
curl -s "${BASE}/review/items?status=pending" | jq .

echo ""
echo "=== Reports latest ==="
curl -s "${BASE}/reports/latest" | jq .

echo ""
echo "=== UI dashboard (HTML) ==="
curl -s "${BASE}/ui" | head -20
