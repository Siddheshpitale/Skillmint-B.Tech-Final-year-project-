import json
import random
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from django.db.models import Q, Avg, Count, Sum
from django.views.decorators.http import require_POST
from .models import Exam, Question, StudentExamAttempt, StudentAnswer, Notification



def _get_available_exams(student):
    """Return active exams visible to this student's department."""
    all_active = Exam.objects.filter(is_active=True).prefetch_related('questions')
    return [
        exam for exam in all_active
        if not exam.departments or student.department in exam.departments
    ]


@login_required
def student_dashboard(request):
    student = request.user

    # ── Available exams for this student's department ──────────────────────
    available_exams = _get_available_exams(student)

    # ── This student's attempts ────────────────────────────────────────────
    my_attempts = StudentExamAttempt.objects.filter(
        student=student
    ).select_related('exam').order_by('-start_time')

    attempted_exam_ids = list(my_attempts.values_list('exam_id', flat=True))

    # ── Stats ──────────────────────────────────────────────────────────────
    total_attempted = my_attempts.count()
    total_passed    = my_attempts.filter(result='pass').count()
    pass_rate       = round(total_passed / total_attempted * 100, 1) if total_attempted > 0 else 0

    # ── Department leaderboard ─────────────────────────────────────────────
    lb_raw = (
        StudentExamAttempt.objects
        .filter(student__department=student.department, status='completed')
        .values('student__id', 'student__username', 'student__first_name', 'student__last_name')
        .annotate(
            avg_score=Avg('percentage'),
            total_exams=Count('id'),
            passed=Count('id', filter=Q(result='pass')),
        )
        .order_by('-avg_score')[:10]
    )

    leaderboard = []
    my_rank     = None
    avg_score   = None

    for rank, entry in enumerate(lb_raw, start=1):
        is_me     = (entry['student__id'] == student.id)
        full_name = f"{entry['student__first_name']} {entry['student__last_name']}".strip()
        leaderboard.append({
            'student': {
                'username':      entry['student__username'],
                'first_name':    entry['student__first_name'],
                'last_name':     entry['student__last_name'],
                'get_full_name': full_name or entry['student__username'],
            },
            'avg_score':   round(entry['avg_score'] or 0, 1),
            'total_exams': entry['total_exams'],
            'passed':      entry['passed'],
            'is_me':       is_me,
        })
        if is_me:
            my_rank   = rank
            avg_score = round(entry['avg_score'] or 0, 1)

    unread_count = Notification.objects.filter(user=student, is_read=False).count()

    context = {
        'total_exams_available': len(available_exams),
        'total_attempted':       total_attempted,
        'total_passed':          total_passed,
        'pass_rate':             pass_rate,
        'available_exams':       available_exams,
        'attempted_exam_ids':    attempted_exam_ids,
        'my_attempts':           my_attempts[:5],
        'leaderboard':           leaderboard,
        'my_rank':               my_rank,
        'avg_score':             avg_score,
        'student':               student,
        'unread_count':          unread_count,
    }
    return render(request, 'student/dashboard.html', context)


# ── Exam flow ──────────────────────────────────────────────────────────────

@login_required
def start_exam(request, exam_id):
    student = request.user
 
    exam = get_object_or_404(Exam, pk=exam_id, is_active=True)
 
    # Department access check
    if exam.departments and student.department not in exam.departments:
        return redirect('student_dashboard')
 
    existing_attempt = StudentExamAttempt.objects.filter(
        student=student, exam=exam
    ).first()
 
    if existing_attempt:
        if existing_attempt.status == 'in_progress':
            return redirect('take_exam', attempt_id=existing_attempt.id)
        else:
            return redirect('exam_results', attempt_id=existing_attempt.id)
 
    # Create attempt immediately on GET — no intermediate page needed.
    # The gate overlay on exam.html handles the "agree & begin" UX.
    attempt = StudentExamAttempt.objects.create(
        student=student,
        exam=exam,
        status='in_progress',
        start_time=timezone.now(),
    )
    return redirect('take_exam', attempt_id=attempt.id)


