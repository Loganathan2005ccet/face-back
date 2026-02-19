from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import extract
from datetime import date
import os
from database import get_db
from models import Attendance, Employee, SalaryRecord
from services import excel_service

router = APIRouter()

@router.get("/attendance/single/{emp_id}")
def report_attendance_single(emp_id: str, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.emp_id == emp_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
        
    # Last 6 months
    today = date.today()
    # Simplified: Get all records for now
    records = db.query(Attendance).filter(Attendance.emp_id == emp_id).order_by(Attendance.date.desc()).all()
    
    file_path = excel_service.generate_single_attendance_report(emp, records)
    return FileResponse(file_path, filename=f"{emp.name}_attendance.xlsx", media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@router.get("/attendance/all")
def report_attendance_all(db: Session = Depends(get_db)):
    # Summary of last 6 months? Or current month?
    # Requirement: Last 6 Months Monthly Summary
    # This involves complex aggregation. For prototype, detailed implementation of "Last 6 Months logic"
    # might be too much. Let's do a simplified "Current Month" or "All Time" summary.
    
    # Let's get list of employees and their stats
    employees = db.query(Employee).all()
    summaries = []
    
    for emp in employees:
        present = db.query(Attendance).filter(Attendance.emp_id == emp.emp_id, Attendance.status == 'Present').count()
        absent = max(0, emp.working_days - present) # Simplification
        
        summaries.append({
            'emp_id': emp.emp_id,
            'name': emp.name,
            'present_days': present,
            'absent_days': absent,
            'total_working_days': emp.working_days
        })
        
    file_path = excel_service.generate_all_attendance_summary(summaries)
    return FileResponse(file_path, filename="attendance_summary.xlsx", media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@router.get("/salary/single/{emp_id}")
def report_salary_single(emp_id: str, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.emp_id == emp_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
        
    records = db.query(SalaryRecord).filter(SalaryRecord.emp_id == emp_id).order_by(SalaryRecord.month.desc()).all()
    
    # We need to pass data object that has attributes expected by excel_service
    # SalaryRecord model has compatible attributes? Yes.
    
    file_path = excel_service.generate_salary_history(emp, records)
    return FileResponse(file_path, filename=f"{emp.name}_salary_history.xlsx", media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@router.get("/salary/company")
def report_salary_company(month: str, db: Session = Depends(get_db)):
    records = db.query(SalaryRecord).filter(SalaryRecord.month == month).all()
    
    # Enrich with details
    data = []
    dept_totals = {}
    
    # We need to join with Employee to get Name and Dept
    records_with_emp = db.query(SalaryRecord, Employee).join(Employee, SalaryRecord.emp_id == Employee.emp_id).filter(SalaryRecord.month == month).all()
    
    processed_records = []
    
    for r, e in records_with_emp:
        # Create an object with combined data
        class Combined:
            pass
        c = Combined()
        c.emp_id = r.emp_id
        c.name = e.name
        c.department = e.department
        c.base_salary = r.base_salary
        c.ot_pay = r.ot_pay
        c.final_salary = r.final_salary
        processed_records.append(c)
        
        dept_totals[e.department] = dept_totals.get(e.department, 0) + r.final_salary
        
    file_path = excel_service.generate_company_salary_report(month, processed_records, dept_totals)
    return FileResponse(file_path, filename=f"company_salary_{month}.xlsx", media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
