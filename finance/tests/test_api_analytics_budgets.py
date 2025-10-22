from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from finance.models import Transaction, Category, Budget
import datetime

class AnalyticsBudgetsTests(TestCase):
    def setUp(self):
        # create user and client
        self.user = User.objects.create_user(username='testuser', password='pass')
        self.client = Client()
        self.client.login(username='testuser', password='pass')
        # create categories
        self.cat_a = Category.objects.create(name='A', color='#111111')
        self.cat_b = Category.objects.create(name='B', color='#222222')

    def test_monthly_series_length_and_totals(self):
        # create transactions spanning last 12 months
        today = datetime.date.today()
        # create one income and one expense each month
        for i in range(12):
            # month start
            ym = today.year * 12 + (today.month - 1) - i
            y = ym // 12
            m = (ym % 12) + 1
            d = datetime.date(y, m, 15)
            Transaction.objects.create(user=self.user, amount=100 + i, date=d, description='inc', category=self.cat_a, is_income=True)
            Transaction.objects.create(user=self.user, amount=50 + i, date=d, description='exp', category=self.cat_b, is_income=False)
        resp = self.client.get(reverse('finance:api_analytics'))
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        # monthly labels should be 12
        self.assertIn('monthly', data)
        self.assertEqual(len(data['monthly']['labels']), 12)
        self.assertEqual(len(data['monthly']['income']), 12)
        self.assertEqual(len(data['monthly']['expense']), 12)
        # totals for current month should match last created month (i=0)
        self.assertAlmostEqual(data['total_income'], 100.0 + 0)
        self.assertAlmostEqual(data['total_expense'], 50.0 + 0)

    def test_by_category_sums_for_current_month(self):
        today = datetime.date.today()
        # clear any existing and create specific set in current month
        Transaction.objects.filter(user=self.user).delete()
        # incomes: cat A -> 200, expenses: cat B -> 80
        Transaction.objects.create(user=self.user, amount=200, date=today, description='inc', category=self.cat_a, is_income=True)
        Transaction.objects.create(user=self.user, amount=80, date=today, description='exp', category=self.cat_b, is_income=False)
        resp = self.client.get(reverse('finance:api_analytics'))
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        by_cat = data.get('by_category', {})
        self.assertIn('incomes', by_cat)
        self.assertIn('expenses', by_cat)
        self.assertEqual(by_cat['incomes'].get('A'), 200)
        self.assertEqual(by_cat['expenses'].get('B'), 80)

    def test_budgets_default_and_user_override(self):
        # ensure category default budget_limit is used when no user budget exists,
        # and that a user Budget overrides it.
        today = datetime.date.today()
        first = today.replace(day=1)
        # set category default
        self.cat_a.budget_limit = 300
        self.cat_a.save()
        # no user budget yet
        resp = self.client.get(reverse('finance:api_budgets'))
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        budgets = {b['category']: b for b in data['budgets']}
        self.assertIn('A', budgets)
        self.assertEqual(budgets['A']['limit'], 300.0)
        # create user budget that should override
        Budget.objects.create(user=self.user, category=self.cat_a, month=first, limit=150)
        resp2 = self.client.get(reverse('finance:api_budgets'))
        self.assertEqual(resp2.status_code, 200)
        data2 = resp2.json()
        budgets2 = {b['category']: b for b in data2['budgets']}
        self.assertEqual(budgets2['A']['limit'], 150.0)