@login_required
def take_exam(request, attempt_id):
    attempt = get_object_or_404(
        StudentExamAttempt,
        pk=attempt_id,
        student=request.user,
        status='in_progress'
    )

    exam = attempt.exam

    if not exam.is_active:
        attempt.status = 'abandoned'
        attempt.save()
        return redirect('student_dashboard')

    questions_qs   = exam.questions.all().order_by('order')
    questions_list = list(questions_qs)
    if exam.randomize_questions:
        random.shuffle(questions_list)

    saved_answers = {
        ans.question_id: ans.answer_text
        for ans in attempt.answers.all()
    }

    elapsed_seconds   = (timezone.now() - attempt.start_time).total_seconds()
    total_seconds     = exam.duration_minutes * 60
    remaining_seconds = max(0, int(total_seconds - elapsed_seconds))

    if remaining_seconds <= 0:
        return redirect('submit_exam', attempt_id=attempt.id)

    questions_data = []
    for q in questions_list:
        q_data = {
            'id':           q.id,
            'text':         q.question_text,
            'type':         q.question_type,
            'marks':        q.marks,
            'saved_answer': saved_answers.get(q.id, ''),
        }
        if q.question_type in ('mcq', 'true_false') and q.options:
            q_data['options'] = q.options
        questions_data.append(q_data)

    context = {
        'attempt':            attempt,
        'exam':               exam,
        'questions_json':     json.dumps(questions_data),
        'remaining_seconds':  remaining_seconds,
        'total_questions':    len(questions_list),
        'proctoring_enabled': exam.enable_proctoring,
    }
    return render(request, 'student/exam.html', context)


@login_required
@require_POST
def auto_save(request, attempt_id):
    attempt = get_object_or_404(
        StudentExamAttempt,
        pk=attempt_id,
        student=request.user,
        status='in_progress'
    )

    try:
        data    = json.loads(request.body)
        answers = data.get('answers', {})
    except (json.JSONDecodeError, KeyError):
        return JsonResponse({'status': 'error', 'message': 'Invalid data'}, status=400)

    saved_count = 0
    for question_id_str, answer_text in answers.items():
        try:
            question_id = int(question_id_str)
            question    = Question.objects.get(pk=question_id, exam=attempt.exam)
            StudentAnswer.objects.update_or_create(
                attempt=attempt,
                question=question,
                defaults={'answer_text': str(answer_text).strip()}
            )
            saved_count += 1
        except (Question.DoesNotExist, ValueError):
            continue

    return JsonResponse({'status': 'ok', 'saved': saved_count})


@login_required
@require_POST
def log_tab_switch(request, attempt_id):
    attempt = get_object_or_404(
        StudentExamAttempt,
        pk=attempt_id,
        student=request.user,
        status='in_progress'
    )

    try:
        data = json.loads(request.body)
        ts   = data.get('timestamp', timezone.now().isoformat())
    except json.JSONDecodeError:
        ts = timezone.now().isoformat()

    attempt.tab_switches += 1
    violations = attempt.violations or []
    violations.append({
        'type':      'tab_switch',
        'timestamp': ts,
        'count':     attempt.tab_switches,
    })
    attempt.violations = violations
    attempt.save(update_fields=['tab_switches', 'violations'])

    return JsonResponse({'status': 'ok', 'tab_switches': attempt.tab_switches})

@login_required
@require_POST
def log_violation(request, attempt_id):
    """
    Unified violation logger. Called ONCE per violation from the frontend.
    The frontend warningCount and this backend warning_count must stay in sync.
    """
    attempt = get_object_or_404(
        StudentExamAttempt,
        pk=attempt_id,
        student=request.user,
        status='in_progress'
    )

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'status': 'error', 'message': 'Invalid JSON'}, status=400)

    violation_type = data.get('type', 'unknown')
    timestamp      = data.get('timestamp', timezone.now().isoformat())
    snapshot       = data.get('snapshot', None)

    # Build violation record
    record = {
        'type':      violation_type,
        'timestamp': timestamp,
    }
    if snapshot:
        record['snapshot'] = snapshot

    # Append to violations log
    violations = attempt.violations or []
    violations.append(record)
    attempt.violations = violations

    # tab_switches is a separate counter kept for backward compat with admin views
    if violation_type == 'tab_switch':
        attempt.tab_switches = (attempt.tab_switches or 0) + 1

    # warning_count is the single source of truth for auto-submit enforcement
    attempt.warning_count = (attempt.warning_count or 0) + 1

    update_fields = ['violations', 'warning_count', 'tab_switches']
    attempt.save(update_fields=update_fields)

    MAX_WARNINGS  = 2   # warn at 1 and 2, auto-submit at 3
    should_submit = attempt.warning_count > MAX_WARNINGS

    return JsonResponse({
        'status':        'ok',
        'warning_count': attempt.warning_count,
        'auto_submit':   should_submit,
    })

