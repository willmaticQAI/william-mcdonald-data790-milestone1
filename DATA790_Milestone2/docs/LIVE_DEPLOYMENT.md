# Live deployment (Render)

**URL:** https://secure-rag-demo.onrender.com (free tier; the first request after idle can take 20 to 30 seconds while the instance wakes).

**What it is.** A Docker web service defined by [`render.yaml`](../../render.yaml) at the repository root (Docker runtime, `/health` check, auto-deploy from `main`). Observed at the time of writing: it answers, `/ready` reports `demo_mode: true`, an injection attempt returns HTTP 400, and a client-supplied `role` returns 422.

**What it is not (yet).**
- By default it runs the **keyless offline demo**: no language model, extractive answers. The evaluated configuration (real model plus LLM guard) is not what runs there until the owner enables it (below).
- It is **one instance**. Render's free plan does not scale out, so there is **no auto-scaling**. The local `make scale-demo` shows manual scale-out; the Azure design (`infra/`) was never deployed.
- In demo mode `/metrics`, `/dashboard` and `/docs` are open (`OPS_REQUIRE_AUTH=false`) so a reviewer can see them. They contain counters, not question text.

## Switching the live service to the real model (owner only)

You enter the key yourself in the Render dashboard; it never goes in git, in `render.yaml` or in a chat. In the service's **Environment** tab set:

| Variable | Value | Why |
|---|---|---|
| `DEMO_MODE` | `false` | use the real model |
| `UNC_AI_API_KEY` | your key (Render stores it as a secret) | gateway access |
| `LLM_GUARD` | `true` | the configuration evaluated in the report (one extra model call per question) |
| `DAILY_QUERY_CAP` | e.g. `100` | global cap on real-model queries per UTC day; cache hits are free; answers HTTP 429 once reached |
| `RATE_LIMIT_PER_MIN` | e.g. `10` | per-client limit |
| `OPS_REQUIRE_AUTH` | `true` (and set `JWT_SECRET`, 32+ random characters) | keeps `/metrics` and the dashboard data private; mint an operator token with `python -m app.issue_token --sub me --role staff` |

Save; Render redeploys. **Verify:** open `/ready` and expect `"demo_mode": false`, `"chat_model": "gpt-4o-mini"`, `"llm_guard": true` and a `daily_usage` block; ask a question and confirm the answer is no longer prefixed `(offline demo, extractive)`; try an injection and a paraphrased attack.

**Roll back in seconds:** set `DEMO_MODE=true` (the key can stay) or suspend the service. If the key may have leaked, rotate it at the gateway.

## Caveats to know before enabling it
- **A public URL spends your quota.** Anyone who finds it can use your key up to the caps.
- **The daily cap is in memory.** It resets whenever the instance restarts (a redeploy, or waking from idle on the free tier), so the true daily maximum can exceed the setting.
- **If `/ready` shows `not_ready`, its `reason` names the cause:** `UpstreamError: UNC_AI_API_KEY is not configured` (variable missing or misspelled), `UpstreamError: AuthenticationError` (key rejected), `UpstreamError: APIConnectionError` (cannot reach the gateway, or a key with a stray space, quote or newline), or another SDK error name. Render's logs show the same text.
- **Gateway reachability from Render is unverified.** If the UNC gateway refuses calls from Render, `/ready` and `/query` return 503 while `/health` stays green, so the site looks up but cannot answer. Set `DEMO_MODE=true` to recover.
- **Check the key's terms** with the instructor before publishing a service that uses it.
- Questions are sent to the UNC AI Gateway in real mode; the page's privacy notice says so, and redaction is best-effort.
