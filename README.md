# AurumIO Backend (Metals RSA)

FastAPI backend for a South Africa–only precious-metals marketplace (Krugerrands & silver) with async SQLAlchemy 2.0, Alembic, Pydantic v2, and JWT auth. Supports fee-aware matching, partial fills, escrow state machine, idempotency, and simple notifications stubs.

## Setup

- Requirements: Python 3.11+, Postgres 14+ (for dev you can use local), make
- Create venv and install deps

```
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]
```

- Configure env: copy `.env.example` → `.env` and adjust `DATABASE_URL`
- Run migrations

```
make migrate
```

- Seed products, fee schedules, and admin bank account

```
make seed
```

- Start dev server

```
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

OpenAPI docs: http://localhost:8000/docs

CORS is enabled for `http://localhost:5173` by default.

## Key Features
- Offers: BUY/SELL with partial fills and fee-aware price nets
- Matching: equality on 2 decimal places with tolerance ±0.005
- Transactions: MATCHED → PAID → SHIPPED → DELIVERED → RELEASED
- Files: local uploads with metadata (S3-swappable abstraction)
- Idempotency: `Idempotency-Key` supported on POST/PATCH (24h cache)
- Request tracing: `X-Request-ID` and `X-Trace-ID` response headers
- Rate limiting: light limiter on public endpoints

## Example cURL

Register and login
```
curl -sX POST http://localhost:8000/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"account_name":"Alice","cell_number":"+27821234567","email":"alice@example.com","password":"secret12345"}'

TOKEN=$(curl -sX POST http://localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"alice@example.com","password":"secret12345"}' | jq -r .access_token)
```

List products and pick one
```
PROD=$(curl -s http://localhost:8000/api/v1/market/products | jq -r '.[0].id')
```

Create SELL and BUY to match (R100)
```
IDEMP=offer-1
curl -sX POST http://localhost:8000/api/v1/offers/ \
  -H "Authorization: Bearer $TOKEN" -H "Idempotency-Key: $IDEMP" \
  -H 'Content-Type: application/json' \
  -d '{"side":"SELL","product_id":"'"$PROD"'","price_per_unit_gross":"100.00","qty_total":"2"}' | jq .

curl -sX POST http://localhost:8000/api/v1/offers/ \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"side":"BUY","product_id":"'"$PROD"'","price_per_unit_gross":"100.00","qty_total":"1"}' | jq .
```

View pending, then pay → ship → delivered → release
```
PTX=$(curl -s http://localhost:8000/api/v1/transactions/pending -H "Authorization: Bearer $TOKEN" | jq -r '.[0].id')

curl -sX POST http://localhost:8000/api/v1/transactions/$PTX/pay \
  -H "Authorization: Bearer $TOKEN" -H "Idempotency-Key: pay-1" \
  -H 'Content-Type: application/json' \
  -d '{"amount":100.00,"reference":"REF123"}' | jq .

# Ship (seller would call)
curl -sX POST http://localhost:8000/api/v1/transactions/$PTX/ship \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"method":"RAM","tracking_number":"TRACK1"}' | jq .

# Delivered (buyer)
curl -sX POST http://localhost:8000/api/v1/transactions/$PTX/delivered \
  -H "Authorization: Bearer $TOKEN" | jq .

# Release (admin) — requires admin token
# curl -sX POST http://localhost:8000/api/v1/transactions/$PTX/release -H "Authorization: Bearer $ADMIN_TOKEN" -d 'amount=100.00&reference=PAY1' | jq .
```

## Testing

Run the test suite (async pytest):
```
pytest -q
```

## Notes
- All monetary values are in ZAR with 2-decimal rounding; quantities allow 3 decimals for granules, else integers.
- Public endpoints are lightly rate limited; tune in `app/core/rate_limit.py`.
- Include the `X-Trace-ID` header in support requests to help trace issues.

# aurumio-backend
