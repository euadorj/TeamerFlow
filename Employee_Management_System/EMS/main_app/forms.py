from django import forms
from .models import Program, EmployeeRequest

class ProgramForm(forms.ModelForm):
    class Meta:
        model = Program
        fields = ['name']  # Include the fields you want to expose
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Enter program name', 'required': 'required'}),
        }
    
    def __str__(self):
        return self.cleaned_data['name']

class EmployeeRequestForm(forms.ModelForm):
    class Meta:
        model = EmployeeRequest
        fields = ['request_type', 'priority_level', 'request_details']  # Exclude emp_id, it's set in the view
        widgets = {
            'request_details': forms.Textarea(attrs={'placeholder': 'Enter request details', 'required': 'required'}),
            'priority_level': forms.NumberInput(attrs={'min': 1, 'max': 5}),
        }
    
    def __str__(self):
        return f"{self.cleaned_data['request_type']} request"
