from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('dashboard/subcategorias/', views.dashboard_subcategorias, name='dashboard_subcategorias'), # <-- NOVA ROTA
]