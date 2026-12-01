# Deployment: Azure Container Apps, CI/CD, monitoring

> **Where it actually runs.** Locally (`docker compose up --build`, `make demo`, `make scale-demo`) and live on Render's free tier (https://secure-rag-demo.onrender.com; see [`LIVE_DEPLOYMENT.md`](LIVE_DEPLOYMENT.md)). Everything below is the optional **Azure** design: authored and validated locally, **never deployed**.

> **Validation status (2026-11-22).**
> - **Verified locally:** `bicep build` compiles `infra/main.bicep` with no errors or warnings; `actionlint` passes both workflows; `hadolint` passes the Dockerfile; the image **builds and runs** (non-root uid 10001, Docker healthcheck healthy, `/ready` 503 without a key, 200 with a key, injection and paraphrase attacks return 400, `/metrics` returns 403 to anonymous callers, persistent Chroma volume + audit log are writable and the index is reused after restart, no secrets in logs).
> - **Not verified:** no Azure subscription was used. `az deployment group what-if`/create, role-assignment propagation, Container Apps probes and autoscaling, alert rules, OIDC login and the GitHub Actions runs themselves have **not** been exercised. Run `what-if` before the first deploy; prices below are estimates.

## Architecture

```mermaid
flowchart LR
  U[User / grader] -->|HTTPS| I[Container Apps ingress]
  I --> A1[Replica 1<br/>FastAPI + gateway + Chroma]
  I --> A2[Replica 2..N<br/>autoscaled on concurrent requests]
  A1 & A2 -->|embeddings + chat| G[UNC AI Gateway<br/>Azure OpenAI]
  A1 & A2 -->|JSON logs| L[(Log Analytics)]
  L --> AL[Scheduled-query alerts] --> E[Email action group]
  GH[GitHub Actions<br/>OIDC, no stored Azure creds] -->|az acr build| R[(ACR)]
  R -->|AcrPull via managed identity| I
  GH -->|bicep deploy + smoke tests| I
```

| Concern | Implementation |
|---|---|
| Compute / autoscaling | Container Apps, single-revision mode, 0.5 vCPU / 1 GiB, **1-5 replicas**, HTTP rule: scale out at 20 concurrent requests per replica |
| Health | Startup + liveness on `/health`, readiness on `/ready` (index built). A revision that fails probes never replaces the healthy one |
| Image supply chain | Built in ACR from the commit, tagged with the SHA, pulled with a user-assigned managed identity (no registry password); runs as non-root |
| Secrets | `UNC_AI_API_KEY`, `JWT_SECRET` are Container Apps secrets, supplied from GitHub secrets at deploy time (upgrade path: Key Vault references) |
| Auth | Public demo: anonymous = `public` role, rate-limited; `/metrics*` need a `staff` JWT (`OPS_REQUIRE_AUTH=true`) |
| State | None shared: each replica builds its small in-memory index at startup, so scaling needs no shared store. Rate limits and the cache are **per replica** |
| Observability | `/metrics` (Prometheus), `/metrics/summary` + `/dashboard`, JSON logs to Log Analytics |
| Alerts | Log-based rules for error rate >5%, injection-block spike, auth-failure spike, spend >$1/h (`infra/main.bicep`; Prometheus equivalents in `ops/alerts.yml`) |
| IaC | `infra/main.bicep`, deployed in two passes (infra, then app after the image exists) |

## One-time setup

```bash
# 1. Resource group
az group create -n rg-data790-rag -l eastus

# 2. GitHub -> Azure trust via OIDC (no client secret). Replace <APP_ID>, <SUB_ID>.
az ad app create --display-name data790-rag-deployer          # note appId
az ad sp create --id <APP_ID>
az ad app federated-credential create --id <APP_ID> --parameters '{
  "name": "github-production",
  "issuer": "https://token.actions.githubusercontent.com",
  "subject": "repo:willmaticQAI/william-mcdonald-data790-milestone1:environment:production",
  "audiences": ["api://AzureADTokenExchange"]}'
# Contributor to create resources; User Access Administrator because the template assigns AcrPull.
az role assignment create --assignee <APP_ID> --role Contributor \
  --scope /subscriptions/<SUB_ID>/resourceGroups/rg-data790-rag
az role assignment create --assignee <APP_ID> --role "User Access Administrator" \
  --scope /subscriptions/<SUB_ID>/resourceGroups/rg-data790-rag
```

In the GitHub repo: create environment **production** (add yourself as a required reviewer for manual approval), then set

| Kind | Name | Value |
|---|---|---|
| secret | `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` | from the steps above |
| secret | `UNC_AI_API_KEY` | your gateway key |
| secret | `JWT_SECRET` | `openssl rand -hex 32` |
| secret | `ALERT_EMAIL` | where alerts go (optional) |
| variable | `AZURE_RESOURCE_GROUP` | `rg-data790-rag` |

Check whether the UNC gateway accepts calls from Azure-hosted workloads before relying on the live deployment; if it is network-restricted, point `UNC_AI_BASE_URL` at an Azure OpenAI resource instead.

Pushing to `main` (or running the workflow manually) then: runs tests, deploys infra, builds the image in ACR, deploys the revision, and smoke-tests it (ready, injection blocked, metrics not public).

Mint an operator token for the dashboard/metrics: `JWT_SECRET=... python -m app.issue_token --sub me --role staff --ttl 3600`.

## Operations

- **Rollback:** `az containerapp revision list -n d790rag-api -g rg-data790-rag`, then re-run the deploy workflow on a previous commit (image tags are commit SHAs).
- **Logs:** Log Analytics, e.g. `ContainerAppConsoleLogs_CL | extend j=parse_json(Log_s) | where j.msg=="query" | summarize count() by tostring(j.outcome)`.
- **Teardown (stops all charges):** `az group delete -n rg-data790-rag`.

## Cost projection (estimates)

Model spend uses the **measured** live cost of $0.0000618/query (gpt-4o-mini, no cache, no guard; `reports/benchmarks/baseline.json`). The deployed config enables the semantic guard (one extra, shorter call per query; its cost was **not benchmarked**), so treat model costs as a lower bound, plausibly up to ~2x.

| Monthly queries | Model cost, measured baseline | With 30% cache hits (assumed rate) |
|---|---:|---:|
| 10,000 | ~$0.62 | ~$0.43 |
| 100,000 | ~$6.18 | ~$4.33 |

Azure infrastructure (approximate list prices, not queried live): Container Apps with one mostly-idle 0.5 vCPU / 1 GiB replica roughly $10-15/month (up to ~$40 if continuously busy; `minReplicas=0` makes idle cost ~$0 at the price of a cold start that re-embeds the corpus), ACR Basic ~$5/month, Log Analytics ~$0 at this volume (within the free ingestion allowance). **Infrastructure dominates at this scale; plan on roughly $15-25/month while the app stays deployed.** Delete the resource group when not demoing.

## Known limitations

- Not yet deployed or validated end to end (see status note).
- Rate limiting and caching are per replica; use a shared store (Redis / API Management) for global limits.
- Static `JWT_SECRET` HS256 tokens are an operator-minted placeholder for institutional SSO (e.g. Entra ID).
- No private networking, WAF, or Key Vault; reasonable next hardening steps for real data.
