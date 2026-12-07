import unittest

from telix.platform.payments import PaymentProviderPayloadAdapter, PaymentWebhookError


class PaymentProviderPayloadAdapterTests(unittest.TestCase):
    def test_normalizes_stripe_payment(self):
        event = PaymentProviderPayloadAdapter.normalize(
            "stripe",
            {
                "id": "evt_1",
                "type": "payment_intent.succeeded",
                "data": {
                    "object": {
                        "id": "pi_1",
                        "amount_received": 2500,
                        "currency": "usd",
                        "status": "succeeded",
                        "metadata": {"tenant_id": "school-1"},
                    }
                },
            },
        )
        self.assertEqual(event["event_id"], "evt_1")
        self.assertEqual(event["amount_minor"], 2500)

    def test_normalizes_paystack_transaction(self):
        event = PaymentProviderPayloadAdapter.normalize(
            "paystack",
            {
                "event": "charge.success",
                "data": {
                    "id": 12,
                    "reference": "ref-1",
                    "amount": 5000,
                    "currency": "GHS",
                    "status": "success",
                    "metadata": {"tenant_id": "school-1"},
                },
            },
        )
        self.assertEqual(event["event_id"], "12")
        self.assertEqual(event["tenant_id"], "school-1")

    def test_rejects_unknown_provider(self):
        with self.assertRaises(PaymentWebhookError):
            PaymentProviderPayloadAdapter.normalize("unknown", {})
