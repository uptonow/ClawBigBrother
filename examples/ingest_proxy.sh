#!/usr/bin/env bash
# Ingest a proxy log entry.
BASE="${BASE:-http://localhost:8000}"
curl -s -X POST "${BASE}/ingest/proxy" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://api.example.com/v1/data",
    "method": "GET",
    "domain": "api.example.com",
    "path": "/v1/data",
    "status": 200,
    "bytes": 512,
    "actor_id": "agent-1",
    "run_id": "run-1"
  }' | jq .
