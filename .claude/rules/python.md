---
paths:
  - "apps/api/**"
  - "packages/**/*.py"
  - "packages/**/pyproject.toml"
---

# Python rules

- Python 3.12, uv workspace. Add dependencies with `uv add --package <member> <dep>`. Never pip-install into
  the system.
- Use the `src/` layout, with package names `brace_api`, `brace_engine`, `brace_rag`, `brace_evals` and
  `brace_cli`.
- Pydantic v2 models at every boundary: API, config, files on disk (manifest, rules, golden, chunks).
  Generate JSON Schemas from the models into `rules/schema/` and `eval/golden/schema/`.
- Config: `pydantic-settings` reads env and `.env`. Tunables (thresholds, k, weights) go in versioned
  `config/*.yaml`, not in env.
- Logging: `structlog` JSON with `trace_id`. **Never log** raw questions, facts, names, phone, Aadhaar or
  income. Log lengths, hashes, reason codes and timings.
- Errors: typed exceptions mapped to RFC 9457 problem+json in one exception handler.
- Async: FastAPI handlers are `async`. Run CPU-bound model inference in a thread pool, or a bounded
  process pool for the reranker. No blocking calls on the event loop.
- Torch is CPU-only by default. Use the PyTorch CPU wheel index via `[[tool.uv.index]]` on every Linux
  (x86_64 and aarch64: PyPI's aarch64 wheel pulls in CUDA, ADR-049). Windows uses PyPI, which is CPU-only
  there.
- Tests: pytest, with `-m "not slow"` by default. Model-loading tests are marked `slow`. Use the `fake` LLM
  provider in all unit and integration tests, and never call a real LLM in `make test`.
- Lint/type: `ruff check`, `ruff format`, and `pyright` (strict for `packages/engine`, standard elsewhere).
  Zero warnings policy on new code.
