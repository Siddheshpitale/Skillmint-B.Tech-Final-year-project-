from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db.models import Q
from .models import Exam, Question, StudentExamAttempt, StudentAnswer, Notification
from django.urls import reverse

import csv
from django.http import HttpResponse

User = get_user_model()


def admin_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        if not (request.user.is_admin() or request.user.is_staff):
            messages.error(request, 'Access denied.')
            return redirect('student_dashboard')
        return view_func(request, *args, **kwargs)
    wrapper.__name__ = view_func.__name__
    return wrapper


@admin_required
def dashboard(request):
    return redirect('accounts:admin_dashboard')


# ── EXAMS ─────────────────────────────────────────────────────────────────────

@admin_required
def exam_list(request):
    search     = request.GET.get('q', '')
    difficulty = request.GET.get('difficulty', '')
    status     = request.GET.get('status', '')
    department = request.GET.get('department', '')

    exams = Exam.objects.prefetch_related('questions', 'attempts').all()

    if search:
        exams = exams.filter(Q(title__icontains=search) | Q(topic__icontains=search))
    if difficulty:
        exams = exams.filter(difficulty=difficulty)
    if status == 'active':
        exams = exams.filter(is_active=True)
    elif status == 'inactive':
        exams = exams.filter(is_active=False)

    exams = list(exams)    
    if department:
        # Filter exams that include this department in their list
        exams = [e for e in exams if not e.departments or department in e.departments]

    total = len(exams) if isinstance(exams, list) else exams.count()    

    from accounts.models import DEPARTMENT_CHOICES
    return render(request, 'admin/exams/list.html', {
        'exams': exams,
        'search': search,
        'difficulty': difficulty,
        'status': status,
        'department': department,
        'total': total,
        'department_choices': DEPARTMENT_CHOICES,
    })


@admin_required
def exam_create(request):
    from accounts.models import DEPARTMENT_CHOICES
    if request.method == 'POST':
        try:
            exam = Exam.objects.create(
                title=request.POST['title'],
                description=request.POST.get('description', ''),
                topic=request.POST['topic'],
                difficulty=request.POST['difficulty'],
                departments=request.POST.getlist('departments'),
                duration_minutes=int(request.POST['duration_minutes']),
                total_marks=int(request.POST['total_marks']),
                passing_marks=int(request.POST['passing_marks']),
                created_by=request.user,
                is_active=request.POST.get('is_active') == 'on',
                allow_review=request.POST.get('allow_review') == 'on',
                randomize_questions=request.POST.get('randomize_questions') == 'on',
                enable_proctoring=request.POST.get('enable_proctoring') == 'on',
            )
            messages.success(request, f'Exam "{exam.title}" created successfully!')
            return redirect('exam_detail', pk=exam.id)  # ← fixed
        except Exception as e:
            messages.error(request, f'Error creating exam: {e}')

    return render(request, 'admin/exams/create.html', {
        'department_choices': list(DEPARTMENT_CHOICES),
    })


