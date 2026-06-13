from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator
from django.utils import timezone
from accounts.models import DEPARTMENT_CHOICES

User = get_user_model()


class Exam(models.Model):
    DIFFICULTY_CHOICES = (
        ('easy',   'Easy'),
        ('medium', 'Medium'),
        ('hard',   'Hard'),
    )

    title       = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    topic       = models.CharField(max_length=100, help_text='Main topic/subject')

    difficulty = models.CharField(
        max_length=10, choices=DIFFICULTY_CHOICES, default='medium'
    )

    # Stores list of department codes e.g. ["cse", "ct", "aiml"]
    # Empty list [] means visible to ALL departments
    departments = models.JSONField(
        default=list,
        blank=True,
        help_text='List of department codes. Empty = all departments.'
    )

    duration_minutes = models.IntegerField(
        validators=[MinValueValidator(5)], help_text='Duration in minutes'
    )
    total_marks   = models.IntegerField(validators=[MinValueValidator(1)])
    passing_marks = models.IntegerField(validators=[MinValueValidator(1)])

    created_by = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='created_exams'
    )

    is_active           = models.BooleanField(default=True)
    allow_review        = models.BooleanField(default=True)
    randomize_questions = models.BooleanField(default=False)
    enable_proctoring   = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Exam'
        verbose_name_plural = 'Exams'

    def __str__(self):
        return self.title

    def get_question_count(self):
        return self.questions.count()

    def get_attempts_count(self):
        return self.attempts.count()

    def is_for_all_departments(self):
        return not self.departments  # empty list = all

    def get_department_labels(self):
        """Returns list of human-readable department names"""
        dept_map = dict(DEPARTMENT_CHOICES)
        if not self.departments:
            return ['All Departments']
        return [dept_map.get(d, d) for d in self.departments]


class Question(models.Model):
    QUESTION_TYPES = (
        ('mcq',          'Multiple Choice'),
        ('true_false',   'True/False'),
        ('short_answer', 'Short Answer'),
    )

    exam = models.ForeignKey(
        Exam, on_delete=models.CASCADE, related_name='questions'
    )

    question_text = models.TextField()
    question_type = models.CharField(
        max_length=20, choices=QUESTION_TYPES, default='mcq'
    )

    options = models.JSONField(blank=True, null=True)
    correct_answer = models.TextField()

    marks = models.IntegerField(validators=[MinValueValidator(1)], default=1)
    difficulty = models.CharField(
        max_length=10, choices=Exam.DIFFICULTY_CHOICES, default='medium'
    )

    explanation = models.TextField(blank=True)
    order      = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'id']

    def __str__(self):
        return f"Q{self.order}: {self.question_text[:50]}..."


class StudentExamAttempt(models.Model):
    STATUS_CHOICES = (
        ('in_progress', 'In Progress'),
        ('completed',   'Completed'),
        ('abandoned',   'Abandoned'),
    )

    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='exam_attempts')
    exam    = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='attempts')

    start_time = models.DateTimeField(auto_now_add=True)
    end_time   = models.DateTimeField(blank=True, null=True)

    status     = models.CharField(max_length=20, choices=STATUS_CHOICES, default='in_progress')
    score      = models.FloatField(blank=True, null=True)
    percentage = models.FloatField(blank=True, null=True)
    result     = models.CharField(max_length=10, blank=True)

    tab_switches = models.IntegerField(default=0)
    violations   = models.JSONField(default=list, blank=True)
    warning_count = models.IntegerField(default=0)
    video_url    = models.URLField(blank=True, null=True)

    class Meta:
        ordering = ['-start_time']
        unique_together = ['student', 'exam']

    def __str__(self):
        return f"{self.student.username} - {self.exam.title}"

    def is_active(self):
        return self.status == 'in_progress'

    def get_duration(self):
        if self.end_time:
            return (self.end_time - self.start_time).total_seconds() / 60
        return None


class StudentAnswer(models.Model):
    attempt  = models.ForeignKey(StudentExamAttempt, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)

    answer_text    = models.TextField()
    is_correct     = models.BooleanField(default=False)
    marks_obtained = models.FloatField(default=0)
    answered_at    = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['attempt', 'question']

    def __str__(self):
        return f"{self.attempt.student.username} - Q{self.question.id}"
    

class Notification(models.Model):
    TYPE_CHOICES = (
        ('new_exam',    'New Exam Available'),
        ('result_ready', 'Result Available'),
    )

    user       = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notif_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    title      = models.CharField(max_length=200)
    message    = models.TextField()
    exam       = models.ForeignKey(Exam, on_delete=models.CASCADE, null=True, blank=True)
    is_read    = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} — {self.title}"    