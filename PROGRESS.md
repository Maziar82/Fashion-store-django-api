# Roadmap Progress

Tracking against the 29-phase plan. Update this file as work continues in
future sessions so nothing gets rebuilt or skipped.

## Done
- [x] Phase 1 — Requirements & user flows (roles, flow implicit in models)
- [x] Phase 2 — Database design (all core models across apps)
- [x] Phase 3 — Django app architecture (apps/ split as specified)
- [x] Phase 4 — Auth (custom user, JWT login/refresh, register, me, addresses)
- [x] Phase 5 — Product catalog (category/brand/product/variant/images)
- [x] Phase 6 — Search & filtering (ProductFilter + search/ordering)
- [x] Phase 7 — Inventory (select_for_update services + StockMovement audit)
- [x] Phase 8 — Cart (server-side pricing, no client-trusted totals)
- [x] Phase 10 — Checkout (atomic, idempotent)
- [x] Phase 11 — Orders (state machine with enforced transitions)
- [x] Phase 12 — Payment (mock gateway, duplicate-callback protection)
- [x] Phase 13 — Coupons (percentage/fixed, limits, restrictions)
- [x] Phase 14 — Reviews (delivered-purchase eligibility, no duplicates)
- [x] Phase 15 — Notifications (model + Celery task stubs)
- [x] Phase 16 — Redis & Celery (broker wired in settings + celery.py)
- [x] Phase 17 (partial) — Automated tests for inventory, checkout, payments
- [x] Phase 21 — Swagger/OpenAPI (drf-spectacular wired, /api/docs/)
- [x] Phase 22 — Docker (Dockerfile + docker-compose: db/redis/web/celery)
- [x] Phase 23 — CI/CD (GitHub Actions: lint, migrate, test+coverage, build)
- [x] Phase 28 (partial) — README

## Not started yet
- [ ] Phase 9 — Wishlist
- [ ] Phase 17 — Full test coverage (accounts, catalog, cart, coupons, permissions)
- [ ] Phase 18 — Full integration test walking the entire user journey
- [ ] Phase 19 — Security review (CORS, rate limiting, upload validation, secrets audit)
- [ ] Phase 20 — DB optimization pass (indexes review, N+1 query audit)
- [ ] Phase 24 — Actual production deployment (server, HTTPS, backups, logging)
- [ ] Phase 25 — Load & stress testing
- [ ] Phase 26 — Dedicated final bug-hunt pass
- [ ] Phase 27 — Regression test suite tied to specific fixed bugs
- [ ] Phase 28 — Full README polish (screenshots, DB diagram, setup walkthrough)
- [ ] Phase 29 — Client delivery checklist walkthrough

## Known gaps / TODOs left in code
- Email sending is stubbed (`apps/notifications/tasks.py`) — needs a real
  backend (SMTP/SES/etc.) wired to `EMAIL_*` settings.
- Password reset endpoints return placeholder responses — token
  generation/validation not yet implemented.
- Migrations have not been generated (no DB available in this environment) —
  run `python manage.py makemigrations` once you have Postgres running.
- No `requirements.txt` has been pip-installed/tested in this sandbox
  (no network access here) — validate the full flow locally or in CI.
