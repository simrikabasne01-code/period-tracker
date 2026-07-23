from datetime import date, timedelta
import calendar as cal_module
import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.views.decorators.http import require_POST

from .models import UserProfile, PeriodEntry, MoodEntry, SymptomEntry, Reminder
from .forms import (RegisterForm, UserProfileForm, OnboardingForm,
                    PeriodEntryForm, MoodEntryForm, SymptomEntryForm, ReminderForm)
from .predictions import CyclePrediction, PHASE_LABELS
from . import rules

def get_or_create_profile(user):
    """Every logged-in user should have exactly one UserProfile; this
    creates one with defaults the first time it's needed (e.g. right
    after registration, before onboarding has run)."""
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile


def get_prediction_for(user, today=None):
    """Convenience wrapper used by every view that needs cycle math:
    fetches (or creates) the user's profile and builds a CyclePrediction
    from it in one call, instead of repeating both steps in each view."""
    profile = get_or_create_profile(user)
    return profile, CyclePrediction(user, profile, today=today or date.today())


# ── Auth ──────────────────────────────────────────────────────────────────────
def register(request):
    """Create a new User + blank UserProfile, log them in immediately,
    then send them to onboarding to fill in cycle details."""
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            get_or_create_profile(user)
            return redirect('onboarding')
    else:
        form = RegisterForm()
    return render(request, 'tracker/register.html', {'form': form})


def login_view(request):
    """Standard username/password login using Django's built-in
    AuthenticationForm, which already handles bad-credential errors."""
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect('dashboard')
    else:
        form = AuthenticationForm()
    return render(request, 'tracker/login.html', {'form': form})


@require_POST
def logout_view(request):
    """POST-only (see Module 17): prevents a malicious page from logging
    a user out via a plain GET request, e.g. an <img src="/logout/">."""
    logout(request)
    return redirect('login')


# ── Onboarding ────────────────────────────────────────────────────────────────
@login_required
def onboarding(request):
    """One-time setup form (cycle length, period length, goal, etc.) that
    every new user must complete before reaching the dashboard. Already-
    onboarded users are redirected straight past this."""
    profile = get_or_create_profile(request.user)
    if profile.onboarding_complete:
        return redirect('dashboard')
    if request.method == 'POST':
        form = OnboardingForm(request.POST, instance=profile)
        if form.is_valid():
            p = form.save(commit=False)
            p.onboarding_complete = True
            p.save()
            messages.success(request, 'Welcome! Your profile is set up. 🌸')
            return redirect('dashboard')
    else:
        form = OnboardingForm(instance=profile)
    return render(request, 'tracker/onboarding.html', {'form': form})


