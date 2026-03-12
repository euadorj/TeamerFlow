from django.urls import path
from .views import *

urlpatterns = [
    path('', login_view, name='login'),
    path('dashboard', dashboard, name='dashboard'),
    path('logout', logout_view, name='logout'),

    path('search_employees', search_employees, name='search_employees'),
    path('get_programs/', get_programs, name='get_programs'),
    path('get_employee_requests/', get_employee_requests, name='get_employee_requests'),
    
    path('add_program_to_employee', add_program_to_employee, name='add_program_to_employee'),

    path('update_status/<int:request_id>/', update_status, name='update_status'),

    path('get_statistics', get_statistics, name='get_statistics'),
    path('export_requests/', export_requests_to_pdf, name='export_requests'),
    path('export_employees/', export_employees_to_excel, name='export_employees'),
]
