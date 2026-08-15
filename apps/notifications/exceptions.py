"""
Phase 19 — a consistent, non-leaking error envelope for every DRF exception.
Registered as REST_FRAMEWORK.EXCEPTION_HANDLER in settings.
"""
from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        response.data = {
            "error": {
                "status_code": response.status_code,
                "detail": response.data,
            }
        }
    return response
