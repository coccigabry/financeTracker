from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponseBadRequest
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login as auth_login
from django.views.decorators.http import require_http_methods
from .models import Transaction, Category, Budget
from django.db.models import Q
from django.core.paginator import Paginator
from django.forms.models import model_to_dict
import datetime


@login_required
def dashboard(request):
	"""Render a basic dashboard page. Frontend JS will call API endpoints for data."""
	return render(request, "finance/dashboard.html", {"show_navbar": True})


@login_required
def transactions_list_view(request):
	return render(request, "finance/transactions_list.html", {"show_navbar": True})


@login_required
@require_http_methods(["GET"])
def api_transactions(request):
	"""Return paginated transactions for the logged-in user as JSON. Supports ?page= and optional ?q= filter for description."""
	user = request.user
	q = request.GET.get("q", "")
	page = int(request.GET.get("page", 1))
	txs = Transaction.objects.filter(user=user)
	if q:
		txs = txs.filter(description__icontains=q)
	paginator = Paginator(txs, 20)
	page_obj = paginator.get_page(page)
	data = {
		"transactions": [
			{
				"id": t.id,
				"amount": float(t.amount),
				"date": t.date.isoformat(),
				"description": t.description,
				"category": t.category.name if t.category else None,
				"is_income": t.is_income,
			}
			for t in page_obj
		],
		"page": page_obj.number,
		"num_pages": paginator.num_pages,
		"total": paginator.count,
	}
	return JsonResponse(data)


@login_required
@require_http_methods(["POST"])
def api_add_transaction(request):
	user = request.user
	try:
		amount = request.POST.get("amount")
		date_s = request.POST.get("date")
		# Accept checkbox values like "on" as truthy, as well as '1','true','yes'
		raw_in = request.POST.get("is_income")
		if raw_in is None:
			is_income = False
		else:
			is_income = str(raw_in).lower() in ("1", "true", "yes", "on")
		description = request.POST.get("description", "")
		category_id = request.POST.get("category_id")
		if not amount or not date_s:
			return HttpResponseBadRequest("amount and date are required")
		amount = float(amount)
		date = datetime.date.fromisoformat(date_s)
		category = None
		if category_id:
			category = get_object_or_404(Category, id=category_id)
		tx = Transaction.objects.create(
			user=user,
			amount=amount,
			date=date,
			description=description,
			category=category,
			is_income=is_income,
		)
		return JsonResponse({"success": True, "transaction": model_to_dict(tx)})
	except Exception as e:
		return HttpResponseBadRequest(str(e))


@login_required
@require_http_methods(["GET"])
def api_analytics(request):
	"""Return simple analytics: total income, total expenses, sum per category for current month."""
	user = request.user
	today = datetime.date.today()
	# current month range
	first = today.replace(day=1)
	month_txs = list(Transaction.objects.filter(user=user, date__gte=first, date__lte=today))
	# totals for current month
	total_income = sum([float(t.amount) for t in month_txs if t.is_income])
	total_expense = sum([float(t.amount) for t in month_txs if not t.is_income])

	# per-category aggregates for current month, separated by income/expense
	by_category_expenses = {}
	by_category_incomes = {}
	by_category_net = {}
	for t in month_txs:
		key = t.category.name if t.category else "Uncategorized"
		amt = float(t.amount)
		if t.is_income:
			by_category_incomes.setdefault(key, 0)
			by_category_incomes[key] += amt
			by_category_net.setdefault(key, 0)
			by_category_net[key] += amt
		else:
			by_category_expenses.setdefault(key, 0)
			by_category_expenses[key] += amt
			by_category_net.setdefault(key, 0)
			by_category_net[key] -= amt

	# Monthly series (last 12 months): labels and income/expense/net per month
	def month_iter(end_date, months=12):
		# yield month start dates (first day) from (end_date - months+1) .. end_date
		ym = end_date.year * 12 + (end_date.month - 1)
		start_ym = ym - (months - 1)
		for m in range(start_ym, ym + 1):
			y = m // 12
			mo = (m % 12) + 1
			yield datetime.date(y, mo, 1)

	months = list(month_iter(today, months=12))
	monthly_labels = [d.isoformat() for d in months]
	monthly_income = []
	monthly_expense = []
	monthly_net = []
	# preload all relevant txs for last 12 months to avoid repeated queries
	start_date = months[0]
	relevant_txs = list(Transaction.objects.filter(user=user, date__gte=start_date, date__lte=today))
	for i, mstart in enumerate(months):
		# compute month end as next month's first day minus one day
		if i + 1 < len(months):
			next_start = months[i+1]
		else:
			# compute next month
			ny = mstart.year + (1 if mstart.month == 12 else 0)
			nm = 1 if mstart.month == 12 else (mstart.month + 1)
			next_start = datetime.date(ny, nm, 1)
		inc = 0.0
		exp = 0.0
		for t in relevant_txs:
			if t.date >= mstart and t.date < next_start:
				if t.is_income:
					inc += float(t.amount)
				else:
					exp += float(t.amount)
		monthly_income.append(inc)
		monthly_expense.append(exp)
		monthly_net.append(inc - exp)

	return JsonResponse({
		"total_income": float(total_income),
		"total_expense": float(total_expense),
		"by_category": {
			"expenses": by_category_expenses,
			"incomes": by_category_incomes,
			"net": by_category_net,
		},
		"monthly": {
			"labels": monthly_labels,
			"income": monthly_income,
			"expense": monthly_expense,
			"net": monthly_net,
		}
	})


