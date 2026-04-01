SHELL := /bin/bash

PROJECT_ROOT := $(CURDIR)
K8S_NAMESPACE := ml-platform

.PHONY: help
help:
	@echo "Targets:"
	@echo "  build-api"
	@echo "  build-ui"
	@echo "  build-pseudo-prod"
	@echo "  build-collector"
	@echo "  load-kind-api"
	@echo "  load-kind-ui"
	@echo "  deploy-raw"
	@echo "  helm-lint"
	@echo "  helm-template-local"
	@echo "  helm-template-demo"
	@echo "  helm-template-dev"
	@echo "  logs-api"
	@echo "  logs-ui"
	@echo "  backup-state"
	@echo "  demo-chaos"

.PHONY: build-api
build-api:
	docker build --pull=false -t aiops-api:latest -f ./api/Dockerfile.aiops .

.PHONY: build-ui
build-ui:
	docker build -t aiops-ui:latest ./aiops-ui

.PHONY: build-pseudo-prod
build-pseudo-prod:
	docker build -t pseudo-prod-service:latest ./aiops/pseudo_prod

.PHONY: build-collector
build-collector:
	docker build -t aiops-pseudo-prod-collector:latest -f ./aiops/inference/Dockerfile.collector .

.PHONY: load-kind-api
load-kind-api:
	kind load docker-image aiops-api:latest --name ml-platform

.PHONY: load-kind-ui
load-kind-ui:
	kind load docker-image aiops-ui:latest --name ml-platform

.PHONY: deploy-raw
deploy-raw:
	kubectl apply -f ./k8s

.PHONY: helm-lint
helm-lint:
	helm lint ./helm/aiops-platform

.PHONY: helm-template-local
helm-template-local:
	helm template aiops-platform ./helm/aiops-platform -f ./helm/aiops-platform/values-local.yaml

.PHONY: helm-template-demo
helm-template-demo:
	helm template aiops-platform ./helm/aiops-platform -f ./helm/aiops-platform/values-demo.yaml

.PHONY: helm-template-dev
helm-template-dev:
	helm template aiops-platform ./helm/aiops-platform -f ./helm/aiops-platform/values-dev.yaml

.PHONY: logs-api
logs-api:
	kubectl logs -n $(K8S_NAMESPACE) deploy/aiops-api --tail=200 -f

.PHONY: logs-ui
logs-ui:
	kubectl logs -n $(K8S_NAMESPACE) deploy/aiops-ui --tail=200 -f

.PHONY: backup-state
backup-state:
	./ops/backups/backup_aiops_state.sh

.PHONY: demo-chaos
demo-chaos:
	AIOPS_POD=$$(kubectl get pods -n $(K8S_NAMESPACE) -l app=aiops-api -o jsonpath='{.items[0].metadata.name}') && \
	kubectl cp ./scripts/run_chaos_batch.py $(K8S_NAMESPACE)/$$AIOPS_POD:/tmp/run_chaos_batch.py && \
	kubectl exec -i -n $(K8S_NAMESPACE) $$AIOPS_POD -- python /tmp/run_chaos_batch.py

restore-state:
	./ops/backups/restore_aiops_state.sh $(BACKUP_DIR)
