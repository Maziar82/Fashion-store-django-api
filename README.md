# Fashion Store — Django E-commerce Backend

A production-oriented clothing e-commerce backend built with Django + DRF.
Built in progressive phases (MVP → Business Logic → Tests → Security →
Optimization → Redis/Celery → Docker → CI/CD → Deployment).

## Features implemented so far

- Custom User model (email login), JWT auth, addresses, password reset stubs
- Product / Category / Brand / ProductVariant / ProductImage catalog,
  with the Product ≠ ProductVariant rule enforced (stock lives on the variant)
- Search, filtering (price/category/brand/size/color/rating) and pagination
- Concurrency-safe inventory (`select_for_update`) with a full audit trail
  (`StockMovement`)
- Cart with server-side price/total recalculation (client totals are never trusted)
- Coupons: percentage/fixed, expiry, minimum order amount, usage limits
  (total + per-user), category/product restriction
- Atomic, idempotent checkout — safe to retry after a dropped response
- Order state machine (PENDING → PAID → PROCESSING → SHIPPED → DELIVERED,
  plus CANCELLED / REFUNDED / PAYMENT_FAILED) with enforced transitions
- Mock payment gateway with duplicate-callback protection and amount
  cross-checking
- Reviews restricted to users with a delivered order for that product
- Notification model + Celery task stubs for async email/order updates
- Swagger/OpenAPI docs via drf-spectacular (`/api/docs/`)
- Pytest test suite covering inventory concurrency, checkout idempotency,
  and duplicate payment callbacks
- Dockerfile + docker-compose (Postgres, Redis, web, Celery worker)
- GitHub Actions CI (lint → migrate → test+coverage → docker build)

See `PROGRESS.md` for exactly what's done vs. still pending against the
full 29-phase roadmap.

## Stack

Python · Django · Django REST Framework · PostgreSQL · Redis · Celery ·
Pytest · Swagger/OpenAPI · Docker · GitHub Actions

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
│   └── notifications/ # in-app notifications + Celery tasks
├── tests/             # shared pytest fixtures (conftest.py)
├── requirements/       # base / dev / prod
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
```

API docs: http://localhost:8000/api/docs/
Admin: http://localhost:8000/admin/

## Running tests

```bash
pip install -r requirements/dev.txt
pytest --cov=apps
```

## Environment variables

See `.env.example` for the full list (database, Redis/Celery, JWT
lifetimes, email). Secrets are never committed — `.env` is gitignored.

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

## License

MIT (adjust as needed before publishing).
