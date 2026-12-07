from telix.platform.keyring import BackupKeyRing
from cryptography.fernet import Fernet
from telix.platform.payments import PaymentEvent
from telix.platform.settlement import SettlementReconciler


def test_backup_key_ring_rotates_and_retire_previous_key():
    ring = BackupKeyRing()
    first = ring.current
    second = ring.rotate()
    assert second.version == 2
    assert ring.get(first.version).retired_at is not None
    escrow_key = Fernet.generate_key()
    wrapped = ring.export_wrapped(escrow_key)
    restored = BackupKeyRing.import_wrapped(wrapped, escrow_key)
    assert restored.current.material == ring.current.material


def test_settlement_reconciliation_surfaces_duplicates_and_unpaid_events():
    events = [
        PaymentEvent("1", "school", "paid", 100, "GHS", "ref-1"),
        PaymentEvent("2", "school", "paid", 100, "GHS", "ref-1"),
        PaymentEvent("3", "school", "failed", 100, "GHS", "ref-2"),
    ]
    matches, exceptions = SettlementReconciler().reconcile(events, set())
    assert [match.status for match in matches] == ["ready_for_review"]
    assert len(exceptions) == 2
