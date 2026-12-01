# Incident response runbook (untested; written for the prototype)

| Trigger (alert in `infra/main.bicep` / `ops/alerts.yml`) | First actions |
|---|---|
| **Injection-block spike** | Check `/metrics/summary` and logs for `outcome=blocked` reasons; if one source dominates, tighten `RATE_LIMIT_PER_MIN`; review whether any attack passed (answers with unexpected content) |
| **Auth-failure spike** | Rotate `JWT_SECRET` (redeploy; all tokens invalidate); check for leaked tokens; reduce token TTL |
| **Spend > $1/h or error-rate > 5%** | Lower `RATE_LIMIT_PER_MIN`, set `LLM_GUARD`/router appropriately, or scale `maxReplicas` down; check gateway status; re-run `deploy.yml` on last good commit |
| **Suspected data exposure** | Stop traffic (`az containerapp ingress disable`), preserve Log Analytics, rotate gateway and JWT keys, assess what the logs record (no raw prompts by design), notify the course instructor / data owner |

Severity: S1 confirmed leak of restricted content; S2 sustained abuse or outage; S3 isolated block/false-positive complaints. Roll back by redeploying a previous commit SHA. After resolution write a blameless postmortem: timeline, root cause, detection gap, new regression test (add the attack to `redteam/cases.py`). Owner: William McDonald (sole maintainer).

**Render (live demo).** To stop spend or abuse immediately, set `DEMO_MODE=true` in the service's Environment tab (the real model stops being called) or suspend the service. Rotate the gateway key if it may have leaked. A global daily cap (`DAILY_QUERY_CAP`) limits real-model queries per UTC day but resets on restart.
