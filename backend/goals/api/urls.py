"""Пути API целей."""

from django.urls import path

from goals.api.views import GoalListView

urlpatterns = [
    path('goals', GoalListView.as_view(), name='goals'),
]
