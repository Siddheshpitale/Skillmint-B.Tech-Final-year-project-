from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Exam, StudentExamAttempt, Notification
from django.contrib.auth import get_user_model

User = get_user_model()


@receiver(post_save, sender=Exam)
def notify_new_exam(sender, instance, created, **kwargs):
    """When a new exam is created and active, notify relevant students."""
    if not created or not instance.is_active:
        return

    students = User.objects.filter(role='student', is_active=True)

    for student in students:
        # Check department match
        if instance.departments and student.department not in instance.departments:
            continue

        Notification.objects.create(
            user=student,
            notif_type='new_exam',
            title=f'New Exam: {instance.title}',
            message=f'A new exam "{instance.title}" on {instance.topic} has been published for your department. Duration: {instance.duration_minutes} mins.',
            exam=instance,
        )


@receiver(post_save, sender=StudentExamAttempt)
def notify_result_ready(sender, instance, **kwargs):
    """When an attempt is marked completed, notify the student."""
    if instance.status != 'completed':
        return

    # Avoid duplicate notifications
    already = Notification.objects.filter(
        user=instance.student,
        exam=instance.exam,
        notif_type='result_ready',
    ).exists()

    if already:
        return

    result_text = 'Passed ✅' if instance.result == 'pass' else 'Failed ❌'
    Notification.objects.create(
        user=instance.student,
        notif_type='result_ready',
        title=f'Result Ready: {instance.exam.title}',
        message=f'Your result for "{instance.exam.title}" is available. Score: {instance.percentage:.1f}% — {result_text}',
        exam=instance.exam,
    )