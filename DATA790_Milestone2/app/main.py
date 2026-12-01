"""FastAPI application: /query, /health, /ready, minimal UI."""
from __future__ import annotations

import logging
import socket
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from .auth import Principal, resolve_principal
from .ratelimit import SlidingWindowLimiter
from .usage import DailyCap
from .config import Settings
from dataclasses import replace

from .demo_llm import OfflineDemoLLM
from .llm import LLMClient, OpenAICompatibleLLM, UpstreamError
from .logging_config import configure_logging
from .metrics import Metrics
from .rag import PROMPT_VERSION, BlockedInput, RAGService
from .version import APP_VERSION

log = logging.getLogger("app")
STATIC_DIR = Path(__file__).parent / "static"
MAX_BODY_BYTES = 16_384
INSTANCE = socket.gethostname()


class QueryRequest(BaseModel):
    # forbid: a client-supplied "role" or other unknown field is rejected (422),
    # so identity can never be injected through the body.
    model_config = ConfigDict(extra="forbid")
    question: str = Field(..., min_length=1, max_length=4000)
    top_k: int | None = Field(None, ge=1, le=8)


class SourceRef(BaseModel):
    chunk_id: str
    section: str


class QueryResponse(BaseModel):
    request_id: str
    answer: str
    sources: list[SourceRef]
    support: str
    pii_redacted_types: list[str]
    cache_hit: bool
    model: str
    cost_usd: float
    prompt_version: str
    retrieval_latency_ms: float
    generation_latency_ms: float
    total_latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


