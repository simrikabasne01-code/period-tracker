from django.db import models
from django.contrib.auth.models import User

# Shared choice sets, used by both UserProfile and MoodEntry so the same
# scale/labels aren't duplicated in two places.
SLEEP_CHOICES = [('poor', 'Poor'), ('fair', 'Fair'), ('good', 'Good'), ('excellent', 'Excellent')]
LEVEL_CHOICES = [
    (1, 'Very Low'),
    (2, 'Low'),
    (3, 'Moderate'),
    (4, 'High'),
    (5, 'Very High'),
]


class PeriodEntry(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    last_period_date = models.DateField(db_index=True)
    cycle_length = models.IntegerField(default=28)
    period_length = models.IntegerField(null=True, blank=True,
                                         help_text='How many days this particular period lasted (optional).')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Ordered by the actual period date, not when the row was created,
        # so a backfilled/late-logged entry still sorts correctly.
        ordering = ['-last_period_date']
        indexes = [models.Index(fields=['user', 'last_period_date'])]

    def __str__(self):
        return f"{self.user.username} - {self.last_period_date}"


class UserProfile(models.Model):
    GOAL_CHOICES = [
        ('track', 'Track Period'),
        ('conceive', 'Trying to Conceive'),
        ('avoid', 'Avoid Pregnancy'),
        ('symptoms', 'Symptom Monitoring'),
    ]
    SLEEP_CHOICES = SLEEP_CHOICES
    EXERCISE_CHOICES = [('none','None'),('light','Light'),('moderate','Moderate'),('intense','Intense')]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    cycle_length = models.IntegerField(default=28)
    period_length = models.IntegerField(default=5)
    irregular_cycles = models.BooleanField(default=False)
    goal = models.CharField(max_length=50, choices=GOAL_CHOICES, default='track')
    age = models.IntegerField(null=True, blank=True)
    weight = models.FloatField(null=True, blank=True)
    sleep_quality = models.CharField(max_length=20, choices=SLEEP_CHOICES, default='good')
    exercise_level = models.CharField(max_length=20, choices=EXERCISE_CHOICES, default='light')
    notifications_enabled = models.BooleanField(default=True)
    onboarding_complete = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username}'s Profile"


class MoodEntry(models.Model):
    MOOD_CHOICES = [
        ('happy','Happy'), ('sad','Sad'), ('angry','Angry'),
        ('anxious','Anxious'), ('energetic','Energetic'),
        ('tired','Tired'), ('calm','Calm'), ('irritable','Irritable'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    mood = models.CharField(max_length=50, choices=MOOD_CHOICES)
    stress_level = models.IntegerField(choices=LEVEL_CHOICES, default=3)
    pain_level = models.IntegerField(choices=LEVEL_CHOICES, default=1)
    energy_level = models.IntegerField(choices=LEVEL_CHOICES, default=3)
    sleep_quality = models.CharField(max_length=20, choices=SLEEP_CHOICES, default='good')
    note = models.TextField(blank=True)
    date = models.DateField(auto_now_add=True)

    class Meta:
        ordering = ['-date']
        indexes = [models.Index(fields=['user', 'date'])]

    def __str__(self):
        return f"{self.user.username} - {self.mood} ({self.date})"


class SymptomEntry(models.Model):
    SYMPTOM_CHOICES = [
        ('headache','Headache'), ('cramps','Cramps'), ('acne','Acne'),
        ('bloating','Bloating'), ('back_pain','Back Pain'),
        ('breast_tenderness','Breast Tenderness'), ('fatigue','Fatigue'), ('nausea','Nausea'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    symptom = models.CharField(max_length=100, choices=SYMPTOM_CHOICES)
    severity = models.IntegerField(choices=[(1,'Mild'),(2,'Moderate'),(3,'Severe')])
    date = models.DateField(auto_now_add=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-date']
        indexes = [models.Index(fields=['user', 'date'])]

    def __str__(self):
        return f"{self.user.username} - {self.symptom} ({self.date})"


class Reminder(models.Model):
    TYPE_CHOICES = [
        ('water', 'Drink Water'),
        ('medicine', 'Medicine'),
        ('exercise', 'Exercise'),
        ('appointment', 'Doctor Appointment'),
        ('period', 'Period Starting Soon'),
        ('other', 'Other'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=100)
    reminder_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='other')
    reminder_date = models.DateField(db_index=True)
    completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['reminder_date']
        indexes = [models.Index(fields=['user', 'completed', 'reminder_date'])]

    def __str__(self):
        return f"{self.user.username} - {self.title} ({self.reminder_date})"