"""Transactional workflows for records with cross-row or audit invariants."""

from __future__ import annotations

import hashlib
import secrets
from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from tenancy.context import set_current_tenant
from schoolops.models import (
    Admission,
    AuditRecord,
    BackupRecord,
    FeePayment,
    FeeRefund,
    OfflineAuthorization,
    PaymentAllocation,
    RefundAllocation,
    RegisteredDevice,
    SchoolConfiguration,
    Student,
    StudentCharge,
    StudentStatusHistory,
)

SECRET_AUDIT_FIELDS = {"token_hash", "storage_key", "backup_key", "public_key"}


def _json_value(value: Any) -> Any:
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (int, float, str, bool)) or value is None:
        return value
    if isinstance(value, dict):
        return {str(key): _json_value(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_json_value(item) for item in value]
    return str(value)


def _money(value: Decimal) -> str:
    return str(value.quantize(Decimal("0.01")))


def model_snapshot(instance) -> dict[str, Any]:
    return {
        field.name: _json_value(getattr(instance, field.attname))
        for field in instance._meta.concrete_fields
        if field.name not in {"created_at", "updated_at", *SECRET_AUDIT_FIELDS}
    }


def record_audit(
    *,
    school_id,
    actor,
    event_type: str,
    object_type: str,
    object_id=None,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    request_id: str = "",
) -> AuditRecord:
    set_current_tenant(school_id)
    return AuditRecord.objects.create(
        school_id=school_id,
        actor=actor,
        event_type=event_type,
        object_type=object_type,
        object_id=object_id,
        before=before,
        after=after,
        request_id=request_id[:100],
    )


@transaction.atomic
def accept_admission(admission_id, *, school_id, actor) -> tuple[Admission, Student]:
    admission = Admission.objects.select_for_update().get(pk=admission_id, school_id=school_id)
    if admission.student_id:
        return admission, admission.student
    if admission.status not in {"submitted", "under_review"}:
        raise ValidationError("Only submitted or under-review applications can be accepted.")
    today = timezone.localdate()
    student = Student(
        school_id=school_id,
        admission_number=admission.application_number,
        first_name=admission.applicant_first_name,
        last_name=admission.applicant_last_name,
        date_of_birth=admission.date_of_birth,
        branch_id=admission.branch_id,
        status="active",
        admitted_on=today,
    )
    student.full_clean()
    student.save()
    history = StudentStatusHistory(
        school_id=school_id,
        student=student,
        status=student.status,
        effective_at=timezone.now(),
        changed_by=actor,
        notes="Admission accepted.",
    )
    history.full_clean()
    history.save()
    before = model_snapshot(admission)
    admission.student = student
    admission.status = "accepted"
    admission.decided_on = today
    admission.full_clean()
    admission.save(update_fields=["student", "status", "decided_on", "updated_at"])
    record_audit(
        school_id=school_id,
        actor=actor,
        event_type="admissions.accepted",
        object_type=admission._meta.label_lower,
        object_id=admission.pk,
        before=before,
        after=model_snapshot(admission),
    )
    record_audit(
        school_id=school_id,
        actor=actor,
        event_type="students.admitted",
        object_type=student._meta.label_lower,
        object_id=student.pk,
        after=model_snapshot(student),
    )
    record_audit(
        school_id=school_id,
        actor=actor,
        event_type="students.status_recorded",
        object_type=history._meta.label_lower,
        object_id=history.pk,
        after=model_snapshot(history),
    )
    return admission, student


@transaction.atomic
def allocate_payment(
    *, school_id, actor, payment_id, charge_id, amount: Decimal
) -> PaymentAllocation:
    payment = FeePayment.objects.select_for_update().get(pk=payment_id, school_id=school_id)
    charge = StudentCharge.objects.select_for_update().get(pk=charge_id, school_id=school_id)
    if payment.student_id != charge.student_id:
        raise ValidationError("Payment and charge must belong to the same student.")
    if payment.status != "completed":
        raise ValidationError("Only completed payments can be allocated.")
    if amount <= 0:
        raise ValidationError("Allocation amount must be positive.")
    allocated = PaymentAllocation.objects.filter(school_id=school_id, payment=payment).aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0")
    if allocated + amount > payment.amount:
        raise ValidationError("Allocation exceeds the unallocated payment balance.")
    paid_to_charge = PaymentAllocation.objects.filter(
        school_id=school_id, charge=charge, payment__status="completed"
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
    refunded_from_charge = RefundAllocation.objects.filter(
        school_id=school_id, charge=charge, refund__status="completed"
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
    if paid_to_charge + amount > charge.amount + refunded_from_charge:
        raise ValidationError("Allocation exceeds the charge balance.")
    allocation = PaymentAllocation(
        school_id=school_id, payment=payment, charge=charge, amount=amount
    )
    allocation.full_clean()
    allocation.save()
    record_audit(
        school_id=school_id,
        actor=actor,
        event_type="finance.payment_allocated",
        object_type=allocation._meta.label_lower,
        object_id=allocation.pk,
        after=model_snapshot(allocation),
    )
    return allocation


@transaction.atomic
def create_refund(
    *, school_id, actor, payment_id, refund_number, amount: Decimal, refunded_at, reason
) -> FeeRefund:
    payment = FeePayment.objects.select_for_update().get(pk=payment_id, school_id=school_id)
    if payment.status != "completed":
        raise ValidationError("Only completed payments can be refunded.")
    if amount <= 0:
        raise ValidationError("Refund amount must be positive.")
    refunded = FeeRefund.objects.filter(
        school_id=school_id, payment=payment, status="completed"
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
    if refunded + amount > payment.amount:
        raise ValidationError("Refund total cannot exceed the payment amount.")
    refund = FeeRefund(
        school_id=school_id,
        payment=payment,
        refund_number=refund_number,
        amount=amount,
        refunded_at=refunded_at,
        reason=reason,
        status="completed",
    )
    refund.full_clean()
    refund.save()
    record_audit(
        school_id=school_id,
        actor=actor,
        event_type="finance.refund_created",
        object_type=refund._meta.label_lower,
        object_id=refund.pk,
        after=model_snapshot(refund),
    )
    return refund


@transaction.atomic
def allocate_refund(*, school_id, actor, refund_id, charge_id, amount: Decimal) -> RefundAllocation:
    refund = FeeRefund.objects.select_for_update().get(pk=refund_id, school_id=school_id)
    charge = StudentCharge.objects.select_for_update().get(pk=charge_id, school_id=school_id)
    if refund.payment.student_id != charge.student_id:
        raise ValidationError("Refund and charge must belong to the same student.")
    if refund.status != "completed":
        raise ValidationError("Only completed refunds can be allocated.")
    if amount <= 0:
        raise ValidationError("Refund allocation amount must be positive.")
    allocated = RefundAllocation.objects.filter(school_id=school_id, refund=refund).aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0")
    if allocated + amount > refund.amount:
        raise ValidationError("Allocation exceeds the unallocated refund balance.")
    refundable = PaymentAllocation.objects.filter(
        school_id=school_id, charge=charge, payment=refund.payment
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
    already_refunded = RefundAllocation.objects.filter(
        school_id=school_id, charge=charge, refund__payment=refund.payment
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
    if already_refunded + amount > refundable:
        raise ValidationError("Refund allocation exceeds the amount paid against this charge.")
    allocation = RefundAllocation(school_id=school_id, refund=refund, charge=charge, amount=amount)
    allocation.full_clean()
    allocation.save()
    record_audit(
        school_id=school_id,
        actor=actor,
        event_type="finance.refund_allocated",
        object_type=allocation._meta.label_lower,
        object_id=allocation.pk,
        after=model_snapshot(allocation),
    )
    return allocation


def student_statement(*, school_id, student_id) -> dict[str, Any]:
    student = Student.objects.get(pk=student_id, school_id=school_id)
    charges = list(
        StudentCharge.objects.filter(school_id=school_id, student=student).order_by(
            "due_on", "created_at"
        )
    )
    charge_ids = [charge.pk for charge in charges]
    paid_by_charge = {
        row["charge_id"]: row["total"]
        for row in PaymentAllocation.objects.filter(
            school_id=school_id, charge_id__in=charge_ids, payment__status="completed"
        )
        .values("charge_id")
        .annotate(total=Sum("amount"))
    }
    refunded_by_charge = {
        row["charge_id"]: row["total"]
        for row in RefundAllocation.objects.filter(
            school_id=school_id, charge_id__in=charge_ids, refund__status="completed"
        )
        .values("charge_id")
        .annotate(total=Sum("amount"))
    }
    gross_payments = FeePayment.objects.filter(
        school_id=school_id, student=student, status="completed"
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
    gross_refunds = FeeRefund.objects.filter(
        school_id=school_id, payment__student=student, status="completed"
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
    allocated_payments = sum(paid_by_charge.values(), Decimal("0"))
    allocated_refunds = sum(refunded_by_charge.values(), Decimal("0"))
    currency = (
        SchoolConfiguration.objects.filter(school_id=school_id)
        .values_list("currency", flat=True)
        .first()
        or "USD"
    )
    lines = []
    total_charged = Decimal("0")
    total_paid = Decimal("0")
    total_refunded = Decimal("0")
    for charge in charges:
        paid = paid_by_charge.get(charge.pk, Decimal("0"))
        refunded = refunded_by_charge.get(charge.pk, Decimal("0"))
        total_charged += charge.amount
        total_paid += paid
        total_refunded += refunded
        lines.append(
            {
                "charge_id": str(charge.pk),
                "description": charge.description,
                "amount": _money(charge.amount),
                "paid": _money(paid),
                "refunded": _money(refunded),
                "balance": _money(charge.amount - paid + refunded),
                "due_on": charge.due_on.isoformat() if charge.due_on else None,
            }
        )
    return {
        "student_id": str(student.pk),
        "admission_number": student.admission_number,
        "currency": currency,
        "charges": lines,
        "total_charged": _money(total_charged),
        "total_paid": _money(gross_payments),
        "total_refunded": _money(gross_refunds),
        "allocated_paid": _money(allocated_payments),
        "allocated_refunded": _money(allocated_refunds),
        "unallocated_credit": _money(
            gross_payments - allocated_payments - gross_refunds + allocated_refunds
        ),
        "balance": _money(total_charged - gross_payments + gross_refunds),
    }


@transaction.atomic
def issue_offline_authorization(
    *, school_id, actor, device_id, expires_at, scopes: list[str]
) -> tuple[OfflineAuthorization, str]:
    allowed_scopes = {"students.view", "attendance.record"}
    if not scopes or len(set(scopes)) != len(scopes) or not set(scopes) <= allowed_scopes:
        raise ValidationError("Offline authorization contains unsupported scopes.")
    now = timezone.now()
    if expires_at <= now or expires_at > now + timedelta(days=7):
        raise ValidationError("Offline authorization expiry must be within the next seven days.")
    device = RegisteredDevice.objects.select_for_update().get(
        pk=device_id, school_id=school_id, status="active", owner=actor
    )
    token = secrets.token_urlsafe(48)
    authorization = OfflineAuthorization(
        school_id=school_id,
        device=device,
        token_hash=hashlib.sha256(token.encode("utf-8")).hexdigest(),
        scopes=sorted(scopes),
        expires_at=expires_at,
        issued_by=actor,
    )
    authorization.full_clean()
    authorization.save()
    record_audit(
        school_id=school_id,
        actor=actor,
        event_type="devices.offline_authorization_issued",
        object_type=authorization._meta.label_lower,
        object_id=authorization.pk,
        after={
            "device_id": str(device.pk),
            "scopes": authorization.scopes,
            "expires_at": expires_at.isoformat(),
        },
    )
    return authorization, token


def validate_offline_authorization(*, school_id, token: str, required_scope: str):
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    authorization = (
        OfflineAuthorization.objects.select_related("device")
        .filter(
            school_id=school_id,
            token_hash=digest,
            revoked_at__isnull=True,
            expires_at__gt=timezone.now(),
            device__status="active",
        )
        .first()
    )
    if authorization is None or required_scope not in authorization.scopes:
        return None
    return authorization


@transaction.atomic
def record_backup(*, school_id, backup_key, started_at, status, **metadata) -> BackupRecord:
    """Persist trusted backup-runner output; this does not execute a backup."""
    set_current_tenant(school_id)
    record = BackupRecord(
        school_id=school_id,
        backup_key=backup_key,
        started_at=started_at,
        status=status,
        **metadata,
    )
    record.full_clean()
    record.save()
    record_audit(
        school_id=school_id,
        actor=None,
        event_type="backups.recorded",
        object_type=record._meta.label_lower,
        object_id=record.pk,
        after={
            "status": record.status,
            "started_at": record.started_at.isoformat(),
            "completed_at": record.completed_at.isoformat() if record.completed_at else None,
            "size_bytes": record.size_bytes,
            "sha256": record.sha256,
        },
    )
    return record
