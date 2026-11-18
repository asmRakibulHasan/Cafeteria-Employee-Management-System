from datetime import date, datetime, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from .models import Department, Employee, Shift, ShiftAssignment, Attendance, LeaveRequest, Payroll
from .forms import EmployeeForm, LeaveForm


def login_view(request):
    error = ''
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            if user.is_staff:
                return redirect('dashboard')
            else:
                return redirect('my_panel')
        else:
            error = 'Wrong username or password.'
    return render(request, 'login.html', {'error': error})


def logout_view(request):
    logout(request)
    return redirect('login')


@login_required
def dashboard(request):
    if not request.user.is_staff:
        return redirect('my_panel')
    return render(request, 'dashboard.html')


@login_required
def employee_list(request):
    if not request.user.is_staff:
        return redirect('my_panel')

    search = request.GET.get('search', '')
    dept = request.GET.get('department', '')

    employees = Employee.objects.all().order_by('id')
    if search != '':
        employees = employees.filter(name__icontains=search) | employees.filter(phone__icontains=search)
    if dept != '':
        employees = employees.filter(department__id=dept)

    departments = Department.objects.all()
    return render(request, 'employee_list.html', {
        'employees': employees,
        'departments': departments,
        'search': search,
        'dept': dept,
    })


@login_required
def employee_add(request):
    if not request.user.is_staff:
        return redirect('my_panel')

    error = ''
    username = ''
    if request.method == 'POST':
        form = EmployeeForm(request.POST)
        username = request.POST['username']
        password = request.POST['password']

        if User.objects.filter(username=username).exists():
            error = 'This username is already taken.'
        elif len(password) < 6:
            error = 'Password must be at least 6 characters.'
        elif form.is_valid():
            user = User.objects.create_user(username=username, password=password)
            employee = form.save(commit=False)
            employee.user = user
            employee.save()
            return redirect('employee_list')
    else:
        form = EmployeeForm()

    return render(request, 'employee_form.html', {
        'form': form,
        'title': 'Add employee',
        'is_add': True,
        'error': error,
        'username': username,
    })


@login_required
def employee_edit(request, id):
    if not request.user.is_staff:
        return redirect('my_panel')

    employee = get_object_or_404(Employee, id=id)
    if request.method == 'POST':
        form = EmployeeForm(request.POST, instance=employee)
        if form.is_valid():
            form.save()
            return redirect('employee_detail', id=employee.id)
    else:
        form = EmployeeForm(instance=employee)

    return render(request, 'employee_form.html', {
        'form': form,
        'title': 'Edit employee',
        'is_add': False,
    })


@login_required
def employee_detail(request, id):
    if not request.user.is_staff:
        return redirect('my_panel')

    employee = get_object_or_404(Employee, id=id)
    today = date.today()

    attendances = Attendance.objects.filter(employee=employee).order_by('-date')[:10]
    leaves = LeaveRequest.objects.filter(employee=employee).order_by('-from_date')

    month_att = Attendance.objects.filter(employee=employee, date__year=today.year, date__month=today.month)
    present = month_att.filter(status='Present').count()
    late = month_att.filter(status='Late').count()
    absent = month_att.filter(status='Absent').count()

    return render(request, 'employee_detail.html', {
        'employee': employee,
        'attendances': attendances,
        'leaves': leaves,
        'present': present,
        'late': late,
        'absent': absent,
        'leave_used': leave_used(employee, today.year),
    })


@login_required
def employee_delete(request, id):
    if not request.user.is_staff:
        return redirect('my_panel')

    employee = get_object_or_404(Employee, id=id)
    if request.method == 'POST':
        if employee.user:
            employee.user.delete()
        else:
            employee.delete()
        return redirect('employee_list')

    return render(request, 'employee_delete.html', {'employee': employee})


