"""Initial health, session-authentication, and authorization endpoints."""

from __future__ import annotations

from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.db import DatabaseError, connection, transaction
from django.http import HttpRequest
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.models import PermissionDelegation, PermissionProfile
from accounts.permissions import ACCOUNT_MANAGE, SCHOOL_VIEW, HasSchoolPermission
from accounts.serializers import (
    AuthenticatedUserSerializer,
    LoginSerializer,
    PasswordChangeSerializer,
    PermissionProfileSerializer,
    UserCreateSerializer,
    PermissionDelegationSerializer,
)
from tenancy.context import set_current_tenant
from tenancy.models import School
from records.audit import AuditEventService


class AtomicAPIView(APIView):
    """Keep tenant context and every ORM operation on the same transaction."""

    def dispatch(self, request, *args, **kwargs):
        with transaction.atomic():
            return super().dispatch(request, *args, **kwargs)


class TenantAPIView(AtomicAPIView):
    """Authenticate first, then bind the trusted user's school to PostgreSQL RLS."""

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if request.user.is_authenticated:
            set_current_tenant(request.user.school_id)


class HealthView(AtomicAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request: HttpRequest) -> Response:
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except DatabaseError:
            return Response({"status": "unavailable"}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response({"status": "ok"})


class CsrfTokenView(AtomicAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request: HttpRequest) -> Response:
        return Response({"csrfToken": get_token(request)})


@method_decorator(csrf_protect, name="dispatch")
class LoginView(AtomicAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request: HttpRequest) -> Response:
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {"detail": "Invalid school, email, or password."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        school_id = serializer.validated_data["school_id"]
        # A supplied school id only chooses the credential namespace. It grants
        # no access: the tenant RLS policy scopes the subsequent user lookup and
        # the password must still authenticate an active member of this school.
        set_current_tenant(school_id)
        school = School.objects.filter(pk=school_id).first()
        user = (
            authenticate(
                request,
                username=serializer.validated_data["email"],
                password=serializer.validated_data["password"],
                school_id=school.pk,
            )
            if school
            else None
        )
        if user is None:
            return Response(
                {"detail": "Invalid school, email, or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        login(request, user)
        request.session["school_id"] = str(user.school_id)
        return Response({"user": AuthenticatedUserSerializer(user).data})


class LogoutView(TenantAPIView):
    def post(self, request: HttpRequest) -> Response:
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PasswordChangeView(TenantAPIView):
    permission_classes = [IsAuthenticated]

    def post(self, request: HttpRequest) -> Response:
        serializer = PasswordChangeSerializer(data=request.data, context={"request": request})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        request.user.set_validated_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        update_session_auth_hash(request, request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(TenantAPIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: HttpRequest) -> Response:
        return Response({"user": AuthenticatedUserSerializer(request.user).data})


class CurrentSchoolView(TenantAPIView):
    permission_classes = [IsAuthenticated, HasSchoolPermission]
    required_permission = SCHOOL_VIEW

    def get(self, request: HttpRequest) -> Response:
        school = School.objects.get(pk=request.user.school_id)
        return Response({"id": str(school.pk), "name": school.name, "slug": school.slug})


class PermissionProfileListView(TenantAPIView):
    permission_classes = [IsAuthenticated, HasSchoolPermission]
    required_permission = ACCOUNT_MANAGE

    def get(self, request: HttpRequest) -> Response:
        profiles = PermissionProfile.objects.filter(school_id=request.user.school_id)
        return Response(PermissionProfileSerializer(profiles, many=True).data)


class UserCreateView(TenantAPIView):
    permission_classes = [IsAuthenticated, HasSchoolPermission]
    required_permission = ACCOUNT_MANAGE

    def post(self, request: HttpRequest) -> Response:
        serializer = UserCreateSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        AuditEventService().append(
            request.user.school_id,
            str(request.user.pk),
            "account.created",
            {
                "user_id": str(user.pk),
                "access_category": user.access_category,
                "official_position": user.official_position,
            },
        )
        return Response(AuthenticatedUserSerializer(user).data, status=status.HTTP_201_CREATED)


class DelegationListCreateView(TenantAPIView):
    permission_classes = [IsAuthenticated, HasSchoolPermission]
    required_permission = ACCOUNT_MANAGE

    def get(self, request: HttpRequest) -> Response:
        rows = PermissionDelegation.objects.filter(school_id=request.user.school_id).order_by(
            "-created_at"
        )
        return Response(
            PermissionDelegationSerializer(rows, many=True, context={"request": request}).data
        )

    def post(self, request: HttpRequest) -> Response:
        serializer = PermissionDelegationSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        delegation = serializer.save()
        AuditEventService().append(
            request.user.school_id,
            str(request.user.pk),
            "delegation.created",
            {
                "delegation_id": str(delegation.pk),
                "delegate_id": str(delegation.delegate_id),
                "permission": delegation.permission_id,
            },
        )
        return Response(
            PermissionDelegationSerializer(delegation, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class DelegationDecisionView(TenantAPIView):
    permission_classes = [IsAuthenticated, HasSchoolPermission]
    required_permission = ACCOUNT_MANAGE

    def post(self, request: HttpRequest, pk, decision: str) -> Response:
        delegation = PermissionDelegation.objects.get(pk=pk, school_id=request.user.school_id)
        if decision == "approve":
            delegation.approve(request.user)
        elif decision == "reject":
            delegation.reject(request.user)
        else:
            return Response(
                {"detail": "Unsupported delegation decision."}, status=status.HTTP_400_BAD_REQUEST
            )
        AuditEventService().append(
            request.user.school_id,
            str(request.user.pk),
            f"delegation.{decision}",
            {"delegation_id": str(delegation.pk)},
        )
        return Response(
            PermissionDelegationSerializer(delegation, context={"request": request}).data
        )
