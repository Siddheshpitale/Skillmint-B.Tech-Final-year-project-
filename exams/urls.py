from django.urls import path
from . import admin_views, student_views

urlpatterns = [

    # ─── Admin Routes ──────────────────────────────────────────────────────────
    path('exams/',             admin_views.exam_list,           name='exam_list'),
    path('exams/create/',      admin_views.exam_create,         name='exam_create'),
    path('exams/<int:pk>/',    admin_views.exam_detail,         name='exam_detail'),
    path('exams/<int:pk>/edit/',   admin_views.exam_edit,       name='exam_edit'),
    path('exams/<int:pk>/delete/', admin_views.exam_delete,     name='exam_delete'),
    path('exams/<int:pk>/toggle/', admin_views.exam_toggle,     name='exam_toggle'),

    path('questions/',                  admin_views.question_list,   name='question_list'),
    path('questions/add/',              admin_views.question_add,    name='question_add'),
    path('questions/<int:pk>/delete/',  admin_views.question_delete, name='question_delete'),

    path('students/',                   admin_views.student_list,    name='student_list'),
    path('students/<int:pk>/',          admin_views.student_detail,  name='student_detail'),
    path('students/<int:pk>/suspend/',  admin_views.student_suspend, name='student_suspend'),
    path('students/<int:pk>/remove/',   admin_views.student_remove,  name='student_remove'),

    path('attempts/',           admin_views.attempt_list,    name='attempt_list'),
    path('attempts/<int:pk>/',  admin_views.attempt_detail,  name='attempt_detail'),

    path('ai-generator/',       admin_views.ai_generator,    name='ai_generator'),

    path('exams/<int:pk>/export/', admin_views.export_exam_results_csv, name='export_exam_results_csv'),

    # ─── Student Routes ────────────────────────────────────────────────────────
    path('student/dashboard/',                          student_views.student_dashboard,  name='student_dashboard'),
    path('student/exam/<int:exam_id>/start/',           student_views.start_exam,         name='start_exam'),
    path('student/attempt/<int:attempt_id>/take/',      student_views.take_exam,          name='take_exam'),
    path('student/attempt/<int:attempt_id>/submit/',    student_views.submit_exam,        name='submit_exam'),
    path('student/exam/<int:attempt_id>/results/',      student_views.exam_results,       name='exam_results'),
    path('student/attempt/<int:attempt_id>/autosave/',  student_views.auto_save,          name='auto_save'),
    path('student/attempt/<int:attempt_id>/tabswitch/', student_views.log_tab_switch,     name='log_tab_switch'),
    path('student/attempt/<int:attempt_id>/violation/', student_views.log_violation,      name='log_violation'),
    path('student/profile/',                            student_views.student_profile,    name='student_profile'),
    path('student/notifications/',                      student_views.notifications,      name='notifications'),
    path('student/notifications/<int:notif_id>/read/',  student_views.mark_notification_read,    name='mark_notification_read'),
]