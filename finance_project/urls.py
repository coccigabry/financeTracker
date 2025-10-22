"""
URL configuration for finance_project project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from finance import views as finance_views

urlpatterns = [
    path("admin/", admin.site.urls),
    # public landing page
    path("", finance_views.home, name="home"),
    # private app urls
    path("finance/", include("finance.urls", namespace="finance")),
    # Provide login/logout views with extra_context so templates can hide navbar when needed
    path('accounts/login/', auth_views.LoginView.as_view(template_name='registration/login.html', extra_context={'show_navbar': False}), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(template_name='registration/logged_out.html', extra_context={'show_navbar': False}), name='logout'),
    # include remaining auth urls (password reset, etc.)
    path('accounts/', include('django.contrib.auth.urls')),
    path('accounts/register/', finance_views.register, name='register'),
]
