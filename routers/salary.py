from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from datetime import date, datetime, time
from typing import List, Optional
from pydantic import BaseModel
from database import get_db
from models import SalaryRecord, Employee, Attendance

router = APIRouter()

class OTUpdate(BaseModel):
    month: str # YYYY-MM
    ot_hours: float

class SalaryResponse(BaseModel):
    id: int
    emp_id: str
    name: str | None = None
    month: str
    present_days: int
    absent_days: int
    ot_hours: float
    base_salary: float
    ot_pay: float
    final_salary: float

    model_config = {"from_attributes": True}

class CompanySalarySummary(BaseModel):
    month: str
    total_employees: int
    total_payout: float
    department_breakdown: dict

@router.post("/calculate")
def calculate_salaries(month: str, db: Session = Depends(get_db)):
    # month param: YYYY-MM
    try:
        y, m = map(int, month.split('-'))
    except:
        raise HTTPException(status_code=400, detail="Invalid month format. Use YYYY-MM")

    employees = db.query(Employee).all()
    count = 0
    
    for emp in employees:
        # 1. Get attendance count
        present_days = db.query(Attendance).filter(
            Attendance.emp_id == emp.emp_id,
            extract('year', Attendance.date) == y,
            extract('month', Attendance.date) == m,
            Attendance.status == 'Present'
        ).count()
        
        # 2. Calculate Absent
        # If month is passed, use actual absent. If current, use projected?
        # Requirement: Absent = Working Days - Present
        absent_days = max(0, emp.working_days - present_days)
        
        # 3. Calculate Base Salary
        if emp.working_days == 0:
            # Skip calculation for "Old / Deleted Employees" or special cases
            # This preserves manual entries/aggregations made during deletion
            continue
            
        if emp.working_days > 0:
            per_day = emp.monthly_salary / emp.working_days
        else:
            per_day = 0
            
        base_salary = per_day * present_days
        
        # 4. Check existing record
        existing_rec = db.query(SalaryRecord).filter(
            SalaryRecord.emp_id == emp.emp_id,
            SalaryRecord.month == month
        ).first()
        
        # 5. Calculate OT hours from Attendance records
        month_attendance = db.query(Attendance).filter(
            Attendance.emp_id == emp.emp_id,
            extract('year', Attendance.date) == y,
            extract('month', Attendance.date) == m
        ).all()
        
        calculated_ot_hours = 0.0
        standard_exit = time(17, 0, 0)
        
        for att in month_attendance:
            if att.exit_time and att.exit_time > standard_exit:
                 # Calculate difference
                dummy_date = date(2000, 1, 1)
                dt_exit = datetime.combine(dummy_date, att.exit_time)
                dt_standard = datetime.combine(dummy_date, standard_exit)
                diff = dt_exit - dt_standard
                hours = diff.seconds / 3600 # Total hours as float
                calculated_ot_hours += hours
        
        # We will use the calculated OT. 
        # Note: This overwrites manual edits if "Run Payroll" is clicked again. 
        # This is usually desired behavior for an automated system.
        ot_hours = round(calculated_ot_hours, 2)
        ot_pay = ot_hours * emp.ot_rate
        
        final_salary = base_salary + ot_pay
        
        if existing_rec:
            existing_rec.present_days = present_days
            existing_rec.absent_days = absent_days
            existing_rec.base_salary = round(base_salary, 2)
            existing_rec.ot_pay = round(ot_pay, 2)
            existing_rec.final_salary = round(final_salary, 2)
            existing_rec.ot_hours = ot_hours
        else:
            new_rec = SalaryRecord(
                emp_id=emp.emp_id,
                month=month,
                present_days=present_days,
                absent_days=absent_days,
                ot_hours=ot_hours,
                base_salary=round(base_salary, 2),
                ot_pay=round(ot_pay, 2),
                final_salary=round(final_salary, 2)
            )
            db.add(new_rec)
        
        count += 1
    
    db.commit()
    return {"message": f"Calculated salaries for {count} employees for {month}"}

@router.put("/ot/{emp_id}")
def update_ot(emp_id: str, data: OTUpdate, db: Session = Depends(get_db)):
    rec = db.query(SalaryRecord).filter(
        SalaryRecord.emp_id == emp_id,
        SalaryRecord.month == data.month
    ).first()
    
    if not rec:
        # Must calculate first? Or create placeholder?
        # Let's return error asking to calculate first.
        raise HTTPException(status_code=404, detail="Salary record not found. Please calculate salary for this month first.")
    
    rec.ot_hours = data.ot_hours
    
    # Recalculate
    emp = db.query(Employee).filter(Employee.emp_id == emp_id).first()
    if emp:
        rec.ot_pay = rec.ot_hours * emp.ot_rate
        rec.final_salary = rec.base_salary + rec.ot_pay
        
    db.commit()
    return {"message": "OT updated", "final_salary": rec.final_salary}

@router.get("/dashboard", response_model=List[SalaryResponse])
def get_salary_dashboard(month: str, db: Session = Depends(get_db)):
    records = db.query(SalaryRecord).filter(SalaryRecord.month == month).all()
    
    # Enrich with names
    emp_map = {e.emp_id: e.name for e in db.query(Employee).all()}
    
    resp = []
    for r in records:
        data = {c.name: getattr(r, c.name) for c in r.__table__.columns}
        data['name'] = emp_map.get(r.emp_id, "Unknown")
        sr = SalaryResponse.model_validate(data)
        resp.append(sr)
        
    return resp

@router.get("/company-summary", response_model=CompanySalarySummary)
def get_company_summary(month: str, db: Session = Depends(get_db)):
    records = db.query(SalaryRecord).filter(SalaryRecord.month == month).all()
    
    total_payout = sum(r.final_salary for r in records)
    total_emps = len(records)
    
    # Dept breakdown
    dept_map = {e.emp_id: e.department for e in db.query(Employee).all()}
    dept_totals = {}
    
    for r in records:
        dept = dept_map.get(r.emp_id, "Unknown")
        dept_totals[dept] = dept_totals.get(dept, 0) + r.final_salary
        
    return CompanySalarySummary(
        month=month,
        total_employees=total_emps,
        total_payout=round(total_payout, 2),
        department_breakdown=dept_totals
    )
