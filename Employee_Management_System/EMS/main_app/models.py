from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import date 
import random 

class Program(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name
    
class Employee(AbstractUser):
    DEPT_TYPES = [
        ('HR', 'HR'),
        ('IT', 'IT'),
        ('Marketing', 'Marketing'),
        ('Finance', 'Finance'),
        ('Customer Service', 'Customer Service'),
        ('Other', 'Other'),
    ]
    e_ID = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    en_prog = models.ManyToManyField(Program, blank=True)  # Store comma-separated programs
    dept = models.CharField(max_length=20, choices=DEPT_TYPES)
    status = models.BooleanField(default=True)  # True for full-time
    hire_date = models.DateField(blank=True, null=True)
    dob = models.DateField(blank=True, null=True)  # Date of Birth field

    base_salary = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    bonus = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    overtime_hours = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    overtime_rate = models.DecimalField(max_digits=10, decimal_places=2, default=1.5)  # 1.5x base salary
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.2)  # 20% default tax

    total_leave_days = models.IntegerField(default=21)  # Assuming 30 days as the default total leave
    used_leave_days = models.IntegerField(default=0)      # Track used leave days

    @property
    def remaining_leave_days(self):
        return self.total_leave_days - self.used_leave_days
    @property
    def age(self):
        today = date.today()
        return today.year - self.dob.year - ((today.month, today.day) < (self.dob.month, self.dob.day))

    def save(self, *args, **kwargs):
        if self.hire_date >= timezone.now().date():
            raise ValidationError("Hire date cannot be today or in the future.")
        
        if self.dob >= timezone.now().date():
            raise ValidationError("Date of Birth cannot be today or in the future.")
        
        super().save(*args, **kwargs)
    
    def calculate_total_pay(self):
        # Base salary
        total_pay = self.base_salary
        
        # Add bonus
        total_pay += self.bonus
        
        # Calculate overtime
        overtime_pay = self.overtime_hours * (self.base_salary / 160) * self.overtime_rate  # Assuming 160 hours per month
        total_pay += overtime_pay
        
        # Subtract taxes
        total_pay -= total_pay * self.tax_rate
        
        return round(total_pay, 2)
    
    def random_hours_worked(self): ## should not be hardcoded LOL
        return random.randint(200, 230)

    def get_performance_ratio(self):
        hours_worked = self.random_hours_worked()
        return self.calculate_total_pay() / hours_worked if hours_worked > 0 else 0

    def get_contribution_rating(self):
        ratio = self.get_performance_ratio()
        
        if ratio >= 25:  # Example threshold for A+
            return "A+"
        elif ratio >= 20:  # Example threshold for A
            return "A"
        elif ratio >= 15:  # Example threshold for B
            return "B"
        elif ratio >= 10:  # Example threshold for C
            return "C"
        elif ratio >= 5:   # Example threshold for D
            return "D"
        else:
            return "F"

    def get_recommendation(self):
        contribution = self.get_contribution_rating()
        
        if contribution in ["A+", "A", "B"]:
            return "Star Performer. Keep Around"
        elif contribution in ["B", "C"]:
            return "Average at Position. Encourage or Prevent Promotion"
        else:
            return "Cut. Not Good Enough"
    def __str__(self):
        return self.name


class EmployeeRequest(models.Model):
    EMPLOYEE_REQUEST_TYPES = [
        ('leave', 'Leave'),
        ('promotion', 'Promotion'),
        ('raise', 'Raise'),
        ('complaint', 'Complaint'),
        ('other', 'Other'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    emp_id = models.ForeignKey(Employee, on_delete=models.CASCADE)  # Assuming emp_id is linked to e_id
    request_type = models.CharField(max_length=20, choices=EMPLOYEE_REQUEST_TYPES)
    priority_level = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])  # Lower number = higher priority
    request_details = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.request_type} request by {self.emp_id.name}'