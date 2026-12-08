PYTHON := .venv/bin/python

.PHONY: infra order payment agent up down ps logs

infra:
	docker compose up -d --wait

order:
	$(PYTHON) -m uvicorn services.order_service.app.main:app --reload --port 8000

payment:
	$(PYTHON) -m uvicorn services.payment_service.app.main:app --reload --port 8001

agent:
	$(PYTHON) -m services.opspilot_agent.agent --order-id "$(ORDER_ID)"

ps:
	docker compose ps
	@echo ""
	@echo "Order Service:"
	@lsof -nP -iTCP:8000 -sTCP:LISTEN || true
	@echo ""
	@echo "Payment Service:"
	@lsof -nP -iTCP:8001 -sTCP:LISTEN || true

up:
	bash scripts/start.sh

down:
	bash scripts/stop.sh