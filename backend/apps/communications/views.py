from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.assignments.models import RequirementAssignment
from apps.audit.services import AuditAction, record_audit
from apps.core.permissions import IsCustomer, IsSeller, IsSuperAdmin
from apps.organizations.selectors import customer_organization_for_user
from apps.sellers.selectors import seller_organization_for_user
from apps.sellers.services import get_or_create_seller_profile

from .selectors import (
    messages_for_admin,
    messages_visible_to_customer,
    messages_visible_to_seller,
    thread_for_assignment,
    threads_for_admin,
)
from .serializers import (
    AdminMessageSerializer,
    AdminPostMessageSerializer,
    AdminThreadSerializer,
    MessageSerializer,
    PostMessageSerializer,
)
from .services import post_admin_message, post_customer_message, post_seller_message


def _caller_customer_organization(user):
    organization = customer_organization_for_user(user)
    if organization is None:
        raise DRFValidationError(
            {"detail": "No customer organisation found for this account."}, code="not_found"
        )
    return organization


def _caller_seller_profile(user):
    organization = seller_organization_for_user(user)
    if organization is None:
        raise DRFValidationError(
            {"detail": "No seller organisation found for this account."}, code="not_found"
        )
    return get_or_create_seller_profile(organization)


def _owned_customer_assignment(user, pk) -> RequirementAssignment:
    organization = _caller_customer_organization(user)
    return get_object_or_404(
        RequirementAssignment.objects.select_related("requirement"),
        pk=pk,
        requirement__customer_organization=organization,
    )


def _owned_seller_assignment(user, pk) -> RequirementAssignment:
    profile = _caller_seller_profile(user)
    return get_object_or_404(RequirementAssignment, pk=pk, seller_profile=profile)


class CustomerMessageListView(APIView):
    permission_classes = [IsCustomer]

    @extend_schema(responses={200: MessageSerializer(many=True)})
    def get(self, request, pk):
        assignment = _owned_customer_assignment(request.user, pk)
        thread = thread_for_assignment(assignment)
        messages = messages_visible_to_customer(thread) if thread else []
        return Response(MessageSerializer(messages, many=True).data)

    @extend_schema(request=PostMessageSerializer, responses={201: MessageSerializer})
    def post(self, request, pk):
        assignment = _owned_customer_assignment(request.user, pk)
        serializer = PostMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = post_customer_message(
            assignment, actor=request.user, body=serializer.validated_data["body"]
        )
        return Response(MessageSerializer(message).data, status=201)


class SellerMessageListView(APIView):
    permission_classes = [IsSeller]

    @extend_schema(responses={200: MessageSerializer(many=True)})
    def get(self, request, pk):
        assignment = _owned_seller_assignment(request.user, pk)
        thread = thread_for_assignment(assignment)
        messages = messages_visible_to_seller(thread) if thread else []
        return Response(MessageSerializer(messages, many=True).data)

    @extend_schema(request=PostMessageSerializer, responses={201: MessageSerializer})
    def post(self, request, pk):
        assignment = _owned_seller_assignment(request.user, pk)
        serializer = PostMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = post_seller_message(
            assignment, actor=request.user, body=serializer.validated_data["body"]
        )
        return Response(MessageSerializer(message).data, status=201)


class AdminThreadListView(generics.ListAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminThreadSerializer
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    queryset = threads_for_admin()


class AdminMessageListView(APIView):
    """Super Admin monitors every message on every assignment, and is the only
    party who may relay one side's message to the other (D-05)."""

    permission_classes = [IsSuperAdmin]

    @extend_schema(responses={200: AdminMessageSerializer(many=True)})
    def get(self, request, pk):
        assignment = get_object_or_404(RequirementAssignment, pk=pk)
        thread = thread_for_assignment(assignment)
        messages = messages_for_admin(thread) if thread else []
        return Response(AdminMessageSerializer(messages, many=True).data)

    @extend_schema(request=AdminPostMessageSerializer, responses={201: AdminMessageSerializer})
    def post(self, request, pk):
        assignment = get_object_or_404(RequirementAssignment, pk=pk)
        serializer = AdminPostMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = post_admin_message(
            assignment,
            actor=request.user,
            body=serializer.validated_data["body"],
            audience=serializer.validated_data["audience"],
        )
        record_audit(
            AuditAction.MESSAGE_RELAYED,
            actor=request.user,
            target_type="requirement_assignment",
            target_id=str(assignment.id),
            metadata={"audience": message.audience},
            request=request,
        )
        return Response(AdminMessageSerializer(message).data, status=201)
