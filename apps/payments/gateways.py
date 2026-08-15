"""
Mock payment gateway (Phase 12 MVP). Swap for a real provider (Stripe, etc.)
behind the same interface: initiate(amount) -> reference; the callback view
below simulates the provider webhook.
"""
import uuid


class MockGateway:
    name = "mock"

    def initiate(self, amount):
        return {"provider_reference": f"mock_{uuid.uuid4().hex}", "amount": amount}

    def verify_callback(self, payload: dict) -> bool:
        # In a real integration this verifies a signature header.
        return "provider_reference" in payload and "result" in payload
