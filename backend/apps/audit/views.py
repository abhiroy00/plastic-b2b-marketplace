from rest_framework import generics

from apps.core.permissions import IsSuperAdmin

from .models import AuditLog
from .serializers import AuditLogSerializer


class AdminAuditLogListView(generics.ListAPIView):
    """Read-only, append-only audit trail (FR-ADM-02). Super Admin only."""

    permission_classes = [IsSuperAdmin]
    serializer_class = AuditLogSerializer
    filterset_fields = ["action", "target_type"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]
    queryset = AuditLog.objects.all()
