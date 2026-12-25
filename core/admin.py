from django.contrib import admin
from .models import Student, Teacher

admin.site.register(Student)
admin.site.register(Teacher)

from .models import Attendance
admin.site.register(Attendance)

from .models import Fee
admin.site.register(Fee)

from .models import TeacherAttendance, Expense
admin.site.register([TeacherAttendance, Expense])

from .models import Vehicle, TransportStudent, VehicleExpense
admin.site.register([Vehicle, TransportStudent, VehicleExpense])
