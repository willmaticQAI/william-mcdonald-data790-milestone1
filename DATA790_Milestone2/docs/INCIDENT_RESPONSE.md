# Incident response runbook (untested; written for the live Render service)

| Trigger (rules defined in `ops/alerts.yml`; not wired to a pager, so check `/dashboard` and `/ready` by hand) | First actions |
|---|---|
| **Injection-block spike** | Check `/metrics/summary` and logs for `outcome=blocked` reasons; if one source dominates, tighten `RATE_LIMIT_PER_MIN`; review whether any attack passed (answers with unexpected content) |
| **Auth-failure spike** | Rotate `JWT_SECRET` (redeploy; all tokens invalidate); check for leaked tokens; reduce token TTL |
| **Spend > $1/h or error-rate > 5%** | Lower `RATE_LIMIT_PER_MIN`, set `LLM_GUARD`/router appropriately, or suspend the service; check gateway status; redeploy the last good commit from the Render dashboard |
| **Suspected data exposure** | Stop traffic (suspend the service in the Render dashboard), save the Render logs, rotate the gateway key and `JWT_SECRET`, assess what the logs record (no raw prompts by design), notify the course instructor / data owner |

Severity: S1 confirmed leak of restricted content; S2 sustained abuse or outage; S3 isolated block/false-positive complaints. Roll back by redeploying a previous commit SHA. After resolution write a blameless postmortem: timeline, root cause, detection gap, new regression test (add the attack to `redteam/cases.py`). Owner: William McDonald (sole maintainer).

**Render (live service).** To stop spend or abuse immediately, remove the `UNC_AI_API_KEY` value or suspend the service in the Render dashboard (the service then reports not ready). Rotate the gateway key if it may have leaked, and update both the Render and GitHub secrets. The daily cap (`DAILY_QUERY_CAP`) limits model queries per UTC day but resets on restart.
