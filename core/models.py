from django.db import models


class Student(models.Model):
    name = models.CharField(max_length=100)
    roll_no = models.CharField(max_length=20, unique=True)
    student_class = models.CharField(max_length=30)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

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
