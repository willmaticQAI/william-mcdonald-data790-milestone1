# Cloud setup (Render + GitHub Actions)

**Live site:** https://secure-rag-demo.onrender.com. Defined by [`render.yaml`](../../render.yaml): Docker runtime, `/health` check, auto-deploy from `main`, free plan (one instance that sleeps when idle; the first request after idle takes 20 to 30 seconds; no automatic scaling, which this project does not require).

## Render environment (dashboard: service, Environment)

| Variable | Value | Why |
|---|---|---|
| `UNC_AI_API_KEY` | the account's gateway key (secret; entered by the owner in the dashboard, never in git or chat) | model gateway access |
| `LLM_GUARD` | `true` | extra model call that blocks paraphrased attacks |
| `CHUNK_STRATEGY` | `section` | chosen from the evaluation (`fixed`, `record`, `section`) |
| `RETRIEVAL_MODE` | `hybrid` | `hybrid`, `dense` or `bm25` |
| `DAILY_QUERY_CAP` | `100` | global model queries per UTC day (in memory; resets on restart) |
| `RATE_LIMIT_PER_MIN` | `10` | per client |
| `OPS_REQUIRE_AUTH` | `false`, or `true` plus `JWT_SECRET` (32+ random characters) | `true` keeps `/metrics` and the dashboard data private; mint an operator token with `python -m app.issue_token --sub me --role staff` |

`/ready` shows what is running: model names, `llm_guard`, `daily_usage`, versions. If the model cannot start, `/ready` returns 503 with a reason such as `UpstreamError: AuthenticationError` (key rejected), `UpstreamError: UNC_AI_API_KEY is not configured`, or `UpstreamError: APIConnectionError`.

## GitHub Actions

Add the model key once as a repository secret (the command asks for the value with hidden input):

```
gh secret set UNC_AI_API_KEY --repo willmaticQAI/william-mcdonald-data790-milestone1
```

| Workflow | Trigger | What it does |
|---|---|---|
| `CI` | every push and pull request | tests, keyword-search baseline, dependency audit, builds the image and checks it starts as non-root and answers `/health` |
| `Build index` | Actions tab, Run workflow | chunks and embeds the football data and commits `index/` so the service starts fast |
| `Evaluation` | Actions tab, Run workflow | retrieval comparison and end-to-end answer evaluation; results are an artifact named `evaluation-results`; the run fails if accuracy regresses more than 0.05 against `eval/baseline.json` (tested: pass in run 46747910834, fail in run 46750839824) |

## Alerting
`ops/alerts.yml` defines seven Prometheus alert rules on the exported metrics (model errors, server errors, block and auth-failure spikes, spend, latency, service down). They are **not wired**: the Render free service has no Prometheus or Alertmanager attached, so nothing pages anyone. To enable them, scrape `/metrics` with Prometheus or Grafana Cloud, load the file under `rule_files:` and route alerts to email or Slack.

## Caveats
- The daily cap and the rate limiter are per process; a restart resets the cap.
- Anyone with the URL can spend the daily quota; the cap and rate limit bound it.
- `/metrics`, `/dashboard` and `/docs` are open unless `OPS_REQUIRE_AUTH=true`; they contain counters, not question text.
- Check the key's terms with the instructor before publishing a service that uses it.

**Roll back:** redeploy a previous commit from the Render dashboard, or suspend the service. If the key may have leaked, rotate it at the gateway and update both the Render and GitHub secrets.
