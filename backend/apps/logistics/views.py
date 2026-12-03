from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditAction, record_audit
from apps.core.permissions import IsCustomer, IsSeller, IsSuperAdmin
from apps.orders.models import Order
from apps.orders.selectors import orders_for_customer, orders_for_seller
from apps.orders.serializers import AdminOrderSerializer, CustomerOrderSerializer
from apps.organizations.selectors import customer_organization_for_user
from apps.sellers.selectors import seller_organization_for_user
from apps.sellers.services import get_or_create_seller_profile

from .selectors import shipments_for_admin, shipments_for_order
from .serializers import (
    AdminShipmentSerializer,
    DeliveryFailedSerializer,
    DeliveryNoteSerializer,
    DispatchOrderSerializer,
    ShipmentSerializer,
)
from .services import (
    complete_order,
    dispatch_order,
    mark_shipment_delivered,
    mark_shipment_delivery_failed,
    mark_shipment_in_transit,
    redispatch_order,
)


def _caller_seller_profile(user):
    organization = seller_organization_for_user(user)
    if organization is None:
        raise DRFValidationError(
            {"detail": "No seller organisation found for this account."}, code="not_found"
        )
    return get_or_create_seller_profile(organization)


def _caller_customer_organization(user):
    organization = customer_organization_for_user(user)
    if organization is None:
        raise DRFValidationError(
            {"detail": "No customer organisation found for this account."}, code="not_found"
        )
    return organization


def _owned_seller_order(user, pk) -> Order:
    return get_object_or_404(orders_for_seller(_caller_seller_profile(user)), pk=pk)


def _owned_customer_order(user, pk) -> Order:
    return get_object_or_404(orders_for_customer(_caller_customer_organization(user)), pk=pk)


class CustomerShipmentListView(APIView):
    """Read-only tracking view (D-05: status/carrier/tracking reference only,
    never an address or either party's contact details)."""

    permission_classes = [IsCustomer]

    @extend_schema(responses={200: ShipmentSerializer(many=True)})
    def get(self, request, pk):
        order = _owned_customer_order(request.user, pk)
        return Response(ShipmentSerializer(shipments_for_order(order), many=True).data)


class CustomerConfirmReceiptView(APIView):
    permission_classes = [IsCustomer]

    @extend_schema(request=None, responses={200: CustomerOrderSerializer})
    def post(self, request, pk):
        order = _owned_customer_order(request.user, pk)
        try:
            order = complete_order(order, actor=request.user)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.ORDER_COMPLETED,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(CustomerOrderSerializer(order).data)


class SellerShipmentListView(APIView):
    permission_classes = [IsSeller]

    @extend_schema(responses={200: ShipmentSerializer(many=True)})
    def get(self, request, pk):
        order = _owned_seller_order(request.user, pk)
        return Response(ShipmentSerializer(shipments_for_order(order), many=True).data)


class SellerDispatchOrderView(APIView):
    permission_classes = [IsSeller]

    @extend_schema(request=DispatchOrderSerializer, responses={201: ShipmentSerializer})
    def post(self, request, pk):
        order = _owned_seller_order(request.user, pk)
        serializer = DispatchOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            shipment = dispatch_order(order, actor=request.user, **serializer.validated_data)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.SHIPMENT_DISPATCHED,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(ShipmentSerializer(shipment).data, status=201)


