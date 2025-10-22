from django.test import TestCase, Client
from django.contrib.auth.models import User
from finance.models import Category, Transaction
import datetime


class ViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='bob', password='secret')
        self.cat = Category.objects.create(name='Transport')

    def test_categories_requires_login(self):
        res = self.client.get('/finance/api/categories/')
        # should redirect to login
        self.assertIn(res.status_code, (302, 301))

    def test_add_transaction_and_analytics(self):
        self.client.login(username='bob', password='secret')
        today = datetime.date.today()
        # missing fields -> bad request
        res = self.client.post('/finance/api/add_transaction/', {})
        self.assertEqual(res.status_code, 400)

        # add a valid transaction
        res = self.client.post('/finance/api/add_transaction/', {
            'amount': '25.50', 'date': today.isoformat(), 'description': 'Taxi', 'category_id': str(self.cat.id), 'is_income': 'false'
        })
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get('success'))

        # analytics should reflect expense
        res2 = self.client.get('/finance/api/analytics/')
        self.assertEqual(res2.status_code, 200)
        analytics = res2.json()
        self.assertIn('total_expense', analytics)
