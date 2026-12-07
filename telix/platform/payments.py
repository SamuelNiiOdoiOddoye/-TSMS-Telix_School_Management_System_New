"""Provider-neutral payment webhook verification and idempotency."""

from __future__ import annotations

import hashlib
import hmac
import time
from dataclasses import dataclass
from typing import Any


class PaymentWebhookError(ValueError):
    """Raised for an untrusted or replayed payment event."""


class PaymentProviderPayloadAdapter:
    """Normalize authenticated Stripe and Paystack envelopes."""

    @staticmethod
    def normalize(provider: str, payload: dict[str, Any]) -> dict[str, Any]:
        if provider.strip().casefold() == "stripe":
            obj = payload.get("data", {}).get("object", {})
            metadata = obj.get("metadata", {})
            return {
                "event_id": str(payload.get("id", "")).strip(),
                "tenant_id": str(metadata.get("tenant_id", "")).strip(),
                "status": str(obj.get("status", payload.get("type", ""))).strip(),
                "amount_minor": obj.get("amount_received", obj.get("amount")),
                "currency": obj.get("currency", ""),
                "provider_reference": str(obj.get("payment_intent") or obj.get("id", "")).strip(),
            }
        if provider.strip().casefold() == "paystack":
            data = payload.get("data", {})
            metadata = data.get("metadata", {}) or {}
            customer = data.get("customer", {}) or {}
            customer_metadata = customer.get("metadata", {}) or {}
            return {
                "event_id": str(data.get("id") or data.get("reference", "")).strip(),
                "tenant_id": str(
                    metadata.get("tenant_id") or customer_metadata.get("tenant_id", "")
                ).strip(),
                "status": str(data.get("status", payload.get("event", ""))).strip(),
                "amount_minor": data.get("amount"),
                "currency": data.get("currency", ""),
                "provider_reference": str(data.get("reference", "")).strip(),
            }
        raise PaymentWebhookError(f"unsupported payment provider: {provider}")


@dataclass(frozen=True)
class PaymentEvent:
    event_id: str
    tenant_id: str
    status: str
    amount_minor: int
    currency: str
    provider_reference: str


class PaymentWebhookVerifier:
    def __init__(self, secret: bytes, tolerance_seconds: int = 300) -> None:
        if not secret or tolerance_seconds <= 0:
            raise ValueError("a webhook secret and positive tolerance are required")
        self._secret = secret
        self._tolerance_seconds = tolerance_seconds
        self._processed: set[str] = set()

    def verify(
        self, payload: bytes, signature: str, timestamp: int, event: dict[str, Any]
    ) -> PaymentEvent | None:
        if abs(int(time.time()) - timestamp) > self._tolerance_seconds:
            raise PaymentWebhookError("payment webhook timestamp is outside the replay window")
        signed = f"{timestamp}.".encode() + payload
        expected = hmac.new(self._secret, signed, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature):
            raise PaymentWebhookError("payment webhook signature is invalid")
        event_id = str(event.get("event_id", "")).strip()
        if not event_id:
            raise PaymentWebhookError("payment event ID is required")
        if event_id in self._processed:
            return None
        try:
            normalized = PaymentEvent(
                event_id,
                str(event["tenant_id"]),
                str(event["status"]),
                int(event["amount_minor"]),
                str(event["currency"]).upper(),
                str(event["provider_reference"]),
            )
        except (KeyError, TypeError, ValueError) as error:
            raise PaymentWebhookError("payment event payload is invalid") from error
        if (
            normalized.amount_minor <= 0
            or not normalized.tenant_id
            or not normalized.provider_reference
        ):
            raise PaymentWebhookError("payment event contains invalid values")
        self._processed.add(event_id)
        return normalized
