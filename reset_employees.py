# -*- coding: utf-8 -*-
from database import AttendanceDB

db = AttendanceDB()

# 1. 기존 직원 모두 삭제
db.clear_all_employees()
print("All employees cleared")

# 2. 새로운 좌표로 등록
employees = [
    # 이주강 - CH1 좌측 하단
    {"nvr_id": "NVR2", "channel": 1, "name": "이주강", "department": "8층", 
     "x1": 50, "y1": 180, "x2": 280, "y2": 350},
    
    # 이재원 - CH1 우측 하단  
    {"nvr_id": "NVR2", "channel": 1, "name": "이재원", "department": "8층",
     "x1": 320, "y1": 180, "x2": 580, "y2": 350},
    
    # 변홍주 - CH4 중앙 하단
    {"nvr_id": "NVR2", "channel": 4, "name": "변홍주", "department": "8층",
     "x1": 180, "y1": 180, "x2": 480, "y2": 350},
]

for emp in employees:
    emp_id = db.add_employee(
        nvr_id=emp["nvr_id"],
        channel=emp["channel"],
        name=emp["name"],
        x1=emp["x1"],
        y1=emp["y1"],
        x2=emp["x2"],
        y2=emp["y2"],
        department=emp.get("department", "")
    )
    print(f"Added: {emp['name']} (ID: {emp_id}) at CH{emp['channel']} ({emp['x1']},{emp['y1']},{emp['x2']},{emp['y2']})")

print("\nAll employees registered successfully!")
