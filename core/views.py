from .permissions import admin_only
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from .models import Student, Teacher
from .forms import StudentForm


@login_required
def dashboard(request):
    return render(request, "core/dashboard.html", {
        "total_students": Student.objects.count(),
        "total_teachers": Teacher.objects.count(),
        "latest_students": Student.objects.order_by("-created_at")[:5],
    })


@login_required
def student_list(request):
    q = request.GET.get("q", "")
    students = Student.objects.all().order_by("student_class", "roll_no")
    if q:
        students = students.filter(
            Q(name__icontains=q) | Q(roll_no__icontains=q) | Q(student_class__icontains=q)
        )
    return render(request, "core/student_list.html", {"students": students, "q": q})


@admin_only
def student_add(request):
    form = StudentForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect("student_list")
    return render(request, "core/student_form.html", {"form": form, "title": "New Student"})


@admin_only
def student_edit(request, pk):
    student = get_object_or_404(Student, pk=pk)
    form = StudentForm(request.POST or None, instance=student)
    if form.is_valid():
        form.save()
        return redirect("student_list")
    return render(request, "core/student_form.html", {"form": form, "title": "Edit Student"})


@admin_only
def student_delete(request, pk):
    student = get_object_or_404(Student, pk=pk)
    if request.method == "POST":
        student.delete()
        return redirect("student_list")
    return render(request, "core/student_confirm_delete.html", {"student": student})


from .forms import TeacherForm


@admin_only
def teacher_list(request):
    q = request.GET.get("q", "")
    teachers = Teacher.objects.all().order_by("name")
    if q:
        teachers = teachers.filter(Q(name__icontains=q) | Q(subject__icontains=q))
    return render(request, "core/teacher_list.html", {"teachers": teachers, "q": q})


@admin_only
def teacher_add(request):
    form = TeacherForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect("teacher_list")
    return render(request, "core/teacher_form.html", {"form": form, "title": "New Teacher"})


@admin_only
def teacher_edit(request, pk):
    teacher = get_object_or_404(Teacher, pk=pk)
    form = TeacherForm(request.POST or None, instance=teacher)
    if form.is_valid():
        form.save()
        return redirect("teacher_list")
    return render(request, "core/teacher_form.html", {"form": form, "title": "Edit Teacher"})


@admin_only
def teacher_delete(request, pk):
    teacher = get_object_or_404(Teacher, pk=pk)
    if request.method == "POST":
        teacher.delete()
        return redirect("teacher_list")
    return render(request, "core/teacher_confirm_delete.html", {"teacher": teacher})


from .models import Fee
from .forms import FeeForm


@admin_only
def fee_list(request):
    q = request.GET.get("q", "")
    status = request.GET.get("status", "")
    fees = Fee.objects.select_related("student").order_by("-date", "-id")
    if q:
        fees = fees.filter(
            Q(student__name__icontains=q) | Q(student__roll_no__icontains=q) | Q(title__icontains=q)
        )
    fees = list(fees)
    if status in ("Paid", "Partial", "Unpaid"):
        fees = [x for x in fees if x.status == status]
    total = sum(x.amount for x in fees)
    paid = sum(x.paid for x in fees)
    return render(request, "core/fee_list.html", {
        "fees": fees,
        "q": q,
        "status": status,
        "total": total,
        "paid": paid,
        "balance": total - paid,
    })


@admin_only
def fee_add(request):
    form = FeeForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect("fee_list")
    return render(request, "core/fee_form.html", {"form": form, "title": "New Fee"})


@admin_only
def fee_edit(request, pk):
    fee = get_object_or_404(Fee, pk=pk)
    form = FeeForm(request.POST or None, instance=fee)
    if form.is_valid():
        form.save()
        return redirect("fee_list")
    return render(request, "core/fee_form.html", {"form": form, "title": "Edit Fee"})


@admin_only
def fee_delete(request, pk):
    fee = get_object_or_404(Fee, pk=pk)
    if request.method == "POST":
        fee.delete()
        return redirect("fee_list")
    return render(request, "core/fee_confirm_delete.html", {"fee": fee})


@admin_only
def fee_receipt(request, pk):
    fee = get_object_or_404(Fee, pk=pk)
    return render(request, "core/fee_receipt.html", {"fee": fee})


from datetime import date as date_type, datetime
from urllib.parse import urlencode
from .models import Attendance

STATUS_LABELS = {"P": "Present", "A": "Absent", "L": "Leave"}


