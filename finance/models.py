from django.db import models
from django.contrib.auth.models import User


# Category for transactions, can hold a monthly budget limit and color for charts
class Category(models.Model):
	# name is not globally unique anymore; categories can be global (owner=None) or user-owned
	name = models.CharField(max_length=64)
	owner = models.ForeignKey(User, null=True, blank=True, on_delete=models.CASCADE, related_name='categories')
	budget_limit = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
	color = models.CharField(max_length=7, default="#007bff", help_text="Hex color for charts, e.g. #ff0000")

	def __str__(self):
		return self.name

	class Meta:
		# ensure a user cannot have duplicate category names; global categories have owner=None
		unique_together = (('owner', 'name'),)


# UserProfile to store additional per-user info (one-to-one with Django User)
class UserProfile(models.Model):
	user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
	monthly_income = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

	def __str__(self):
		return f"{self.user.username} profile"


# Transaction model records income/expense entries
class Transaction(models.Model):
	user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="transactions")
	amount = models.DecimalField(max_digits=12, decimal_places=2)
	date = models.DateField()
	description = models.TextField(blank=True)
	category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="transactions")
	is_income = models.BooleanField(default=False)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ["-date", "-created_at"]

	def __str__(self):
		sign = "+" if self.is_income else "-"
		return f"{self.user.username}: {sign}{self.amount} on {self.date} ({self.category})"


# Optional Budget model to track monthly budgets per category (mirrors Category.budget_limit but per-user)
class Budget(models.Model):
	user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="budgets")
	category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="budgets")
	month = models.DateField(help_text="Any date within the month this budget applies to; normalize to first of month ideally")
	limit = models.DecimalField(max_digits=12, decimal_places=2)

	class Meta:
		unique_together = ("user", "category", "month")

	def __str__(self):
		return f"{self.user.username} - {self.category.name} - {self.month:%Y-%m} : {self.limit}"
