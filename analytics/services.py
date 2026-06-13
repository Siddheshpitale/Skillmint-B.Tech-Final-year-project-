from django.db.models import Avg, Count, Q
from django.contrib.auth import get_user_model
from exams.models import Exam, StudentExamAttempt

User = get_user_model()

class AnalyticsService:
    """Service to handle business logic for platform metrics."""
    
    @staticmethod
    def get_platform_stats():
        """Returns overview dict with core platform totals and averages."""
        total_exams = Exam.objects.count()
        total_students = User.objects.filter(role='student').count()
        total_attempts = StudentExamAttempt.objects.count()
        
        # Avg percentage across all completed attempts
        avg_score = StudentExamAttempt.objects.filter(status='completed').aggregate(Avg('percentage'))['percentage__avg'] or 0
        
        return {
            'total_exams': total_exams,
            'total_students': total_students,
            'total_attempts': total_attempts,
            'avg_score': round(float(avg_score), 2)
        }

    @staticmethod
    def get_exam_stats(exam_id):
        """Returns deep-dive stats for a specific exam by ID."""
        attempts = StudentExamAttempt.objects.filter(exam_id=exam_id, status='completed')
        total = attempts.count()
        passed = attempts.filter(result='pass').count()
        
        # Calculate scores and pass rate
        avg_score = attempts.aggregate(Avg('percentage'))['percentage__avg'] or 0
        pass_rate = (passed / total * 100) if total > 0 else 0
        
        # Flag attempts with high tab switches (> 3 as default threshold)
        flagged_count = attempts.filter(tab_switches__gt=3).count()
        
        return {
            'attempt_count': total,
            'avg_score': round(float(avg_score), 2),
            'pass_rate': round(float(pass_rate), 2),
            'flagged_count': flagged_count
        }

    @staticmethod
    def get_student_stats(student_id):
        """Returns performance profile for a specific student."""
        attempts = StudentExamAttempt.objects.filter(student_id=student_id, status='completed')
        
        # Calculate overall avg score across all exams
        avg_score = attempts.aggregate(Avg('percentage'))['percentage__avg'] or 0
        
        # Aggregate total violations/tab switches across all attempts
        total_violations_raw = attempts.aggregate(count=Count('tab_switches'))['count'] or 0
        import django.db.models as models
        from django.db.models.functions import Coalesce
        from django.db.models import Sum
        
        total_violations = attempts.aggregate(sum=Sum('tab_switches'))['sum'] or 0
        
        return {
            'exams_taken': attempts.count(),
            'avg_score': round(float(avg_score), 2),
            'total_violations': total_violations
        }
