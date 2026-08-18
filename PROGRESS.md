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
- [x] Phase 9 — Wishlist (add/remove/list, unique constraint prevents duplicates, tested)
- [x] Phase 18 — Integration test walking register → login → browse → cart →
      checkout → payment → order (tests/test_integration_journey.py)
- [x] Phase 19 — Security review: CORS (django-cors-headers, allow-listed
      origins), rate limiting (DRF throttling — 10/min on auth endpoints,
      global anon/user caps), upload validation (size cap + content-type +
      real-image verification via Pillow), fixed a real bug where JWT
      BLACKLIST_AFTER_ROTATION was on but the required token_blacklist app
      was never installed (refresh tokens weren't actually being revoked),
      SECRET_KEY guard (refuses to boot with the dev placeholder if DEBUG=False),
      CSRF_TRUSTED_ORIGINS, explicit X_FRAME_OPTIONS, object/role permissions
      re-verified with tests (non-staff blocked from writing to catalog)
- [x] Phase 17 — Full test coverage: accounts (register/login/me/address
      ownership), catalog (search/filter/ordering/pagination/draft-exclusion),
      cart (add/update/remove/clear/server-side pricing), promotions
      (discount calc, expiry, minimum order, invalid code via API)
- [x] Phase 20 — DB optimization: found and fixed two real N+1 bugs (cart
      views weren't prefetching item→variant→product before serializing;
      `get_primary_image` on Product/Wishlist serializers called
      `.filter()` on a relation, which silently bypasses Django's
      `prefetch_related` cache and re-queries per row). Added
      `django_assert_max_num_queries` regression tests so this can't
      silently regress again.
- [x] Phase 28 — README polish: CI badge, architecture diagram, "what this
      demonstrates" section for a reviewing employer, full setup/test
      instructions

## Not started yet
- [ ] Phase 24 — Actual production deployment (server, HTTPS, backups, logging)
- [ ] Phase 25 — Load & stress testing
- [ ] Phase 26 — Dedicated final bug-hunt pass
- [ ] Phase 27 — Regression test suite tied to specific fixed bugs
- [ ] Phase 29 — Client delivery checklist walkthrough

## Known gaps / TODOs left in code
- `CORS_ALLOWED_ORIGINS` / `CSRF_TRUSTED_ORIGINS` default to `localhost:3000` —
  update these to the real frontend domain(s) before deploying.
- Email sending is stubbed (`apps/notifications/tasks.py`) — needs a real
  backend (SMTP/SES/etc.) wired to `EMAIL_*` settings.
- Password reset endpoints return placeholder responses — token
  generation/validation not yet implemented.
- Migrations have not been generated (no DB available in this environment) —
  run `python manage.py makemigrations` once you have Postgres running.
- No `requirements.txt` has been pip-installed/tested in this sandbox
  (no network access here) — validate the full flow locally or in CI.
