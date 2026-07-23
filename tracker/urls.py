from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('onboarding/', views.onboarding, name='onboarding'),
    path('mood/', views.mood_tracker, name='mood_tracker'),
    path('symptoms/', views.symptoms, name='symptoms'),
    path('food/', views.food_suggestions, name='food_suggestions'),
    path('exercise/', views.exercise_suggestions, name='exercise_suggestions'),
    path('reminders/', views.reminders, name='reminders'),
    path('reminders/<int:pk>/complete/', views.complete_reminder, name='complete_reminder'),
    path('reminders/<int:pk>/delete/', views.delete_reminder, name='delete_reminder'),
    path('notifications/', views.notifications, name='notifications'),
    path('calendar/', views.calendar_view, name='calendar'),
    path('profile/', views.profile_view, name='profile'),
]