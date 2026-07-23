from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('tracker', '0004_periodentry_user'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        # Update PeriodEntry with new fields
        migrations.AddField(
            model_name='periodentry',
            name='period_duration',
            field=models.IntegerField(default=5),
        ),
        migrations.AddField(
            model_name='periodentry',
            name='flow_level',
            field=models.CharField(choices=[('light', 'Light'), ('medium', 'Medium'), ('heavy', 'Heavy')], default='medium', max_length=20),
        ),
        migrations.AddField(
            model_name='periodentry',
            name='notes',
            field=models.TextField(blank=True),
        ),
        # UserProfile
        migrations.CreateModel(
            name='UserProfile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('age', models.IntegerField(blank=True, null=True)),
                ('cycle_length', models.IntegerField(default=28)),
                ('period_duration', models.IntegerField(default=5)),
                ('birth_control', models.CharField(blank=True, max_length=100)),
                ('conditions', models.TextField(blank=True)),
                ('onboarding_complete', models.BooleanField(default=False)),
                ('notification_reminders', models.BooleanField(default=True)),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='profile', to=settings.AUTH_USER_MODEL)),
            ],
        ),
        # MoodEntry
        migrations.CreateModel(
            name='MoodEntry',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField(default=django.utils.timezone.now)),
                ('mood', models.CharField(choices=[('happy', '😊 Happy'), ('calm', '😌 Calm'), ('sad', '😢 Sad'), ('anxious', '😰 Anxious'), ('angry', '😠 Angry'), ('tired', '😴 Tired'), ('energetic', '⚡ Energetic'), ('irritable', '😤 Irritable')], max_length=20)),
                ('energy_level', models.IntegerField(default=5)),
                ('notes', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='mood_entries', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-date']},
        ),
        # SymptomEntry
        migrations.CreateModel(
            name='SymptomEntry',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField(default=django.utils.timezone.now)),
                ('symptom', models.CharField(choices=[('cramps', 'Cramps'), ('bloating', 'Bloating'), ('headache', 'Headache'), ('backache', 'Backache'), ('breast_tenderness', 'Breast Tenderness'), ('nausea', 'Nausea'), ('acne', 'Acne'), ('fatigue', 'Fatigue'), ('spotting', 'Spotting'), ('mood_swings', 'Mood Swings')], max_length=50)),
                ('severity', models.CharField(choices=[('mild', 'Mild'), ('moderate', 'Moderate'), ('severe', 'Severe')], default='mild', max_length=20)),
                ('notes', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='symptom_entries', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-date']},
        ),
        # Reminder
        migrations.CreateModel(
            name='Reminder',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=200)),
                ('reminder_type', models.CharField(choices=[('period', 'Period Reminder'), ('medication', 'Medication'), ('appointment', 'Doctor Appointment'), ('custom', 'Custom')], default='custom', max_length=20)),
                ('remind_date', models.DateField()),
                ('remind_time', models.TimeField(blank=True, null=True)),
                ('note', models.TextField(blank=True)),
                ('is_completed', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='reminders', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['remind_date']},
        ),
    ]
