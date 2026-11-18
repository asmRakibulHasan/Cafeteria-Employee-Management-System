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

    today = date.today()
    hour = datetime.now().hour
    if hour < 12:
        greeting = 'Good morning'
    elif hour < 17:
        greeting = 'Good afternoon'
    else:
        greeting = 'Good evening'

    present = Attendance.objects.filter(date=today, status='Present').count()
    late = Attendance.objects.filter(date=today, status='Late').count()
    leaves_today = LeaveRequest.objects.filter(status='Approved', from_date__lte=today, to_date__gte=today)
    pending = LeaveRequest.objects.filter(status='Pending').order_by('from_date')

    duty = []
    for a in ShiftAssignment.objects.filter(date=today).order_by('shift__start_time'):
        att = Attendance.objects.filter(employee=a.employee, date=today).first()
        if leaves_today.filter(employee=a.employee).exists():
            status = 'On leave'
        elif att:
            status = att.status
        else:
            status = 'Not yet'
        duty.append({'assignment': a, 'status': status})

    first_day = today.replace(day=1)
    last_month = (first_day - timedelta(days=1)).strftime('%Y-%m')
    last_month_date = first_day - timedelta(days=1)
    payrolls = Payroll.objects.filter(month=last_month)
    salary_total = 0
    paid = 0
    for p in payrolls:
        salary_total = salary_total + p.net_salary
        if p.is_paid:
            paid = paid + 1

    return render(request, 'dashboard.html', {
        'greeting': greeting,
        'total_employees': Employee.objects.filter(is_active=True).count(),
        'total_departments': Department.objects.count(),
        'present': present + late,
        'late': late,
        'leaves_today': leaves_today,
        'pending': pending,
        'duty': duty,
        'last_month': last_month,
        'last_month_date': last_month_date,
        'salary_total': salary_total,
        'payroll_count': payrolls.count(),
        'paid': paid,
    })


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
def reports(request):
    if not request.user.is_staff:
        return redirect('my_panel')

    month = request.GET.get('month', date.today().strftime('%Y-%m'))
    month_date = datetime.strptime(month + '-01', '%Y-%m-%d').date()

    rows = []
    total_present = 0
    total_late = 0
    total_absent = 0
    for e in Employee.objects.filter(is_active=True).order_by('id'):
        month_att = Attendance.objects.filter(employee=e, date__year=month_date.year, date__month=month_date.month)
        present = month_att.filter(status='Present').count()
        late = month_att.filter(status='Late').count()
        absent = month_att.filter(status='Absent').count()

        leave_days = 0
        for l in LeaveRequest.objects.filter(employee=e, status='Approved'):
            day = l.from_date
            while day <= l.to_date:
                if day.year == month_date.year and day.month == month_date.month and day.weekday() != 4:
                    leave_days = leave_days + 1
                day = day + timedelta(days=1)

        marked = present + late + absent
        if marked > 0:
            percent = round((present + late) * 100 / marked)
        else:
            percent = None

        rows.append({
            'employee': e,
            'present': present,
            'late': late,
            'absent': absent,
            'leave': leave_days,
            'percent': percent,
        })
        total_present = total_present + present
        total_late = total_late + late
        total_absent = total_absent + absent

    departments = []
    for d in Department.objects.all():
        d_present = 0
        d_marked = 0
        for row in rows:
            if row['employee'].department == d:
                d_present = d_present + row['present'] + row['late']
                d_marked = d_marked + row['present'] + row['late'] + row['absent']
        if d_marked > 0:
            departments.append({'name': d.name, 'percent': round(d_present * 100 / d_marked)})
        else:
            departments.append({'name': d.name, 'percent': None})

    total_marked = total_present + total_late + total_absent
    if total_marked > 0:
        rate = round((total_present + total_late) * 100 / total_marked)
    else:
        rate = None

    salary_cost = 0
    for p in Payroll.objects.filter(month=month):
        salary_cost = salary_cost + p.net_salary

    return render(request, 'reports.html', {
        'month': month,
        'month_date': month_date,
        'rows': rows,
        'departments': departments,
        'rate': rate,
        'total_late': total_late,
        'total_absent': total_absent,
        'salary_cost': salary_cost,
    })


@login_required
def my_panel(request):
    if not hasattr(request.user, 'employee'):
        return redirect('dashboard')

    employee = request.user.employee
    today = date.today()
    year = today.year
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

    today_shifts = ShiftAssignment.objects.filter(employee=employee, date=today).order_by('shift__start_time')
    today_attendance = Attendance.objects.filter(employee=employee, date=today).first()

    start = today
    while start.weekday() != 5:
        start = start - timedelta(days=1)
    week = []
    for i in range(6):
        day = start + timedelta(days=i)
        shifts = ShiftAssignment.objects.filter(employee=employee, date=day).order_by('shift__start_time')
        week.append({'day': day, 'shifts': shifts})

    attendances = Attendance.objects.filter(employee=employee).order_by('-date')[:7]
    slips = Payroll.objects.filter(employee=employee).order_by('-month')

    return render(request, 'my_panel.html', {
        'employee': employee,
        'form': form,
        'sent': sent,
        'my_leaves': my_leaves,
        'leave_left': 14 - used,
        'today': today,
        'today_shifts': today_shifts,
        'today_attendance': today_attendance,
        'week': week,
        'attendances': attendances,
        'slips': slips,
        'last_slip': slips.first(),
    })
