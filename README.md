# Personal Finance Tracker 
This repository contains a Personal Finance Tracker web application built with Django (backend) and JavaScript (frontend). The app helps you record income and expenses, set monthly budgets by category, and get a clear view of your spending each month.

## Features

- Authentication
	- Django login/logout (`/accounts/`) and a simple registration view (`/accounts/register/`), with `LOGIN_REDIRECT_URL` configured to land users on the dashboard.

- Transactions
	- Add transactions at `/finance/add/` (POST to `POST /finance/api/add_transaction/`). Transactions include amount, date, description, category (optional), and an `is_income` flag.
	- Transactions list at `/finance/transactions/` with server-side pagination and client-side filtering.

- Categories
	- `Category` supports global categories (owner=None) and per-user categories (owner=User). This allows the app to provide defaults while letting users create private categories.
	- Inline category creation: on the Add Transaction page you can create a new category via a modal (only a name is requested). The server creates a user-owned category (or clones a global category for the user) and the new category becomes selectable immediately.

- Budgets
	- Monthly budgets per category are supported. Budgets can be defined as a Category default (used when a user hasn't set a monthly budget) or as a per-user monthly `Budget` record.
	- Dashboard shows budget progress bars for the current month and allows quick inline budget creation/update.

- Analytics & Charts
	- The `GET /finance/api/analytics/` endpoint returns:
		- `total_income`, `total_expense` for the current month
		- `by_category`: { `expenses`, `incomes`, `net` } for the current month
		- `monthly`: last 12 months `labels` and series for `income`, `expense`, `net`
	- Dashboard visualizations:
		- Pie/Donut: Expenses per category (default). Toggle to Incomes or Net per category.
		- Line chart: Net cashflow per month (last 12 months).
		- Stacked bar chart: Income vs Expense per month (last 12 months).

- Admin
	- All models are registered in Django admin for complete data management.

## File-by-file summary

- `finance/models.py`
	- `Category`: name, color, optional `owner` (User) to allow per-user categories, optional `budget_limit` for default budget.
	- `Transaction`: amount, date, description, category (FK), `is_income` boolean, and `user` FK.
	- `Budget`: user, category, month (date normalized to first-of-month), and `limit`.
	- `UserProfile` (minimal profile fields if present).

- `finance/views.py`
	- Page views: `dashboard`, `transactions_list_view`, `add_transaction_view`, `register`, `home`.
	- API endpoints (authenticated):
		- `api_categories` — returns global + user-owned categories.
		- `api_add_category` — creates user-owned category or clones global one for the user.
		- `api_transactions` — paginated transactions (supports `page` and `q`).
		- `api_add_transaction` — creates transaction and normalizes checkbox values.
		- `api_budgets` — returns budgets + spent per category for the current month.
		- `api_add_budget` — create/update per-user monthly budget.
		- `api_analytics` — returns separate expenses/incomes/net per category and monthly timeseries used by Chart.js views.

- `finance/urls.py` — app routes.
- `finance/templates/finance/` — templates for `dashboard.html` (Chart.js + toggle + budget UI), `transactions_list.html`, `add_transaction.html` (modal to create categories), and registration/login templates.
- `finance/tests/` — unit tests for model constraints and key API flows.
- `finance/admin.py` — model admin registrations and list displays for easier inspection.
- `finance_project/settings.py` — project settings (including `LOGIN_REDIRECT_URL = '/finance/'`).

## Quick start

1. Create and activate a virtual environment (recommended):

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
python -m pip install -r requirements.txt
```

If `pip install -r requirements.txt` fails due to an optional pinned wheel (e.g. heavy binary packages), install the essentials:

```bash
python -m pip install Django
```

3. Apply migrations:

```bash
python manage.py makemigrations
python manage.py migrate
```

4. Create a superuser (recommended to use admin for seeding/checking data):

```bash
python manage.py createsuperuser
```

5. Start the development server:

```bash
python manage.py runserver
```

6. Visit:

- Dashboard: `http://127.0.0.1:8000/finance/`
- Add transaction: `http://127.0.0.1:8000/finance/add/`
- Transactions list: `http://127.0.0.1:8000/finance/transactions/`
- Admin: `http://127.0.0.1:8000/admin/`

### Quick environment for graders / minimal install

This repository includes a `requirements-minimal.txt` file with the minimal Python packages required to run the web app (Django). The main `requirements.txt` includes many optional/extra packages used during development; some of them are heavy binary wheels and might fail to install on some environments. For a fast and reliable setup (for graders or quick local testing), use the minimal file:

```bash
python -m pip install -r requirements-minimal.txt
```

If you need to run the (optional) test suite using pytest, install `pytest-django` as well (or just run `python manage.py test finance`).

## API reference

- `GET /finance/api/categories/` — `{ categories: [{id,name,color}, ...] }` (global + user-owned)
- `POST /finance/api/add_category/` — form fields: `name`, optional `color`, optional `budget_limit`. Returns created category JSON.
- `GET /finance/api/transactions/?page=&q=` — paginated transactions for user.
- `POST /finance/api/add_transaction/` — `amount`, `date` (ISO), `description` (optional), `category_id` (optional), `is_income` (checkbox-like). Returns created transaction.
- `GET /finance/api/budgets/` — budgets + spent per category for current month.
- `POST /finance/api/add_budget/` — `category_id`, `limit`, optional `month` (YYYY-MM or YYYY-MM-DD).
- `GET /finance/api/analytics/` — returns totals and the richer payload used by dashboard charts (see "What I built").

All endpoints are protected (login required) and the client includes CSRF tokens in AJAX requests.

## Tests

Run unit tests:

```bash
python manage.py test finance
```

Current tests include model validations and a few API smoke tests (category auth, add-transaction, analytics). Recommended additional tests:

- `api_analytics` correctness for mixed income/expense data
- Category ownership isolation (user A's categories not visible to user B)
- Budgets aggregation edge cases (no budget set vs default category budget)

## Implementation notes & known issues

- The current `api_analytics` implementation builds aggregates in Python after querying transactions. This is straightforward and correct for typical personal datasets, but for large datasets you should rewrite these aggregates using Django ORM `annotate()` and `aggregate()` to push work into the DB.
- `requirements.txt` may include optional heavy packages; if `pip install -r requirements.txt` fails on your platform, installing `Django` alone is normally sufficient to run the web app.
- CSRF and authentication: all mutating endpoints require login and expect the CSRF token in the `X-CSRFToken` header for fetch requests. Templates include client JS helpers to read the cookie and include `credentials: 'same-origin'`.
