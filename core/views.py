from .permissions import admin_only, is_teacher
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
    return render(request, "core/student_list.html", {"students": students, "q": q, "is_teacher": is_teacher(request.user)})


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
    from .classes import all_classes
    return all_classes(Student.objects.values_list("student_class", flat=True).distinct())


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
        **dash_extras(request),
    })


@admin_only
def fee_message(request, student_pk):
    student = get_object_or_404(Student, pk=student_pk)
    fees = list(student.fees.order_by("-date", "-id"))
    return render(request, "core/fee_message.html", {"student": student, "fees": fees})


@admin_only
def fee_pending(request):
    rows = {}
    for f in Fee.objects.select_related("student").order_by("student__student_class", "student__roll_no"):
        if f.balance > 0:
            r = rows.setdefault(f.student_id, {"student": f.student, "balance": 0, "items": 0})
            r["balance"] += f.balance
            r["items"] += 1
    rows = sorted(rows.values(), key=lambda r: -r["balance"])
    return render(request, "core/fee_pending.html", {"rows": rows, "total": sum(r["balance"] for r in rows)})


from datetime import timedelta as _td
from urllib.parse import urlencode as _urlencode
from django import forms as _forms
from django.db.models import Sum as _Sum
from .models import Expense, TeacherAttendance


class ExpenseForm(_forms.ModelForm):
    class Meta:
        model = Expense
        fields = ["date", "title", "category", "amount"]
        widgets = {"date": _forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}


@admin_only
def accounts(request):
    today = date_type.today()
    form = ExpenseForm(request.POST or None, initial={"date": today})
    for _name, _list in (("title", "titles"), ("category", "categories")):
        form.fields[_name].widget.attrs.update({"list": _list, "autocomplete": "off", "placeholder": "Click to choose or type your own"})
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("accounts")
    periods = [
        ("Today", today, today),
        ("This week (from Monday)", today - _td(days=today.weekday()), today),
        ("This month", today.replace(day=1), today),
    ]
    if request.GET.get("from") and request.GET.get("to"):
        periods.append(("Selected period", parse_date(request.GET["from"]), parse_date(request.GET["to"])))
    rows = []
    for label, s, e in periods:
        got = Fee.objects.filter(date__range=(s, e)).aggregate(t=_Sum("paid"))["t"] or 0
        spent = Expense.objects.filter(date__range=(s, e)).aggregate(t=_Sum("amount"))["t"] or 0
        from .models import SalaryRecord as _SR
        spent += sum((r.net for r in _SR.objects.filter(paid=True, paid_on__range=(s, e))), 0)
        from .models import VehicleExpense as _VE
        spent += _VE.objects.filter(date__range=(s, e)).aggregate(t=_Sum("amount"))["t"] or 0
        rows.append({"label": label, "start": s, "end": e, "collected": got, "spent": spent, "net": got - spent})
    return render(request, "core/accounts.html", {
        "rows": rows,
        "form": form,
        "expenses": Expense.objects.order_by("-date", "-id")[:20],
        **expense_hints(),
        "from_value": request.GET.get("from", ""),
        "to_value": request.GET.get("to", ""),
    })


