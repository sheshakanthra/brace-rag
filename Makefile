# BRACE task runner. Recipes run in bash: Linux / CI natively, Windows via Git Bash (see ADR-013).
# Policy: no git commands in any target or script (CLAUDE.md non-negotiable 5).
# Targets for later phases print "TODO: Phase NN" and exit 0.

SHELL := bash
.SHELLFLAGS := -eu -o pipefail -c
.DEFAULT_GOAL := help
MAKEFLAGS += --no-print-directory

UV       ?= uv
PNPM     ?= pnpm
WEB      := apps/web
API_HOST ?= 127.0.0.1
API_PORT ?= 8000
PROFILE  ?=
DOC      ?=
Q        ?=
URL      ?=
HOST     ?=

todo = @echo "TODO: Phase $(1): '$@' is not implemented yet."

.PHONY: help setup up down dev-api dev-web \
        lint fmt typecheck test check py-lint py-typecheck py-test py-check \
        web-lint web-typecheck web-i18n web-test web-check web-build e2e \
        corpus-validate corpus-fetch corpus-audit ingest index search rules-validate         golden-validate golden-stats schemas \
        eval-retrieval eval-full smoke deploy rollback demo demo-down

help: ## List targets
	@grep -hE '^[a-zA-Z0-9_-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-16s %s\n", $$1, $$2}'

# ------------------------------------------------------------------ setup and services
setup: ## uv sync + pnpm install + model pre-download (bge-m3, PyTorch weights)
	$(UV) sync --all-packages
	$(PNPM) --dir $(WEB) install
	$(UV) run python -c "from brace_rag.ingest.tokens import hf_counter; hf_counter()"
	$(UV) run python -c "from brace_rag.index.embed import DEFAULT_MODEL, local_model_path; local_model_path(DEFAULT_MODEL)"
	@echo "Tesseract 5 with the 'tam' language pack is a system package: see docs/03-TECH-STACK.md."

up: ## docker compose up: qdrant (PROFILE=full adds the api)
	docker compose $(if $(PROFILE),--profile $(PROFILE)) up -d

down: ## docker compose down (all profiles)
	docker compose --profile full down

dev-api: ## FastAPI with reload on $(API_HOST):$(API_PORT)
	$(UV) run uvicorn --factory brace_api.main:create_app --reload --no-access-log \
		--host $(API_HOST) --port $(API_PORT)

dev-web: ## Next.js dev server on :3000
	$(PNPM) --dir $(WEB) dev

# ------------------------------------------------------------------ quality gates
py-lint:
	$(UV) run ruff check .
	$(UV) run ruff format --check .

py-typecheck:
	$(UV) run pyright

py-test:
	$(UV) run pytest --cov --cov-report=term

web-lint:
	$(PNPM) --dir $(WEB) run lint
	$(PNPM) --dir $(WEB) run format:check

web-typecheck:
	$(PNPM) --dir $(WEB) run typecheck

web-i18n:
	$(PNPM) --dir $(WEB) run i18n:check

web-test:
	$(PNPM) --dir $(WEB) run test

lint: py-lint web-lint ## ruff + eslint + prettier

fmt: ## Auto-format Python and web code
	$(UV) run ruff check --fix .
	$(UV) run ruff format .
	$(PNPM) --dir $(WEB) run format

typecheck: py-typecheck web-typecheck ## pyright + tsc

test: py-test web-test ## pytest (not slow) + vitest

py-check: py-lint py-typecheck py-test ## Python half of check (CI job: python)

web-check: web-lint web-typecheck web-i18n web-test ## Web half of check (CI job: web)

check: py-check web-check ## lint + typecheck + i18n + tests (py + web)

web-build: ## Static export to apps/web/out
	$(PNPM) --dir $(WEB) run build

e2e: web-build ## Playwright against the static export (mocked API)
	$(PNPM) --dir $(WEB) run e2e

# ------------------------------------------------------------------ data pipeline
corpus-validate: ## Validate data/manifest.yaml
	$(UV) run brace corpus validate

corpus-fetch: ## Download the corpus politely (skips unchanged files)
	$(UV) run brace corpus fetch

corpus-audit: ## Audit the corpus -> docs/reports/CORPUS_AUDIT.md
	$(UV) run brace corpus audit

ingest: ## Extract + chunk -> data/processed/ (make ingest DOC=<doc_id> for one document)
	$(UV) run brace ingest run $(if $(DOC),--doc $(DOC))

index: ## Build the Qdrant collection (alias `chunks`) + export data/index/{chunks.parquet,meta.json}
	$(UV) run brace index build
	$(UV) run brace index export

search: ## Search the index: make search Q="..." [ARGS="--explain --k 5"]
	$(UV) run brace search "$(Q)" $(ARGS)

rules-validate: ## Validate rules/: registry, facts, rule files (quotes on page) and scenarios
	$(UV) run brace rules validate

golden-validate: ## Validate the golden set (golden.yaml, else the template)
	$(UV) run brace golden validate

golden-stats: ## Golden set coverage matrix -> eval/golden/STATS.md
	$(UV) run brace golden stats

schemas: ## Regenerate JSON Schemas from the Pydantic models
	$(UV) run brace schemas

eval-retrieval: ## recall@k on the golden set (verified items only, ADR-022): make eval-retrieval SPLIT=dev
	$(UV) run brace eval retrieval --split $(or $(SPLIT),dev)

eval-full: ## Ask the real LLM chain some dev questions; unscored until Phase 06. Spends free-tier quota
	$(UV) run brace eval full --split dev

# ------------------------------------------------------------------ ship (Phase 09; rsync + ssh, never git)
smoke: ## Smoke test a deployment: make smoke URL=https://... (SMOKE_RATE_LIMIT=1 adds the 429 check)
	@test -n "$(URL)" || { echo "usage: make smoke URL=https://<name>.duckdns.org"; exit 2; }
	bash deploy/scripts/smoke.sh "$(URL)"

deploy: web-build ## Deploy over SSH (rsync or tar, never git): make deploy HOST=ubuntu@<ip>
	@test -n "$(HOST)" || { echo "usage: make deploy HOST=ubuntu@<vm-ip>"; exit 2; }
	bash deploy/scripts/deploy.sh "$(HOST)"

rollback: ## Put the previous api image back: make rollback HOST=ubuntu@<ip>
	@test -n "$(HOST)" || { echo "usage: make rollback HOST=ubuntu@<vm-ip>"; exit 2; }
	bash deploy/scripts/rollback.sh "$(HOST)"

demo: web-build ## Laptop demo: prod compose + Cloudflare quick tunnel (DEMO_TUNNEL=0: local only)
	bash deploy/scripts/demo.sh

demo-down: ## Stop the laptop demo stack
	DOMAIN=:80 docker compose -p brace-demo -f deploy/docker-compose.prod.yml -f deploy/compose.demo.yml down
