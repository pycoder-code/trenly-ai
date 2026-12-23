"""Пути API клиента."""

from django.urls import path

from clients.api.views import ClientCreateView, ClientListView

urlpatterns = [
    path('clients', ClientListView.as_view(), name='clients'),
    path('clients/create/', ClientCreateView.as_view(), name='clients-create'),
]
