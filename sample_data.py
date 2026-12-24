from datetime import date, time
from django.contrib.auth.models import User
from staff.models import Department, Employee, Shift

if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', '', 'admin123', first_name='Habibur', last_name='Rahman')

kitchen, created = Department.objects.get_or_create(name='Kitchen')
counter, created = Department.objects.get_or_create(name='Counter')
cashier, created = Department.objects.get_or_create(name='Cashier')
cleaning, created = Department.objects.get_or_create(name='Cleaning')

Shift.objects.get_or_create(name='Morning', start_time=time(7, 0), end_time=time(11, 0))
Shift.objects.get_or_create(name='Lunch', start_time=time(11, 0), end_time=time(15, 0))
Shift.objects.get_or_create(name='Evening', start_time=time(15, 0), end_time=time(20, 0))

employees = [
    ['rahim', 'Rahim Uddin', '01711234567', 'Male', 'Head Cook', kitchen, 22000, date(2022, 1, 12)],
    ['karim', 'Karim Hossain', '01819552310', 'Male', 'Cook', kitchen, 16500, date(2023, 3, 3)],
    ['tanvir', 'Tanvir Ahmed', '01920118844', 'Male', 'Kitchen Helper', kitchen, 11000, date(2024, 7, 20)],
    ['nusrat', 'Nusrat Jahan', '01611900123', 'Female', 'Cashier', cashier, 15000, date(2023, 2, 1)],
    ['sumaiya', 'Sumaiya Akter', '01755321908', 'Female', 'Server', counter, 12000, date(2024, 8, 15)],
    ['jahid', 'Jahid Hasan', '01533765412', 'Male', 'Server', counter, 12000, date(2024, 10, 10)],
    ['mitu', 'Mitu Rani', '01877440219', 'Female', 'Server', counter, 12000, date(2025, 1, 5)],
    ['fatema', 'Fatema Begum', '01399128876', 'Female', 'Cleaner', cleaning, 10000, date(2021, 9, 22)],
]

for e in employees:
    if not User.objects.filter(username=e[0]).exists():
        user = User.objects.create_user(e[0], '', 'staff123')
        Employee.objects.create(
            user=user,
            name=e[1],
            phone=e[2],
            gender=e[3],
            address='Mirpur, Dhaka',
            position=e[4],
            department=e[5],
            basic_salary=e[6],
            join_date=e[7],
        )

print('Sample data added.')
