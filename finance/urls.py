from django.urls import path
from . import views

app_name = 'finance'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('transactions/', views.transactions_list_view, name='transactions_list'),
    path('add/', views.add_transaction_view, name='add_transaction'),
    # API endpoints
    path('api/transactions/', views.api_transactions, name='api_transactions'),
    path('api/add_transaction/', views.api_add_transaction, name='api_add_transaction'),
    path('api/analytics/', views.api_analytics, name='api_analytics'),
    path('api/budgets/', views.api_budgets, name='api_budgets'),
    path('api/categories/', views.api_categories, name='api_categories'),
    path('api/add_budget/', views.api_add_budget, name='api_add_budget'),
    path('api/add_category/', views.api_add_category, name='api_add_category'),
    path('api/create_default_categories/', views.api_create_default_categories, name='api_create_default_categories'),
]
