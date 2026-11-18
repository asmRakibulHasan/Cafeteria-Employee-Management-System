from django import forms
from .models import Employee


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
