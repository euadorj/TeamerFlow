from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Q
from .models import *
from .forms import *
import logging
import pandas as pd 
from django.contrib.auth import logout
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from django.db.models import Count
import json


logger = logging.getLogger(__name__)
class RequestStackHelper:
    def __init__(self):
        self.undo_stack = []
        self.redo_stack = []

    def add_request(self, request):
        # Store a copy of the request state rather than the request object
        self.undo_stack.append((request.id, request.status))
        self.redo_stack.clear()  # Clear redo stack upon new action

    def undo(self):
        if self.undo_stack:
            request_id, previous_status = self.undo_stack.pop()
            try:
                request = EmployeeRequest.objects.get(id=request_id)
                request.status = previous_status
                request.save()
                self.redo_stack.append((request.id, request.status))  # Save state for redo
                return request
            except EmployeeRequest.DoesNotExist:
                return None
        return None

    def redo(self):
        if self.redo_stack:
            request_id, previous_status = self.redo_stack.pop()
            try:
                request = EmployeeRequest.objects.get(id=request_id)
                request.status = previous_status
                request.save()
                self.undo_stack.append((request.id, request.status))  # Save state for undo
                return request
            except EmployeeRequest.DoesNotExist:
                return None
        return None

    

def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)

        if user is not None:  # Successful authentication
            login(request, user)  # Log in the user
            messages.success(request, 'Login successful!')  # Success message
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid username or password.')  # Informative error message

    return render(request, 'login.html')

def logout_view(request):
    logout(request)  # Log out the user
    return redirect('login')  # Redirect to the login page or home page

def dashboard(request):
    if request.user.is_authenticated:
        employee = Employee.objects.filter(email=request.user.email).first()
        personal_requests = EmployeeRequest.objects.filter(emp_id = employee.e_ID)
    employees = Employee.objects.all()
    total_employees = employees.count()
    full_time_count = employees.filter(status='True').count()
    part_time_count = employees.filter(status='False').count()
    pending_requests_count = EmployeeRequest.objects.filter(status='pending').count()
    request_stack = RequestStackHelper()

    logger.debug(f'Total employees: {total_employees}, Full-time: {full_time_count}, Part-time: {part_time_count}, Pending requests: {pending_requests_count}')


    if request.method == 'POST':
        if 'add_request' in request.POST:
            request_form = EmployeeRequestForm(request.POST)
            if request_form.is_valid():
                emp_request = request_form.save(commit=False)
                emp_request.emp_id = request.user
                emp_request.save()
                request_stack.add_request(emp_request)  # Push to stack
                messages.success(request, "Request submitted successfully.")
                return redirect('dashboard')
        
        elif 'add_program' in request.POST:
            program_form = ProgramForm(request.POST)
            if program_form.is_valid():
                program_form.save()
                messages.success(request, "Program added successfully.")
                return redirect('dashboard')
              
        # Optional: Handle Undo and Redo Logic
        elif 'undo' in request.POST:
            undone_request = request_stack.undo()
            if undone_request:
                undone_request.delete()  # Handle undo logic per your requirements
                messages.success(request, "Undo successful.")
            else:
                messages.warning(request, "No requests to undo.")
            return redirect('dashboard')

        elif 'redo' in request.POST:
            redone_request = request_stack.redo()
            if redone_request:
                redone_request.save()  # Handle redo logic per your requirements
                messages.success(request, "Redo successful.")
            else:
                messages.warning(request, "No requests to redo.")
            return redirect('dashboard')

    else:
        request_form = EmployeeRequestForm()
        program_form = ProgramForm()

    return render(request, 'dashboard.html',{
        'request_form': request_form, 
        'program_form': program_form,
        'employees': employees,
        'total_employees': total_employees,
        'full_time_count': full_time_count,
        'part_time_count': part_time_count,
        'pending_requests_count': pending_requests_count,
        'employee' : employee,
        'personal_requests' : personal_requests,
        'request_stack' : request_stack
    })

