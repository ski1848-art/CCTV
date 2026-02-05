"""ROI 설정 확인"""
import sys
sys.path.insert(0, '..')

from database import AttendanceDB

db = AttendanceDB()
emps = db.get_all_employees()

print("\n=== NVR2 ROI 설정 현황 ===\n")
for e in emps:
    if e['nvr_id'] == 'NVR2':
        w = e['x2'] - e['x1']
        h = e['y2'] - e['y1']
        print(f"{e['name']:6s}: CH{e['channel']} ROI({e['x1']:3d},{e['y1']:3d},{e['x2']:3d},{e['y2']:3d}) 크기={w:3d}x{h:3d}")
