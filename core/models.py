from django.db import models


class Student(models.Model):
    name = models.CharField(max_length=100)
    roll_no = models.CharField(max_length=20)
    student_class = models.CharField(max_length=30)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["student_class", "roll_no"], name="unique_roll_per_class"),
        ]

    def __str__(self):
        return f"{self.name} ({self.roll_no})"


class Teacher(models.Model):
    name = models.CharField(max_length=100)
    subject = models.CharField(max_length=60)
    phone = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return self.name


class Attendance(models.Model):
    STATUS_CHOICES = [("P", "Present"), ("A", "Absent"), ("L", "Leave")]

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="attendances")
    date = models.DateField()
    status = models.CharField(max_length=1, choices=STATUS_CHOICES, default="P")

    class Meta:
        unique_together = ("student", "date")

    def __str__(self):
        return f"{self.student.name} - {self.date} - {self.status}"


import datetime


class Fee(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="fees")
    title = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    date = models.DateField(default=datetime.date.today)
    remarks = models.CharField(max_length=200, blank=True)

    @property
    def balance(self):
        return self.amount - self.paid

    @property
    def status(self):
        if self.paid >= self.amount:
            return "Paid"
        if self.paid > 0:
            return "Partial"
        return "Unpaid"

    def __str__(self):
        return f"{self.student.name} - {self.title}"


class TeacherAttendance(models.Model):
    STATUS_CHOICES = [("P", "Present"), ("A", "Absent"), ("L", "Leave")]

    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name="attendances")
    date = models.DateField()
    status = models.CharField(max_length=1, choices=STATUS_CHOICES, default="P")

    class Meta:
        unique_together = ("teacher", "date")

    def __str__(self):
        return f"{self.teacher.name} - {self.date} - {self.status}"


class Expense(models.Model):
    date = models.DateField(default=datetime.date.today)
    title = models.CharField(max_length=100)
    category = models.CharField(max_length=60, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.title} - {self.amount}"


class Vehicle(models.Model):
    name = models.CharField("Vehicle name", max_length=60)
    number_plate = models.CharField("Number plate", max_length=20, blank=True)
    driver_name = models.CharField("Driver name", max_length=100, blank=True)
    driver_phone = models.CharField("Driver phone", max_length=20, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class TransportStudent(models.Model):
    student = models.OneToOneField(Student, on_delete=models.CASCADE, related_name="transport")
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="students")
    monthly_fee = models.DecimalField("Monthly fare (Rs.)", max_digits=8, decimal_places=2)

    def __str__(self):
        return f"{self.student.name} - {self.vehicle.name}"


class VehicleExpense(models.Model):
    KINDS = [("FUEL", "Petrol / Diesel"), ("REPAIR", "Repairs"), ("SERVICE", "Service / Oil"),
             ("SALARY", "Driver salary"), ("DOCS", "Token / Insurance"), ("OTHER", "Other")]
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="expenses")
    date = models.DateField(default=datetime.date.today)
    kind = models.CharField("Expense type", max_length=10, choices=KINDS)
    amount = models.DecimalField("Amount (Rs.)", max_digits=10, decimal_places=2)
    note = models.CharField("Note", max_length=150, blank=True)

    def __str__(self):
        return f"{self.vehicle.name} - {self.kind} - {self.amount}"


class TeacherPay(models.Model):
    teacher = models.OneToOneField(Teacher, on_delete=models.CASCADE, related_name="pay")
    monthly_salary = models.DecimalField("Monthly salary (Rs.)", max_digits=10, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.teacher.name} - {self.monthly_salary}"


class SalaryRecord(models.Model):
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name="salaries")
    month = models.DateField()
    base = models.DecimalField(max_digits=10, decimal_places=2)
    deduction = models.DecimalField("Deduction (Rs.)", max_digits=10, decimal_places=2, default=0)
    bonus = models.DecimalField("Bonus (Rs.)", max_digits=10, decimal_places=2, default=0)
    paid = models.BooleanField(default=False)
    paid_on = models.DateField(null=True, blank=True)
    note = models.CharField("Note", max_length=150, blank=True)

    class Meta:
        unique_together = ("teacher", "month")

    @property
    def net(self):
        return self.base - self.deduction + self.bonus

    def __str__(self):
        return f"{self.teacher.name} - {self.month:%b %Y}"
