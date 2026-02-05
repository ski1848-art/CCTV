"""ROI 좌표 업데이트 스크립트"""
import sys
sys.path.insert(0, '..')

from database import AttendanceDB

print("=== ROI 좌표 업데이트 ===\n")

db = AttendanceDB()
employees = db.get_all_employees()

print("현재 등록된 직원:")
for emp in employees:
    print(f"  ID {emp['id']}: {emp['name']} - {emp['nvr_id']} CH{emp['channel']} - ROI({emp['x1']}, {emp['y1']}, {emp['x2']}, {emp['y2']})")

updates = []

for emp in employees:
    print(f"\n[{emp['name']}] {emp['nvr_id']} CH{emp['channel']}")
    print(f"  현재 ROI: ({emp['x1']}, {emp['y1']}, {emp['x2']}, {emp['y2']})")
    
    choice = input("  수정? (y/n): ").strip().lower()
    
    if choice == 'y':
        try:
            coords = input("  새 좌표 (예: 100,50,300,200): ").strip()
            x1, y1, x2, y2 = map(int, coords.split(','))
            updates.append({'id': emp['id'], 'name': emp['name'], 'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2})
            print(f"  ✓ 새 좌표: ({x1}, {y1}, {x2}, {y2})")
        except Exception as e:
            print(f"  ✗ 오류: {e}")

if updates:
    confirm = input("\n적용? (y/n): ").strip().lower()
    if confirm == 'y':
        for upd in updates:
            db.update_employee(upd['id'], x1=upd['x1'], y1=upd['y1'], x2=upd['x2'], y2=upd['y2'])
            print(f"✓ {upd['name']} 업데이트 완료")