@login_required
def shifts(request):
    if not request.user.is_staff:
        return redirect('my_panel')

    error = ''
    if request.method == 'POST':
        employee = get_object_or_404(Employee, id=request.POST['employee'])
        shift = get_object_or_404(Shift, id=request.POST['shift'])
        day = datetime.strptime(request.POST['date'], '%Y-%m-%d').date()

        if day.weekday() == 4:
            error = 'Cafeteria is closed on Friday.'
        elif ShiftAssignment.objects.filter(employee=employee, shift=shift, date=day).exists():
            error = employee.name + ' already has this shift on that day.'
        else:
            ShiftAssignment.objects.create(employee=employee, shift=shift, date=day)
            return redirect('/shifts/?start=' + str(day))

    today = date.today()
    if request.GET.get('start'):
        start = datetime.strptime(request.GET['start'], '%Y-%m-%d').date()
    else:
        start = today
    while start.weekday() != 5:
        start = start - timedelta(days=1)

    days = []
    for i in range(6):
        days.append(start + timedelta(days=i))

    rows = []
    for shift in Shift.objects.all().order_by('start_time'):
        cells = []
        for day in days:
            people = ShiftAssignment.objects.filter(shift=shift, date=day)
            cells.append({'day': day, 'people': people})
        rows.append({'shift': shift, 'cells': cells})

    return render(request, 'shifts.html', {
        'rows': rows,
        'days': days,
        'today': today,
        'prev_week': start - timedelta(days=7),
        'next_week': start + timedelta(days=7),
        'employees': Employee.objects.filter(is_active=True),
        'all_shifts': Shift.objects.all().order_by('start_time'),
        'error': error,
    })


@login_required
def shift_remove(request, id):
    if not request.user.is_staff:
        return redirect('my_panel')

    assignment = get_object_or_404(ShiftAssignment, id=id)
    day = assignment.date
    if request.method == 'POST':
        assignment.delete()
    return redirect('/shifts/?start=' + str(day))


@login_required
def attendance(request):
    if not request.user.is_staff:
        return redirect('my_panel')

    if request.GET.get('date'):
        day = datetime.strptime(request.GET['date'], '%Y-%m-%d').date()
    else:
        day = date.today()

    on_leave = []
    employees = []
    for e in Employee.objects.filter(is_active=True).order_by('id'):
        if LeaveRequest.objects.filter(employee=e, status='Approved', from_date__lte=day, to_date__gte=day).exists():
            on_leave.append(e)
        else:
            employees.append(e)

    if request.method == 'POST':
        for e in employees:
            if 'all_present' in request.POST:
                status = 'Present'
            else:
                status = request.POST.get('status_' + str(e.id), '')
            note = request.POST.get('note_' + str(e.id), '')

            if status != '':
                old = Attendance.objects.filter(employee=e, date=day).first()
                if old:
                    old.status = status
                    old.note = note
                    old.save()
                else:
                    Attendance.objects.create(employee=e, date=day, status=status, note=note)
        return redirect('/attendance/?date=' + str(day) + '&saved=1')

    rows = []
    present = 0
    late = 0
    absent = 0
    not_marked = 0
    for e in employees:
        a = Attendance.objects.filter(employee=e, date=day).first()
        if a:
            rows.append({'employee': e, 'status': a.status, 'note': a.note})
            if a.status == 'Present':
                present = present + 1
            elif a.status == 'Late':
                late = late + 1
            else:
                absent = absent + 1
        else:
            rows.append({'employee': e, 'status': '', 'note': ''})
            not_marked = not_marked + 1

    return render(request, 'attendance.html', {
        'day': day,
        'rows': rows,
        'on_leave': on_leave,
        'present': present,
        'late': late,
        'absent': absent,
        'not_marked': not_marked,
        'saved': request.GET.get('saved'),
    })


def leave_used(employee, year):
    total = 0
    for leave in LeaveRequest.objects.filter(employee=employee, status='Approved', from_date__year=year):
        total = total + leave.days()
    return total