@admin_only
def teacher_attendance(request):
    data = request.POST if request.method == "POST" else request.GET
    d = parse_date(data.get("date"))
    teachers = list(Teacher.objects.order_by("name"))
    if request.method == "POST":
        for t in teachers:
            status = request.POST.get("status_%s" % t.pk, "P")
            if status not in STATUS_LABELS:
                status = "P"
            TeacherAttendance.objects.update_or_create(teacher=t, date=d, defaults={"status": status})
        return redirect("/teachers/attendance/?" + _urlencode({"date": d.isoformat(), "saved": 1}))
    saved = {x.teacher_id: x.status for x in TeacherAttendance.objects.filter(date=d)}
    counts = {"P": 0, "A": 0, "L": 0}
    for st in saved.values():
        if st in counts:
            counts[st] += 1
    month = {}
    for r in TeacherAttendance.objects.filter(date__range=(d.replace(day=1), d)).values("teacher_id", "status").annotate(n=Count("id")):
        month.setdefault(r["teacher_id"], {})[r["status"]] = r["n"]
    rows = [{"teacher": t, "status": saved.get(t.pk, "P"),
             "present_m": month.get(t.pk, {}).get("P", 0), "absent_m": month.get(t.pk, {}).get("A", 0)} for t in teachers]
    return render(request, "core/teacher_attendance.html", {
        "rows": rows,
        "date_str": d.isoformat(),
        "counts": counts,
        "not_marked": max(0, len(teachers) - len(saved)),
        "just_saved": request.GET.get("saved"),
    })


@admin_only
def notices(request):
    selected = request.GET.get("student_class", "")
    students = Student.objects.order_by("student_class", "roll_no")
    if selected:
        students = students.filter(student_class=selected)
    bal = {r["student_id"]: (r["a"] or 0) - (r["p"] or 0)
           for r in Fee.objects.values("student_id").annotate(a=_Sum("amount"), p=_Sum("paid"))}
    rows = [{"s": s, "balance": bal.get(s.pk, 0)} for s in students]
    return render(request, "core/notices.html", {"classes": class_names(), "selected_class": selected, "rows": rows})


def expense_hints():
    titles = ["Electricity bill", "Gas bill", "Water bill", "Internet bill", "Paper and registers",
              "Stationery", "Chalk and duster", "Markers and board", "Cleaning supplies", "Printing and photocopying",
              "Tea and refreshments", "Repairs", "Building rent", "Fuel and transport", "Event expenses", "Awards and prizes"]
    categories = ["Utility", "Stationery", "Cleaning", "Repair", "Rent", "Salaries", "Transport", "Events", "Other"]
    last = {}
    for e in Expense.objects.order_by("date", "id"):
        last[e.title] = {"amount": str(e.amount.normalize()) if e.amount == e.amount.to_integral() else str(e.amount), "category": e.category}
        if e.title not in titles:
            titles.append(e.title)
        if e.category and e.category not in categories:
            categories.append(e.category)
    return {"title_options": titles, "category_options": categories, "last_expense": last}


from django import forms as _tf
from django.db.models import Sum as _TSum, Count as _TCount
from urllib.parse import urlencode as _tue
from .models import Vehicle, TransportStudent, VehicleExpense


class VehicleForm(_tf.ModelForm):
    class Meta:
        model = Vehicle
        fields = ["name", "number_plate", "driver_name", "driver_phone"]


class VehicleExpenseForm(_tf.ModelForm):
    class Meta:
        model = VehicleExpense
        fields = ["date", "kind", "amount", "note"]
        widgets = {"date": _tf.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}


