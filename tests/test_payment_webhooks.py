import hashlib
import hmac
import json
import time

import pytest

from telix.platform.payments import PaymentWebhookError, PaymentWebhookVerifier


def test_payment_webhook_verifies_and_deduplicates_events():
    secret = b"test-secret"
    verifier = PaymentWebhookVerifier(secret)
    payload = json.dumps({"event_id": "evt-1"}).encode()
    timestamp = int(time.time())
    signature = hmac.new(secret, f"{timestamp}.".encode() + payload, hashlib.sha256).hexdigest()
    event = {
        "event_id": "evt-1",
        "tenant_id": "school-1",
        "status": "paid",
        "amount_minor": 1000,
        "currency": "ghs",
        "provider_reference": "pay-1",
    }
    assert verifier.verify(payload, signature, timestamp, event).currency == "GHS"
    assert verifier.verify(payload, signature, timestamp, event) is None
    with pytest.raises(PaymentWebhookError):
        verifier.verify(payload, "bad", timestamp, event)
