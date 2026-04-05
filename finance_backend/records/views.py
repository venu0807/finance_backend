from django.utils import timezone
from rest_framework import generics, status, permissions
from rest_framework.response import Response

from users.permissions import CanAccessRecords
from .models import FinancialRecord
from .serializers import FinancialRecordSerializer, FinancialRecordUpdateSerializer
from .filters import FinancialRecordFilter


class FinancialRecordListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/records/  — list records (all authenticated users, filters supported)
    POST /api/records/  — create record (admin only)
    """
    serializer_class = FinancialRecordSerializer
    permission_classes = [CanAccessRecords]
    filterset_class = FinancialRecordFilter
    search_fields = ["category", "notes"]
    ordering_fields = ["date", "amount", "created_at", "category"]
    ordering = ["-date"]

    def get_queryset(self):
        return FinancialRecord.objects.filter(is_deleted=False)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def list(self, request, *args, **kwargs):
        qs = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(qs)
        serializer = self.get_serializer(page or qs, many=True)
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response({"success": True, "count": qs.count(), "data": serializer.data})

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return Response({"success": True, "message": "Record created.", "data": serializer.data}, status=201)


class FinancialRecordDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    /api/records/<id>/  — retrieve (all authenticated users)
    PATCH  /api/records/<id>/  — update (admin only)
    DELETE /api/records/<id>/  — soft delete (admin only)
    """
    permission_classes = [CanAccessRecords]

    def get_queryset(self):
        return FinancialRecord.objects.filter(is_deleted=False)

    def get_serializer_class(self):
        return FinancialRecordUpdateSerializer if self.request.method in ("PUT", "PATCH") else FinancialRecordSerializer

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        return Response({"success": True, "data": FinancialRecordSerializer(instance).data})

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", True)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"success": True, "message": "Record updated.", "data": serializer.data})

    def destroy(self, request, *args, **kwargs):
        """Soft delete: sets is_deleted=True instead of removing from DB."""
        instance = self.get_object()
        instance.is_deleted = True
        instance.deleted_at = timezone.now()
        instance.deleted_by = request.user
        instance.save()
        return Response({"success": True, "message": "Record deleted."}, status=200)
