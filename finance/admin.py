from django.contrib import admin
from .models import Category, UserProfile, Transaction, Budget


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
	list_display = ("name", "budget_limit", "color")
	search_fields = ("name",)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
	list_display = ("user", "monthly_income")
	search_fields = ("user__username",)


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
	list_display = ("user", "amount", "date", "category", "is_income")
	list_filter = ("is_income", "category", "date")
	search_fields = ("user__username", "description")


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
	list_display = ("user", "category", "month", "limit")
	list_filter = ("month", "category")
