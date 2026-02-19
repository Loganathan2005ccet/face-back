from fastapi import APIRouter, Depends, HTTPException, File, UploadFile, Form
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from models import Employee
from pydantic import BaseModel
import shutil
import os
import uuid
import pickle
from services import face_engine

router = APIRouter()

class EmployeeBase(BaseModel):
    name: str
    department: str
    monthly_salary: float
    ot_rate: float = 0.0
    working_days: int = 30

class EmployeeCreate(EmployeeBase):
    pass

class EmployeeResponse(EmployeeBase):
    emp_id: str
    encoding_path: str | None = None
    
    model_config = {"from_attributes": True}

@router.get("/", response_model=List[EmployeeResponse])
def get_employees(db: Session = Depends(get_db)):
    # Filter out the "Old / Deleted Employees" placeholder
    return db.query(Employee).filter(Employee.emp_id != "OLD_EMP").all()

@router.post("/", response_model=EmployeeResponse)
def create_employee(emp: EmployeeCreate, db: Session = Depends(get_db)):
    new_id = str(uuid.uuid4())[:8]
    db_emp = Employee(**emp.model_dump(), emp_id=new_id)
    db.add(db_emp)
    db.commit()
    db.refresh(db_emp)
    return db_emp

@router.delete("/{emp_id}")
def delete_employee(emp_id: str, db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.emp_id == emp_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    # Check for salary records
    from models import SalaryRecord
    salary_records = db.query(SalaryRecord).filter(SalaryRecord.emp_id == emp_id).all()
    
    if salary_records:
        # Create or Get "Old Employee" placeholder
        old_emp_id = "OLD_EMP"
        old_emp = db.query(Employee).filter(Employee.emp_id == old_emp_id).first()
        
        if not old_emp:
            old_emp = Employee(
                emp_id=old_emp_id,
                name="Old / Deleted Employees",
                department="Archived",
                monthly_salary=0.0,
                working_days=0
            )
            db.add(old_emp)
            db.commit()
            
        # Reassign records
        for rec in salary_records:
            # Check if record for this month already exists for OLD_EMP
            existing = db.query(SalaryRecord).filter(
                SalaryRecord.emp_id == old_emp_id,
                SalaryRecord.month == rec.month
            ).first()
            
            if existing:
                # Merge values
                existing.base_salary += rec.base_salary
                existing.ot_pay += rec.ot_pay
                existing.final_salary += rec.final_salary
                existing.ot_hours += rec.ot_hours
                # We can't easily sum present/absent days meaningfully, but maybe for record keeping?
                # Let's just sum costs as requested.
                db.delete(rec) # Delete individual record after merging
            else:
                # Reassign
                rec.emp_id = old_emp_id
                
    db.delete(emp)
    db.commit()
    return {"message": "Employee deleted, salary records archived"}

@router.post("/{emp_id}/register-face")
async def register_face(emp_id: str, file: UploadFile = File(...), db: Session = Depends(get_db)):
    emp = db.query(Employee).filter(Employee.emp_id == emp_id).first()
    if not emp:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    # Save temp file
    temp_filename = f"temp_{emp_id}_{file.filename}"
    with open(temp_filename, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    try:
        # Get encoding
        encoding = face_engine.get_face_encoding(temp_filename)
        if encoding is None:
             raise HTTPException(status_code=400, detail="No face detected in image")
             
        # Save encoding
        filepath = face_engine.save_encoding(emp_id, encoding)
             
        emp.encoding_path = filepath
        db.commit()
        
        return {"message": "Face registered successfully", "path": filepath}
        
    finally:
        if os.path.exists(temp_filename):
            os.remove(temp_filename)
