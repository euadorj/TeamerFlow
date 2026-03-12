from django.contrib import admin
from .models import Program, Employee, EmployeeRequest

# Admin view for the Program model
class ProgramAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)

# Admin view for the Employee model
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'dept', 'status', 'get_programs', 'hire_date','dob', 'get_total_pay')
    search_fields = ('name', 'email')
    list_filter = ('dept', 'status', 'en_prog')

    def get_programs(self, obj):
        return ", ".join([prog.name for prog in obj.en_prog.all()])  # Join program names with commas

    get_programs.short_description = 'Programs'  # Set a column name for the display
    
    def get_total_pay(self, obj):
        return obj.calculate_total_pay()  # Call the calculate_total_pay method

    get_total_pay.short_description = 'Total Pay'  # Set a column name for the display

# Admin view for the EmployeeRequest model
class EmployeeRequestAdmin(admin.ModelAdmin):
    list_display = ('emp_id', 'request_type', 'priority_level', 'timestamp', 'status')
    search_fields = ('emp_id__name', 'request_type')
    list_filter = ('request_type', 'priority_level', 'timestamp')

# Registering the models with the admin site
admin.site.register(Program, ProgramAdmin)
admin.site.register(Employee, EmployeeAdmin)
admin.site.register(EmployeeRequest, EmployeeRequestAdmin)
