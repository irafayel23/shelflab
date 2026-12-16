# ShelfLab

ShelfLab is a stationery inventory, storefront, and shopping cart app built with **Reflex** and **PostgreSQL** (with local SQLite fallback).

- **Shoppers (`/shop`)** can sign up or sign in, browse by category, sort and search the catalog, adjust quantities inline, manage a live cart, check out, and track their order history and live fulfillment status.
- **Admins (`/admin`)** can monitor total revenue, active stock, low/out-of-stock alerts, and orders; add, edit, archive/restore, or delete products (with optional custom image URLs); filter inventory; search orders; and update fulfillment status (`Confirmed`, `Preparing`, `Completed`).

## Run locally

Install Python 3.12+ and Node.js 24, then run:

```powershell
& '.\Start ShelfLab.cmd'
```

When no database URL is set, ShelfLab automatically creates `data/shelfside.sqlite3` with sample products and local demo accounts:

| Role | Username | Password |
| --- | --- | --- |
| Admin | `admin` | `admin12345` |
| Shopper | `shopper` | `shopper12345` |

## Deploy on Render with Neon PostgreSQL

This repo includes a single-container `Dockerfile` (pre-compiles the Reflex frontend and serves both the static UI and WebSocket/ASGI backend on Render's `$PORT` via Granian) and a `render.yaml` Blueprint.

### Required Environment Variables on Render

| Variable | Value |
| --- | --- |
| `SHELFLAB_CLOUD` | `1` |
| `SHELFLAB_DATABASE_URL` | Your Neon PostgreSQL connection string (`postgresql://...?sslmode=require`) |
| `SHELFLAB_ADMIN_PASSWORD` | Initial admin password (≥ 14 chars, only needed on a brand-new empty DB) |
| `SHELFLAB_SHOPPER_PASSWORD` | Initial demo shopper password (≥ 14 chars, distinct from admin, only needed on a brand-new empty DB) |

### Architecture

- `shelfside/shelfside.py` — Reflex pages, components, and routes (`/`, `/admin`, `/shop`)
- `shelfside/state.py` — Reflex state, route guards, cart/checkout logic, and live polling
- `shelfside/database.py` — Shared SQLite + PostgreSQL (`psycopg` pool) storage with idempotent schema migrations
- `assets/shelfside.css` — Custom editorial stationery theme & responsive mobile styles
- `Dockerfile` & `render.yaml` — Single-port Render production container configuration
