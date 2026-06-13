from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import StudentRegistrationForm, CustomLoginForm


def login_view(request):
    if request.user.is_authenticated:
        return _redirect_by_role(request.user)
    if request.method == 'POST':
        form = CustomLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.get_full_name()}!')
            return _redirect_by_role(user)
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = CustomLoginForm()
    return render(request, 'accounts/login.html', {'form': form})


def register_view(request):
    if request.user.is_authenticated:
        return _redirect_by_role(request.user)
    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Account created! Welcome to SkillMint, {user.get_full_name()}!')
            return redirect('student_dashboard')
        else:
            messages.error(request, 'Please fix the errors below.')
    else:
        form = StudentRegistrationForm()
    return render(request, 'accounts/register.html', {'form': form})


def logout_view(request):
    if request.method == 'POST':
        logout(request)
        messages.success(request, 'Logged out successfully.')
    return redirect('home')


@login_required
def dashboard_redirect(request):
    return _redirect_by_role(request.user)


def _redirect_by_role(user):
    if user.is_admin() or user.is_staff:
        return redirect('accounts:admin_dashboard')
    return redirect('student_dashboard')


@login_required
def student_dashboard(request):
    """Redirect to real student dashboard"""
    return redirect('student_dashboard')


@login_required
def admin_dashboard(request):
    if not (request.user.is_admin() or request.user.is_staff):
        messages.error(request, 'Access denied.')
        return redirect('student_dashboard')

    from exams.models import Exam, Question, StudentExamAttempt
    from django.contrib.auth import get_user_model
    User = get_user_model()

    total_exams      = Exam.objects.count()
    total_questions  = Question.objects.count()
    total_students   = User.objects.filter(role='student').count()
    total_attempts   = StudentExamAttempt.objects.count()
    active_exams     = Exam.objects.filter(is_active=True).count()

    completed  = StudentExamAttempt.objects.filter(status='completed')
    passed     = completed.filter(result='pass').count()
    pass_rate  = round((passed / completed.count() * 100), 1) if completed.count() > 0 else 0

    exams           = Exam.objects.prefetch_related('questions', 'attempts').order_by('-created_at')
    recent_attempts = StudentExamAttempt.objects.select_related(
        'student', 'exam'
    ).order_by('-start_time')[:8]

    context = {
        'user': request.user,
        'total_exams': total_exams,
        'total_questions': total_questions,
        'total_students': total_students,
        'total_attempts': total_attempts,
        'active_exams': active_exams,
        'pass_rate': pass_rate,
        'exams': exams,
        'recent_attempts': recent_attempts,
    }
    return render(request, 'admin/dashboard.html', context)