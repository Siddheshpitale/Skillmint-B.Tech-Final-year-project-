from django.contrib import admin
from django.urls import path
from django.shortcuts import render, redirect
from django.contrib import messages
from .models import Exam, Question, StudentExamAttempt, StudentAnswer
from .services import ExamService

@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ['title', 'topic', 'difficulty', 'duration_minutes', 'total_marks', 'created_by', 'is_active', 'created_at']
    list_filter = ['difficulty', 'is_active', 'created_at']
    search_fields = ['title', 'topic', 'description']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'description', 'topic', 'difficulty')
        }),
        ('Exam Settings', {
            'fields': ('duration_minutes', 'total_marks', 'passing_marks', 'created_by')
        }),
        ('Options', {
            'fields': ('is_active', 'allow_review', 'randomize_questions', 'enable_proctoring')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_urls(self):
        """Add custom URL for question generation"""
        urls = super().get_urls()
        custom_urls = [
            path(
                '<int:exam_id>/generate-questions/',
                self.admin_site.admin_view(self.generate_questions_view),
                name='exams_exam_generate_questions',
            ),
        ]
        return custom_urls + urls
    
    def generate_questions_view(self, request, exam_id):
        """View to generate questions for an exam using AI"""
        exam = Exam.objects.get(pk=exam_id)
        
        if request.method == 'POST':
            count = int(request.POST.get('count', 10))
            question_type = request.POST.get('question_type', 'mcq')
            
            # Generate questions using AI
            success, message, created = ExamService.generate_questions_for_exam(
                exam=exam,
                count=count,
                question_type=question_type
            )
            
            if success:
                messages.success(request, message)
            else:
                messages.error(request, message)
            
            return redirect('admin:exams_exam_change', exam_id)
        
        # GET request - show form
        context = {
            'exam': exam,
            'title': f'Generate Questions for: {exam.title}',
            'opts': self.model._meta,
            'has_view_permission': True,
        }
        return render(request, 'admin/exams/generate_questions.html', context)


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['question_text', 'exam', 'question_type', 'marks', 'difficulty', 'order']
    list_filter = ['question_type', 'difficulty', 'exam']
    search_fields = ['question_text', 'correct_answer']
    list_editable = ['order']


@admin.register(StudentExamAttempt)
class StudentExamAttemptAdmin(admin.ModelAdmin):
    list_display = ['student', 'exam', 'status', 'score', 'percentage', 'result', 'start_time']
    list_filter = ['status', 'result', 'start_time']
    search_fields = ['student__username', 'exam__title']
    readonly_fields = ['start_time', 'end_time']


@admin.register(StudentAnswer)
class StudentAnswerAdmin(admin.ModelAdmin):
    list_display = ['attempt', 'question', 'is_correct', 'marks_obtained', 'answered_at']
    list_filter = ['is_correct', 'answered_at']
    search_fields = ['attempt__student__username', 'question__question_text']
    readonly_fields = ['answered_at']