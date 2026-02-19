from fastapi import APIRouter, Depends, HTTPException, File, UploadFile, Form
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from typing import List, Optional
from datetime import date, datetime, time
import shutil
import os
from database import get_db
from models import Attendance, Employee
from services import face_engine
from pydantic import BaseModel

router = APIRouter()

class AttendanceResponse(BaseModel):
    id: int
    emp_id: str
    name: str | None = None
    date: date
    entry_time: time | None = None
    exit_time: time | None = None
    status: str

    model_config = {"from_attributes": True}

class MonthlySummary(BaseModel):
    emp_id: str
    name: str
    present_days: int
    absent_days: int
    total_working_days: int

@router.post("/mark")
async def mark_attendance(
    file: UploadFile = File(...), 
    attendance_type: str = Form(...), 
    db: Session = Depends(get_db)
):
    # 1. Save temp image
    temp_filename = f"temp_att_{file.filename}"
    with open(temp_filename, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        # Fetch all employees with encodings
        employees = db.query(Employee).filter(Employee.encoding_path.isnot(None)).all()
        known_encodings = {}
        known_ids = []
        known_encs = []
        
        for emp in employees:
            if emp.encoding_path and os.path.exists(emp.encoding_path):
                enc = face_engine.load_encoding(emp.emp_id)
                if enc is not None:
                    known_ids.append(emp.emp_id)
                    known_encs.append(enc)
        
        if not known_encs:
             raise HTTPException(status_code=400, detail="No registered faces found in system")

        # Match face
        known_encodings_dict = dict(zip(known_ids, known_encs))
        
        matched_emp_id = face_engine.recognize_face(temp_filename, known_encodings_dict)
        
        if not matched_emp_id:
            raise HTTPException(status_code=404, detail="Face not recognized")

        # Process Attendance
        today = date.today()
        now_time = datetime.now().time()
        
        att_record = db.query(Attendance).filter(
            Attendance.emp_id == matched_emp_id,
            Attendance.date == today
        ).first()

        emp = db.query(Employee).filter(Employee.emp_id == matched_emp_id).first()
        emp_name = emp.name if emp else "Unknown"
        emp_dept = emp.department if emp else "Unknown"
        emp_ot_rate = emp.ot_rate if emp else 0.0

        if attendance_type.lower() == "entry":
            if att_record:
                 return {
                     "message": f"Welcome {emp_name}, Entry already recorded at {att_record.entry_time}", 
                     "type": "Info", 
                     "time": str(att_record.entry_time), 
                     "name": emp_name, 
                     "emp_id": matched_emp_id,
                     "department": emp_dept,
                     "ot_rate": emp_ot_rate
                }
            
            new_record = Attendance(
                emp_id=matched_emp_id,
                date=today,
                entry_time=now_time,
                status="Present"
            )
            db.add(new_record)
            db.commit()
            return {
                "message": f"Welcome {emp_name}, Entry Marked", 
                "type": "Success", 
                "time": str(now_time), 
                "name": emp_name, 
                "emp_id": matched_emp_id,
                "department": emp_dept,
                "ot_rate": emp_ot_rate
            }
        
        elif attendance_type.lower() == "exit":
            if not att_record:
                 raise HTTPException(status_code=400, detail=f"No entry record found for {emp_name} today. Cannot mark exit.")
            
            if att_record.exit_time:
                 return {
                     "message": f"Goodbye {emp_name}, Exit already recorded at {att_record.exit_time}", 
                     "type": "Info", 
                     "time": str(att_record.exit_time), 
                     "name": emp_name, 
                     "emp_id": matched_emp_id,
                     "department": emp_dept,
                     "ot_rate": emp_ot_rate
                }
            
            att_record.exit_time = now_time
            
            # Calculate OT
            ot_msg = ""
            standard_exit = time(17, 0, 0) # 5 PM
            if now_time > standard_exit:
                # Calculate difference
                # Convert to datetime for subtraction
                dummy_date = date(2000, 1, 1)
                dt_exit = datetime.combine(dummy_date, now_time)
                dt_standard = datetime.combine(dummy_date, standard_exit)
                diff = dt_exit - dt_standard
                hours, remainder = divmod(diff.seconds, 3600)
                minutes = remainder // 60
                
                # Format OT string
                ot_str = []
                if hours > 0: ot_str.append(f"{hours} hr")
                if minutes > 0: ot_str.append(f"{minutes} min")
                
                if ot_str:
                    ot_msg = f"(OT: {' '.join(ot_str)})"
            
            # Calculate Salary for Today
            # Daily Rate
            daily_rate = emp.monthly_salary / emp.working_days if emp.working_days > 0 else 0
            
            # OT Pay
            ot_hours = hours + (minutes / 60) if 'hours' in locals() else 0
            ot_pay = ot_hours * emp.ot_rate
            
            total_pay = daily_rate + ot_pay

            db.commit()
            return {
                "message": f"Goodbye {emp_name}, Exit Marked {ot_msg}", 
                "type": "Success", 
                "time": str(now_time), 
                "name": emp_name, 
                "emp_id": matched_emp_id,
                "ot": ot_msg,
                "department": emp_dept,
                "ot_rate": emp_ot_rate,
                "daily_salary": round(total_pay, 2)
            }
        
        else:
            raise HTTPException(status_code=400, detail="Invalid attendance type. Use 'entry' or 'exit'.")

    finally:
        if os.path.exists(temp_filename):
            os.remove(temp_filename)

@router.get("/daily", response_model=List[AttendanceResponse])
def get_daily_attendance(date_str: Optional[date] = None, db: Session = Depends(get_db)):
    query_date = date_str if date_str else date.today()
    
    # Filter to only include active employees (exclude deleted/OLD_EMP)
    # matching what is returned by /employees endpoint
    records = db.query(Attendance).join(Employee).filter(
        Attendance.date == query_date,
        Employee.emp_id != "OLD_EMP"
    ).all()
    
    # helper map
    emp_names = {e.emp_id: e.name for e in db.query(Employee).all()}
    
    resp = []
    for att in records:
        data = {c.name: getattr(att, c.name) for c in att.__table__.columns}
        data['name'] = emp_names.get(att.emp_id, "Unknown")
        r = AttendanceResponse.model_validate(data)
        resp.append(r)
        
    return resp

@router.get("/monthly", response_model=List[MonthlySummary])
def get_monthly_attendance(month: str, db: Session = Depends(get_db)):
    # month format YYYY-MM
    try:
        y, m = map(int, month.split('-'))
    except:
        raise HTTPException(status_code=400, detail="Invalid month format. Use YYYY-MM")

    # Get all employees
    employees = db.query(Employee).all()
    
    summary = []
    for emp in employees:
        # Count present days
        present_count = db.query(Attendance).filter(
            Attendance.emp_id == emp.emp_id,
            extract('year', Attendance.date) == y,
            extract('month', Attendance.date) == m,
            Attendance.status == 'Present'
        ).count()
        
        # Calculate absent days
        # Simple logic: If today is past end of month, absent = working_days - present.
        # But for current month, absent = (days_so_far) - present?
        # Requirement says: Absent Days = working_days - present. (Simplification)
        
        absent_count = emp.working_days - present_count
        if absent_count < 0: absent_count = 0
        
        summary.append(MonthlySummary(
            emp_id=emp.emp_id,
            name=emp.name,
            present_days=present_count,
            absent_days=absent_count,
            total_working_days=emp.working_days
        ))
        
    return summary