# ── Dashboard ─────────────────────────────────────────────────────────────────
@login_required
def dashboard(request):
    """Main landing page after login. Handles logging a new period (POST)
    and assembles every rule-based prediction (phase, mood, food, exercise,
    health tip) for 'today' via CyclePrediction + rules.py."""
    profile = get_or_create_profile(request.user)
    if not profile.onboarding_complete:
        return redirect('onboarding')

    today = date.today()

    period_form = PeriodEntryForm(initial={
        'cycle_length': profile.cycle_length,
        'period_length': profile.period_length,
    })
    if request.method == 'POST':
        period_form = PeriodEntryForm(request.POST)
        if period_form.is_valid():
            entry = period_form.save(commit=False)
            entry.user = request.user
            entry.save()
            messages.success(request, 'Period logged! 🌸')
            return redirect('dashboard')

    prediction = CyclePrediction(request.user, profile, today=today)

    # Genuine average period duration from logged history (falls back to
    # the profile default when nobody has entered a per-period value yet).
    logged_lengths = [
        e.period_length for e in prediction.entries if e.period_length
    ]
    avg_period_length = round(sum(logged_lengths) / len(logged_lengths), 1) if logged_lengths else profile.period_length

    health_tip = rules.get_health_tip(prediction.phase) if prediction.phase else None
    predicted_mood = rules.get_predicted_mood(prediction.phase) if prediction.phase else None
    food_preview = rules.get_food_preview(prediction.phase) if prediction.phase else None
    exercise_preview = rules.get_exercise_preview(prediction.phase) if prediction.phase else None

    todays_mood_entry = MoodEntry.objects.filter(user=request.user, date=today).first()
    mood_comparison = None
    if prediction.phase:
        mood_comparison = rules.compare_predicted_vs_actual(prediction.phase, todays_mood_entry)

    return render(request, 'tracker/dashboard.html', {
        'profile': profile,
        'latest': prediction.latest,
        'prediction': prediction,
        'next_period': prediction.next_period,
        'days_until': prediction.days_until_next_period,
        'cycle_day': prediction.cycle_day,
        'phase': prediction.phase,
        'phase_label': prediction.phase_label,
        'fertile_start': prediction.fertile_start,
        'fertile_end': prediction.fertile_end,
        'is_late': prediction.is_late,
        'confidence': prediction.confidence,
        'confidence_score': prediction.confidence_score,
        'avg_period_length': avg_period_length,
        'health_tip': health_tip,
        'predicted_mood': predicted_mood,
        'food_preview': food_preview,
        'exercise_preview': exercise_preview,
        'mood_comparison': mood_comparison,
        'period_form': period_form,
        'recent_moods': MoodEntry.objects.filter(user=request.user)[:5],
        'upcoming_reminders': Reminder.objects.filter(
            user=request.user, completed=False, reminder_date__gte=today)[:5],
        'recent_symptoms': SymptomEntry.objects.filter(user=request.user)[:5],
        'today': today,
    })


# ── Mood ──────────────────────────────────────────────────────────────────────
@login_required
def mood_tracker(request):
    """Logs a mood entry (mood, stress/pain/energy levels, sleep quality,
    note) and shows history plus a Chart.js graph of the last 30 entries."""
    if request.method == 'POST':
        form = MoodEntryForm(request.POST)
        if form.is_valid():
            entry = form.save(commit=False)
            entry.user = request.user
            entry.save()
            messages.success(request, 'Mood logged! 💜')
            return redirect('mood_tracker')
    else:
        form = MoodEntryForm()
    moods = MoodEntry.objects.filter(user=request.user)

    # Chart data: oldest-first, last 30 entries, for the mood history graph.
    chart_entries = list(moods.order_by('date')[:30]) if moods.count() <= 30 else \
        list(moods.order_by('-date')[:30])[::-1]
    chart_data = {
        'labels': [e.date.strftime('%b %d') for e in chart_entries],
        'stress': [e.stress_level for e in chart_entries],
        'pain': [e.pain_level for e in chart_entries],
        'energy': [e.energy_level for e in chart_entries],
    }

    return render(request, 'tracker/mood_tracker.html', {
        'form': form,
        'moods': moods,
        'chart_data_json': json.dumps(chart_data),
        'has_chart_data': len(chart_entries) > 0,
    })


# ── Symptoms ──────────────────────────────────────────────────────────────────
@login_required
def symptoms(request):
    """Logs a symptom (headache, cramps, etc.) with a severity rating.
    Recent entries here feed the symptom-based half of food_suggestions()."""
    if request.method == 'POST':
        form = SymptomEntryForm(request.POST)
        if form.is_valid():
            entry = form.save(commit=False)
            entry.user = request.user
            entry.save()
            messages.success(request, 'Symptom logged! 🌿')
            return redirect('symptoms')
    else:
        form = SymptomEntryForm()
    symptom_entries = SymptomEntry.objects.filter(user=request.user)
    return render(request, 'tracker/symptoms.html', {'form': form, 'symptom_entries': symptom_entries})


