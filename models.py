from sqlalchemy import Column, Integer, String, Float, Date, Time, ForeignKey, DateTime, UniqueConstraint
from sqlalchemy.sql import func
from database import Base

class Employee(Base):
    __tablename__ = "employees"

    emp_id = Column(String(20), primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    department = Column(String(50), nullable=False)
    monthly_salary = Column(Float, nullable=False)
    ot_rate = Column(Float, default=0.0)
    working_days = Column(Integer, default=30)
    encoding_path = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Attendance(Base):
    __tablename__ = "attendance"

    id = Column(Integer, primary_key=True, index=True)
    emp_id = Column(String(20), ForeignKey("employees.emp_id"), nullable=False)
    date = Column(Date, nullable=False)
    entry_time = Column(Time, nullable=True)
    exit_time = Column(Time, nullable=True)
    status = Column(String(20), default="Present")

    __table_args__ = (UniqueConstraint('emp_id', 'date', name='unique_emp_date'),)

class SalaryRecord(Base):
    __tablename__ = "salary_records"

    id = Column(Integer, primary_key=True, index=True)
    emp_id = Column(String(20), ForeignKey("employees.emp_id"), nullable=False)
    month = Column(String(7), nullable=False) # YYYY-MM
    present_days = Column(Integer, default=0)
    absent_days = Column(Integer, default=0)
    ot_hours = Column(Float, default=0.0)
    base_salary = Column(Float, default=0.0)
    ot_pay = Column(Float, default=0.0)
    final_salary = Column(Float, default=0.0)

    __table_args__ = (UniqueConstraint('emp_id', 'month', name='unique_emp_month'),)
