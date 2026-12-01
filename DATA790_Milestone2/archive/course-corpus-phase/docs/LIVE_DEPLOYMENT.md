# Live deployment (Render)

**URL:** https://secure-rag-demo.onrender.com (free tier; the first request after idle can take 20 to 30 seconds while the instance wakes).

**What it is.** A Docker web service defined by [`render.yaml`](../../render.yaml) at the repository root (Docker runtime, `/health` check, auto-deploy from `main`). The page has a question box and five one-click example questions (answered, answered, personal data redacted, out of scope, attack blocked).

**Which mode it runs.** `render.yaml` configures the **real model** behind a daily cap (`DEMO_MODE=false`, `LLM_GUARD=true`, `DAILY_QUERY_CAP=100`). The API key is a secret that only the owner enters in the Render dashboard; it is declared with `sync: false` and is never in git. If the key is missing or the model gateway cannot be reached, `DEMO_FALLBACK=true` makes the site serve the **clearly labeled offline demo** instead of an error: the page shows a banner with the reason and `/ready` returns `"fallback": true`. Check `/ready` to see which mode is active (`"demo_mode": false` means the real model).

**What it is not (yet).**
- It is **one instance**. Render's free plan does not scale out, so there is **no auto-scaling**. `make scale-demo` shows manual scale-out locally; the Azure design (`infra/`) was never deployed.
- `/metrics`, `/dashboard` and `/docs` are open (`OPS_REQUIRE_AUTH=false`) so a reviewer can see them. They contain counters, not question text.

## Environment variables (Render dashboard, Environment tab)

| Variable | Value | Why |
|---|---|---|
| `DEMO_MODE` | `false` | use the real model (`true` forces the keyless demo) |
| `UNC_AI_API_KEY` | your key (secret; enter it yourself) | gateway access |
| `LLM_GUARD` | `true` | the configuration evaluated in the report (one extra model call per question) |
| `DEMO_FALLBACK` | `true` | serve the labeled offline demo instead of a 503 if the real model cannot start |
| `DAILY_QUERY_CAP` | `100` | global cap on real-model queries per UTC day; cache hits are free; HTTP 429 once reached |
| `RATE_LIMIT_PER_MIN` | `10` | per-client limit |
| `OPS_REQUIRE_AUTH` | `false`, or `true` plus `JWT_SECRET` (32+ random characters) | `true` keeps the dashboard data private; mint a token with `python -m app.issue_token --sub me --role staff` |

Save; Render redeploys. **Verify:** `/ready` shows `"demo_mode": false`, `"chat_model": "gpt-4o-mini"`, `"llm_guard": true`, `"fallback": false` and a `daily_usage` block; the page shows a green "Live model" badge and no demo banner; an example question gets a fluent answer, not one starting `(offline demo, extractive)`.

**Roll back in seconds:** set `DEMO_MODE=true` (the key can stay) or suspend the service. If the key may have leaked, rotate it at the gateway.

## Reading a failure
If `/ready` shows `not_ready` (fallback off) or `"fallback": true`, its reason names the cause: `UpstreamError: UNC_AI_API_KEY is not configured` (variable missing or misspelled), `UpstreamError: AuthenticationError` (key rejected), `UpstreamError: APIConnectionError` (gateway unreachable, or a key with a stray space, quote or newline), or another SDK error name. Render's logs show the same text. After fixing it, redeploy: the fallback does not retry on its own.

## Caveats
- **A public URL spends your quota.** Anyone who finds it can use your key up to the caps.
- **The daily cap is in memory.** It resets whenever the instance restarts (a redeploy, or waking from idle on the free tier), so the true daily maximum can exceed the setting.
- **Gateway reachability from Render is unverified** until the first successful real-model start.
- **Check the key's terms** with the instructor before publishing a service that uses it.
- Questions are sent to the UNC AI Gateway in real mode; the page's privacy notice says so, and redaction is best-effort.
