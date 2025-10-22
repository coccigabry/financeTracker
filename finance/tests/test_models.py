from django.test import TestCase
from django.contrib.auth.models import User
from finance.models import Category, Transaction, Budget, UserProfile
import datetime
from django.db import IntegrityError


class ModelsTest(TestCase):
    def test_create_models_and_budget_unique(self):
        user = User.objects.create_user(username='alice', password='password')
        cat = Category.objects.create(name='Food', budget_limit=200.00)
        profile = UserProfile.objects.create(user=user, monthly_income=3000)

        tx = Transaction.objects.create(
            user=user,
            amount=12.34,
            date=datetime.date.today(),
            description='Lunch',
            category=cat,
            is_income=False,
        )

        self.assertEqual(str(cat), 'Food')
        self.assertEqual(tx.user, user)
        self.assertFalse(tx.is_income)

        # create a budget and assert unique constraint
        month = datetime.date.today().replace(day=1)
        b = Budget.objects.create(user=user, category=cat, month=month, limit=200)
        with self.assertRaises(Exception):
            # attempting to create a duplicate budget for same user/category/month should fail
            Budget.objects.create(user=user, category=cat, month=month, limit=100)