# ── Food Suggestions ──────────────────────────────────────────────────────────
@login_required
def food_suggestions(request):
    """Combines two sources of advice: phase-based (from rules.py, always
    shown) and symptom-based (built from recently logged symptoms)."""
    profile, prediction = get_prediction_for(request.user)
    phase_food = rules.get_food_preview(prediction.phase) if prediction.phase else None

    recent = SymptomEntry.objects.filter(user=request.user).order_by('-date')[:10]
    symptom_names = [s.symptom for s in recent]

    suggestions = []
    if 'cramps' in symptom_names:
        suggestions.append({'symptom': 'Cramps', 'foods': ['Ginger tea', 'Turmeric milk', 'Dark chocolate', 'Bananas'], 'avoid': ['Salty snacks', 'Caffeine', 'Alcohol']})
    if 'bloating' in symptom_names:
        suggestions.append({'symptom': 'Bloating', 'foods': ['Peppermint tea', 'Cucumber', 'Fennel seeds', 'Yogurt'], 'avoid': ['Beans', 'Carbonated drinks']})
    if 'headache' in symptom_names:
        suggestions.append({'symptom': 'Headache', 'foods': ['Water', 'Magnesium-rich nuts', 'Spinach', 'Ginger'], 'avoid': ['Aged cheese', 'Red wine', 'Processed meats']})
    if 'fatigue' in symptom_names:
        suggestions.append({'symptom': 'Fatigue', 'foods': ['Iron-rich lentils', 'Leafy greens', 'Eggs', 'Oats'], 'avoid': ['Sugar spikes', 'Heavy fried foods']})
    if 'nausea' in symptom_names:
        suggestions.append({'symptom': 'Nausea', 'foods': ['Ginger biscuits', 'Lemon water', 'Plain rice', 'Toast'], 'avoid': ['Fatty foods', 'Spicy food']})
    if 'acne' in symptom_names:
        suggestions.append({'symptom': 'Acne', 'foods': ['Blueberries', 'Green tea', 'Pumpkin seeds', 'Avocado'], 'avoid': ['Dairy', 'High-GI foods', 'Sugar']})
    if not suggestions:
        suggestions.append({'symptom': 'General Wellbeing', 'foods': ['Leafy greens', 'Whole grains', 'Berries', 'Water', 'Nuts'], 'avoid': ['Processed foods', 'Excess sugar']})

    return render(request, 'tracker/food_suggestions.html', {
        'suggestions': suggestions,
        'recent_symptoms': recent,
        'phase_food': phase_food,
        'phase_label': prediction.phase_label if prediction.phase else None,
    })


# ── Exercise Suggestions ───────────────────────────────────────────────────────
@login_required
def exercise_suggestions(request):
    """Shows today's phase-based exercise suggestion plus a reference
    table of all four phases so the user can see what's coming up."""
    profile, prediction = get_prediction_for(request.user)
    phase_exercise = rules.get_exercise_preview(prediction.phase) if prediction.phase else None

    # Show the full week's worth of phase-based guidance too, so the user
    # can see what's coming up, not just today.
    all_phases = [
        {'key': rules.PHASE_MENSTRUAL, 'label': PHASE_LABELS[rules.PHASE_MENSTRUAL], 'info': rules.get_exercise_preview(rules.PHASE_MENSTRUAL)},
        {'key': rules.PHASE_FOLLICULAR, 'label': PHASE_LABELS[rules.PHASE_FOLLICULAR], 'info': rules.get_exercise_preview(rules.PHASE_FOLLICULAR)},
        {'key': rules.PHASE_OVULATION, 'label': PHASE_LABELS[rules.PHASE_OVULATION], 'info': rules.get_exercise_preview(rules.PHASE_OVULATION)},
        {'key': rules.PHASE_LUTEAL, 'label': PHASE_LABELS[rules.PHASE_LUTEAL], 'info': rules.get_exercise_preview(rules.PHASE_LUTEAL)},
    ]

    return render(request, 'tracker/exercise_suggestions.html', {
        'phase': prediction.phase,
        'phase_label': prediction.phase_label if prediction.phase else None,
        'phase_exercise': phase_exercise,
        'all_phases': all_phases,
    })