class SellerMarkInTransitView(APIView):
    permission_classes = [IsSeller]

    @extend_schema(request=DeliveryNoteSerializer, responses={200: ShipmentSerializer})
    def post(self, request, pk):
        order = _owned_seller_order(request.user, pk)
        serializer = DeliveryNoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            shipment = mark_shipment_in_transit(
                order, actor=request.user, note=serializer.validated_data.get("note", "")
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.SHIPMENT_IN_TRANSIT,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(ShipmentSerializer(shipment).data)


class SellerMarkDeliveredView(APIView):
    permission_classes = [IsSeller]

    @extend_schema(request=DeliveryNoteSerializer, responses={200: ShipmentSerializer})
    def post(self, request, pk):
        order = _owned_seller_order(request.user, pk)
        serializer = DeliveryNoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            shipment = mark_shipment_delivered(
                order, actor=request.user, note=serializer.validated_data.get("note", "")
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.SHIPMENT_DELIVERED,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(ShipmentSerializer(shipment).data)


class SellerMarkDeliveryFailedView(APIView):
    permission_classes = [IsSeller]

    @extend_schema(request=DeliveryFailedSerializer, responses={200: ShipmentSerializer})
    def post(self, request, pk):
        order = _owned_seller_order(request.user, pk)
        serializer = DeliveryFailedSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            shipment = mark_shipment_delivery_failed(
                order, actor=request.user, reason=serializer.validated_data["reason"]
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.SHIPMENT_DELIVERY_FAILED,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(ShipmentSerializer(shipment).data)


class SellerRedispatchOrderView(APIView):
    permission_classes = [IsSeller]

    @extend_schema(request=DispatchOrderSerializer, responses={201: ShipmentSerializer})
    def post(self, request, pk):
        order = _owned_seller_order(request.user, pk)
        serializer = DispatchOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            shipment = redispatch_order(order, actor=request.user, **serializer.validated_data)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.SHIPMENT_REDISPATCHED,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(ShipmentSerializer(shipment).data, status=201)


class AdminShipmentListView(generics.ListAPIView):
    permission_classes = [IsSuperAdmin]
    serializer_class = AdminShipmentSerializer
    filterset_fields = ["status"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    queryset = shipments_for_admin()


class AdminShipmentOrderListView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(responses={200: AdminShipmentSerializer(many=True)})
    def get(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        return Response(AdminShipmentSerializer(shipments_for_order(order), many=True).data)


class AdminDispatchOrderView(APIView):
    """Super Admin override/monitoring - the normal path is the seller
    dispatching their own order."""

    permission_classes = [IsSuperAdmin]

    @extend_schema(request=DispatchOrderSerializer, responses={201: AdminShipmentSerializer})
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        serializer = DispatchOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            shipment = dispatch_order(order, actor=request.user, **serializer.validated_data)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.SHIPMENT_DISPATCHED,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(AdminShipmentSerializer(shipment).data, status=201)


class AdminMarkInTransitView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=DeliveryNoteSerializer, responses={200: AdminShipmentSerializer})
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        serializer = DeliveryNoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            shipment = mark_shipment_in_transit(
                order, actor=request.user, note=serializer.validated_data.get("note", "")
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.SHIPMENT_IN_TRANSIT,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(AdminShipmentSerializer(shipment).data)


class AdminMarkDeliveredView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=DeliveryNoteSerializer, responses={200: AdminShipmentSerializer})
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        serializer = DeliveryNoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            shipment = mark_shipment_delivered(
                order, actor=request.user, note=serializer.validated_data.get("note", "")
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.SHIPMENT_DELIVERED,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(AdminShipmentSerializer(shipment).data)


class AdminMarkDeliveryFailedView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=DeliveryFailedSerializer, responses={200: AdminShipmentSerializer})
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        serializer = DeliveryFailedSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            shipment = mark_shipment_delivery_failed(
                order, actor=request.user, reason=serializer.validated_data["reason"]
            )
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.SHIPMENT_DELIVERY_FAILED,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(AdminShipmentSerializer(shipment).data)


class AdminRedispatchOrderView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=DispatchOrderSerializer, responses={201: AdminShipmentSerializer})
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        serializer = DispatchOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            shipment = redispatch_order(order, actor=request.user, **serializer.validated_data)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.SHIPMENT_REDISPATCHED,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(AdminShipmentSerializer(shipment).data, status=201)


class AdminCompleteOrderView(APIView):
    permission_classes = [IsSuperAdmin]

    @extend_schema(request=None, responses={200: AdminOrderSerializer})
    def post(self, request, pk):
        order = get_object_or_404(Order, pk=pk)
        try:
            order = complete_order(order, actor=request.user)
        except DjangoValidationError as exc:
            raise DRFValidationError({"detail": exc.messages}, code="invalid_state") from exc
        record_audit(
            AuditAction.ORDER_COMPLETED,
            actor=request.user,
            target_type="order",
            target_id=str(order.id),
            request=request,
        )
        return Response(AdminOrderSerializer(order).data)
