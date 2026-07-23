"""
Rule-based cycle prediction engine.

This module contains NO machine learning — every value is derived from
simple, explainable date arithmetic based on the user's logged period
history and profile settings. Centralising it here means the dashboard,
notifications, mood prediction, and food/exercise suggestion views can
all share one consistent, tested source of truth instead of duplicating
date math in multiple views.
"""

from datetime import date, timedelta
from statistics import pstdev

from .models import PeriodEntry

# Standard luteal phase length used in cycle-based (not hormone-based)
# ovulation estimation: ovulation is assumed to occur 14 days before the
# NEXT period starts, regardless of cycle length. This is the same rule
# used by most calendar-based period-tracking apps.
LUTEAL_PHASE_LENGTH = 14

PHASE_MENSTRUAL = 'menstrual'
PHASE_FOLLICULAR = 'follicular'
PHASE_OVULATION = 'ovulation'
PHASE_LUTEAL = 'luteal'

PHASE_LABELS = {
    PHASE_MENSTRUAL: 'Menstrual Phase',
    PHASE_FOLLICULAR: 'Follicular Phase',
    PHASE_OVULATION: 'Ovulation Phase',
    PHASE_LUTEAL: 'Luteal Phase',
}


class CyclePrediction:
    """
    Computes cycle day, current phase, and upcoming predictions for a
    single user, based on their logged PeriodEntry history and
    UserProfile defaults.

    Usage:
        prediction = CyclePrediction(request.user, profile)
        prediction.phase          -> 'follicular'
        prediction.cycle_day      -> 9
        prediction.next_period    -> date(2026, 7, 20)
        prediction.to_dict()      -> full dict for template context
    """

    def __init__(self, user, profile=None, today=None):
        self.user = user
        self.profile = profile
        self.today = today or date.today()

        # All logged periods, most recent first.
        self.entries = list(
            PeriodEntry.objects.filter(user=user).order_by('-last_period_date')
        )
        self.latest = self.entries[0] if self.entries else None
        self.has_data = self.latest is not None

        # Defaults, used when no period has been logged yet.
        self.cycle_length = self._resolve_cycle_length()
        self.period_length = self._resolve_period_length()

        # Computed fields (None if no data yet).
        self.cycle_day = None
        self.phase = None
        self.next_period = None
        self.days_until_next_period = None
        self.ovulation_date = None
        self.fertile_start = None
        self.fertile_end = None
        self.is_late = False
        self.confidence = 'low'
        self.confidence_score = 0

        if self.has_data:
            self._calculate()

    # ── Internal helpers ────────────────────────────────────────────────
    def _resolve_cycle_length(self):
        if self.latest and self.latest.cycle_length:
            return self.latest.cycle_length
        if self.profile and self.profile.cycle_length:
            return self.profile.cycle_length
        return 28

    def _resolve_period_length(self):
        if self.latest and self.latest.period_length:
            return self.latest.period_length
        if self.profile and self.profile.period_length:
            return self.profile.period_length
        return 5

    def _calculate(self):
        start = self.latest.last_period_date
        cycle_len = self.cycle_length

        # Cycle day: 1-indexed day since the last logged period started.
        # Uses modulo so it wraps correctly even if the period is overdue.
        days_since_start = (self.today - start).days
        self.cycle_day = (days_since_start % cycle_len) + 1

        # Next period + ovulation, based on days-since-start rather than
        # the wrapped cycle_day, so "late period" detection stays correct.
        self.next_period = start + timedelta(days=cycle_len)
        self.days_until_next_period = (self.next_period - self.today).days
        self.is_late = self.days_until_next_period < 0

        ovulation_day_offset = cycle_len - LUTEAL_PHASE_LENGTH
        self.ovulation_date = start + timedelta(days=ovulation_day_offset)
        self.fertile_start = self.ovulation_date - timedelta(days=3)
        self.fertile_end = self.ovulation_date + timedelta(days=1)

        self.phase = self._detect_phase(ovulation_day_offset)
        self.confidence, self.confidence_score = self._calculate_confidence()

    def _detect_phase(self, ovulation_day_offset):
        """
        Determine the current cycle phase from cycle_day.

        ovulation_day_offset is the cycle day (0-indexed) ovulation falls
        on; we treat a 3-day window around it as the "ovulation" phase,
        matching the fertile-window definition used elsewhere.
        """
        cycle_day = self.cycle_day
        ovulation_day = ovulation_day_offset + 1  # convert to 1-indexed

        if cycle_day <= self.period_length:
            return PHASE_MENSTRUAL
        if (ovulation_day - 1) <= cycle_day <= (ovulation_day + 1):
            return PHASE_OVULATION
        if cycle_day < ovulation_day - 1:
            return PHASE_FOLLICULAR
        return PHASE_LUTEAL

    def _calculate_confidence(self):
        """
        Rule-based confidence score (0-100), NOT machine learning.

        - Fewer than 2 logged periods: low confidence, we're relying on
          a single data point or the profile default.
        - 2+ logged periods: measure how consistent the actual gaps
          between logged start dates are. Low variance -> high
          confidence; high variance (irregular cycles) -> lower
          confidence, which is itself useful information for the user.
        """
        count = len(self.entries)
        if count < 2:
            return 'low', 30 if count == 1 else 10

        # Gaps between consecutive logged start dates, oldest to newest.
        dates_asc = sorted(e.last_period_date for e in self.entries)
        gaps = [
            (dates_asc[i + 1] - dates_asc[i]).days
            for i in range(len(dates_asc) - 1)
        ]
        if not gaps:
            return 'low', 30

        deviation = pstdev(gaps) if len(gaps) > 1 else 0

        if deviation <= 2:
            score = min(95, 70 + count * 5)
            return 'high', score
        if deviation <= 5:
            score = min(80, 50 + count * 4)
            return 'medium', score
        score = max(20, 40 - int(deviation))
        return 'low', score

    # ── Public API ───────────────────────────────────────────────────────
    @property
    def phase_label(self):
        return PHASE_LABELS.get(self.phase, 'Unknown')

    def to_dict(self):
        """Convenience dict for passing straight into template context."""
        return {
            'has_data': self.has_data,
            'cycle_day': self.cycle_day,
            'cycle_length': self.cycle_length,
            'period_length': self.period_length,
            'phase': self.phase,
            'phase_label': self.phase_label,
            'next_period': self.next_period,
            'days_until_next_period': self.days_until_next_period,
            'ovulation_date': self.ovulation_date,
            'fertile_start': self.fertile_start,
            'fertile_end': self.fertile_end,
            'is_late': self.is_late,
            'confidence': self.confidence,
            'confidence_score': self.confidence_score,
        }
