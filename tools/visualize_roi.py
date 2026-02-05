"""현재 ROI를 채널 이미지에 표시"""
import sys
sys.path.insert(0, '..')

from database import AttendanceDB
from capture import ScreenCapture
import cv2

print("=== ROI 시각화 ===\n")

db = AttendanceDB()
cap = ScreenCapture()

img = cap.capture_nvr("NVR2")
channels = cap.split_channels(img)

employees = db.get_all_employees()
nvr2_emps = [e for e in employees if e['nvr_id'] == 'NVR2']

print(f"NVR2에 등록된 직원: {len(nvr2_emps)}명\n")

processed_channels = set()

for emp in nvr2_emps:
    ch = emp['channel']
    
    if ch not in processed_channels:
        processed_channels.add(ch)
        ch_img = channels[ch].copy()
        ch_employees = [e for e in nvr2_emps if e['channel'] == ch]
        
        print(f"\n[CH{ch}] {len(ch_employees)}명")
        
        for i, e in enumerate(ch_employees):
            x1, y1, x2, y2 = e['x1'], e['y1'], e['x2'], e['y2']
            color = [(0, 255, 0), (255, 0, 0), (0, 0, 255), (255, 255, 0)][i % 4]
            cv2.rectangle(ch_img, (x1, y1), (x2, y2), color, 2)
            cv2.putText(ch_img, e['name'], (x1, y1-10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            print(f"  {e['name']}: ({x1}, {y1}, {x2}, {y2}) - 크기 {x2-x1}x{y2-y1}")
        
        filename = f"roi_marked_NVR2_CH{ch:02d}.jpg"
        cv2.imwrite(filename, ch_img)
        print(f"  → {filename} 저장됨")

print("\n=== ROI가 표시된 이미지 확인 ===")
print("roi_marked_NVR2_CH*.jpg 파일들을 열어서 ROI 위치를 확인하세요.")