@login_required
def submit_exam(request, attempt_id):
    attempt = get_object_or_404(
        StudentExamAttempt,
        pk=attempt_id,
        student=request.user,
    )

    if attempt.status == 'completed':
        return redirect('exam_results', attempt_id=attempt.id)

    if request.method == 'POST':
        try:
            data    = json.loads(request.body)
            answers = data.get('answers', {})
            auto_submit = data.get('auto_submit', False)
            for question_id_str, answer_text in answers.items():
                try:
                    question_id = int(question_id_str)
                    question    = Question.objects.get(pk=question_id, exam=attempt.exam)
                    StudentAnswer.objects.update_or_create(
                        attempt=attempt,
                        question=question,
                        defaults={'answer_text': str(answer_text).strip()}
                    )
                except (Question.DoesNotExist, ValueError):
                    continue
        except (json.JSONDecodeError, AttributeError):
            pass

    # ── Grading ────────────────────────────────────────────────────────────
    total_marks_obtained = 0.0
    all_questions        = attempt.exam.questions.all()
    saved_answers_map    = {ans.question_id: ans for ans in attempt.answers.all()}

    for question in all_questions:
        student_answer_obj = saved_answers_map.get(question.id)

        if student_answer_obj is None:
            StudentAnswer.objects.get_or_create(
                attempt=attempt,
                question=question,
                defaults={'answer_text': '', 'is_correct': False, 'marks_obtained': 0}
            )
            continue

        answer_text    = student_answer_obj.answer_text.strip()
        correct_answer = question.correct_answer.strip()
        is_correct     = False
        marks_obtained = 0.0

        if question.question_type in ('mcq', 'true_false'):
            is_correct = answer_text.lower() == correct_answer.lower()

        elif question.question_type == 'short_answer':
            answer_words  = set(answer_text.lower().split())
            correct_words = set(correct_answer.lower().split())
            overlap       = correct_words & answer_words
            if correct_words and len(overlap) / len(correct_words) >= 0.6:
                is_correct = True

        if is_correct:
            marks_obtained        = float(question.marks)
            total_marks_obtained += marks_obtained

        student_answer_obj.is_correct     = is_correct
        student_answer_obj.marks_obtained = marks_obtained
        student_answer_obj.save(update_fields=['is_correct', 'marks_obtained'])

    total_possible = attempt.exam.total_marks
    percentage     = round(total_marks_obtained / total_possible * 100, 2) if total_possible > 0 else 0
    result         = 'pass' if total_marks_obtained >= attempt.exam.passing_marks else 'fail'

    attempt.score      = total_marks_obtained
    attempt.percentage = percentage
    attempt.result     = result
    attempt.status     = 'completed'
    attempt.end_time   = timezone.now()
    attempt.save()

    if request.method == 'POST' and request.content_type == 'application/json':
        return JsonResponse({
            'status':   'ok',
            'redirect': f'/skillmint-admin/student/exam/{attempt.id}/results/'
        })

    return redirect('exam_results', attempt_id=attempt.id)


@login_required
def exam_results(request, attempt_id):
    attempt = get_object_or_404(
        StudentExamAttempt,
        pk=attempt_id,
        student=request.user,
        status='completed'
    )

    answers = attempt.answers.select_related('question').order_by('question__order')

    context = {
        'attempt':         attempt,
        'exam':            attempt.exam,
        'answers':         answers,
        'total_questions': answers.count(),
        'correct_count':   answers.filter(is_correct=True).count(),
        'skipped_count':   answers.filter(answer_text='').count(),
        'wrong_count':     answers.filter(is_correct=False).exclude(answer_text='').count(),
    }
    return render(request, 'student/results.html', context)


@login_required
def student_profile(request):
    user = request.user
    attempts = StudentExamAttempt.objects.filter(
        student=user, status='completed'
    ).select_related('exam').order_by('-start_time')

    total_attempts = attempts.count()
    passed = attempts.filter(result='pass').count()
    failed = attempts.filter(result='fail').count()
    avg_score = attempts.aggregate(avg=Avg('percentage'))['avg'] or 0
    total_violations = sum(len(a.violations) for a in attempts)

    # Chart — last 8 attempts, oldest first
    chart_attempts = list(attempts[:8])[::-1]
    chart_labels = [a.exam.title[:20] for a in chart_attempts]
    chart_scores = [round(a.percentage or 0, 1) for a in chart_attempts]

    recent_violations = [a for a in attempts if a.violations][:5]

    context = {
        'user': user,
        'attempts': attempts[:10],
        'total_attempts': total_attempts,
        'passed': passed,
        'failed': failed,
        'avg_score': round(avg_score, 1),
        'total_violations': total_violations,
        'chart_labels': json.dumps(chart_labels),
        'chart_scores': json.dumps(chart_scores),
        'recent_violations': recent_violations,
        'pass_rate': round((passed / total_attempts * 100), 1) if total_attempts else 0,
    }
    return render(request, 'exams/student_profile.html', context)


@login_required
def notifications(request):
    user = request.user
    all_notifs = Notification.objects.filter(user=user).select_related('exam')
    unread_count = all_notifs.filter(is_read=False).count()

    # Mark all as read when page is opened
    all_notifs.filter(is_read=False).update(is_read=True)

    context = {
        'notifications': all_notifs,
        'unread_count': unread_count,
    }
    return render(request, 'exams/notifications.html', context)


@login_required
def mark_notification_read(request, notif_id):
    from .models import Notification
    notif = get_object_or_404(Notification, pk=notif_id, user=request.user)
    notif.is_read = True
    notif.save()
    return JsonResponse({'status': 'ok'})
