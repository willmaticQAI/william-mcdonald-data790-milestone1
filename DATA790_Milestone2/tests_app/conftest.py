"""Offline API tests: a deterministic fake model gateway, no network or API key."""
import hashlib
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import Settings  # noqa: E402
from app.llm import ChatResult, UpstreamError  # noqa: E402
from app.main import create_app  # noqa: E402


class FakeLLM:
    def __init__(self):
        self.chat_calls: list[tuple[str, str]] = []
        self.reply = "Sources let users verify claims. [fake]"
        self.fail_chat = False
        self.models: list = []

    def embed(self, texts):
        out = []
        for t in texts:
            v = [0.0] * 64
            for w in t.lower().split():
                v[int(hashlib.md5(w.encode()).hexdigest(), 16) % 64] += 1.0
            out.append(v)
        return out

    def chat(self, system, user, model=None):
        if self.fail_chat:
            raise UpstreamError("Boom")
        self.chat_calls.append((system, user))
        self.models.append(model)
        return ChatResult(self.reply, 100, 20, model or "fake")


@pytest.fixture
def llm():
    return FakeLLM()


@pytest.fixture
def client(llm):
    settings = Settings(api_key="test", api_keys={"coach-key": "coach"})
    with TestClient(create_app(settings, llm)) as c:
        yield c
