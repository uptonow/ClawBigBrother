#!/usr/bin/env bash
# Egress proxy decision: check if request should be allowed.
BASE="${BASE:-http://localhost:8000}"
ACTOR_ID="${1:-agent-1}"
URL="${2:-https://api.safe.com/path}"
METHOD="${3:-GET}"
curl -s "${BASE}/gate/decision?actor_id=${ACTOR_ID}&url=${URL}&method=${METHOD}" | jq .
