from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('flocks/', views.flock_list, name='flock_list'),
    path('flocks/create/', views.flock_create, name='flock_create'),
    path('flocks/<int:pk>/', views.flock_detail, name='flock_detail'),
    path('flocks/<int:pk>/edit/', views.flock_edit, name='flock_edit'),
    path('analytics/', views.analytics, name='analytics'),
]