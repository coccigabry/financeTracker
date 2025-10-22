from django.test import TestCase
from django.contrib.auth.models import User
from finance.models import Category, Transaction, Budget
import datetime

class AnalyticsOwnershipTests(TestCase):
    def setUp(self):
        # users
        self.u1 = User.objects.create_user(username='usera', password='pass')
        self.u2 = User.objects.create_user(username='userb', password='pass')
        # global category
        self.cat_global = Category.objects.create(name='Groceries', color='#28a745')
        # user-specific category for user A
        self.cat_a = Category.objects.create(owner=self.u1, name='A_only', color='#007bff')
        # transactions: user A has one expense in Groceries and one income in A_only
        Transaction.objects.create(user=self.u1, amount=100, date=datetime.date.today(), description='groc', category=self.cat_global, is_income=False)
        Transaction.objects.create(user=self.u1, amount=200, date=datetime.date.today(), description='pay', category=self.cat_a, is_income=True)
        # user B has a transaction in Groceries
        Transaction.objects.create(user=self.u2, amount=50, date=datetime.date.today(), description='groc', category=self.cat_global, is_income=False)

    def test_category_ownership_visibility(self):
        # user A should see both global and their own category
        cats_a = Category.objects.filter(owner__isnull=True) | Category.objects.filter(owner=self.u1)
        names_a = set([c.name for c in cats_a])
        self.assertIn('Groceries', names_a)
        self.assertIn('A_only', names_a)
        # user B should not see A_only
        cats_b = Category.objects.filter(owner__isnull=True) | Category.objects.filter(owner=self.u2)
        names_b = set([c.name for c in cats_b])
        self.assertIn('Groceries', names_b)
        self.assertNotIn('A_only', names_b)

    def test_analytics_totals_and_by_category(self):
        # compute totals for user A manually
        txs = Transaction.objects.filter(user=self.u1, date__year=datetime.date.today().year, date__month=datetime.date.today().month)
        total_income = sum([t.amount for t in txs if t.is_income])
        total_expense = sum([t.amount for t in txs if not t.is_income])
        self.assertEqual(total_income, 200)
        self.assertEqual(total_expense, 100)
        # per-category sums
        by_cat = {}
        for t in txs:
            key = t.category.name if t.category else 'Uncategorized'
            by_cat.setdefault(key, 0)
            by_cat[key] += float(t.amount)
        self.assertEqual(by_cat['Groceries'], 100)
        self.assertEqual(by_cat['A_only'], 200)

    def test_budgets_spent_aggregation(self):
        # set a budget for Groceries for user A
        first = datetime.date.today().replace(day=1)
        Budget.objects.create(user=self.u1, category=self.cat_global, month=first, limit=150)
        # spent should be 100 for Groceries for user A
        spent = sum([float(t.amount) for t in Transaction.objects.filter(user=self.u1, category=self.cat_global, date__gte=first, date__lte=datetime.date.today(), is_income=False)])
        self.assertEqual(spent, 100)
        # budgets lookup
        b_qs = Budget.objects.filter(user=self.u1, category=self.cat_global, month__year=first.year, month__month=first.month)
        self.assertTrue(b_qs.exists())
        self.assertEqual(float(b_qs.first().limit), 150.0)
