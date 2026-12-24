from django.contrib import admin
from .models import Department, Employee, Shift, ShiftAssignment, Attendance, LeaveRequest, Payroll

admin.site.register(Department)
admin.site.register(Employee)
admin.site.register(Shift)
admin.site.register(ShiftAssignment)
admin.site.register(Attendance)
admin.site.register(LeaveRequest)
admin.site.register(Payroll)
