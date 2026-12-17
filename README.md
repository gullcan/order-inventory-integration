# NovaCommerce · Order & Inventory Integration

A FastAPI and Next.js operations dashboard for a WooCommerce store. Operators can reconcile external orders, inspect delayed deliveries, search stock and ask questions about the local operational data.

## Business problem

Polling alone delays visibility. Webhooks can arrive repeatedly or while the upstream API is unavailable. The receiver persists delivery metadata before acknowledging a request. A worker owns retries. WooCommerce owns its stock, while local orders reserve local stock in a PostgreSQL transaction.

## Architecture and system workflow

```mermaid
flowchart TD
    WC[WooCommerce] -->|Signed delivery| API[FastAPI]
    API -->|Persist inbox| DB[(PostgreSQL)]
    Worker[Python worker] -->|Claim due event| DB
    Worker -->|Read REST orders and products| WC
    Worker -->|Upsert and record outcome| DB
    Web[Next.js dashboard] -->|Server-side requests| API
    API -->|Historical reporting rate| FX[Frankfurter]
    API -->|Question and bounded tool result| LLM[Groq]
```

## Features and tech stack

- FastAPI, SQLAlchemy 2, Alembic and PostgreSQL 17 handle local order transactions, external identifiers, order lines and synchronization history.
- Next.js App Router, React, TypeScript and Tailwind provide overview, inventory, orders, event monitoring, synchronization and assistant views. Filters and pagination are encoded in URLs.
- Orders with a recorded monetary total support an on-demand historical EUR valuation. The original invoice is preserved. The provider receives the UTC order date and currency. The reported effective date can precede the order date.
- WooCommerce HMAC verification checks the raw body. The inbox detects repeated deliveries. The worker locks a due event with `SKIP LOCKED`, schedules exponential retries, and marks it failed after five unsuccessful attempts. WooCommerce reconciliation uses an advisory lock and idempotent upserts.
- The assistant can query low stock or failed webhook events. The backend validates the proposed tool name and arguments, runs a predefined read-only query and sends its bounded result back to the model. Webhook references are derived locally. The model never receives a database connection.

## Database design

```mermaid
erDiagram
    PRODUCTS ||--o{ ORDER_ITEMS : identifies
    ORDERS ||--o{ ORDER_ITEMS : contains
    WEBHOOK_EVENTS o|..o{ SYNC_RUNS : correlates
```

The sync-run event ID is a logical correlation. Local and WooCommerce identifiers are scoped by source. See the [architecture decisions](docs/adr/) for ownership, delivery processing and run-history trade-offs.

## Local setup and environment

From the repository root in PowerShell, create configuration files once on a fresh checkout. Populate them from the examples with local credentials. Keep the existing configuration when resuming an installation.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
if (!(Test-Path frontend/.env.local)) { Copy-Item frontend/.env.example frontend/.env.local }
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
docker compose -f compose.yaml -f compose.woocommerce.yaml up -d
.\.venv\Scripts\python.exe -m alembic upgrade head
npm.cmd --prefix frontend ci
```

Configure WooCommerce in WordPress on port 8080, create read credentials and configure a webhook secret matching the receiver. Run the following in three separate terminals from the root.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
.\.venv\Scripts\python.exe -m scripts.run_worker
npm.cmd --prefix frontend run dev
```

Open http://localhost:3000. Interactive API documentation is available locally at http://127.0.0.1:8000/docs. A database health probe is available at `/ready`. `/health` checks the API process.

| Setting | Used by |
|---|---|
| POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_HOST, POSTGRES_PORT | API, CLI and worker database connections |
| MARIADB_* | Local WordPress sandbox |
| WC_BASE_URL, WC_CONSUMER_KEY, WC_CONSUMER_SECRET | WooCommerce REST reconciliation |
| WC_WEBHOOK_SECRET, WC_ALLOW_UNSIGNED_PING | Webhook signature and sandbox activation |
| API_BASE_URL | Next.js server-side requests |
| GROQ_API_KEY | Optional assistant provider |
| SYNC_OPERATOR_TOKEN | Optional manual sync action. Configure the same random secret on both servers. Enable only on a trusted local machine or behind dashboard authentication. |

## API examples

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/dashboard/products?q=SHOE&source=woocommerce'
Invoke-RestMethod 'http://127.0.0.1:8000/dashboard/orders?page=1&page_size=10'
Invoke-RestMethod 'http://127.0.0.1:8000/dashboard/webhook-events?status=failed'
Invoke-RestMethod 'http://127.0.0.1:8000/dashboard/sync-runs'
```

## AI integration and evaluation

The question and selected tool result can be processed by Groq. Configure the provider only for data approved for that use. An explicit threshold is required for a low-stock lookup. One request can make up to two provider calls with up to 1,024 completion tokens each. The HTTP service admits up to 20 valid questions per rolling minute per process. Provider latency, request limits and upstream failures can affect availability. The model can still misinterpret valid records.

## Testing

```powershell
$env:RUN_POSTGRES_TESTS = '1'
.\.venv\Scripts\python.exe -m pytest -q tests
Push-Location frontend
npm.cmd run lint
npm.cmd run build
node --test tests/dashboard.test.mjs
Pop-Location
```

PostgreSQL integration tests migrate a new uniquely named schema and remove that schema after each case. CI provisions a separate PostgreSQL service. Integration tests stub external providers. The live dashboard smoke scripts require a running backend and seeded development data. See [test results](docs/test-results.md).

## Docker and deployment

[Deployment and recovery runbook](docs/deployment.md) covers TLS ingress, operator access, migrations, service health, backups and restore verification.

## Screenshots and demo

![AI assistant dashboard](docs/screenshots/assistant.png)

[Watch the 18-second dashboard walkthrough](docs/demo/dashboard.mp4) or [browse the six captured screens](docs/screenshots/).

To demonstrate the flow, filter inventory by SKU, expand a multi-item order, inspect a failed webhook and review the synchronization history. On an approved dataset, ask the assistant which products are at or below a specific threshold.

## Known limitations and future improvements

- Shipment booking and tracking require a carrier integration. Historical currency valuation is a reporting feature.
- The single-operator deployment has a process-local AI budget. Multi-user deployments need identity-based authorization, shared quotas and per-user auditing.
- A worker crash can leave a synchronization run with an unknown outcome. The inbox transaction rolls back and the event can be processed again.
- Stock history is not collected. Historical stock trends cannot be answered from the current snapshot.
- Public deployment, external alert delivery, restore drills and external provider availability require environment-specific verification.
