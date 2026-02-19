"""
Seed the database with test data.
Run from the backend directory: python seed_data.py
"""
from database import engine, Base, SessionLocal
from models import Employee, Attendance
from datetime import date, time, timedelta
import random
import uuid

# Create all tables
Base.metadata.create_all(bind=engine)

db = SessionLocal()

# Clear existing data
db.query(Attendance).delete()
db.query(Employee).delete()
db.commit()

# Sample employees
employees_data = [
    {"name": "Arjun Sharma", "department": "Engineering", "monthly_salary": 75000, "ot_rate": 500},
    {"name": "Priya Patel", "department": "Engineering", "monthly_salary": 72000, "ot_rate": 480},
    {"name": "Rahul Kumar", "department": "Marketing", "monthly_salary": 55000, "ot_rate": 350},
    {"name": "Sneha Gupta", "department": "HR", "monthly_salary": 60000, "ot_rate": 400},
    {"name": "Vikram Singh", "department": "Engineering", "monthly_salary": 80000, "ot_rate": 550},
    {"name": "Anita Desai", "department": "Finance", "monthly_salary": 65000, "ot_rate": 420},
    {"name": "Karthik Nair", "department": "Engineering", "monthly_salary": 70000, "ot_rate": 470},
    {"name": "Meera Joshi", "department": "Marketing", "monthly_salary": 58000, "ot_rate": 380},
    {"name": "Sanjay Reddy", "department": "Operations", "monthly_salary": 50000, "ot_rate": 320},
    {"name": "Divya Krishnan", "department": "HR", "monthly_salary": 62000, "ot_rate": 410},
    {"name": "Amit Verma", "department": "Finance", "monthly_salary": 68000, "ot_rate": 450},
    {"name": "Pooja Mehta", "department": "Engineering", "monthly_salary": 78000, "ot_rate": 520},
    {"name": "Ravi Iyer", "department": "Operations", "monthly_salary": 52000, "ot_rate": 340},
    {"name": "Kavya Menon", "department": "Marketing", "monthly_salary": 56000, "ot_rate": 360},
    {"name": "Deepak Chauhan", "department": "Engineering", "monthly_salary": 74000, "ot_rate": 490},
    {"name": "Nisha Agarwal", "department": "HR", "monthly_salary": 59000, "ot_rate": 390},
    {"name": "Suresh Pandey", "department": "Finance", "monthly_salary": 63000, "ot_rate": 415},
    {"name": "Lakshmi Rao", "department": "Operations", "monthly_salary": 48000, "ot_rate": 310},
    {"name": "Manoj Tiwari", "department": "Engineering", "monthly_salary": 76000, "ot_rate": 510},
    {"name": "Aarti Saxena", "department": "Marketing", "monthly_salary": 54000, "ot_rate": 345},
]

created_emps = []
for emp_data in employees_data:
    emp = Employee(
        emp_id=str(uuid.uuid4())[:8],
        name=emp_data["name"],
        department=emp_data["department"],
        monthly_salary=emp_data["monthly_salary"],
        ot_rate=emp_data["ot_rate"],
        working_days=30
    )
    db.add(emp)
    created_emps.append(emp)

db.commit()
print(f"✅ Created {len(created_emps)} employees")

# Generate attendance for last 6 months
today = date.today()
start_date = today - timedelta(days=180)

attendance_count = 0
current_date = start_date

while current_date <= today:
    # Skip weekends
    if current_date.weekday() < 6:  # Mon-Sat
        for emp in created_emps:
            # 85% chance of being present
            if random.random() < 0.85:
                entry_hour = random.randint(8, 10)
                entry_min = random.randint(0, 59)
                exit_hour = random.randint(17, 20)
                exit_min = random.randint(0, 59)
                
                att = Attendance(
                    emp_id=emp.emp_id,
                    date=current_date,
                    entry_time=time(entry_hour, entry_min),
                    exit_time=time(exit_hour, exit_min),
                    status="Present"
                )
                db.add(att)
                attendance_count += 1
    
    current_date += timedelta(days=1)

db.commit()
db.close()

print(f"✅ Generated {attendance_count} attendance records")
print(f"✅ Database seeded successfully!")
print(f"📂 Database file: evai.db")
