import random
from decimal import Decimal
from datetime import date, timedelta
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

from records.models import FinancialRecord

User = get_user_model()

CATEGORIES_INCOME = ["Salary", "Freelance", "Dividends", "Rental", "Bonus", "Interest"]
CATEGORIES_EXPENSE = ["Rent", "Utilities", "Groceries", "Transport", "Healthcare", "Software", "Entertainment", "Taxes"]


class Command(BaseCommand):
    help = "Seeds the database with demo users and financial records."

    def handle(self, *args, **kwargs):
        self.stdout.write("Seeding users...")

        admin, _ = User.objects.get_or_create(
            username="admin",
            defaults={"email": "admin@finance.dev", "role": "admin", "first_name": "Admin", "last_name": "User"},
        )
        admin.set_password("Admin@1234")
        admin.save()

        analyst, _ = User.objects.get_or_create(
            username="analyst",
            defaults={"email": "analyst@finance.dev", "role": "analyst", "first_name": "Ana", "last_name": "Lyst"},
        )
        analyst.set_password("Analyst@1234")
        analyst.save()

        viewer, _ = User.objects.get_or_create(
            username="viewer",
            defaults={"email": "viewer@finance.dev", "role": "viewer", "first_name": "View", "last_name": "Er"},
        )
        viewer.set_password("Viewer@1234")
        viewer.save()

        self.stdout.write("Seeding financial records...")

        today = date.today()
        records = []
        for i in range(120):
            rec_date = today - timedelta(days=random.randint(0, 365))
            rec_type = random.choice(["income", "expense"])
            category = random.choice(CATEGORIES_INCOME if rec_type == "income" else CATEGORIES_EXPENSE)
            amount = Decimal(str(round(random.uniform(50, 5000), 2)))
            records.append(FinancialRecord(
                amount=amount,
                type=rec_type,
                category=category,
                date=rec_date,
                notes=f"Auto-seeded {rec_type} record for {category}.",
                created_by=admin,
            ))

        FinancialRecord.objects.bulk_create(records, ignore_conflicts=True)
        self.stdout.write(self.style.SUCCESS(
            "\nDone! Demo credentials:\n"
            "  admin   / Admin@1234\n"
            "  analyst / Analyst@1234\n"
            "  viewer  / Viewer@1234\n"
        ))