def parse_date(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return date_type.today()


def class_names():
    return Student.objects.order_by("student_class").values_list("student_class", flat=True).distinct()


@login_required
def attendance_mark(request):
    data = request.POST if request.method == "POST" else request.GET
    selected_class = data.get("student_class", "")
    d = parse_date(data.get("date"))
    students = Student.objects.none()
    if selected_class:
        students = Student.objects.filter(student_class=selected_class).order_by("roll_no")

    if request.method == "POST" and selected_class:
        for s in students:
            status = request.POST.get("status_%s" % s.pk, "P")
            if status not in STATUS_LABELS:
                status = "P"
            Attendance.objects.update_or_create(student=s, date=d, defaults={"status": status})
        query = urlencode({"student_class": selected_class, "date": d.isoformat()})
        return redirect("/attendance/report/?" + query)

    existing = {a.student_id: a.status for a in Attendance.objects.filter(date=d, student__in=students)}
    rows = [{"student": s, "status": existing.get(s.pk, "P")} for s in students]
    return render(request, "core/attendance_mark.html", {
        "classes": class_names(),
        "selected_class": selected_class,
        "date_str": d.isoformat(),
        "rows": rows,
    })


@login_required
def attendance_report(request):
    selected_class = request.GET.get("student_class", "")
    d = parse_date(request.GET.get("date"))
    rows = []
    counts = {"P": 0, "A": 0, "L": 0}
    if selected_class:
        students = Student.objects.filter(student_class=selected_class).order_by("roll_no")
        day_status = {a.student_id: a.status for a in Attendance.objects.filter(date=d, student__in=students)}
        for s in students:
            st = day_status.get(s.pk)
            total = s.attendances.count()
            present = s.attendances.filter(status="P").count()
            percent = round(present * 100 / total) if total else 0
            if st in counts:
                counts[st] += 1
            rows.append({
                "student": s,
                "status": st,
                "label": STATUS_LABELS.get(st, "Not marked"),
                "percent": percent,
            })
    return render(request, "core/attendance_report.html", {
        "classes": class_names(),
        "selected_class": selected_class,
        "date_str": d.isoformat(),
        "rows": rows,
        "counts": counts,
    })


@login_required
def student_detail(request, pk):
    student = get_object_or_404(Student, pk=pk)
    atts = student.attendances.order_by("-date")
    total = atts.count()
    present = atts.filter(status="P").count()
    absent = atts.filter(status="A").count()
    leave = atts.filter(status="L").count()
    percent = round(present * 100 / total) if total else 0
    fees = list(student.fees.order_by("-date", "-id"))
    fee_total = sum(f.amount for f in fees)
    fee_paid = sum(f.paid for f in fees)
    return render(request, "core/student_detail.html", {
        "student": student,
        "recent_att": atts[:10],
        "total_days": total,
        "present": present,
        "absent": absent,
        "leave": leave,
        "percent": percent,
        "fees": fees,
        "fee_total": fee_total,
        "fee_paid": fee_paid,
        "fee_balance": fee_total - fee_paid,
    })


import datetime as dt
from django.db.models import Sum, Count


@login_required
def dashboard_v2(request):
    today = dt.date.today()

    today_counts = {"P": 0, "A": 0, "L": 0}
    for row in Attendance.objects.filter(date=today).values("status").annotate(n=Count("id")):
        if row["status"] in today_counts:
            today_counts[row["status"]] = row["n"]

    fee_total = Fee.objects.aggregate(s=Sum("amount"))["s"] or 0
    fee_paid = Fee.objects.aggregate(s=Sum("paid"))["s"] or 0

    week = []
    for i in range(6, -1, -1):
        d = today - dt.timedelta(days=i)
        total = Attendance.objects.filter(date=d).count()
        present = Attendance.objects.filter(date=d, status="P").count()
        percent = round(present * 100 / total) if total else 0
        week.append({"label": d.strftime("%d %b"), "percent": percent, "total": total})

    class_rows = list(
        Student.objects.values("student_class").annotate(n=Count("id")).order_by("student_class")
    )
    biggest = max([c["n"] for c in class_rows], default=1)
    for c in class_rows:
        c["percent"] = round(c["n"] * 100 / biggest)

    return render(request, "core/dashboard.html", {
        "total_students": Student.objects.count(),
        "total_teachers": Teacher.objects.count(),
        "today": today,
        "today_counts": today_counts,
        "fee_total": fee_total,
        "fee_paid": fee_paid,
        "fee_balance": fee_total - fee_paid,
        "week": week,
        "class_rows": class_rows,
        "latest_students": Student.objects.order_by("-created_at")[:5],
        "recent_fees": Fee.objects.select_related("student").order_by("-date", "-id")[:5],
    })
