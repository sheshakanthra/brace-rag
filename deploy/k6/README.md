# Load and performance runs (Phase 08.7 / 08.8)

Local only, against the prod compose with its 2-CPU / 12 GB limit on the API. No free-tier quota is used:
the LLM chains are the `loadtest:<ms>` provider (`compose.loadtest.yml`).

From the repo root, in Git Bash (on Linux drop `MSYS_NO_PATHCONV` and use normal paths):

```bash
# 1. Build the web export and the API image
make web-build
docker build -f apps/api/Dockerfile -t brace-api:latest .

# 2. Start the stack on plain HTTP, port 8088
export DOMAIN=:80 HTTP_PORT=8088 HTTPS_PORT=8448 HF_CACHE="$HOME/.cache/huggingface"
docker compose -p brace-perf -f deploy/docker-compose.prod.yml -f deploy/k6/compose.loadtest.yml up -d

# 3. Nothing to do: at start-up the API loads data/index into Qdrant and sets the alias (Phase 09,
#    INDEX_DIR). Look for "index_synced" in `docker compose -p brace-perf logs api`. By hand, for an
#    image older than Phase 09: uv run brace index load --qdrant-url http://127.0.0.1:6339

# 4. Wait for readiness, then run k6 (10 VUs x 5 min)
curl -s http://127.0.0.1:8088/api/readyz
mkdir -p var/k6
MSYS_NO_PATHCONV=1 docker run --rm -e BASE_URL=http://host.docker.internal:8088/api \
  -v "C:/path/to/repo/deploy/k6:/k6:ro" -v "C:/path/to/repo/var/k6:/out" \
  grafana/k6:1.5.0 run --summary-export /out/summary.json /k6/load.js </dev/null
# (Linux: --network host and the default BASE_URL instead of host.docker.internal)
docker stats --no-stream   # resource use, in a second shell during the run

# 5. Tear down
docker compose -p brace-perf -f deploy/docker-compose.prod.yml -f deploy/k6/compose.loadtest.yml down -v
```

`BASE_URL` (default `http://127.0.0.1:8088/api`) and `DURATION` (default `5m`) are read from the
environment: pass them with `-e`.

What the run checks (k6 thresholds): error rate < 1%, and `/v1/eligibility/evaluate` p95 < 100 ms. The ask
p95 under load is reported (its bound is `ASK_TIMEOUT_S`, 30 s), not gated here: the 6 s budget is
measured on Gemini (below). Every ask carries a per-run suffix (`RUN_ID`, default the start time). The
API's LLM cache outlives a run in the `app-var` volume, so without the suffix a second run would be
served from the cache.

## Ask latency on the real chain (Phase 08 DoD 3)

This spends about 2–3 Gemini requests per question, so run it when the daily quota allows. The API keys
come from the repo-root `.env` through Compose (`ENV_FILE=../.env`); they are never printed.

```bash
export ENV_FILE=../.env   # plus the variables of step 2
docker compose -p brace-perf -f deploy/docker-compose.prod.yml -f deploy/k6/compose.latency.yml up -d
uv run python deploy/k6/first_event.py http://127.0.0.1:8088/api 20   # one question at a time
```

It prints p50 and p95 of the time to the first `progress` event and to the `result`, plus the answer
modes. The API log's `ask` events give the per-stage timings (`timings_ms`).
