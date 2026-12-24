from django import forms
from .models import Employee, LeaveRequest


class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = ['name', 'phone', 'email', 'gender', 'address', 'department', 'position', 'join_date', 'basic_salary', 'is_active']
        widgets = {
            'join_date': forms.DateInput(attrs={'type': 'date'}),
            'address': forms.Textarea(attrs={'rows': 2}),
        }

    def clean_phone(self):
        phone = self.cleaned_data['phone']
        if len(phone) != 11 or not phone.isdigit():
            raise forms.ValidationError('Phone number must be 11 digits.')
        return phone


class LeaveForm(forms.ModelForm):
    class Meta:
        model = LeaveRequest
        fields = ['leave_type', 'from_date', 'to_date', 'reason']
        widgets = {
            'from_date': forms.DateInput(attrs={'type': 'date'}),
            'to_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def clean(self):
        data = super().clean()
        from_date = data.get('from_date')
        to_date = data.get('to_date')
        if from_date and to_date and to_date < from_date:
            raise forms.ValidationError('"To" date can not be before "From" date.')
        return data
