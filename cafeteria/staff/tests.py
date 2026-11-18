from datetime import date, time
from django.test import TestCase
from django.contrib.auth.models import User
from .models import Department, Employee, Shift, ShiftAssignment, Attendance, LeaveRequest, Payroll


class CafeteriaTest(TestCase):

    def setUp(self):
        User.objects.create_superuser('admin', '', 'admin123', first_name='Habibur')
        self.kitchen = Department.objects.create(name='Kitchen')
        self.morning = Shift.objects.create(name='Morning', start_time=time(7, 0), end_time=time(11, 0))
        user = User.objects.create_user('rahim', '', 'staff123')
        self.rahim = Employee.objects.create(
            user=user, name='Rahim Uddin', phone='01711234567', gender='Male',
            position='Head Cook', department=self.kitchen, basic_salary=22000, join_date=date(2022, 1, 12),
        )

    def login_manager(self):
        self.client.post('/login/', {'username': 'admin', 'password': 'admin123'})

    def login_staff(self):
        self.client.post('/login/', {'username': 'rahim', 'password': 'staff123'})

    def test_login(self):
        response = self.client.post('/login/', {'username': 'admin', 'password': 'wrong'})
        self.assertContains(response, 'Wrong username or password.')

        response = self.client.post('/login/', {'username': 'admin', 'password': 'admin123'})
        self.assertRedirects(response, '/')

        self.client.get('/logout/')
        response = self.client.post('/login/', {'username': 'rahim', 'password': 'staff123'})
        self.assertRedirects(response, '/my-panel/')

    def test_manager_pages_open(self):
        self.login_manager()
        pages = ['/', '/employees/', '/employees/add/', '/employees/' + str(self.rahim.id) + '/',
                 '/employees/' + str(self.rahim.id) + '/edit/', '/shifts/', '/attendance/',
                 '/leave/', '/payroll/', '/reports/']
        for page in pages:
            response = self.client.get(page)
            self.assertEqual(response.status_code, 200, page)

    def test_staff_can_not_open_manager_pages(self):
        self.login_staff()
        pages = ['/', '/employees/', '/employees/add/', '/shifts/', '/attendance/',
                 '/leave/', '/payroll/', '/reports/']
        for page in pages:
            response = self.client.get(page)
            self.assertRedirects(response, '/my-panel/')

    def test_add_employee(self):
        self.login_manager()
        response = self.client.post('/employees/add/', {
            'name': 'Karim Hossain', 'phone': '01819552310', 'gender': 'Male',
            'department': self.kitchen.id, 'position': 'Cook', 'join_date': '2023-03-03',
            'basic_salary': 16500, 'is_active': 'on', 'username': 'karim', 'password': 'staff123',
        })
        self.assertRedirects(response, '/employees/')
        self.assertTrue(Employee.objects.filter(name='Karim Hossain').exists())
        self.assertTrue(self.client.login(username='karim', password='staff123'))

    def test_leave_request(self):
        self.login_staff()
        self.client.post('/my-panel/', {'leave_type': 'Casual', 'from_date': '2026-11-25', 'to_date': '2026-11-26', 'reason': 'Prize day'})
        leave = LeaveRequest.objects.get(reason='Prize day')
        self.assertEqual(leave.status, 'Pending')

        self.client.get('/logout/')
        self.login_manager()
        self.client.post('/leave/' + str(leave.id) + '/update/', {'status': 'Approved'})
        leave.refresh_from_db()
        self.assertEqual(leave.status, 'Approved')

    def test_attendance(self):
        self.login_manager()
        self.client.post('/attendance/?date=2026-11-03', {'status_' + str(self.rahim.id): 'Late', 'note_' + str(self.rahim.id): 'Bus'})
        attendance = Attendance.objects.get(employee=self.rahim, date=date(2026, 11, 3))
        self.assertEqual(attendance.status, 'Late')

    def test_payroll(self):
        Attendance.objects.create(employee=self.rahim, date=date(2026, 10, 29), status='Absent')
        self.login_manager()
        self.client.post('/payroll/?month=2026-10')
        payroll = Payroll.objects.get(employee=self.rahim, month='2026-10')
        self.assertEqual(payroll.deduction, 733)
        self.assertEqual(payroll.net_salary, 21267)

        self.client.post('/payroll/' + str(payroll.id) + '/', {'bonus': '1000'})
        payroll.refresh_from_db()
        self.assertEqual(payroll.net_salary, 22267)

    def test_my_panel(self):
        ShiftAssignment.objects.create(employee=self.rahim, shift=self.morning, date=date.today())
        self.login_staff()
        response = self.client.get('/my-panel/')
        self.assertContains(response, 'Rahim Uddin')
        self.assertContains(response, 'Morning')
