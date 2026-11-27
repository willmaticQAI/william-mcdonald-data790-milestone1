.PHONY: demo test live docker-demo scale-demo
PYTHON ?= python3   # needs Python 3.10+
VENV ?= .venv
PY := $(VENV)/bin/python

$(VENV)/.ok: requirements-app.txt
	$(PYTHON) -m venv $(VENV)
	$(PY) -m pip install -q --upgrade pip
	$(PY) -m pip install -q -r requirements-app.txt pytest httpx
	touch $(VENV)/.ok

test: $(VENV)/.ok          ## 168 offline tests, no key or network
	$(PY) -m pytest -q tests tests_app

demo: $(VENV)/.ok          ## run the full app offline at http://127.0.0.1:8000
	DEMO_MODE=true OPS_REQUIRE_AUTH=false $(PY) -m uvicorn app.main:app --port 8000

live: $(VENV)/.ok          ## real model; needs UNC_AI_API_KEY in .env (see README)
	@test -f .env || { echo "No .env found. Run: cp .env.example .env  then set UNC_AI_API_KEY (see README)."; exit 1; }
	set -a; . ./.env; set +a; $(PY) -m uvicorn app.main:app --port 8000

docker-demo:
	docker compose up --build

scale-demo:                 ## 3 replicas behind a load balancer (needs Docker)
	bash scripts/scale_demo.sh
