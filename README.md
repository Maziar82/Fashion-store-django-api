# Fashion Store — Django E-commerce Backend

[![CI](https://github.com/Maziar82/Fashion-store-django-api/actions/workflows/ci.yml/badge.svg)](https://github.com/Maziar82/Fashion-store-django-api/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![Django](https://img.shields.io/badge/Django-5.0-092E20)
![Tests](https://img.shields.io/badge/tests-53%20passing-brightgreen)
![Coverage](https://img.shields.io/badge/coverage-92%25-brightgreen)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

A production-oriented clothing e-commerce backend built with Django + Django
REST Framework. Built in progressive phases — MVP → Business Logic → Tests →
Security → Optimization → Redis/Celery → Docker → CI/CD → Deployment —
rather than all at once, so every layer is tested before the next is built
on top of it.

**Live checks:** every push runs the full test suite, a lint pass, database
migrations, and a Docker build in CI before anything is considered "done."
See the badge above or the [`Actions`](../../actions) tab.

## What this demonstrates

- Designing a normalized, e-commerce-correct data model (Product ≠
  ProductVariant — inventory, SKUs, and pricing live on the variant)
- Concurrency-safe stock handling under simultaneous checkouts
  (`select_for_update`, tested with a double-reservation race scenario)
- Idempotent, atomic checkout and payment flows that are safe to retry after
  a dropped connection or a duplicated webhook callback
- An explicit, enforced order state machine rather than free-form status
  strings
- Real security review with a caught-and-fixed bug (JWT rotation blacklist
  was configured but its required app was never installed — refresh tokens
  weren't actually being revoked) rather than a checklist that was never
  exercised
- Diagnosing and fixing two N+1 query bugs — including one that silently
  bypassed Django's `prefetch_related` cache — with regression tests that
  assert a query-count ceiling so it can't come back unnoticed
- A CI pipeline that actually gates merges: lint → migrate → test with
  coverage → Docker build, in that order, so a broken build never reaches
  "deployable"

## Architecture

```
Client (web / mobile / Swagger)
        │
        ▼
   Django REST Framework  ──►  JWT auth (access/refresh, blacklist-on-rotate)
        │
        ├── accounts ──── custom User, addresses
        ├── catalog ───── category / brand / product / variant / images
        ├── inventory ─── select_for_update stock services + audit trail
        ├── cart ──────── server-computed pricing (client totals never trusted)
        ├── promotions ── coupon validation + discount calculation
        ├── orders ────── atomic/idempotent checkout, order state machine
        ├── payments ──── mock gateway, idempotent webhook callback handling
        ├── reviews ───── purchase-gated (delivered order required)
        ├── wishlist ──── add/remove/list, duplicate-safe
        └── notifications ─ in-app notifications + Celery task stubs
        │
        ▼
   PostgreSQL (transactional data)   Redis (Celery broker / cache)
```

## Features implemented

- Custom User model (email login), JWT auth with rotation + blacklist,
  addresses, password reset endpoints (token flow stubbed — see
  `PROGRESS.md`)
- Product / Category / Brand / ProductVariant / ProductImage catalog, with
  the Product ≠ ProductVariant rule enforced end-to-end
- Search, filtering (price / category / brand / size / color / rating) and
  pagination
- Concurrency-safe inventory with a full `StockMovement` audit trail
- Cart with server-side price/total recalculation
- Coupons: percentage/fixed, expiry, minimum order amount, usage limits
  (total + per-user), category/product restriction
- Atomic, idempotent checkout — safe to retry after a dropped response
- Order state machine (PENDING → PAID → PROCESSING → SHIPPED → DELIVERED,
  plus CANCELLED / REFUNDED / PAYMENT_FAILED) with enforced transitions
- Mock payment gateway with duplicate-callback protection and amount
  cross-checking against the order
- Wishlist (add/remove/list, unique constraint prevents duplicates)
- Reviews restricted to users with a delivered order for that exact product
- Security: CORS allow-listing, DRF rate limiting (10/min on
  auth endpoints), image upload validation (size cap + content-type +
  real-image verification), SECRET_KEY misconfiguration guard
- Swagger/OpenAPI docs via drf-spectacular (`/api/docs/`)
- 53 automated tests (92% coverage): unit, integration (full
  register → login → cart → checkout → payment journey), and query-count
  regression tests
- Dockerfile + docker-compose (Postgres, Redis, web, Celery worker)
- GitHub Actions CI: lint → migrate → test+coverage → Docker build

See [`PROGRESS.md`](PROGRESS.md) for the full 29-phase roadmap and exactly
what's done vs. still pending.

## Stack

Python 3.12 · Django 5 · Django REST Framework · PostgreSQL · Redis · Celery
· Pytest · Swagger/OpenAPI (drf-spectacular) · Docker · GitHub Actions

## Project layout

```
fashion_store/
├── config/            # settings, urls, wsgi/asgi, celery app
├── apps/
│   ├── accounts/      # custom user, auth, addresses
│   ├── catalog/       # category, brand, product, variant, images
│   ├── inventory/     # concurrency-safe stock services
│   ├── cart/          # cart + items, server-computed totals
│   ├── promotions/    # coupons
│   ├── orders/        # checkout service, order state machine
│   ├── payments/      # mock gateway, idempotent callbacks
│   ├── reviews/       # purchase-gated reviews
│   ├── wishlist/      # add/remove/list, duplicate-safe
│   └── notifications/ # in-app notifications + Celery tasks
├── tests/             # shared fixtures + full end-to-end integration test
├── requirements/      # base / dev / prod
├── Dockerfile
├── docker-compose.yml
└── .github/workflows/ci.yml
```

## Local setup

```bash
cp .env.example .env        # fill in real values
docker compose up --build   # postgres + redis + web + celery worker
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py seed_data   # sample catalog + a demo coupon
```

API docs: http://localhost:8000/api/docs/
Admin: http://localhost:8000/admin/

## Running tests

```bash
pip install -r requirements/dev.txt
pytest --cov=apps
```

## Environment variables

See [`.env.example`](.env.example) for the full list (database,
Redis/Celery, JWT lifetimes, CORS/CSRF origins, email). Secrets are never
committed — `.env` is gitignored.

## Critical backend rules enforced in code

- Never trust client-supplied prices or totals — cart/order totals are
  always recomputed server-side (`apps/cart/serializers.py`,
  `apps/orders/services.py`).
- Stock is validated and mutated only inside transactions with
  `select_for_update` (`apps/inventory/services.py`).
- Payment callbacks are idempotent and cross-check the amount against the
  order before crediting a sale (`apps/payments/services.py`).
- Reviews require a delivered `OrderItem` for that exact product
  (`apps/reviews/services.py`).
- Order status changes go through an explicit transition table — no
  arbitrary status writes (`apps/orders/models.py::Order.TRANSITIONS`).
- List/detail views prefetch related data before serializing — nested
  lookups read the prefetch cache instead of re-querying per row
  (`apps/cart/views.py::_serialize_cart`, `apps/catalog/serializers.py`).

## Deployment (Railway)

The backend is ready to deploy to [Railway](https://railway.app) (free
tier) as-is — `Procfile`, `requirements.txt`, `.python-version`, WhiteNoise
for static files, and `DATABASE_URL` support are already in place.

1. Push this repo to GitHub (already done if you're reading this on GitHub).
2. On Railway: **New Project → Deploy from GitHub repo** → select this repo.
3. **New → Database → PostgreSQL** in the same project — Railway wires up
   `DATABASE_URL` automatically.
4. On the web service, set these environment variables:
   - `DJANGO_SECRET_KEY` — a real generated key (see local setup below)
   - `DJANGO_DEBUG=False`
   - `DJANGO_ALLOWED_HOSTS` — your Railway domain, e.g. `yourapp.up.railway.app`
   - `CORS_ALLOWED_ORIGINS` / `CSRF_TRUSTED_ORIGINS` — your frontend's deployed
     URL (e.g. `https://yourapp.vercel.app`)
5. Deploy. The start command (`Procfile`) runs migrations, collects static
   files, and starts Gunicorn automatically on every deploy.
6. Create an admin user: Railway's dashboard → your service → **Shell** →
   `python manage.py createsuperuser`, or run `python manage.py seed_data`
   to populate demo products.

## License

MIT (adjust as needed before publishing).