# ── Reminders ─────────────────────────────────────────────────────────────────
@login_required
def reminders(request):
    """Create + list reminders, split into upcoming (not completed) and
    a short history of completed ones."""
    today = date.today()
    if request.method == 'POST':
        form = ReminderForm(request.POST)
        if form.is_valid():
            r = form.save(commit=False)
            r.user = request.user
            r.save()
            messages.success(request, 'Reminder set! 🔔')
            return redirect('reminders')
    else:
        form = ReminderForm()
    upcoming = Reminder.objects.filter(user=request.user, completed=False)
    past = Reminder.objects.filter(user=request.user, completed=True)[:10]
    return render(request, 'tracker/reminders.html', {'form': form, 'upcoming': upcoming, 'past': past, 'today': today})


@login_required
def complete_reminder(request, pk):
    """Marks a reminder done. get_object_or_404 filters by user=request.user
    so one user can never complete another user's reminder by guessing an id."""
    r = get_object_or_404(Reminder, pk=pk, user=request.user)
    r.completed = True
    r.save()
    messages.success(request, 'Reminder completed! ✅')
    return redirect('reminders')


@login_required
def delete_reminder(request, pk):
    """Deletes a reminder. Same ownership check as complete_reminder above."""
    get_object_or_404(Reminder, pk=pk, user=request.user).delete()
    messages.success(request, 'Reminder deleted.')
    return redirect('reminders')


# ── Notifications ─────────────────────────────────────────────────────────────
@login_required
def notifications(request):
    """Builds today's list of alerts: period-soon/late, ovulation-tomorrow,
    due/overdue reminders, a log-your-mood nudge, and today's exercise tip.
    All rule-based — nothing here is stored, it's recomputed every visit."""
    today = date.today()
    notifs = []
    profile, prediction = get_prediction_for(request.user, today=today)

    if prediction.has_data:
        days_until = prediction.days_until_next_period
        if 0 <= days_until <= 3:
            notifs.append({'type': 'warning', 'message': f'Your period is expected in {days_until} day(s)!'})
        elif prediction.is_late:
            notifs.append({'type': 'info', 'message': 'Your period may have started. Remember to log it!'})

        days_to_ovulation = (prediction.ovulation_date - today).days
        if days_to_ovulation == 1:
            notifs.append({'type': 'info', 'message': 'Ovulation expected tomorrow.'})
        elif days_to_ovulation == 0:
            notifs.append({'type': 'info', 'message': 'Ovulation expected today.'})

    for r in Reminder.objects.filter(user=request.user, completed=False, reminder_date=today):
        notifs.append({'type': 'reminder', 'message': f'Reminder due today: {r.title}'})

    for r in Reminder.objects.filter(user=request.user, completed=False, reminder_date__lt=today):
        notifs.append({'type': 'danger', 'message': f'Overdue reminder: {r.title} (was {r.reminder_date})'})

    if not MoodEntry.objects.filter(user=request.user, date=today).exists():
        notifs.append({'type': 'info', 'message': "You haven't logged today's mood yet."})

    if prediction.phase:
        exercise_tip = rules.get_exercise_preview(prediction.phase)
        if exercise_tip:
            notifs.append({
                'type': 'info',
                'message': f"Today's suggested exercise: {', '.join(exercise_tip['exercises'])}.",
            })

    if not notifs:
        notifs.append({'type': 'success', 'message': 'All clear! No urgent notifications right now.'})

    return render(request, 'tracker/notifications.html', {'notifs': notifs})


