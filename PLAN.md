# Cafeteria Employee Management System — Implementation Plan

A simple student project. The cafeteria manager keeps staff records, makes shifts, marks attendance, approves leave and makes monthly salary. Staff can log in and see their own information.

## 1. Tools

| Part | What we use |
|---|---|
| Backend | Django |
| Frontend | HTML templates + one CSS file |
| Database | SQLite (Django default) |
| Extra packages | None |

No JavaScript, no Bootstrap, no REST API.

## 2. Users

| Role | How we know | Goes to after login |
|---|---|---|
| Manager | `user.is_staff == True` | Dashboard |
| Staff | normal user linked to an Employee | My Panel |

Login uses Django's built-in `User` table. The manager account is made with `createsuperuser`.

## 3. Folder structure

```
cafeteria/                  <- project folder
    manage.py
    db.sqlite3
    cafeteria/
        settings.py
        urls.py
    staff/                  <- our only app
        models.py
        forms.py
        views.py
        urls.py
        admin.py
        templates/
            base.html
            login.html
            dashboard.html
            employee_list.html
            employee_form.html
            employee_detail.html
            shifts.html
            attendance.html
            leave_list.html
            payroll.html
            salary_slip.html
            reports.html
            my_panel.html
        static/
            style.css
```

## 4. Database models (`staff/models.py`)

7 simple models.

**Department**
- `name` (Kitchen, Counter, Cashier, Cleaning)

**Employee**
- `user` → OneToOne to `User`
- `name`, `phone`, `email`, `gender`, `address`
- `position`
- `department` → ForeignKey to Department
- `basic_salary` (integer)
- `join_date`
- `is_active` (True / False)

**Shift**
- `name` (Morning, Lunch, Evening)
- `start_time`, `end_time`

**ShiftAssignment**
- `employee`, `shift`, `date`

**Attendance**
- `employee`, `date`
- `status` → choices: Present / Late / Absent
- `note` (optional)

**LeaveRequest**
- `employee`
- `leave_type` → choices: Casual / Sick
- `from_date`, `to_date`, `reason`
- `status` → choices: Pending / Approved / Rejected
- `applied_on` (auto date)

**Payroll**
- `employee`, `month` (e.g. "2026-10")
- `basic`, `absent_days`, `deduction`, `bonus`, `net_salary`
- `is_paid` (True / False)

Simple rules (to keep it easy):
- Salary formula: `net = basic - (basic / 30 * absent_days) + bonus`
- Late does not cut salary.
- Each employee gets 14 leave days per year (fixed number in the code).
- No employee photo (we show name initials instead). This avoids installing Pillow.

## 5. Pages and URLs

| # | Page | URL | Who |
|---|---|---|---|
| 1 | Login | `/login/` | Both |
| 2 | Dashboard | `/` | Manager |
| 3 | Employee list (search + department filter) | `/employees/` | Manager |
| 4 | Add employee | `/employees/add/` | Manager |
| 4 | Edit employee | `/employees/<id>/edit/` | Manager |
| 5 | Employee profile | `/employees/<id>/` | Manager |
| – | Delete employee | `/employees/<id>/delete/` | Manager |
| 6 | Shift schedule + assign shift | `/shifts/` | Manager |
| 7 | Mark attendance | `/attendance/` | Manager |
| 8 | Leave requests (approve / reject) | `/leave/` | Manager |
| 9 | Payroll (pick month, generate) | `/payroll/` | Manager |
| 9 | Salary slip (printable) | `/payroll/<id>/` | Both |
| 10 | Reports | `/reports/` | Manager |
| 11 | My panel + apply for leave | `/my-panel/` | Staff |
| – | Logout | `/logout/` | Both |

All views are normal functions in `views.py`. Each one uses `@login_required`. Manager pages also check `if not request.user.is_staff: return redirect('my_panel')`.

## 6. How each page works

1. **Login** – form with username and password. Use `authenticate()` and `login()`. Manager goes to dashboard, staff goes to my panel.
2. **Dashboard** – count total employees, present today, on leave today, pending leave. Show today's shift list and pending leave.
3. **Employee list** – get all employees. If search box has text, filter with `name__icontains`. If department picked, filter by department.
4. **Add / Edit employee** – one `EmployeeForm` (ModelForm) for both. Add page also has username and password boxes; we create the `User` first, then the `Employee`.
5. **Employee profile** – show details, last 10 attendance rows and leave history.
6. **Shift schedule** – table for this week (Saturday to Thursday, Friday closed). Rows = shifts, columns = days. Form below to assign an employee to a shift on a date.
7. **Mark attendance** – pick a date, show all active employees, choose Present / Late / Absent for each with radio buttons, one Save button. Employees on approved leave that day are not shown.
8. **Leave requests** – table of all requests. Pending ones have Approve and Reject buttons (small POST forms).
9. **Payroll** – pick a month, click Generate. For each employee: count Absent days from Attendance in that month, calculate net salary, save a Payroll row. Show table with totals. Each row links to the salary slip. "Mark as paid" button.
10. **Reports** – pick a month. For each employee count Present, Late, Absent, Leave and show attendance %. Show total salary cost for that month.
11. **My panel** – logged-in staff sees own profile, this week's shifts, last attendance, salary slips and a form to apply for leave.

## 7. Design

- Follow the design canvas: green left sidebar, cream background, white cards, simple tables.
- Colours: green `#1F5F4A`, mustard `#F2C14E`, cream `#FBF8F1`, dark text `#23261F`.
- Font: Source Sans 3 from Google Fonts.
- Status badges: green = Present / Approved / Paid, yellow = Late / Pending / Unpaid, red = Absent / Rejected.
- One `style.css` file for everything. `base.html` holds the sidebar and every page extends it.
- Print the salary slip with the browser's print (Ctrl + P).

## 8. Build steps

| Step | Work | Check |
|---|---|---|
| 1 | `django-admin startproject cafeteria`, `python manage.py startapp staff`, add app to `INSTALLED_APPS`, set static and templates | `runserver` shows a page |
| 2 | Write the 7 models, `makemigrations`, `migrate`, register in `admin.py` | Can add data in `/admin/` |
| 3 | `createsuperuser` for the manager, add departments, shifts and 8 sample employees in admin | Data shows in admin |
| 4 | `base.html` + `style.css` + login / logout | Can log in and out |
| 5 | Employee list, add, edit, profile, delete | Can manage employees |
| 6 | Shift schedule + assign shift | Week table fills |
| 7 | Mark attendance | Saving works, can change it again |
| 8 | Leave requests + apply for leave on My Panel | Staff applies, manager approves |
| 9 | Payroll + salary slip | Net salary is correct |
| 10 | Dashboard + reports | Numbers match the other pages |
| 11 | My Panel | Staff sees only own data |
| 12 | Test everything with one manager and one staff account | Every page works |

## 9. How to run

```
pip install django
python manage.py migrate
python manage.py shell < sample_data.py
python manage.py runserver
```

Open http://127.0.0.1:8000/

Run the tests:

```
python manage.py test staff
```