@admin_required
def exam_detail(request, pk):
    from django.db.models import Avg, Count, Max, Min
    exam = get_object_or_404(Exam, pk=pk)
    
    all_attempts = exam.attempts.select_related('student').filter(status='completed')
    total_attempts = exam.attempts.count()
    completed = all_attempts.count()
    in_progress = exam.attempts.filter(status='in_progress').count()

    passed = all_attempts.filter(result='pass').count()
    failed = all_attempts.filter(result='fail').count()
    pass_rate = round((passed / completed * 100), 1) if completed else 0

    stats = all_attempts.aggregate(
        avg_score=Avg('percentage'),
        max_score=Max('percentage'),
        min_score=Min('percentage'),
    )
    avg_score = round(stats['avg_score'] or 0, 1)
    max_score = round(stats['max_score'] or 0, 1)
    min_score = round(stats['min_score'] or 0, 1)

    # Score distribution buckets: 0-20, 21-40, 41-60, 61-80, 81-100
    buckets = [0, 0, 0, 0, 0]
    labels = ['0–20%', '21–40%', '41–60%', '61–80%', '81–100%']
    for a in all_attempts:
        if a.percentage is not None:
            idx = min(int(a.percentage // 20), 4)
            buckets[idx] += 1

    # Recent attempts (all statuses)
    recent_attempts = exam.attempts.select_related('student').order_by('-start_time')[:8]

    # Top performers
    top_students = all_attempts.order_by('-percentage')[:5]

    return render(request, 'admin/exams/detail.html', {
        'exam': exam,
        'total_attempts': total_attempts,
        'completed': completed,
        'in_progress': in_progress,
        'passed': passed,
        'failed': failed,
        'pass_rate': pass_rate,
        'avg_score': avg_score,
        'max_score': max_score,
        'min_score': min_score,
        'score_buckets': buckets,
        'score_labels': labels,
        'recent_attempts': recent_attempts,
        'top_students': top_students,
    })


@admin_required
def exam_edit(request, pk):
    from accounts.models import DEPARTMENT_CHOICES
    exam = get_object_or_404(Exam, pk=pk)
    if request.method == 'POST':
        try:
            exam.title               = request.POST['title']
            exam.description         = request.POST.get('description', '')
            exam.topic               = request.POST['topic']
            exam.difficulty          = request.POST['difficulty']
            exam.departments         = request.POST.getlist('departments')
            exam.duration_minutes    = int(request.POST['duration_minutes'])
            exam.total_marks         = int(request.POST['total_marks'])
            exam.passing_marks       = int(request.POST['passing_marks'])
            exam.is_active           = request.POST.get('is_active') == 'on'
            exam.allow_review        = request.POST.get('allow_review') == 'on'
            exam.randomize_questions = request.POST.get('randomize_questions') == 'on'
            exam.enable_proctoring   = request.POST.get('enable_proctoring') == 'on'
            exam.save()
            messages.success(request, 'Exam updated successfully!')
            return redirect('exam_detail', pk=exam.id)  # ← fixed
        except Exception as e:
            messages.error(request, f'Error: {e}')

    return render(request, 'admin/exams/edit.html', {
        'exam': exam,
        'department_choices': list(DEPARTMENT_CHOICES),
    })


@admin_required
def exam_toggle(request, pk):           # ← renamed from exam_toggle_status
    exam = get_object_or_404(Exam, pk=pk)
    if request.method == 'POST':
        exam.is_active = not exam.is_active
        exam.save()
        messages.success(request, f'Exam {"activated" if exam.is_active else "deactivated"}.')
    return redirect('exam_list')        # ← fixed (was 'admin_exam_list')


@admin_required
def exam_delete(request, pk):
    exam = get_object_or_404(Exam, pk=pk)
    if request.method == 'POST':
        title = exam.title
        exam.delete()
        messages.success(request, f'Exam "{title}" deleted.')
        return redirect('exam_list')    # ← fixed (was 'admin_exam_list')
    return render(request, 'admin/exams/delete_confirm.html', {'exam': exam})


# ── QUESTIONS ─────────────────────────────────────────────────────────────────

@admin_required
def question_list(request):
    exam_id = request.GET.get('exam', '')
    q_type  = request.GET.get('type', '')

    questions = Question.objects.select_related('exam').all()
    if exam_id:
        questions = questions.filter(exam_id=exam_id)
    if q_type:
        questions = questions.filter(question_type=q_type)

    return render(request, 'admin/questions/list.html', {
        'questions': questions,
        'exams': Exam.objects.all(),
        'selected_exam': exam_id,
        'selected_type': q_type,
    })


@admin_required
def question_add(request):
    exams   = Exam.objects.filter(is_active=True)
    exam_id = request.GET.get('exam', '')

    if request.method == 'POST':
        try:
            exam   = get_object_or_404(Exam, pk=request.POST['exam'])
            q_type = request.POST['question_type']
            options = None
            if q_type == 'mcq':
                opts    = [request.POST.get(f'option_{i}', '').strip() for i in range(1, 5)]
                options = [o for o in opts if o]
            elif q_type == 'true_false':
                options = ['True', 'False']

            Question.objects.create(
                exam=exam,
                question_text=request.POST['question_text'],
                question_type=q_type,
                options=options,
                correct_answer=request.POST['correct_answer'],
                marks=int(request.POST.get('marks', 1)),
                difficulty=request.POST.get('difficulty', 'medium'),
                explanation=request.POST.get('explanation', ''),
                order=int(request.POST.get('order', 0)),
            )
            messages.success(request, 'Question added successfully!')
            if request.POST.get('add_another'):
                return redirect(reverse('question_add') + f'?exam={exam.id}')
            return redirect(reverse('question_list') + f'?exam={exam.id}')
        except Exception as e:
            messages.error(request, f'Error: {e}')

    return render(request, 'admin/questions/add.html', {
        'exams': exams, 'selected_exam': exam_id,
    })


@admin_required
def question_delete(request, pk):
    question = get_object_or_404(Question, pk=pk)
    exam_id  = question.exam.id
    if request.method == 'POST':
        question.delete()
        messages.success(request, 'Question deleted.')
    return redirect(reverse('question_list') + f'?exam={exam_id}')


# ── STUDENTS ──────────────────────────────────────────────────────────────────

@admin_required
def student_list(request):
    from accounts.models import DEPARTMENT_CHOICES
    search     = request.GET.get('q', '')
    department = request.GET.get('department', '')

    students = User.objects.filter(role='student').prefetch_related('exam_attempts').order_by('-date_joined')

    if search:
        students = students.filter(
            Q(username__icontains=search) |
            Q(email__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search)
        )
    if department:
        students = students.filter(department=department)

    return render(request, 'admin/students/list.html', {
        'students': students,
        'search': search,
        'department': department,
        'department_choices': DEPARTMENT_CHOICES,
        'total': students.count(),
    })


@admin_required
def student_detail(request, pk):
    student  = get_object_or_404(User, pk=pk, role='student')
    attempts = StudentExamAttempt.objects.filter(
        student=student
    ).select_related('exam').order_by('-start_time')
    return render(request, 'admin/students/detail.html', {
        'student': student, 'attempts': attempts,
    })


@admin_required
def student_remove(request, pk):
    student = get_object_or_404(User, pk=pk, role='student')
    if request.method == 'POST':
        reason = request.POST.get('reason', 'Malpractice detected')
        name   = student.get_full_name()
        student.delete()
        messages.success(request, f'Student "{name}" has been removed. Reason: {reason}')
        return redirect('student_list')   # ← already correct, kept
    return render(request, 'admin/students/remove_confirm.html', {'student': student})


@admin_required
def student_suspend(request, pk):       # ← renamed from student_toggle_active
    student = get_object_or_404(User, pk=pk, role='student')
    if request.method == 'POST':
        student.is_active = not student.is_active
        student.save()
        action = 'activated' if student.is_active else 'suspended'
        messages.success(request, f'Student "{student.get_full_name()}" has been {action}.')
    return redirect('student_list')     # ← fixed (was 'admin_student_list')


# ── ATTEMPTS ──────────────────────────────────────────────────────────────────

@admin_required
def attempt_list(request):
    status  = request.GET.get('status', '')
    exam_id = request.GET.get('exam', '')
    risk    = request.GET.get('risk', '')

    attempts = StudentExamAttempt.objects.select_related('student', 'exam').all()
    if status:
        attempts = attempts.filter(status=status)
    if exam_id:
        attempts = attempts.filter(exam_id=exam_id)

    # Annotate risk level onto each attempt
    def get_risk(attempt):
        v_count = len(attempt.violations) if attempt.violations else 0
        total   = v_count + attempt.tab_switches
        has_device = attempt.violations and any(
            v.get('type') == 'device_detected'
            for v in attempt.violations
            if isinstance(v, dict)
        )
        if total >= 5 or has_device:
            return 'high'
        elif total >= 2:
            return 'medium'
        return 'low'

    enriched = []
    for a in attempts:
        a.risk       = get_risk(a)
        a.v_count    = len(a.violations) if a.violations else 0
        enriched.append(a)

    # Filter by risk after annotation
    if risk:
        enriched = [a for a in enriched if a.risk == risk]

    return render(request, 'admin/attempts/list.html', {
        'attempts':      enriched,
        'exams':         Exam.objects.all(),
        'status':        status,
        'selected_exam': exam_id,
        'risk':          risk,
    })


@admin_required
def attempt_detail(request, pk):
    import json
    attempt = get_object_or_404(
        StudentExamAttempt.objects.select_related('student', 'exam'), pk=pk
    )
    answers = attempt.answers.select_related('question').all()

    # Parse violations JSON — each entry has type, timestamp, warning_count
    violations = []
    if attempt.violations:
        try:
            raw = attempt.violations if isinstance(attempt.violations, list) else json.loads(attempt.violations)
            for v in raw:
                violations.append({
                    'type': v.get('type', 'unknown'),
                    'timestamp': v.get('timestamp', ''),
                    'warning_count': v.get('warning_count', 0),
                    'has_snapshot': bool(v.get('snapshot')),
                    'snapshot': v.get('snapshot', None),
                    'label': v.get('type', 'unknown').replace('_', ' ').title(),
                })
        except Exception:
            pass

    # Risk level based on violations + tab switches
    total_flags = len(violations) + attempt.tab_switches
    if total_flags >= 5 or any(v['type'] == 'device_detected' for v in violations):
        risk = 'high'
    elif total_flags >= 2:
        risk = 'medium'
    else:
        risk = 'low'

    return render(request, 'admin/attempts/detail.html', {
        'attempt': attempt,
        'answers': answers,
        'violations': violations,
        'risk': risk,
        'total_flags': total_flags,
    })


# ── AI GENERATOR ──────────────────────────────────────────────────────────────

@admin_required
def ai_generator(request):
    exams               = Exam.objects.filter(is_active=True)
    generated_questions = []
    form_data           = {}

    if request.method == 'POST':
        topic      = request.POST.get('topic', '')
        difficulty = request.POST.get('difficulty', 'medium')
        count      = int(request.POST.get('count', 10))
        q_type     = request.POST.get('question_type', 'mcq')
        exam_id    = request.POST.get('exam_id', '')
        action     = request.POST.get('action', 'generate')

        form_data = {
            'topic': topic, 'difficulty': difficulty,
            'count': count, 'question_type': q_type, 'exam_id': exam_id,
        }

        if action == 'generate':
            from ai_engine.services import QuestionGeneratorService
            try:
                generated_questions = QuestionGeneratorService.generate_questions(
                    topic=topic, difficulty=difficulty, count=count, question_type=q_type,
                )
                if generated_questions:
                    messages.success(request, f'✅ Generated {len(generated_questions)} questions!')
                else:
                    messages.error(request, 'No questions generated. Try again.')
            except Exception as e:
                messages.error(request, f'AI Error: {e}')

        elif action == 'save' and exam_id:
            exam = get_object_or_404(Exam, pk=exam_id)
            import json as json_mod
            raw = request.POST.get('questions_json', '[]')
            try:
                qs = json_mod.loads(raw)
                if not qs:
                    messages.error(request, 'No questions selected. Please select at least one.')
                else:
                    existing_count = exam.questions.count()
                    saved = 0
                    for i, q in enumerate(qs):
                        Question.objects.create(
                            exam=exam,
                            question_text=q.get('question', ''),
                            question_type=q_type,
                            options=q.get('options'),
                            correct_answer=q.get('correct_answer', ''),
                            explanation=q.get('explanation', ''),
                            marks=q.get('marks', 2),
                            difficulty=difficulty,
                            order=existing_count + i + 1,
                        )
                        saved += 1
                    messages.success(request, f'✅ Saved {saved} questions to "{exam.title}"!')
                    return redirect('exam_detail', pk=exam.id)  # ← fixed
            except json_mod.JSONDecodeError:
                messages.error(request, 'Invalid question data. Please regenerate and try again.')
            except Exception as e:
                messages.error(request, f'Save error: {e}')

    return render(request, 'admin/ai_generator.html', {
        'exams': exams,
        'generated_questions': generated_questions,
        'form_data': form_data,
    })


# ── CSV EXPORT ──────────────────────────────────────────────────────────────

@admin_required
def export_exam_results_csv(request, pk):
    exam = get_object_or_404(Exam, pk=pk)
    attempts = StudentExamAttempt.objects.filter(
        exam=exam, status='completed'
    ).select_related('student').order_by('-start_time')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{exam.title}_results.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Student Name', 'Username', 'Department',
        'Score', 'Total Marks', 'Percentage', 'Result',
        'Violations', 'Tab Switches', 'Duration (min)', 'Date'
    ])

    for attempt in attempts:
        duration = attempt.get_duration()
        writer.writerow([
            attempt.student.get_full_name() or attempt.student.username,
            attempt.student.username,
            attempt.student.get_department_display() or '—',
            attempt.score,
            exam.total_marks,
            f"{attempt.percentage:.1f}",
            attempt.result.upper(),
            len(attempt.violations or []),
            attempt.tab_switches,
            f"{duration:.1f}" if duration else '—',
            attempt.start_time.strftime('%d %b %Y'),
        ])

    return response