# Finance Backend — Django REST API

A role-based finance dashboard backend built with **Python + Django REST Framework** and **SQLite**.

---

## Tech Stack

| Layer | Choice | Reason |
|---|---|---|
| Language | Python 3.10+ | Readability, ecosystem |
| Framework | Django 4.2 + DRF 3.15 | Batteries-included, mature REST support |
| Auth | JWT (SimpleJWT) | Stateless, easy to integrate with any frontend |
| Database | SQLite | Zero-setup, sufficient for assessment scale |
| Filtering | django-filter | Declarative, clean filter logic |
| CORS | django-cors-headers | Frontend-ready |

---

## Project Structure

```
finance_backend/
├── finance_backend/        # Project config
│   ├── settings.py         # All configuration
│   ├── urls.py             # Root URL routing
│   └── exceptions.py       # Uniform error response shape
│
├── users/                  # User & auth domain
│   ├── models.py           # Custom User with role field
│   ├── serializers.py      # Register, update, JWT pair
│   ├── views.py            # Auth + user management views
│   ├── permissions.py      # Role-based permission classes
│   ├── urls.py             # /api/auth/ routes
│   └── user_urls.py        # /api/users/ routes (admin only)
│
├── records/                # Financial records domain
│   ├── models.py           # FinancialRecord with soft delete
│   ├── serializers.py      # Create / update serializers
│   ├── filters.py          # FilterSet (date range, amount, type, category)
│   ├── views.py            # CRUD views
│   └── urls.py             # /api/records/ routes
│
├── dashboard/              # Analytics domain
│   ├── views.py            # Summary, trends, category breakdown
│   └── urls.py             # /api/dashboard/ routes
│
├── manage.py
├── requirements.txt
└── db.sqlite3              # Auto-created on migrate
```

---

## Setup

```bash
# 1. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Apply migrations
python manage.py migrate

# 4. (Optional) Seed demo users and 120 sample records
python manage.py seed_data

# 5. Start the server
python manage.py runserver
```

The API will be available at `http://127.0.0.1:8000`.

### Demo Credentials (after seed_data)

| Username | Password | Role |
|---|---|---|
| admin | Admin@1234 | admin |
| analyst | Analyst@1234 | analyst |
| viewer | Viewer@1234 | viewer |

---

## Role Model

| Permission | Viewer | Analyst | Admin |
|---|:---:|:---:|:---:|
| View records | ✅ | ✅ | ✅ |
| View dashboard | ✅ | ✅ | ✅ |
| Create records | ❌ | ❌ | ✅ |
| Update records | ❌ | ❌ | ✅ |
| Delete records | ❌ | ❌ | ✅ |
| Manage users | ❌ | ❌ | ✅ |

Roles are enforced via `BasePermission` subclasses in `users/permissions.py`, applied per-view.

---

## API Reference

All responses follow a consistent envelope:
```json
{ "success": true, "data": { ... } }
{ "success": false, "status_code": 400, "errors": { ... } }
```

### Auth — `/api/auth/`

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/auth/register/` | Public | Register a new viewer |
| POST | `/api/auth/login/` | Public | Get access + refresh tokens |
| POST | `/api/auth/logout/` | Bearer | Blacklist refresh token |
| POST | `/api/auth/token/refresh/` | — | Refresh access token |
| GET | `/api/auth/me/` | Bearer | Current user profile |
| PATCH | `/api/auth/me/` | Bearer | Update own profile |
| POST | `/api/auth/change-password/` | Bearer | Change password |

**Login response:**
```json
{
  "access": "<jwt>",
  "refresh": "<jwt>",
  "user": { "id": 1, "username": "admin", "role": "admin", ... }
}
```

---

### User Management — `/api/users/` *(Admin only)*

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/users/` | List all users (`?role=viewer&is_active=true`) |
| POST | `/api/users/` | Create a user with any role |
| GET | `/api/users/<id>/` | Get user detail |
| PATCH | `/api/users/<id>/` | Update role / status |
| DELETE | `/api/users/<id>/` | Deactivate user (soft) |

---

### Financial Records — `/api/records/`

