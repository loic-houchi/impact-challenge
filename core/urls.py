# core/urls.py

from django.urls import path

from .views.dashboard_view import DashboardView
from .views.home_view import HomeView

app_name = "core"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
]