def create_app(settings: Settings | None = None, llm: LLMClient | None = None,
               sections: list[dict] | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    if settings.demo_mode:  # keyless offline demo: no guard call, no real model names
        settings = replace(settings, llm_guard=False, chat_model="offline-demo",
                           embed_model="offline-hash", chat_model_large="", router_enabled=False)
    limiter = SlidingWindowLimiter(settings.rate_limit_per_min)
    daily = DailyCap(0 if settings.demo_mode else settings.daily_query_cap)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        configure_logging()
        app.state.init_error = None
        app.state.fallback_reason = None
        app.state.live_settings = settings   # settings actually in effect (differs after a fallback)
        corpus_version = "none"
        try:
            app.state.rag = RAGService(settings, llm or (OfflineDemoLLM() if settings.demo_mode
                                                      else OpenAICompatibleLLM(settings)))
            n = app.state.rag.build_index(sections)
            corpus_version = app.state.rag.corpus_version
            log.info("index ready", extra={"fields": {"chunks": n, "corpus_version": corpus_version}})
        except Exception as exc:  # noqa: BLE001 - stay up so /health works; /ready reports
            app.state.rag = None
            detail = type(exc).__name__
            if isinstance(exc, UpstreamError) and str(exc):
                # Our own message or the SDK exception CLASS NAME (e.g. AuthenticationError,
                # APIConnectionError): never request content, URLs or secrets.
                detail += f": {exc}"
            app.state.init_error = detail
            log.error("startup failed", extra={"fields": {"error": detail}})
            if settings.demo_fallback and not settings.demo_mode:
                # Keep the public site useful: serve the labeled offline demo instead of 503.
                # Recovery needs a restart/redeploy once the real model works again.
                try:
                    fb = replace(settings, demo_mode=True, llm_guard=False, chat_model="offline-demo",
                                 embed_model="offline-hash", chat_model_large="", router_enabled=False)
                    fb_rag = RAGService(fb, OfflineDemoLLM())
                    fb_rag.build_index(sections)
                    app.state.rag, app.state.live_settings = fb_rag, fb
                    app.state.fallback_reason = detail
                    corpus_version = fb_rag.corpus_version
                    log.error("falling back to offline demo", extra={"fields": {"reason": detail}})
                except Exception as fb_exc:  # noqa: BLE001
                    log.error("fallback failed", extra={"fields": {"error": type(fb_exc).__name__}})
        eff = app.state.live_settings
        app.state.metrics = Metrics({
            "app_version": APP_VERSION, "git_sha": eff.git_sha,
            "prompt_version": PROMPT_VERSION, "corpus_version": corpus_version,
            "chat_model": eff.chat_model, "embed_model": eff.embed_model})
        yield

    app = FastAPI(title="DATA 790 Secure RAG", version=APP_VERSION, lifespan=lifespan)
    app.state.settings = settings

    @app.middleware("http")
    async def guard(request: Request, call_next):
        declared = request.headers.get("content-length")
        if declared and declared.isdigit() and int(declared) > MAX_BODY_BYTES:
            return JSONResponse({"detail": "payload_too_large"}, status_code=413)
        response = await call_next(request)
        response.headers["X-Instance"] = INSTANCE  # which replica answered (scale-out demo)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self'; script-src 'self'; frame-ancestors 'none'")
        return response

    def principal_dep(request: Request, authorization: str | None = Header(default=None),
                      x_api_key: str | None = Header(default=None)) -> Principal:
        ip = request.client.host if request.client else "unknown"
        try:
            principal = resolve_principal(settings, authorization, x_api_key, ip)
        except HTTPException:
            # Failed credentials count against the caller's IP (brute-force throttle).
            request.app.state.metrics.record("unauthorized", 0.0)
            log.warning("auth_failure", extra={"fields": {"outcome": "unauthorized"}})
            allowed, retry = limiter.check(f"authfail:{ip}")
            if not allowed:
                raise HTTPException(429, "rate_limited", headers={"Retry-After": str(retry)})
            raise
        allowed, retry = limiter.check(principal.identity)
        if not allowed:
            request.app.state.metrics.record("rate_limited", 0.0)
            log.warning("rate_limited", extra={"fields": {"outcome": "rate_limited"}})
            raise HTTPException(429, "rate_limited", headers={"Retry-After": str(retry)})
        return principal

    @app.get("/health")
    def health():
        """Liveness: process is up (does not check the model gateway)."""
        return {"status": "ok"}

    @app.get("/ready")
    def ready(request: Request):
        """Readiness: index built and service able to answer."""
        rag = request.app.state.rag
        if rag is None or not rag.ready:
            return JSONResponse({"status": "not_ready",
                                 "reason": request.app.state.init_error or "starting"},
                                status_code=503)
        eff = request.app.state.live_settings
        return {"status": "ready", "chunks": rag.chunk_count,
                "chat_model": eff.chat_model, "embed_model": eff.embed_model,
                "chunk_strategy": eff.chunk_strategy,
                "versions": request.app.state.metrics.build_info,
                "router_enabled": eff.router_enabled and bool(eff.chat_model_large),
                "cache_enabled": eff.cache_enabled, "llm_guard": eff.llm_guard, "demo_mode": eff.demo_mode,
                "fallback": request.app.state.fallback_reason is not None,
                "fallback_reason": request.app.state.fallback_reason,
                "daily_usage": (DailyCap(0).snapshot() if eff.demo_mode else daily.snapshot()),
                "security_events": rag.security_counters()}

    @app.post("/query", response_model=QueryResponse)
    def query(body: QueryRequest, request: Request, principal: Principal = Depends(principal_dep)):
        actor = principal.actor
        rag: RAGService | None = request.app.state.rag
        if rag is None or not rag.ready:
            raise HTTPException(503, "service_not_ready")
        metrics: Metrics = request.app.state.metrics
        counts_toward_cap = not request.app.state.live_settings.demo_mode  # demo answers cost nothing
        if counts_toward_cap and not daily.available():
            metrics.record("rate_limited", 0.0)
            raise HTTPException(429, {"error": "daily_limit_reached"},
                                headers={"Retry-After": "3600"})
        request_id = uuid.uuid4().hex[:12]
        start = time.perf_counter()

        def emit(outcome: str, **fields) -> None:
            log.info("query", extra={"fields": {"request_id": request_id, "role": actor.role,
                                                "outcome": outcome, "prompt_version": PROMPT_VERSION,
                                                "app_version": APP_VERSION, **fields}})

        try:
            result = rag.ask(body.question, actor, body.top_k)
        except BlockedInput as blocked:
            # Reason codes are rule categories, never echoed user text.
            ms = (time.perf_counter() - start) * 1000
            category = blocked.reason.split(":")[0]
            metrics.record("blocked", ms / 1000, block_category=category)
            emit("blocked", reason=blocked.reason, latency_ms=round(ms))
            raise HTTPException(400, {"error": "blocked_by_security_policy",
                                      "reason": blocked.reason, "request_id": request_id})
        except UpstreamError as exc:
            metrics.record("upstream_error", time.perf_counter() - start)
            emit("upstream_error", error=str(exc))
            raise HTTPException(502, {"error": "model_gateway_unavailable",
                                      "request_id": request_id})
        total_s = time.perf_counter() - start
        usage = result.pop("usage")
        pt = sum(u["prompt_tokens"] for u in usage)
        ct = sum(u["completion_tokens"] for u in usage)
        cost = sum(u["cost_usd"] for u in usage)
        metrics.record("ok", total_s, usage=usage, cache_hit=result["cache_hit"], cost_usd=cost)
        if counts_toward_cap and not result["cache_hit"]:
            daily.record()
        emit("ok", support=result["support"], cache_hit=result["cache_hit"], model=result["model"],
             prompt_tokens=pt, completion_tokens=ct, cost_usd=round(cost, 8),
             latency_ms=round(total_s * 1000), pii_types=result["pii_redacted_types"])
        return QueryResponse(request_id=request_id, total_latency_ms=total_s * 1000,
                             prompt_tokens=pt, completion_tokens=ct, total_tokens=pt + ct,
                             cost_usd=cost, prompt_version=PROMPT_VERSION, **result)

    def operator_dep(request: Request, authorization: str | None = Header(default=None),
                     x_api_key: str | None = Header(default=None)) -> None:
        """Metrics/dashboards: open in local dev; `staff` role when REQUIRE_AUTH is on."""
        if not settings.ops_protected:
            return
        ip = request.client.host if request.client else "unknown"
        principal = resolve_principal(settings, authorization, x_api_key, ip)
        if principal.actor.role != "staff":
            raise HTTPException(403, "operators_only")

    @app.get("/metrics", dependencies=[Depends(operator_dep)], include_in_schema=False)
    def prometheus(request: Request):
        return Response(request.app.state.metrics.exposition(),
                        media_type="text/plain; version=0.0.4")

    @app.get("/metrics/summary", dependencies=[Depends(operator_dep)])
    def metrics_summary(request: Request):
        rag = request.app.state.rag
        data = request.app.state.metrics.summary()
        data["cache"]["entries"] = len(rag.cache) if rag else 0
        return data

    @app.get("/dashboard", include_in_schema=False)
    def dashboard():
        return FileResponse(STATIC_DIR / "dashboard.html")

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception):
        log.error("unhandled", extra={"fields": {"error": type(exc).__name__,
                                                  "path": request.url.path}})
        m = getattr(request.app.state, "metrics", None)
        if m:
            m.record("error", 0.0)
        return JSONResponse({"detail": "internal_error"}, status_code=500)

    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(STATIC_DIR / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return app


app = create_app()
