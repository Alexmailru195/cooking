from django.urls import path
from . import views

urlpatterns = [
    path('', views.recipe_search, name='recipe_search'),
    path('recipe/<int:recipe_id>/', views.recipe_detail, name='recipe_detail'),
    path('clear/', views.clear_fridge, name='clear_fridge'),
    path('favorite/<int:recipe_id>/', views.toggle_favorite, name='toggle_favorite'),
    path('favorites/', views.favorites_page, name='favorites_page'),
    path('recipe/<int:recipe_id>/pdf/', views.recipe_pdf, name='recipe_pdf'),
    path('recipe/local/<int:recipe_id>/', views.local_recipe_detail, name='local_recipe_detail'),
]