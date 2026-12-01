"""Environment-driven configuration. No secrets are hard-coded or logged."""
from __future__ import annotations

import os
from pathlib import Path
from dataclasses import dataclass, field

CHUNK_CONFIGS = {
    "small": {"chunk_size": 180, "overlap": 30},
    "medium": {"chunk_size": 320, "overlap": 60},
    "large": {"chunk_size": 600, "overlap": 100},
}


def _parse_api_keys(raw: str) -> dict[str, str]:
    """Parse 'key1:role,key2:role' into {key: role}. Malformed entries are ignored."""
    keys: dict[str, str] = {}
    for entry in raw.split(","):
        key, sep, role = entry.strip().partition(":")
        if sep and key and role in {"public", "coach", "staff", "trainer"}:
            keys[key] = role
    return keys


# Class pricing snapshot (USD per 1K tokens) from Lab 3; illustrative, not live pricing.
PRICING_PER_1K = {
    "gpt-4.1-mini": {"input": 0.0004, "output": 0.0016},
    "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
    "gpt-4o": {"input": 0.0025, "output": 0.01},
}


def cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    price = PRICING_PER_1K.get(model)
    if not price:
        return 0.0  # unknown model (e.g. test fake): not priced
    return prompt_tokens / 1000 * price["input"] + completion_tokens / 1000 * price["output"]


def _secret(name: str, default: str = "") -> str:
    """Read a secret from $NAME, or from the file named by $NAME_FILE.

    The _FILE form supports Docker/Kubernetes/Azure mounted secrets so values
    never have to appear in environment listings or image layers.
    """
    path = os.environ.get(f"{name}_FILE")
    if path:
        return Path(path).read_text(encoding="utf-8").strip()
    return os.environ.get(name, default)


@dataclass(frozen=True)
class Settings:
    api_key: str = field(default="", repr=False)  # never printed
    base_url: str = "https://azureaiapi.cloud.unc.edu/openai/v1"
    embed_model: str = "text-embedding-3-small"
    chat_model: str = "gpt-4o-mini"
    chunk_strategy: str = "medium"
    chroma_path: str = ""          # "" -> in-memory index rebuilt at startup
    audit_log_path: str = ""       # "" -> bounded in-memory audit events only
    api_keys: dict[str, str] = field(default_factory=dict, repr=False)  # key -> role
    self_rag: bool = False         # extra LLM support-judge call (adds cost/latency)
    default_top_k: int = 3
    max_top_k: int = 8
    max_audit_events: int = 1000
    jwt_secret: str = field(default="", repr=False)   # HS256 key; >= 32 chars
    jwt_issuer: str = "data790-secure-rag"
    jwt_audience: str = "data790-secure-rag-api"
    require_auth: bool = False     # True -> anonymous callers get 401 (production)
    rate_limit_per_min: int = 30   # per identity; 0 disables
    daily_query_cap: int = 0       # global real-model queries per UTC day; 0 disables (ignored in demo mode)
    ops_require_auth: bool | None = None  # /metrics + /metrics/summary need `staff`; None -> follow require_auth
    chat_model_large: str = ""    # used by the router for complex queries (empty = router off)
    router_enabled: bool = False
    cache_enabled: bool = True
    cache_ttl_s: int = 3600
    cache_max_entries: int = 512
    git_sha: str = "unknown"
    demo_mode: bool = False        # offline, key-free demo model (NOT the real LLM)
    demo_fallback: bool = False    # if the real model cannot start, serve the offline demo (clearly labeled) instead of 503
    llm_guard: bool = False        # extra LLM injection classifier (semantic; +1 call/query)

    @property
    def ops_protected(self) -> bool:
        return self.require_auth if self.ops_require_auth is None else self.ops_require_auth

    @classmethod
    def from_env(cls) -> "Settings":
        env = os.environ.get
        secret = _secret("JWT_SECRET")
        if secret and len(secret) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters")
        strategy = env("CHUNK_STRATEGY", "medium")
        if strategy not in CHUNK_CONFIGS:
            raise ValueError(f"CHUNK_STRATEGY must be one of {sorted(CHUNK_CONFIGS)}")
        return cls(
            api_key=_secret("UNC_AI_API_KEY"),
            base_url=env("UNC_AI_BASE_URL", cls.base_url),
            embed_model=env("EMBED_MODEL", cls.embed_model),
            chat_model=env("UNC_CHAT_MODEL", cls.chat_model),
            chunk_strategy=strategy,
            chroma_path=env("CHROMA_PATH", ""),
            audit_log_path=env("AUDIT_LOG_PATH", ""),
            api_keys=_parse_api_keys(_secret("APP_API_KEYS")),
            jwt_secret=_secret("JWT_SECRET"),
            jwt_issuer=env("JWT_ISSUER", cls.jwt_issuer),
            jwt_audience=env("JWT_AUDIENCE", cls.jwt_audience),
            require_auth=env("REQUIRE_AUTH", "false").lower() in {"1", "true", "yes"},
            rate_limit_per_min=int(env("RATE_LIMIT_PER_MIN", "30")),
            daily_query_cap=int(env("DAILY_QUERY_CAP", "0")),
            ops_require_auth=(None if env("OPS_REQUIRE_AUTH") is None
                              else env("OPS_REQUIRE_AUTH", "").lower() in {"1", "true", "yes"}),
            chat_model_large=env("CHAT_MODEL_LARGE", ""),
            router_enabled=env("ROUTER_ENABLED", "false").lower() in {"1", "true", "yes"},
            cache_enabled=env("CACHE_ENABLED", "true").lower() in {"1", "true", "yes"},
            cache_ttl_s=int(env("CACHE_TTL_S", "3600")),
            cache_max_entries=int(env("CACHE_MAX_ENTRIES", "512")),
            git_sha=env("GIT_SHA", "unknown"),
            demo_mode=env("DEMO_MODE", "false").lower() in {"1", "true", "yes"},
            demo_fallback=env("DEMO_FALLBACK", "false").lower() in {"1", "true", "yes"},
            llm_guard=env("LLM_GUARD", "false").lower() in {"1", "true", "yes"},
            self_rag=env("SELF_RAG", "false").lower() in {"1", "true", "yes"},
        )
