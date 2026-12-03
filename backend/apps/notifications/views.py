from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Notification
from .selectors import notifications_for_user, unread_count_for_user
from .serializers import NotificationSerializer
from .services import mark_all_read, mark_read


class MyNotificationListView(generics.ListAPIView):
    """Available to any signed-in party - a notification is already scoped to
    its recipient at creation time (see ``services.notify``)."""

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = NotificationSerializer
    filterset_fields = ["is_read", "notif_type"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Notification.objects.none()
        return notifications_for_user(self.request.user)


class MyUnreadCountView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        responses={200: {"type": "object", "properties": {"unread_count": {"type": "integer"}}}}
    )
    def get(self, request):
        return Response({"unread_count": unread_count_for_user(request.user)})


class MyNotificationMarkReadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(request=None, responses={200: NotificationSerializer})
    def post(self, request, pk):
        notification = get_object_or_404(notifications_for_user(request.user), pk=pk)
        notification = mark_read(notification)
        return Response(NotificationSerializer(notification).data)


class MyNotificationMarkAllReadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        request=None,
        responses={200: {"type": "object", "properties": {"marked": {"type": "integer"}}}},
    )
    def post(self, request):
        marked = mark_all_read(request.user)
        return Response({"marked": marked})
