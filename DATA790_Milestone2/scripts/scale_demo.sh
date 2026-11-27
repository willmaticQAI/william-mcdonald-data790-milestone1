#!/usr/bin/env bash
# Scripted local scale-out demo (needs Docker with compose). Run from DATA790_Milestone2/:
#   bash scripts/scale_demo.sh            # 3 replicas
#   REPLICAS=5 bash scripts/scale_demo.sh
set -uo pipefail
cd "$(dirname "$0")/.."
REPLICAS="${REPLICAS:-3}"
# Compose auto-loads a local .env (which may hold a real key). Force the keyless demo and a high
# rate limit so this walkthrough never spends money and is not throttled; override on purpose only.
export DEMO_MODE="${DEMO_MODE:-true}" RATE_LIMIT_PER_MIN="${RATE_LIMIT_PER_MIN:-1000}" LLM_GUARD="${LLM_GUARD:-false}"
F="docker-compose.scale.yml"
URL="http://127.0.0.1:8000"
DC="docker compose"; $DC version >/dev/null 2>&1 || DC="docker-compose"

tally() {  # tally N: send N distinct requests, print requests per replica and status codes
  local n="$1" i
  for i in $(seq 1 "$n"); do
    # vary top_k and the text so the per-replica cache does not hide the balancing
    curl -s -o /dev/null -D - -X POST "$URL/query" -H 'Content-Type: application/json' \
      -d "{\"question\":\"What does top-k mean in retrieval? case $i\",\"top_k\":$(( i % 8 + 1 ))}" \
      | tr -d '\r' | awk 'BEGIN{c="?";h="?"} /^HTTP/{c=$2} tolower($1)=="x-instance:"{h=$2} END{print h, c}'
  done | sort | uniq -c | sort -rn
}

echo "== starting $REPLICAS replicas behind nginx"
$DC -f "$F" up -d --build --scale app="$REPLICAS" || exit 1
for _ in $(seq 1 60); do
  [ "$(curl -s -o /dev/null -w '%{http_code}' "$URL/ready")" = "200" ] && break; sleep 2
done
echo "replicas running: $($DC -f "$F" ps --status running -q app | wc -l | tr -d ' ')"

echo; echo "== 1. 60 sequential requests: requests per replica (count, replica, HTTP status)"
tally 60

echo; echo "== 2. 120 concurrent requests (10 at a time)"
seq 1 120 | xargs -P 10 -I{} curl -s -o /dev/null -D - "$URL/health" \
  | tr -d '\r' | awk 'tolower($1)=="x-instance:"{print $2}' | sort | uniq -c | sort -rn

echo; echo "== 3. kill one replica; the service must keep answering"
VICTIM="$($DC -f "$F" ps -q app | head -1)"
docker stop "$VICTIM" >/dev/null && echo "stopped replica ${VICTIM:0:12}"
sleep 4   # let nginx's DNS cache (2 s) forget it
tally 30

echo; echo "== 4. scale back up to $REPLICAS while running"
$DC -f "$F" up -d --no-recreate --scale app="$REPLICAS" >/dev/null 2>&1
sleep 12
tally 30

echo; echo "== 5. rate limit is per replica: 10 requests/min each, $REPLICAS replicas, 60 requests from one client"
RATE_LIMIT_PER_MIN=10 $DC -f "$F" up -d --force-recreate --scale app="$REPLICAS" >/dev/null 2>&1
for _ in $(seq 1 40); do
  [ "$(curl -s -o /dev/null -w '%{http_code}' "$URL/ready")" = "200" ] && break; sleep 2
done
for i in $(seq 1 60); do
  curl -s -o /dev/null -w '%{http_code}\n' -X POST "$URL/query" -H 'Content-Type: application/json' \
    -d "{\"question\":\"What does top-k mean in retrieval? rl $i\"}"
done | sort | uniq -c
echo "   (accepted = limit x replicas, not the single configured limit)"

echo
echo "Note: each replica has its own cache and rate-limit counters, so a repeated question can miss"
echo "      on a different replica and the effective rate limit is multiplied by the replica count."
echo "Stop everything with: $DC -f $F down"
