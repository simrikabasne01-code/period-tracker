from django.contrib import admin
from .models import PeriodEntry, UserProfile, MoodEntry, SymptomEntry, Reminder


@admin.register(PeriodEntry)
class PeriodEntryAdmin(admin.ModelAdmin):
    list_display = ('user', 'last_period_date', 'cycle_length', 'created_at')
    list_filter = ('cycle_length',)
    search_fields = ('user__username',)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'cycle_length', 'period_length', 'goal', 'onboarding_complete')
    list_filter = ('goal', 'onboarding_complete', 'irregular_cycles')
    search_fields = ('user__username',)


@admin.register(MoodEntry)
class MoodEntryAdmin(admin.ModelAdmin):
    list_display = ('user', 'mood', 'date')
    list_filter = ('mood', 'date')
    search_fields = ('user__username',)


@admin.register(SymptomEntry)
class SymptomEntryAdmin(admin.ModelAdmin):
    list_display = ('user', 'symptom', 'severity', 'date')
    list_filter = ('symptom', 'severity', 'date')
    search_fields = ('user__username',)


@admin.register(Reminder)
class ReminderAdmin(admin.ModelAdmin):
    list_display = ('user', 'title', 'reminder_date', 'completed')
    list_filter = ('completed', 'reminder_date')
    search_fields = ('user__username', 'title')