@login_required
@require_http_methods(["GET"])
def api_budgets(request):
	"""Return budgets and current spent per category for current month for the logged-in user."""
	user = request.user
	today = datetime.date.today()
	first = today.replace(day=1)
	# gather budgets set by Budget model or fall back to Category.budget_limit
	budgets = []
	# only include categories visible to the user: global (owner=None) and those owned by user
	categories = Category.objects.filter(Q(owner__isnull=True) | Q(owner=user)).order_by('name')
	for c in categories:
		# find user-specific budget for this month
		b_qs = Budget.objects.filter(user=user, category=c, month__year=first.year, month__month=first.month)
		if b_qs.exists():
			limit = float(b_qs.first().limit)
		else:
			limit = float(c.budget_limit) if c.budget_limit is not None else None
		spent_qs = Transaction.objects.filter(user=user, category=c, date__gte=first, date__lte=today, is_income=False)
		spent = sum([float(t.amount) for t in spent_qs])
		budgets.append({
			"category": c.name,
			"limit": limit,
			"spent": spent,
			"color": c.color,
		})
	return JsonResponse({"month": first.isoformat(), "budgets": budgets})


@login_required
@require_http_methods(["GET"])
def api_categories(request):
	# return categories visible to the user: global (owner=None) plus those owned by the user
	user = request.user
	cats = Category.objects.filter(Q(owner__isnull=True) | Q(owner=user)).order_by('name')
	data = [{"id": c.id, "name": c.name, "color": c.color} for c in cats]
	return JsonResponse({"categories": data})


@login_required
@require_http_methods(["POST"])
def api_add_budget(request):
	"""Create or update a Budget for the user. Expects POST: category_id, limit, month (optional YYYY-MM or YYYY-MM-DD)."""
	try:
		user = request.user
		category_id = request.POST.get('category_id')
		limit = request.POST.get('limit')
		month_s = request.POST.get('month')
		if not category_id or not limit:
			return HttpResponseBadRequest('category_id and limit are required')
		c = get_object_or_404(Category, id=category_id)
		# parse month, normalize to first day
		import datetime
		if month_s:
			# accept YYYY-MM or YYYY-MM-DD
			if len(month_s) == 7:
				month = datetime.date.fromisoformat(month_s + '-01')
			else:
				month = datetime.date.fromisoformat(month_s)
		else:
			today = datetime.date.today()
			month = today.replace(day=1)
		limit_val = float(limit)
		b, created = Budget.objects.update_or_create(
			user=user, category=c, month=month,
			defaults={'limit': limit_val}
		)
		return JsonResponse({'success': True, 'budget': {'id': b.id, 'category': c.name, 'limit': float(b.limit), 'month': month.isoformat()}})
	except Exception as e:
		return HttpResponseBadRequest(str(e))


@login_required
@require_http_methods(["POST"])
def api_add_category(request):
	"""Create a new Category. Expects POST: name, optional color, optional budget_limit."""
	try:
		name = request.POST.get('name')
		color = request.POST.get('color') or '#007bff'
		budget_limit = request.POST.get('budget_limit')
		if not name:
			return HttpResponseBadRequest('name is required')
		# create category owned by this user (or return existing global category if user left blank)
		# if a category with same name exists for this user, return it; otherwise create new for user
		c_qs = Category.objects.filter(owner=request.user, name=name)
		if c_qs.exists():
			c = c_qs.first()
			created = False
		else:
			# if a global category (owner=None) exists with that name, clone it for this user instead of reusing
			glob = Category.objects.filter(owner__isnull=True, name=name).first()
			if glob:
				c = Category.objects.create(owner=request.user, name=name, color=glob.color, budget_limit=glob.budget_limit)
				created = True
			else:
				c = Category.objects.create(owner=request.user, name=name, color=color)
				created = True
		if budget_limit:
			c.budget_limit = budget_limit
			c.save()
		return JsonResponse({'success': True, 'category': {'id': c.id, 'name': c.name, 'color': c.color}})
	except Exception as e:
		return HttpResponseBadRequest(str(e))


@login_required
@require_http_methods(["POST"])
def api_create_default_categories(request):
	"""Create a set of default categories if they don't exist and return the list."""
	defaults = [
		{'name': 'Bills', 'color': '#ffc107'},
		{'name': 'Rent', 'color': '#dc3545'},
		{'name': 'Groceries', 'color': '#28a745'},
		{'name': 'Salary', 'color': '#007bff'},
		{'name': 'Entertainment', 'color': '#6f42c1'},
	]
	created = []
	for d in defaults:
		c, was_created = Category.objects.get_or_create(name=d['name'], defaults={'color': d['color']})
		created.append({'id': c.id, 'name': c.name, 'color': c.color})
	return JsonResponse({'created': created})


def register(request):
	"""Simple user registration view using Django's UserCreationForm."""
	if request.method == "POST":
		form = UserCreationForm(request.POST)
		if form.is_valid():
			user = form.save()
			# log the user in and render dashboard (show navbar)
			auth_login(request, user)
			return render(request, "finance/dashboard.html", {"show_navbar": True})
		# if the form is invalid, fall through to render the template with the bound form
	else:
		form = UserCreationForm()

	return render(request, "registration/register.html", {"form": form, "show_navbar": False})


def home(request):
	"""Public landing page with links to login/register and to the dashboard."""
	# Show the login page at root for clarity. If already authenticated, redirect to dashboard.
	from django.shortcuts import redirect
	# If user is authenticated, keep previous behavior and redirect to dashboard
	if request.user.is_authenticated:
		return redirect('finance:dashboard')
	# Anonymous users see the public landing page `templates/home.html`
	return render(request, "home.html", {"show_navbar": False})


@login_required
def add_transaction_view(request):
	"""Render the add transaction page (frontend JS will POST to api_add_transaction)."""
	return render(request, "finance/add_transaction.html", {"show_navbar": True})
