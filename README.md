docker compose up -d postgres
source .venv/bin/activate

python -m uvicorn services.payment_service.app.main:app --reload --port 8001

python -m uvicorn services.order_service.app.main:app --reload --port 8000


mcp dev services/opspilot_mcp/server.py

http://127.0.0.1:8000/docs



docker exec -it opspilot-postgres psql -U opspilot -d opspilot