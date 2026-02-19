from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from tempfile import NamedTemporaryFile
from datetime import date, timedelta
import os

def generate_excel(headers, data, sheet_name="Report"):
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name
    
    # Headers
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num, value=header)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")
        cell.alignment = Alignment(horizontal="center")
        
    # Data
    for row_num, row_data in enumerate(data, 2):
        for col_num, value in enumerate(row_data, 1):
            ws.cell(row=row_num, column=col_num, value=value)
            
    # Auto-width
    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter # Get the column name
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = (max_length + 2)
        ws.column_dimensions[column].width = adjusted_width

    # Save to temp file
    tmp = NamedTemporaryFile(delete=False, suffix=".xlsx")
    wb.save(tmp.name)
    tmp.close()
    return tmp.name

def generate_single_attendance_report(emp, records):
    headers = ["Employee Name", "Date", "Entry Time", "Exit Time", "Status"]
    data = []
    for r in records:
        entry = str(r.entry_time) if r.entry_time else "-"
        exit_ = str(r.exit_time) if r.exit_time else "-"
        data.append([emp.name, str(r.date), entry, exit_, r.status])
        
    return generate_excel(headers, data, sheet_name=f"{emp.name} Attendance")

def generate_all_attendance_summary(summaries):
    # summaries is list of objects/dicts with emp_id, name, present, absent
    headers = ["Employee ID", "Name", "Present Days", "Absent Days", "Working Days"]
    data = []
    for s in summaries:
        data.append([s['emp_id'], s['name'], s['present_days'], s['absent_days'], s['total_working_days']])
        
    return generate_excel(headers, data, sheet_name="Attendance Summary")

def generate_salary_history(emp, records):
    headers = ["Employee Name", "Month", "Present Days", "Absent Days", "OT Hours", "Base Salary", "OT Pay", "Final Salary"]
    data = []
    for r in records:
        data.append([
            emp.name,
            r.month,
            r.present_days,
            r.absent_days,
            r.ot_hours,
            r.base_salary,
            r.ot_pay,
            r.final_salary
        ])
    return generate_excel(headers, data, sheet_name=f"{emp.name} Salary")

def generate_company_salary_report(month, records, dept_totals):
    # Sheet 1: Employee List
    headers1 = ["ID", "Name", "Department", "Base Salary", "OT Pay", "Final Salary"]
    data1 = []
    for r in records:
        data1.append([r.emp_id, r.name, r.department, r.base_salary, r.ot_pay, r.final_salary])
        
    # We need a way to add second sheet or just multiple files.
    # Let's simple create one file with multiple sheets manually here since helper is single sheet.
    
    wb = Workbook()
    ws1 = wb.active
    ws1.title = "Employee Salaries"
    
    # Headers 1
    for col, h in enumerate(headers1, 1):
        ws1.cell(row=1, column=col, value=h).font = Font(bold=True)
        
    for r_idx, row in enumerate(data1, 2):
        for c_idx, val in enumerate(row, 1):
            ws1.cell(row=r_idx, column=c_idx, value=val)
            
    # Sheet 2: Dept Summary
    ws2 = wb.create_sheet("Department Summary")
    headers2 = ["Department", "Total Cost"]
    for col, h in enumerate(headers2, 1):
        ws2.cell(row=1, column=col, value=h).font = Font(bold=True)
        
    for r_idx, (dept, total) in enumerate(dept_totals.items(), 2):
        ws2.cell(row=r_idx, column=1, value=dept)
        ws2.cell(row=r_idx, column=2, value=total)
        
    tmp = NamedTemporaryFile(delete=False, suffix=".xlsx")
    wb.save(tmp.name)
    tmp.close()
    return tmp.name
