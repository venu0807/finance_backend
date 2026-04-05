from rest_framework import serializers
from .models import FinancialRecord


class FinancialRecordSerializer(serializers.ModelSerializer):
    created_by_username = serializers.CharField(source="created_by.username", read_only=True)

    class Meta:
        model = FinancialRecord
        fields = (
            "id",
            "amount",
            "type",
            "category",
            "date",
            "notes",
            "created_by",
            "created_by_username",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_by", "created_by_username", "created_at", "updated_at")

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be a positive number.")
        return value

    def validate_type(self, value):
        if value not in (FinancialRecord.Type.INCOME, FinancialRecord.Type.EXPENSE):
            raise serializers.ValidationError("Type must be 'income' or 'expense'.")
        return value


class FinancialRecordUpdateSerializer(FinancialRecordSerializer):
    """All fields optional for partial updates."""
    class Meta(FinancialRecordSerializer.Meta):
        extra_kwargs = {field: {"required": False} for field in ("amount", "type", "category", "date")}