class TransportStudentForm(_tf.ModelForm):
    class Meta:
        model = TransportStudent
        fields = ["student", "monthly_fee"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["student"].queryset = Student.objects.filter(transport__isnull=True).order_by("student_class", "roll_no")


@admin_only
def transport(request):
    start = date_type.today().replace(day=1)
    form = VehicleForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("transport")
    rows = []
    for veh in Vehicle.objects.filter(is_active=True).order_by("name"):
        st = veh.students.aggregate(n=_TCount("id"), fee=_TSum("monthly_fee"))
        spent = veh.expenses.filter(date__gte=start).aggregate(t=_TSum("amount"))["t"] or 0
        expected = st["fee"] or 0
        rows.append({"v": veh, "students": st["n"], "expected": expected, "spent": spent, "net": expected - spent})
    totals = {
        "vehicles": len(rows),
        "students": sum(r["students"] for r in rows),
        "expected": sum(r["expected"] for r in rows),
        "spent": sum(r["spent"] for r in rows),
    }
    totals["net"] = totals["expected"] - totals["spent"]
    return render(request, "core/transport.html", {
        "rows": rows, "form": form, "totals": totals,
        "month_title": "Transport " + date_type.today().strftime("%B %Y"),
        "made": request.GET.get("made"),
    })


@admin_only
def vehicle_detail(request, pk):
    veh = get_object_or_404(Vehicle, pk=pk)
    exp_form = VehicleExpenseForm(prefix="e", initial={"date": date_type.today()})
    stu_form = TransportStudentForm(prefix="s")
    if request.method == "POST":
        if "add_expense" in request.POST:
            exp_form = VehicleExpenseForm(request.POST, prefix="e")
            if exp_form.is_valid():
                x = exp_form.save(commit=False)
                x.vehicle = veh
                x.save()
                return redirect("vehicle_detail", pk=veh.pk)
        elif "add_student" in request.POST:
            stu_form = TransportStudentForm(request.POST, prefix="s")
            if stu_form.is_valid():
                x = stu_form.save(commit=False)
                x.vehicle = veh
                x.save()
                return redirect("vehicle_detail", pk=veh.pk)
    start = date_type.today().replace(day=1)
    month_spent = veh.expenses.filter(date__gte=start).aggregate(t=_TSum("amount"))["t"] or 0
    expected = veh.students.aggregate(t=_TSum("monthly_fee"))["t"] or 0
    return render(request, "core/vehicle_detail.html", {
        "v": veh, "exp_form": exp_form, "stu_form": stu_form,
        "expenses": veh.expenses.order_by("-date", "-id")[:30],
        "students": veh.students.select_related("student").order_by("student__student_class", "student__roll_no"),
        "month_spent": month_spent, "expected": expected, "net": expected - month_spent,
    })


@admin_only
def transport_generate(request):
    made = 0
    if request.method == "POST":
        title = "Transport " + date_type.today().strftime("%B %Y")
        for ts in TransportStudent.objects.select_related("student"):
            if not Fee.objects.filter(student=ts.student, title=title).exists():
                Fee.objects.create(student=ts.student, title=title, amount=ts.monthly_fee)
                made += 1
    return redirect("/transport/?" + _tue({"made": made}))


@admin_only
def transport_remove(request, pk):
    ts = get_object_or_404(TransportStudent, pk=pk)
    vid = ts.vehicle_id
    if request.method == "POST":
        ts.delete()
    return redirect("vehicle_detail", pk=vid)


@admin_only
def vehicle_expense_delete(request, pk):
    x = get_object_or_404(VehicleExpense, pk=pk)
    vid = x.vehicle_id
    if request.method == "POST":
        x.delete()
    return redirect("vehicle_detail", pk=vid)


from decimal import Decimal as _D
from urllib.parse import urlencode as _sue
from django import forms as _sf
from .models import TeacherPay, SalaryRecord, TeacherAttendance


def _month(value):
    try:
        return datetime.strptime((value or "") + "-01", "%Y-%m-%d").date()
    except ValueError:
        return date_type.today().replace(day=1)


def _back(m):
    return redirect("/salary/?" + _sue({"month": m.strftime("%Y-%m")}))


class SalaryEditForm(_sf.ModelForm):
    class Meta:
        model = SalaryRecord
        fields = ["deduction", "bonus", "note"]


@admin_only
def salary(request):
    m = _month(request.GET.get("month"))
    teachers = list(Teacher.objects.order_by("name"))
    if request.method == "POST" and "set_pay" in request.POST:
        for t in teachers:
            raw = request.POST.get("pay_%s" % t.pk, "").strip()
            try:
                val = _D(raw or "0")
            except Exception:
                continue
            if val >= 0:
                TeacherPay.objects.update_or_create(teacher=t, defaults={"monthly_salary": val})
        return _back(m)
    pay_map = {p.teacher_id: p.monthly_salary for p in TeacherPay.objects.all()}
    rows = []
    for r in SalaryRecord.objects.filter(month=m).select_related("teacher").order_by("teacher__name"):
        absent = TeacherAttendance.objects.filter(teacher=r.teacher, status="A", date__year=m.year, date__month=m.month).count()
        rows.append({"r": r, "absent": absent})
    total = sum((x["r"].net for x in rows), _D(0))
    paid = sum((x["r"].net for x in rows if x["r"].paid), _D(0))
    return render(request, "core/salary.html", {
        "rows": rows, "total": total, "paid": paid, "remaining": total - paid,
        "month_value": m.strftime("%Y-%m"), "month_label": m.strftime("%B %Y"),
        "pay_rows": [{"t": t, "pay": pay_map.get(t.pk, 0)} for t in teachers],
    })


@admin_only
def salary_generate(request):
    m = _month(request.POST.get("month"))
    if request.method == "POST":
        for p in TeacherPay.objects.select_related("teacher").filter(monthly_salary__gt=0):
            if SalaryRecord.objects.filter(teacher=p.teacher, month=m).exists():
                continue
            absent = TeacherAttendance.objects.filter(teacher=p.teacher, status="A", date__year=m.year, date__month=m.month).count()
            ded = min((p.monthly_salary / _D(30) * absent).quantize(_D("1")), p.monthly_salary)
            SalaryRecord.objects.create(teacher=p.teacher, month=m, base=p.monthly_salary, deduction=ded)
    return _back(m)


@admin_only
def salary_paid(request, pk):
    r = get_object_or_404(SalaryRecord, pk=pk)
    if request.method == "POST":
        r.paid = not r.paid
        r.paid_on = date_type.today() if r.paid else None
        r.save(update_fields=["paid", "paid_on"])
    return _back(r.month)


@admin_only
def salary_payall(request):
    m = _month(request.POST.get("month"))
    if request.method == "POST":
        SalaryRecord.objects.filter(month=m, paid=False).update(paid=True, paid_on=date_type.today())
    return _back(m)


@admin_only
def salary_edit(request, pk):
    r = get_object_or_404(SalaryRecord, pk=pk)
    form = SalaryEditForm(request.POST or None, instance=r)
    if request.method == "POST" and form.is_valid():
        form.save()
        return _back(r.month)
    return render(request, "core/salary_edit.html", {"form": form, "r": r})


from datetime import timedelta as _dtd
from urllib.parse import quote as _quote
from django.urls import reverse as _reverse, NoReverseMatch as _NoReverse
from django.db.models import Sum as _DSum
from . import models as _dm


def _wa_link(phone, text):
    digits = "".join(ch for ch in (phone or "") if ch.isdigit())
    if not digits:
        return ""
    if digits.startswith("0"):
        digits = "92" + digits[1:]
    return "https://wa.me/%s?text=%s" % (digits, _quote(text))


def _safe_url(name, *args):
    try:
        return _reverse(name, args=args)
    except _NoReverse:
        return ""


def _money_between(start, end):
    Payment = getattr(_dm, "Payment", None)
    if Payment is not None:
        got = Payment.objects.filter(date__gte=start, date__lt=end).aggregate(t=_DSum("amount"))["t"] or 0
    else:
        got = Fee.objects.filter(date__gte=start, date__lt=end).aggregate(t=_DSum("paid"))["t"] or 0
    spent = 0
    for name in ("Expense", "VehicleExpense"):
        M = getattr(_dm, name, None)
        if M is not None:
            spent += M.objects.filter(date__gte=start, date__lt=end).aggregate(t=_DSum("amount"))["t"] or 0
    SR = getattr(_dm, "SalaryRecord", None)
    if SR is not None:
        spent += sum((r.net for r in SR.objects.filter(paid=True, paid_on__gte=start, paid_on__lt=end)), 0)
    return got, spent


def dash_extras(request):
    show_money = not is_teacher(request.user)
    today = date_type.today()
    out = {"show_money": show_money}

    total_students = Student.objects.count()
    counts = {"P": 0, "A": 0, "L": 0}
    for r in Attendance.objects.filter(date=today).values("status").annotate(n=Count("id")):
        if r["status"] in counts:
            counts[r["status"]] = r["n"]
    if total_students:
        p = counts["P"] * 100.0 / total_students
        a = counts["A"] * 100.0 / total_students
        l = counts["L"] * 100.0 / total_students
        p2, p3 = p + a, p + a + l
        out["donut_style"] = "conic-gradient(#0b6b52 0 %.1f%%, #c75e5e %.1f%% %.1f%%, #d4af37 %.1f%% %.1f%%, #e3e8dc %.1f%% 100%%)" % (p, p, p2, p2, p3, p3)
        out["present_percent"] = round(p)
    else:
        out["donut_style"] = "#e3e8dc"
        out["present_percent"] = 0
    out["att_counts"] = counts
    out["not_marked"] = max(0, total_students - sum(counts.values()))

    absent_qs = Attendance.objects.filter(date=today, status="A").select_related("student").order_by("student__student_class", "student__roll_no")
    out["absent_total"] = absent_qs.count()
    out["absent_today"] = [{
        "name": x.student.name, "cls": x.student.student_class,
        "wa": _wa_link(x.student.phone, "Dear Parent, %s (%s) was absent from school today. Regards, TALEEMIX School." % (x.student.name, x.student.student_class)),
    } for x in absent_qs[:8]]

    quick = [("Mark Attendance", "attendance_mark")]
    if show_money:
        quick += [("New Student", "student_add"), ("New Fee", "fee_add"), ("Messages", "notices"), ("Accounts", "accounts"), ("Pending Fees", "fee_pending")]
    else:
        quick += [("Students", "student_list")]
    out["quick"] = [(label, _safe_url(n)) for label, n in quick if _safe_url(n)]

    if show_money:
        y, m = today.year, today.month
        starts = []
        for i in range(5, -1, -1):
            mm, yy = m - i, y
            while mm <= 0:
                mm += 12
                yy -= 1
            starts.append(date_type(yy, mm, 1))
        ends = starts[1:] + [date_type(y + 1, 1, 1) if m == 12 else date_type(y, m + 1, 1)]
        rows = []
        for s, e in zip(starts, ends):
            got, spent = _money_between(s, e)
            rows.append({"label": s.strftime("%b"), "got": float(got), "spent": float(spent)})
        biggest = max([max(r["got"], r["spent"]) for r in rows] + [1])
        for r in rows:
            r["h1"] = max(round(r["got"] * 100 / biggest), 3) if r["got"] > 0 else 0
            r["h2"] = max(round(r["spent"] * 100 / biggest), 3) if r["spent"] > 0 else 0
            r["got_txt"] = "{:,.0f}".format(r["got"])
            r["spent_txt"] = "{:,.0f}".format(r["spent"])
        out["months"] = rows
        out["chart_has_data"] = any(r["got"] or r["spent"] for r in rows)

        got_t, spent_t = _money_between(today, today + _dtd(days=1))
        out["today_collected"] = "{:,.0f}".format(got_t)
        out["today_spent"] = "{:,.0f}".format(spent_t)

        owed = {}
        for f in Fee.objects.select_related("student"):
            if f.balance > 0:
                owed[f.student_id] = owed.get(f.student_id, [f.student, 0])
                owed[f.student_id][1] += f.balance
        ranked = sorted(owed.values(), key=lambda x: -x[1])
        out["pending_total"] = "{:,.0f}".format(sum(x[1] for x in ranked))
        out["top_pending"] = [{"name": s.name, "cls": s.student_class, "balance": "{:,.0f}".format(b), "url": _safe_url("fee_message", s.pk)} for s, b in ranked[:5]]
    return out