@login_required
def leave_list(request):
    if not request.user.is_staff:
        return redirect('my_panel')

    status = request.GET.get('status', 'Pending')
    if status == 'All':
        leaves = LeaveRequest.objects.all().order_by('-applied_on')
    else:
        leaves = LeaveRequest.objects.filter(status=status).order_by('-applied_on')

    rows = []
    for l in leaves:
        rows.append({'leave': l, 'used': leave_used(l.employee, l.from_date.year)})

    return render(request, 'leave_list.html', {
        'rows': rows,
        'status': status,
        'pending_count': LeaveRequest.objects.filter(status='Pending').count(),
        'approved_count': LeaveRequest.objects.filter(status='Approved').count(),
        'rejected_count': LeaveRequest.objects.filter(status='Rejected').count(),
        'all_count': LeaveRequest.objects.count(),
    })


@login_required
def leave_update(request, id):
    if not request.user.is_staff:
        return redirect('my_panel')

    leave = get_object_or_404(LeaveRequest, id=id)
    if request.method == 'POST':
        leave.status = request.POST['status']
        leave.save()
    return redirect('leave_list')


@login_required
def payroll(request):
    if not request.user.is_staff:
        return redirect('my_panel')

    month = request.GET.get('month', date.today().strftime('%Y-%m'))
    month_date = datetime.strptime(month + '-01', '%Y-%m-%d').date()

    if request.method == 'POST':
        for e in Employee.objects.filter(is_active=True):
            absent = Attendance.objects.filter(employee=e, status='Absent', date__year=month_date.year, date__month=month_date.month).count()
            p = Payroll.objects.filter(employee=e, month=month).first()
            if p is None:
                p = Payroll(employee=e, month=month, bonus=0)
            if not p.is_paid:
                p.basic = e.basic_salary
                p.absent_days = absent
                p.deduction = round(e.basic_salary / 30 * absent)
                p.net_salary = p.basic - p.deduction + p.bonus
                p.save()
        return redirect('/payroll/?month=' + month)

    payrolls = Payroll.objects.filter(month=month).order_by('employee__id')
    total_basic = 0
    total_deduction = 0
    total_bonus = 0
    total_net = 0
    for p in payrolls:
        total_basic = total_basic + p.basic
        total_deduction = total_deduction + p.deduction
        total_bonus = total_bonus + p.bonus
        total_net = total_net + p.net_salary

    return render(request, 'payroll.html', {
        'month': month,
        'month_date': month_date,
        'payrolls': payrolls,
        'total_basic': total_basic,
        'total_deduction': total_deduction,
        'total_bonus': total_bonus,
        'total_net': total_net,
    })


@login_required
def salary_slip(request, id):
    p = get_object_or_404(Payroll, id=id)
    if not request.user.is_staff and p.employee.user != request.user:
        return redirect('my_panel')

    if request.method == 'POST' and request.user.is_staff:
        if 'paid' in request.POST:
            p.is_paid = True
        else:
            p.bonus = int(request.POST['bonus'])
            p.net_salary = p.basic - p.deduction + p.bonus
        p.save()
        return redirect('salary_slip', id=p.id)

    month_date = datetime.strptime(p.month + '-01', '%Y-%m-%d').date()
    per_day = round(p.basic / 30)
    return render(request, 'salary_slip.html', {'p': p, 'month_date': month_date, 'per_day': per_day})


@login_required
def my_panel(request):
    if not hasattr(request.user, 'employee'):
        return redirect('dashboard')

    employee = request.user.employee
    year = date.today().year
    used = leave_used(employee, year)
    sent = False

    if request.method == 'POST':
        form = LeaveForm(request.POST)
        if form.is_valid():
            leave = form.save(commit=False)
            if used + leave.days() > 14:
                form.add_error(None, 'You have only ' + str(14 - used) + ' leave days left this year.')
            else:
                leave.employee = employee
                leave.save()
                sent = True
                form = LeaveForm()
    else:
        form = LeaveForm()

    my_leaves = LeaveRequest.objects.filter(employee=employee).order_by('-applied_on')

    return render(request, 'my_panel.html', {
        'employee': employee,
        'form': form,
        'sent': sent,
        'my_leaves': my_leaves,
        'leave_left': 14 - used,
    })
