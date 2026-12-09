from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard_v2, name="dashboard"),
    path("students/", views.student_list, name="student_list"),
    path("students/add/", views.student_add, name="student_add"),
    path("students/<int:pk>/", views.student_detail, name="student_detail"),
    path("students/<int:pk>/edit/", views.student_edit, name="student_edit"),
    path("students/<int:pk>/delete/", views.student_delete, name="student_delete"),
    path("teachers/", views.teacher_list, name="teacher_list"),
    path("teachers/add/", views.teacher_add, name="teacher_add"),
    path("teachers/<int:pk>/edit/", views.teacher_edit, name="teacher_edit"),
    path("teachers/<int:pk>/delete/", views.teacher_delete, name="teacher_delete"),
    path("attendance/", views.attendance_mark, name="attendance_mark"),
    path("attendance/report/", views.attendance_report, name="attendance_report"),
    path("fees/", views.fee_list, name="fee_list"),
    path("fees/add/", views.fee_add, name="fee_add"),
    path("fees/<int:pk>/edit/", views.fee_edit, name="fee_edit"),
    path("fees/<int:pk>/delete/", views.fee_delete, name="fee_delete"),
    path("fees/<int:pk>/receipt/", views.fee_receipt, name="fee_receipt"),
]
