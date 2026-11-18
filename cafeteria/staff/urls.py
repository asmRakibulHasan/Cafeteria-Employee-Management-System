from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('employees/', views.employee_list, name='employee_list'),
    path('employees/add/', views.employee_add, name='employee_add'),
    path('employees/<int:id>/', views.employee_detail, name='employee_detail'),
    path('employees/<int:id>/edit/', views.employee_edit, name='employee_edit'),
    path('employees/<int:id>/delete/', views.employee_delete, name='employee_delete'),
    path('shifts/', views.shifts, name='shifts'),
    path('shifts/remove/<int:id>/', views.shift_remove, name='shift_remove'),
    path('attendance/', views.attendance, name='attendance'),
    path('leave/', views.leave_list, name='leave_list'),
    path('leave/<int:id>/update/', views.leave_update, name='leave_update'),
    path('payroll/', views.payroll, name='payroll'),
    path('payroll/<int:id>/', views.salary_slip, name='salary_slip'),
    path('reports/', views.reports, name='reports'),
    path('my-panel/', views.my_panel, name='my_panel'),
]