# ── Calendar ──────────────────────────────────────────────────────────────────
@login_required
def calendar_view(request):
    """Renders a month grid with logged periods, projected future periods/
    ovulation/fertile windows, today, and reminders. Accepts ?year=&month=
    for navigation; falls back to the current month on bad/missing input."""
    today = date.today()
    try:
        year = int(request.GET.get('year', today.year))
        month = int(request.GET.get('month', today.month))
        date(year, month, 1)  # validate
    except (ValueError, TypeError):
        year, month = today.year, today.month

    # Month grid: list of weeks, each a list of 7 dates (padded with days
    # from the previous/next month so every week is a full row).
    cal = cal_module.Calendar(firstweekday=6)  # Sunday-start week
    weeks = cal.monthdatescalendar(year, month)
    first_day, last_day = weeks[0][0], weeks[-1][-1]

    profile, prediction = get_prediction_for(request.user, today=today)
    default_period_length = profile.period_length or 5

    # Logged periods: mark every day covered by each actual PeriodEntry,
    # using that entry's own logged duration when available for accuracy.
    logged_days = set()
    for entry in PeriodEntry.objects.filter(user=request.user):
        entry_length = entry.period_length or default_period_length
        for i in range(entry_length):
            d = entry.last_period_date + timedelta(days=i)
            if first_day <= d <= last_day:
                logged_days.add(d)

    # Predicted periods, ovulation, and fertile windows: project forward
    # from the most recent logged period using the same cycle-length rule
    # as CyclePrediction, far enough to cover the visible month.
    predicted_days = set()
    ovulation_days = set()
    fertile_days = set()

    if prediction.has_data:
        cycle_start = prediction.latest.last_period_date
        cycle_len = prediction.cycle_length
        # Walk cycles forward from the logged start date until we've
        # covered the visible range (cap iterations as a safety net).
        for _ in range(36):
            if cycle_start > last_day:
                break
            ovulation = cycle_start + timedelta(days=cycle_len - 14)
            f_start, f_end = ovulation - timedelta(days=3), ovulation + timedelta(days=1)

            for i in range(prediction.period_length):
                d = cycle_start + timedelta(days=i)
                if first_day <= d <= last_day and d not in logged_days:
                    predicted_days.add(d)
            if first_day <= ovulation <= last_day:
                ovulation_days.add(ovulation)
            d = f_start
            while d <= f_end:
                if first_day <= d <= last_day:
                    fertile_days.add(d)
                d += timedelta(days=1)

            cycle_start += timedelta(days=cycle_len)

    reminders_by_day = {}
    for r in Reminder.objects.filter(user=request.user, reminder_date__range=(first_day, last_day)):
        reminders_by_day.setdefault(r.reminder_date, []).append(r)

    grid = []
    for week in weeks:
        row = []
        for d in week:
            row.append({
                'date': d,
                'day': d.day,
                'in_month': d.month == month,
                'is_today': d == today,
                'is_period': d in logged_days,
                'is_predicted_period': d in predicted_days,
                'is_ovulation': d in ovulation_days,
                'is_fertile': d in fertile_days,
                'reminders': reminders_by_day.get(d, []),
            })
        grid.append(row)

    # Prev/next month, handling year rollover.
    prev_month, prev_year = (12, year - 1) if month == 1 else (month - 1, year)
    next_month, next_year = (1, year + 1) if month == 12 else (month + 1, year)

    return render(request, 'tracker/calendar.html', {
        'grid': grid,
        'month_name': cal_module.month_name[month],
        'year': year,
        'month': month,
        'prev_year': prev_year, 'prev_month': prev_month,
        'next_year': next_year, 'next_month': next_month,
        'is_current_month': (year, month) == (today.year, today.month),
        'today_year': today.year, 'today_month': today.month,
    })


# ── Profile ───────────────────────────────────────────────────────────────────
@login_required
def profile_view(request):
    """Edit profile settings (age, weight, cycle/period length, goal,
    sleep/exercise level) and show lifetime logging totals."""
    profile = get_or_create_profile(request.user)
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated! 💕')
            return redirect('profile')
    else:
        form = UserProfileForm(instance=profile)
    return render(request, 'tracker/profile.html', {
        'form': form,
        'profile': profile,
        'total_periods': PeriodEntry.objects.filter(user=request.user).count(),
        'total_moods': MoodEntry.objects.filter(user=request.user).count(),
        'total_symptoms': SymptomEntry.objects.filter(user=request.user).count(),
    })