def update_status(request, request_id):
        try:
            data = json.loads(request.body)
            status = data.get('status')
            request_instance = EmployeeRequest.objects.get(id=request_id)
            request_instance.status = status
            request_instance.save()
            return JsonResponse({'status': request_instance.status}, status=200)
        except EmployeeRequest.DoesNotExist:
            return JsonResponse({'error': 'Request not found'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)



## not dependent on html name only on js function name 
def get_programs(request):
    programs = Program.objects.all().values('name')  # Modify as needed
    return JsonResponse(list(programs), safe=False)

def get_employee_requests(request):
    if request.method == 'GET':
        query = request.GET.get('query', '').lower()
        employee_requests = EmployeeRequest.objects.all()

        try:
            if query:
                employee_requests = employee_requests.filter(
                    Q(emp_id__name__icontains=query) |
                    Q(request_type__icontains=query) |
                    Q(request_details__icontains=query)
                )

            employee_requests = employee_requests.values(
                'emp_id__name',
                'request_type',
                'priority_level',
                'request_details',
                'timestamp',
                'status'
            ).order_by('priority_level')

            return JsonResponse(list(employee_requests), safe=False)

        except Exception as e:
            logger.error(f'Error fetching employee requests: {str(e)}', exc_info=True)
            return JsonResponse({'error': 'Failed to fetch employee requests.'}, status=500) 


def add_program_to_employee(request):
    if request.method == 'POST':
        employee_email = request.POST.get('employee_email')
        program_details = request.POST.get('program_details')

        try:
            # Find the employee by email
            employee = get_object_or_404(Employee, email=employee_email)
            
            # Create a new program instance
            program = Program.objects.create(name=program_details)
            
            # Add the program to the employee's program list
            employee.en_prog.add(program)

            return JsonResponse({'success': True, 'message': 'Program added successfully!'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})

    return JsonResponse({'success': False, 'error': 'Invalid request.'})

def get_department_counts(request):
    departments = (
        Employee.objects
        .values('dept')
        .annotate(count=Count('id'))
        .order_by('dept')
    )
    department_counts = [{'name': dept['dept'], 'count': dept['count']} for dept in departments]

    return JsonResponse({'departments': department_counts})

def get_pending_requests(request):
    pending_requests = (
        EmployeeRequest.objects
        .filter(status='pending')
        .values('request_type')
        .annotate(count=Count('id'))
        .order_by('request_type')
    )
    requests_counts = [{'type': req['request_type'], 'count': req['count']} for req in pending_requests]

    return JsonResponse({'requests': requests_counts})

def get_staff_counts(request):
    full_time_count = Employee.objects.filter(status=True).count()
    part_time_count = Employee.objects.filter(status=False).count()

    return JsonResponse({'staff': {'full_time': full_time_count, 'part_time': part_time_count}})

def get_statistics(request):
    total_employees = Employee.objects.count()
    full_time_count = Employee.objects.filter(status=True).count()
    part_time_count = Employee.objects.filter(status=False).count()
    pending_requests_count = EmployeeRequest.objects.filter(status="pending").count()  # Adjust status as necessary

    # Prepare the response data
    data = {
        'total_employees': total_employees,
        'full_time_count': full_time_count,
        'part_time_count': part_time_count,
        'pending_requests_count': pending_requests_count
    }
    return JsonResponse(data)



## exporting functions
    
def export_employees_to_excel(request):
    # Fetch employees and convert to a list of dictionaries
    employees = Employee.objects.all()
    employee_data = []

    for emp in employees:
        emp_dict = {
            'e_ID': emp.e_ID,
            'name': emp.name,
            'email': emp.email,
            'dept': emp.dept,
            'status': emp.status,
            'en_prog': ", ".join([prog.name for prog in emp.en_prog.all()])  # Join program names
        }

        # If there are datetime fields (currently your model doesn't have any), ensure they are naive:
        # if emp.timestamp_field:  # Replace with actual datetime field
        #     emp_dict['timestamp_field'] = emp.timestamp_field.astimezone(timezone.utc).replace(tzinfo=None)

        employee_data.append(emp_dict)

    # Create a DataFrame
    df = pd.DataFrame(employee_data)

    # Create the HttpResponse to export as Excel
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename=employees.xlsx'
    
    # Write the DataFrame to the response without the index
    df.to_excel(response, index=False)

    return response

def export_requests_to_pdf(request):
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="employee_requests.pdf"'

    p = canvas.Canvas(response, pagesize=letter)
    width, height = letter

    p.drawString(100, height - 50, "Employee Requests")
    
    # Table titles
    p.drawString(100, height - 70, "Request Type")
    p.drawString(250, height - 70, "Employee Name")
    p.drawString(400, height - 70, "Priority Level")
    p.drawString(550, height - 70, "Timestamp")

    y_position = height - 100
    for request in EmployeeRequest.objects.all():
        p.drawString(100, y_position, request.request_type)
        p.drawString(250, y_position, request.emp_id.name)
        p.drawString(400, y_position, str(request.priority_level))
        p.drawString(550, y_position, str(request.timestamp))
        y_position -= 20  # adjust y position for next row

    p.showPage()
    p.save()
    return response

def search_employees(request):
    if request.method == 'GET':
        query = request.GET.get('query', '').lower()

        # Check if there's a search term
        if query:
            employees = Employee.objects.filter(
                Q(name__icontains=query) |
                Q(email__icontains=query) |
                Q(en_prog__name__icontains=query) |  # Assuming your Program model has a name field
                Q(dept__icontains=query)
            ).distinct().values('name', 'email', 'dept', 'status', 'en_prog__name')  # Include programs
        else:
            # Return all employees if the search term is empty
            employees = Employee.objects.all().values('name', 'email', 'dept', 'status', 'en_prog__name')

        employee_list = list(employees)

        # Prepare the data structure for programs
        for emp in employee_list:
            emp['programs'] = [emp.pop('en_prog__name')]  # Adjust as needed

        return JsonResponse(employee_list, safe=False)
    