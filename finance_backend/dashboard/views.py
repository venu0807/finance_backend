from decimal import Decimal
from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncMonth, TruncWeek
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

from users.permissions import CanAccessDashboard
from records.models import FinancialRecord


def _active_records():
    return FinancialRecord.objects.filter(is_deleted=False)


class SummaryView(APIView):
    """
    GET /api/dashboard/summary/
    Returns total income, total expenses, net balance, and record count.
    Optional query params: ?year=2024 &month=6
    All authenticated users can access.
    """
    permission_classes = [CanAccessDashboard]

    def get(self, request):
        qs = _active_records()

        year = request.query_params.get("year")
        month = request.query_params.get("month")
        if year:
            qs = qs.filter(date__year=year)
        if month:
            qs = qs.filter(date__month=month)

        totals = qs.aggregate(
            total_income=Sum("amount", filter=Q(type="income")),
            total_expenses=Sum("amount", filter=Q(type="expense")),
            total_records=Count("id"),
        )

        income = totals["total_income"] or Decimal("0")
        expenses = totals["total_expenses"] or Decimal("0")
        net = income - expenses

        return Response({
            "success": True,
            "data": {
                "total_income": income,
                "total_expenses": expenses,
                "net_balance": net,
                "total_records": totals["total_records"],
                "filters": {"year": year, "month": month},
            }
        })


class CategoryBreakdownView(APIView):
    """
    GET /api/dashboard/categories/
    Returns per-category totals broken down by type.
    Optional: ?type=income|expense &year=2024
    """
    permission_classes = [CanAccessDashboard]

    def get(self, request):
        qs = _active_records()

        record_type = request.query_params.get("type")
        year = request.query_params.get("year")
        if record_type:
            qs = qs.filter(type=record_type)
        if year:
            qs = qs.filter(date__year=year)

        breakdown = (
            qs.values("category", "type")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("-total")
        )

        return Response({"success": True, "data": list(breakdown)})


class MonthlyTrendsView(APIView):
    """
    GET /api/dashboard/trends/monthly/
    Returns monthly income and expense totals.
    Optional: ?year=2024
    """
    permission_classes = [CanAccessDashboard]

    def get(self, request):
        qs = _active_records()
        year = request.query_params.get("year")
        if year:
            qs = qs.filter(date__year=year)

        monthly = (
            qs.annotate(month=TruncMonth("date"))
            .values("month", "type")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("month", "type")
        )

        # Reshape: { "2024-01": { income: X, expense: Y }, ... }
        trends = {}
        for row in monthly:
            key = row["month"].strftime("%Y-%m")
            if key not in trends:
                trends[key] = {"month": key, "income": 0, "expense": 0, "net": 0}
            trends[key][row["type"]] = float(row["total"])

        for k in trends:
            trends[k]["net"] = trends[k]["income"] - trends[k]["expense"]

        return Response({"success": True, "data": sorted(trends.values(), key=lambda x: x["month"])})


class WeeklyTrendsView(APIView):
    """
    GET /api/dashboard/trends/weekly/
    Returns weekly totals for the past N weeks (default 12).
    """
    permission_classes = [CanAccessDashboard]

    def get(self, request):
        qs = _active_records()
        weeks = int(request.query_params.get("weeks", 12))

        cutoff = timezone.now().date()
        from datetime import timedelta
        cutoff = cutoff - timedelta(weeks=weeks)
        qs = qs.filter(date__gte=cutoff)

        weekly = (
            qs.annotate(week=TruncWeek("date"))
            .values("week", "type")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("week", "type")
        )

        trends = {}
        for row in weekly:
            key = row["week"].strftime("%Y-%m-%d")
            if key not in trends:
                trends[key] = {"week_start": key, "income": 0, "expense": 0, "net": 0}
            trends[key][row["type"]] = float(row["total"])

        for k in trends:
            trends[k]["net"] = trends[k]["income"] - trends[k]["expense"]

        return Response({"success": True, "data": sorted(trends.values(), key=lambda x: x["week_start"])})


class RecentActivityView(APIView):
    """
    GET /api/dashboard/recent/
    Returns the most recent N financial records (default 10, max 50).
    """
    permission_classes = [CanAccessDashboard]

    def get(self, request):
        limit = min(int(request.query_params.get("limit", 10)), 50)
        records = _active_records().select_related("created_by")[:limit]

        from records.serializers import FinancialRecordSerializer
        data = FinancialRecordSerializer(records, many=True).data
        return Response({"success": True, "count": len(data), "data": data})
