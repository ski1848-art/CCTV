"""좌표 확인 도구 - 마우스 클릭으로 좌표 확인"""
import sys
sys.path.insert(0, '..')

import cv2
from capture import ScreenCapture
from config import MONITORS

class CoordinateHelper:
    def __init__(self):
        self.capture = ScreenCapture()
        self.image = None
        self.points = []
        self.temp_point = None
        
    def show_channel(self, nvr_id: str, channel: int):
        print(f"\n=== {nvr_id} CH{channel} 좌표 확인 ===")
        print("사용법: 좌클릭 2번으로 ROI 선택, 'c': 복사, 'r': 초기화, 'q': 종료")
        
        full_image = self.capture.capture_nvr(nvr_id)
        channels = self.capture.split_channels(full_image)
        
        if channel not in channels:
            print(f"채널 {channel} 없음")
            return
        
        self.image = channels[channel].copy()
        window_name = f"{nvr_id} CH{channel}"
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
        cv2.setMouseCallback(window_name, self._mouse_callback)
        
        while True:
            display = self.image.copy()
            
            for i in range(0, len(self.points), 2):
                if i+1 < len(self.points):
                    pt1, pt2 = self.points[i], self.points[i+1]
                    cv2.rectangle(display, pt1, pt2, (0, 255, 0), 2)
            
            if len(self.points) % 2 == 1:
                pt1 = self.points[-1]
                cv2.circle(display, pt1, 5, (255, 0, 0), -1)
                if self.temp_point:
                    cv2.rectangle(display, pt1, self.temp_point, (0, 255, 255), 2)
            
            cv2.imshow(window_name, display)
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                break
            elif key == ord('c'):
                self._print_copy_text(nvr_id, channel)
            elif key == ord('r'):
                self.points = []
                print("\n[초기화됨]")
        
        cv2.destroyAllWindows()
    
    def _mouse_callback(self, event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            self.points.append((x, y))
            if len(self.points) % 2 == 0:
                pt1, pt2 = self.points[-2], self.points[-1]
                x1, y1 = min(pt1[0], pt2[0]), min(pt1[1], pt2[1])
                x2, y2 = max(pt1[0], pt2[0]), max(pt1[1], pt2[1])
                self.points[-2], self.points[-1] = (x1, y1), (x2, y2)
                print(f"\n[ROI] ({x1}, {y1}, {x2}, {y2}) 크기: {x2-x1}x{y2-y1}")
        elif event == cv2.EVENT_MOUSEMOVE:
            if len(self.points) % 2 == 1:
                self.temp_point = (x, y)
    
    def _print_copy_text(self, nvr_id: str, channel: int):
        if not self.points or len(self.points) % 2 != 0:
            return
        print("\n=== 복사용 좌표 ===")
        for i in range(0, len(self.points), 2):
            pt1, pt2 = self.points[i], self.points[i+1]
            print(f"{nvr_id},{channel},직원명,{pt1[0]},{pt1[1]},{pt2[0]},{pt2[1]}")

if __name__ == "__main__":
    helper = CoordinateHelper()
    while True:
        nvr_id = input("\nNVR ID (NVR1/NVR2, q=종료): ").strip()
        if nvr_id.lower() == 'q':
            break
        if nvr_id not in MONITORS:
            continue
        try:
            channel = int(input("채널 번호 (1-16): "))
            helper.show_channel(nvr_id, channel)
            helper.points = []
        except:
            pass
