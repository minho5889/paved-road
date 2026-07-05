# The only interface anyone — human or agent — needs. `make check` mirrors CI.
.DEFAULT_GOAL := help
RUFF ?= ruff
PYTEST ?= pytest
PROJECT = $(shell python3 -c "import json;print(json.load(open('platform/manifest.json'))['project'])")
REGION  = $(shell python3 -c "import json;print(json.load(open('platform/manifest.json'))['region'])")

help: ## list targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-16s %s\n", $$1, $$2}'

check: consistency lint test terraform ## everything CI runs

consistency: ## manifest <-> tree <-> links invariants
	python3 tools/check_repo.py

lint: ## ruff (py) + prettier/tsc (sites)
	$(RUFF) check .
	$(RUFF) format --check .
	@set -e; for d in services/*/; do \
	  if [ -f "$$d/package.json" ]; then \
	    [ -d "$$d/node_modules" ] || npm ci --prefix "$$d" --no-fund --no-audit --silent; \
	    npm run lint --prefix "$$d" --silent; \
	  fi; \
	done

fmt: ## auto-format
	$(RUFF) check --fix .
	$(RUFF) format .
	terraform -chdir=terraform fmt -recursive

test: ## per-service unit tests (isolated processes — no module collisions)
	@set -e; for d in services/*/; do \
	  echo "== $$d"; \
	  if [ -f "$$d/package.json" ]; then \
	    [ -d "$$d/node_modules" ] || npm ci --prefix "$$d" --no-fund --no-audit --silent; \
	    npm test --prefix "$$d" --silent; \
	  else \
	    $(PYTEST) -q "$$d/tests"; \
	  fi; \
	done

terraform: ## fmt-check + validate (no backend/cloud)
	terraform -chdir=terraform fmt -check -recursive
	terraform -chdir=terraform init -backend=false -input=false > /dev/null
	terraform -chdir=terraform validate

TYPE ?= lambda
service: ## scaffold a service: make service NAME=orders [TYPE=site] [API=chat-api]
	python3 platform/scaffold.py $(TYPE) $(NAME) $(API)

deploy: ## fast local ship of one service: make deploy SERVICE=orders (needs AWS creds)
	@test -n "$(SERVICE)" || { echo "usage: make deploy SERVICE=<name>"; exit 1; }
	cd services/$(SERVICE)/src && zip -qr /tmp/$(PROJECT)-$(SERVICE).zip .
	aws lambda update-function-code --region $(REGION) \
	  --function-name "$(PROJECT)-$(SERVICE)" \
	  --zip-file fileb:///tmp/$(PROJECT)-$(SERVICE).zip --publish
	@rm -f /tmp/$(PROJECT)-$(SERVICE).zip

.PHONY: help check consistency lint fmt test terraform service deploy
