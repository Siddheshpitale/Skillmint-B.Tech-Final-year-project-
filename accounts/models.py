from django.contrib.auth.models import AbstractUser
from django.db import models


# ── Department choices (used by both accounts and exams) ──────────────────────
DEPARTMENT_CHOICES = (
    ('civil',      'Civil Engineering'),
    ('it',         'Information Technology'),
    ('cse',        'Computer Science Engineering'),
    ('ct',         'Computer Technology'),
    ('elex',       'Electronics'),
    ('extc',       'Electronics & Telecommunication'),
    ('mech',       'Mechanical Engineering'),
    ('aids',       'AI & Data Science'),
    ('aiml',       'AI & Machine Learning'),
    ('cse_iot',    'CSE - Internet of Things'),
    ('vlsi',       'VLSI Design'),
    ('csd',        'Computer Science & Design'),
    ('electrical', 'Electrical Engineering'),
)


class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('admin',   'Admin'),
        ('student', 'Student'),
    )

    role = models.CharField(
        max_length=10,
        choices=ROLE_CHOICES,
        default='student',
        help_text='User role: admin or student'
    )

    # ── New fields ──
    department = models.CharField(
        max_length=20,
        choices=DEPARTMENT_CHOICES,
        blank=True, null=True,
        help_text='Student department'
    )
    admission_year = models.IntegerField(
        blank=True, null=True,
        help_text='Year of admission (e.g. 2021)'
    )

    # ── Existing fields ──
    phone = models.CharField(max_length=15, blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    profile_picture = models.ImageField(
        upload_to='profiles/',
        blank=True, null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['-date_joined']

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    def is_admin(self):
        return self.role == 'admin'

    def is_student(self):
        return self.role == 'student'

    def get_full_name(self):
        full_name = super().get_full_name()
        return full_name if full_name else self.username

    def get_final_year(self):
        if self.admission_year:
            return self.admission_year + 4
        return None

    def get_seventh_sem_year(self):
        if self.admission_year:
            return self.admission_year + 3
        return None

    def is_final_year(self):
        from django.utils import timezone
        if self.admission_year:
            current_year = timezone.now().year
            return self.admission_year + 3 <= current_year <= self.admission_year + 4
        return False