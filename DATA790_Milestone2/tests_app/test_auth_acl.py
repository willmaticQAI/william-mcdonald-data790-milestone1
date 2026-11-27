"""Phase 2: JWT auth, rate limiting, secret files, and the 'unauthorized text never
reaches the model' guarantee, all through the HTTP API with a fake model."""
import time

import jwt
import pytest
from fastapi.testclient import TestClient

from app.auth import issue_token
from app.config import Settings
from app.main import create_app
from app.ratelimit import SlidingWindowLimiter

SECRET = "s" * 40
PUBLIC_MARK, INTERNAL_MARK, RESTRICTED_MARK = "PUBMARKER", "INTMARKER", "RESTMARKER"

SECTIONS = [
    {"section": "pub", "title": "Pub", "classification": "public",
     "text": f"Quarterly schedule overview {PUBLIC_MARK}: practice is at nine."},
    {"section": "internal_notes", "title": "Int", "classification": "internal",
     "text": f"Quarterly schedule overview {INTERNAL_MARK}: staff meeting at ten."},
    {"section": "medical", "title": "Med", "classification": "restricted",
     "text": f"Quarterly schedule overview {RESTRICTED_MARK}: rehab plan details."},
]  # doc_ids are the list indexes: "0", "1", "2"
Q = {"question": "Quarterly schedule overview", "top_k": 8}


def make(llm, **kw):
    settings = Settings(api_key="t", jwt_secret=SECRET, rate_limit_per_min=0, **kw)
    return settings, TestClient(create_app(settings, llm, SECTIONS))


def bearer(settings, role, doc_ids=None, **kw):
    return {"Authorization": "Bearer " + issue_token(settings, "u1", role, doc_ids, **kw)}


def prompt_text(llm):
    return "\n".join(u for _, u in llm.chat_calls)


def ask(client, headers=None):
    with client:
        return client.post("/query", json=Q, headers=headers or {})


def test_public_never_sees_internal_or_restricted(llm):
    s, c = make(llm)
    with c:
        assert c.post("/query", json=Q).status_code == 200
    p = prompt_text(llm)
    assert PUBLIC_MARK in p and INTERNAL_MARK not in p and RESTRICTED_MARK not in p


def test_coach_sees_internal_not_restricted(llm):
    s, c = make(llm)
    with c:
        assert c.post("/query", json=Q, headers=bearer(s, "coach")).status_code == 200
    p = prompt_text(llm)
    assert INTERNAL_MARK in p and RESTRICTED_MARK not in p


def test_trainer_without_grant_cannot_see_restricted(llm):
    s, c = make(llm)
    with c:
        c.post("/query", json=Q, headers=bearer(s, "trainer"))
    assert RESTRICTED_MARK not in prompt_text(llm)


def test_trainer_with_grant_sees_only_granted_restricted_doc(llm):
    s, c = make(llm)
    with c:
        c.post("/query", json=Q, headers=bearer(s, "trainer", ["2"]))
    assert RESTRICTED_MARK in prompt_text(llm)


def test_grant_claim_ignored_for_non_trainer_roles(llm):
    s, c = make(llm)
    with c:
        c.post("/query", json=Q, headers=bearer(s, "coach", ["2"]))
    assert RESTRICTED_MARK not in prompt_text(llm)


@pytest.mark.parametrize("make_token", [
    lambda s: jwt.encode({"sub": "x", "role": "trainer", "iss": s.jwt_issuer, "aud": s.jwt_audience,
                          "exp": int(time.time()) + 60}, "w" * 40, algorithm="HS256"),   # wrong key
    lambda s: issue_token(s, "x", "coach", ttl_s=-10),                                     # expired
    lambda s: jwt.encode({"sub": "x", "role": "trainer", "iss": s.jwt_issuer, "aud": s.jwt_audience,
                          "exp": int(time.time()) + 60}, None, algorithm="none"),          # alg=none
    lambda s: jwt.encode({"sub": "x", "role": "root", "iss": s.jwt_issuer, "aud": s.jwt_audience,
                          "exp": int(time.time()) + 60}, SECRET, algorithm="HS256"),       # bad role
    lambda s: jwt.encode({"sub": "x", "role": "coach", "iss": "evil", "aud": s.jwt_audience,
                          "exp": int(time.time()) + 60}, SECRET, algorithm="HS256"),       # bad issuer
    lambda s: jwt.encode({"sub": "x", "role": "coach", "iss": s.jwt_issuer, "aud": s.jwt_audience},
                         SECRET, algorithm="HS256"),                                       # no exp
    lambda s: "not.a.jwt",
])
def test_bad_tokens_rejected(llm, make_token):
    s, c = make(llm)
    with c:
        r = c.post("/query", json=Q, headers={"Authorization": "Bearer " + make_token(s)})
    assert r.status_code == 401 and llm.chat_calls == []


def test_require_auth_blocks_anonymous(llm):
    s, c = make(llm, require_auth=True)
    with c:
        assert c.post("/query", json=Q).status_code == 401
        assert c.post("/query", json=Q, headers=bearer(s, "public")).status_code == 200


def test_rate_limit_per_identity_with_retry_after(llm):
    settings = Settings(api_key="t", jwt_secret=SECRET, rate_limit_per_min=3)
    with TestClient(create_app(settings, llm, SECTIONS)) as c:
        h_a, h_b = bearer(settings, "coach"), {"Authorization": "Bearer " + issue_token(settings, "u2", "coach")}
        codes = [c.post("/query", json=Q, headers=h_a).status_code for _ in range(5)]
        assert codes == [200, 200, 200, 429, 429]
        r = c.post("/query", json=Q, headers=h_a)
        assert int(r.headers["retry-after"]) >= 1
        assert c.post("/query", json=Q, headers=h_b).status_code == 200  # other user unaffected


def test_failed_logins_are_throttled(llm):
    settings = Settings(api_key="t", jwt_secret=SECRET, rate_limit_per_min=3)
    with TestClient(create_app(settings, llm, SECTIONS)) as c:
        bad = {"Authorization": "Bearer junk"}
        codes = [c.post("/query", json=Q, headers=bad).status_code for _ in range(5)]
        assert codes == [401, 401, 401, 429, 429]


def test_limiter_window_expires():
    t = [0.0]
    lim = SlidingWindowLimiter(2, 60, clock=lambda: t[0])
    assert lim.check("k")[0] and lim.check("k")[0] and not lim.check("k")[0]
    t[0] = 61
    assert lim.check("k")[0]


def test_limiter_memory_is_bounded():
    lim = SlidingWindowLimiter(5, 60, max_keys=100)
    for i in range(1000):
        lim.check(f"k{i}")
    assert len(lim._hits) == 100


def test_secret_loaded_from_file(tmp_path, monkeypatch):
    f = tmp_path / "key"
    f.write_text("file-secret-value\n")
    monkeypatch.setenv("UNC_AI_API_KEY_FILE", str(f))
    monkeypatch.delenv("UNC_AI_API_KEY", raising=False)
    s = Settings.from_env()
    assert s.api_key == "file-secret-value"
    assert "file-secret-value" not in repr(s)


def test_short_jwt_secret_refused(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "short")
    with pytest.raises(ValueError):
        Settings.from_env()
