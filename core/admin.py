from django.contrib import admin
from .models import Student, Teacher

admin.site.register(Student)
admin.site.register(Teacher)

from .models import Attendance
admin.site.register(Attendance)

from .models import Fee
admin.site.register(Fee)