| Method | Endpoint | Auth Required | Description |
|---|---|---|---|
| GET | `/api/records/` | Any role | List records (paginated, filterable) |
| POST | `/api/records/` | Admin | Create a record |
| GET | `/api/records/<id>/` | Any role | Retrieve one record |
| PATCH | `/api/records/<id>/` | Admin | Update a record |
| DELETE | `/api/records/<id>/` | Admin | Soft-delete a record |

**Record fields:**
```json
{
  "amount": "1500.00",
  "type": "income",
  "category": "Salary",
  "date": "2024-06-15",
  "notes": "June salary"
}
```

**Query parameters:**
| Param | Example | Description |
|---|---|---|
| `type` | `?type=income` | Filter by income / expense |
| `category` | `?category=Salary` | Exact category match |
| `category__icontains` | `?category__icontains=sal` | Partial match |
| `date_from` | `?date_from=2024-01-01` | Start date (inclusive) |
| `date_to` | `?date_to=2024-12-31` | End date (inclusive) |
| `amount_min` | `?amount_min=500` | Minimum amount |
| `amount_max` | `?amount_max=5000` | Maximum amount |
| `month` | `?month=6` | Filter by month number |
| `year` | `?year=2024` | Filter by year |
| `search` | `?search=rent` | Full-text search (category, notes) |
| `ordering` | `?ordering=-amount` | Sort field (prefix `-` for desc) |
| `page` | `?page=2` | Page number (20 per page) |

---

### Dashboard — `/api/dashboard/`

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/dashboard/summary/` | Totals: income, expense, net (`?year=&month=`) |
| GET | `/api/dashboard/categories/` | Per-category totals (`?type=expense&year=2024`) |
| GET | `/api/dashboard/trends/monthly/` | Monthly income vs expense (`?year=2024`) |
| GET | `/api/dashboard/trends/weekly/` | Weekly trends (`?weeks=12`) |
| GET | `/api/dashboard/recent/` | Recent activity (`?limit=10`) |

**Summary response:**
```json
{
  "success": true,
  "data": {
    "total_income": "45000.00",
    "total_expenses": "28000.00",
    "net_balance": "17000.00",
    "total_records": 87
  }
}
```

**Monthly trends response:**
```json
{
  "success": true,
  "data": [
    { "month": "2024-01", "income": 5000, "expense": 2300, "net": 2700 },
    { "month": "2024-02", "income": 4800, "expense": 3100, "net": 1700 }
  ]
}
```

---

## Key Design Decisions

### Soft Deletes
Records are never hard-deleted. Setting `is_deleted=True` along with `deleted_at` and `deleted_by` preserves the audit trail. All queries filter on `is_deleted=False` by default.

### JWT + Token Blacklisting
On logout, the refresh token is added to a blacklist table, preventing reuse even before expiry. Access tokens are short-lived (1 hour) and cannot be individually revoked — the standard JWT tradeoff.

### Uniform Response Shape
Every endpoint returns `{ "success": bool, "data": ..., "errors": ... }`. This is enforced via a custom DRF exception handler (`finance_backend/exceptions.py`) so the frontend always has a predictable contract.

### Role Escalation Prevention
Users cannot self-assign elevated roles at registration. The `RegisterView.perform_create()` strips the role back to `viewer` unless the requester is already an admin.

### Permission Granularity
Rather than a single `IsAuthenticated` check everywhere, each domain uses a specific permission class:
- `CanAccessRecords` — read for all, write for admins
- `CanAccessDashboard` — read for all authenticated users
- `IsAdmin` — user management

---

## Assumptions

1. **Single-tenant** system — no per-organization data segregation.
2. **Amount must be positive** — sign is encoded in the `type` field (income / expense), not the amount.
3. **Analysts cannot write records** — they are treated as read-only with dashboard access, same as viewers. This can be easily expanded.
4. **Deactivated users cannot log in** (Django's `is_active=False` blocks `authenticate()`), but their historical records are preserved.
5. **No email verification** — out of scope for a local dev assessment.

---

## Running Tests

```bash
python manage.py test
```
