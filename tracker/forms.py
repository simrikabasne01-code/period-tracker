from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import UserProfile, PeriodEntry, MoodEntry, SymptomEntry, Reminder

# Shared attrs so every text-like input gets consistent styling without
# repeating 'class': 'form-control' on every single widget below.
TEXT_ATTRS = {'class': 'form-control'}
SELECT_ATTRS = {'class': 'form-control'}
CHECKBOX_ATTRS = {'class': 'form-checkbox'}


class RegisterForm(UserCreationForm):
    email = forms.EmailField(widget=forms.EmailInput(attrs=TEXT_ATTRS))

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update(TEXT_ATTRS)
        self.fields['password1'].widget.attrs.update(TEXT_ATTRS)
        self.fields['password2'].widget.attrs.update(TEXT_ATTRS)


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['cycle_length', 'period_length', 'irregular_cycles', 'goal',
                  'age', 'weight', 'sleep_quality', 'exercise_level', 'notifications_enabled']
        widgets = {
            'cycle_length': forms.NumberInput(attrs={**TEXT_ATTRS, 'min': 20, 'max': 45}),
            'period_length': forms.NumberInput(attrs={**TEXT_ATTRS, 'min': 2, 'max': 10}),
            'age': forms.NumberInput(attrs={**TEXT_ATTRS, 'min': 10, 'max': 60}),
            'weight': forms.NumberInput(attrs={**TEXT_ATTRS, 'step': '0.1'}),
            'goal': forms.Select(attrs=SELECT_ATTRS),
            'sleep_quality': forms.Select(attrs=SELECT_ATTRS),
            'exercise_level': forms.Select(attrs=SELECT_ATTRS),
            'irregular_cycles': forms.CheckboxInput(attrs=CHECKBOX_ATTRS),
            'notifications_enabled': forms.CheckboxInput(attrs=CHECKBOX_ATTRS),
        }


class OnboardingForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['cycle_length', 'period_length', 'irregular_cycles', 'goal',
                  'age', 'weight', 'sleep_quality', 'exercise_level']
        widgets = {
            'cycle_length': forms.NumberInput(attrs={**TEXT_ATTRS, 'min': 20, 'max': 45}),
            'period_length': forms.NumberInput(attrs={**TEXT_ATTRS, 'min': 2, 'max': 10}),
            'age': forms.NumberInput(attrs={**TEXT_ATTRS, 'min': 10, 'max': 60}),
            'weight': forms.NumberInput(attrs={**TEXT_ATTRS, 'step': '0.1'}),
            'goal': forms.Select(attrs=SELECT_ATTRS),
            'sleep_quality': forms.Select(attrs=SELECT_ATTRS),
            'exercise_level': forms.Select(attrs=SELECT_ATTRS),
            'irregular_cycles': forms.CheckboxInput(attrs=CHECKBOX_ATTRS),
        }


class PeriodEntryForm(forms.ModelForm):
    class Meta:
        model = PeriodEntry
        fields = ['last_period_date', 'cycle_length', 'period_length']
        widgets = {
            'last_period_date': forms.DateInput(attrs={**TEXT_ATTRS, 'type': 'date'}),
            'cycle_length': forms.NumberInput(attrs={**TEXT_ATTRS, 'min': 20, 'max': 45}),
            'period_length': forms.NumberInput(attrs={**TEXT_ATTRS, 'min': 1, 'max': 14}),
        }


class MoodEntryForm(forms.ModelForm):
    class Meta:
        model = MoodEntry
        fields = ['mood', 'stress_level', 'pain_level', 'energy_level', 'sleep_quality', 'note']
        widgets = {
            'mood': forms.Select(attrs=SELECT_ATTRS),
            'stress_level': forms.Select(attrs=SELECT_ATTRS),
            'pain_level': forms.Select(attrs=SELECT_ATTRS),
            'energy_level': forms.Select(attrs=SELECT_ATTRS),
            'sleep_quality': forms.Select(attrs=SELECT_ATTRS),
            'note': forms.Textarea(attrs={**TEXT_ATTRS, 'rows': 3, 'placeholder': 'How are you feeling?'}),
        }


class SymptomEntryForm(forms.ModelForm):
    class Meta:
        model = SymptomEntry
        fields = ['symptom', 'severity', 'notes']
        widgets = {
            'symptom': forms.Select(attrs=SELECT_ATTRS),
            'severity': forms.Select(attrs=SELECT_ATTRS),
            'notes': forms.Textarea(attrs={**TEXT_ATTRS, 'rows': 2}),
        }


class ReminderForm(forms.ModelForm):
    class Meta:
        model = Reminder
        fields = ['title', 'reminder_type', 'reminder_date']
        widgets = {
            'title': forms.TextInput(attrs=TEXT_ATTRS),
            'reminder_type': forms.Select(attrs=SELECT_ATTRS),
            'reminder_date': forms.DateInput(attrs={**TEXT_ATTRS, 'type': 'date'}),
        }
