"""
ROI 선택 도구 - 채널별 직원 자리 좌표 설정
마우스로 드래그해서 영역 선택
"""

import cv2
import numpy as np
from capture import ScreenCapture
from config import MONITORS

class ROISelector:
    def __init__(self):
        self.capture = ScreenCapture()
        self.rois = []
        self.current_roi = None
        self.drawing = False
        self.start_point = None
        self.current_image = None
        self.display_image = None
        
    def select_rois(self, nvr_id: str, channel: int):
        """특정 채널의 ROI 선택"""
        print(f"\n=== {nvr_id} CH{channel} ROI 선택 ===")
        print("사용법:")
        print("  - 마우스 드래그: ROI 영역 선택")
        print("  - 'n': 이름 입력 후 다음 ROI")
        print("  - 'u': 마지막 ROI 취소")
        print("  - 'r': 모두 초기화")
        print("  - 'q': 완료 및 저장")
        print("="*50)
        
        # 채널 이미지 캡처
        full_image = self.capture.capture_nvr(nvr_id)
        channels = self.capture.split_channels(full_image)
        
        if channel not in channels:
            print(f"채널 {channel} 없음")
            return []
        
        self.current_image = channels[channel].copy()
        self.display_image = self.current_image.copy()
        
        # 창 생성
        window_name = f"{nvr_id} CH{channel} - ROI Selection"
        cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
        cv2.setMouseCallback(window_name, self._mouse_callback)
        
        while True:
            # 현재 ROI들 표시
            temp_img = self.current_image.copy()
            
            # 저장된 ROI 그리기
            for i, roi in enumerate(self.rois):
                x1, y1, x2, y2 = roi['box']
                cv2.rectangle(temp_img, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(temp_img, f"{i+1}. {roi['name']}", 
                           (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 
                           0.6, (0, 255, 0), 2)
            
            # 현재 그리는 ROI
            if self.drawing and self.start_point and self.current_roi:
                x1, y1 = self.start_point
                x2, y2 = self.current_roi
                cv2.rectangle(temp_img, (x1, y1), (x2, y2), (0, 255, 255), 2)
            
            cv2.imshow(window_name, temp_img)
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):  # 완료
                break
            elif key == ord('n'):  # 이름 입력
                if self.current_roi:
                    self._save_current_roi()
            elif key == ord('u'):  # 마지막 ROI 취소
                if self.rois:
                    removed = self.rois.pop()
                    print(f"ROI '{removed['name']}' 취소됨")
            elif key == ord('r'):  # 모두 초기화
                self.rois = []
                print("모든 ROI 초기화됨")
        
        cv2.destroyAllWindows()
        
        # 결과 출력
        print(f"\n총 {len(self.rois)}개 ROI 설정됨:")
        for i, roi in enumerate(self.rois):
            print(f"  {i+1}. {roi['name']}: {roi['box']}")
        
        return self.rois
    
    def _mouse_callback(self, event, x, y, flags, param):
        """마우스 콜백"""
        if event == cv2.EVENT_LBUTTONDOWN:
            self.drawing = True
            self.start_point = (x, y)
            
        elif event == cv2.EVENT_MOUSEMOVE:
            if self.drawing:
                self.current_roi = (x, y)
                
        elif event == cv2.EVENT_LBUTTONUP:
            if self.drawing:
                self.drawing = False
                end_point = (x, y)
                
                # 좌표 정규화 (왼쪽 위가 작은 값)
                x1 = min(self.start_point[0], end_point[0])
                y1 = min(self.start_point[1], end_point[1])
                x2 = max(self.start_point[0], end_point[0])
                y2 = max(self.start_point[1], end_point[1])
                
                # 너무 작은 영역 무시
                if (x2 - x1) > 20 and (y2 - y1) > 20:
                    self.current_roi = (x1, y1, x2, y2)
                    print(f"\nROI 선택됨: ({x1}, {y1}, {x2}, {y2})")
                    print("이름을 입력하고 'n'을 누르세요 (예: 김철수)")
                else:
                    self.current_roi = None
    
    def _save_current_roi(self):
        """현재 ROI 저장"""
        if not self.current_roi:
            print("선택된 ROI 없음")
            return
        
        name = input("이름 입력: ").strip()
        if not name:
            print("이름이 비어있어서 취소됨")
            return
        
        x1, y1, x2, y2 = self.current_roi
        self.rois.append({
            'name': name,
            'box': (x1, y1, x2, y2)
        })
        print(f"'{name}' ROI 저장됨")
        self.current_roi = None
    
    def generate_config_code(self, nvr_id: str, channel: int, rois: list):
        """config.py에 붙여넣을 코드 생성"""
        if not rois:
            return ""
        
        code = f'        {channel}: {{\n'
        code += f'            "location": "층수",\n'
        code += f'            "description": "",\n'
        code += f'            "rois": [\n'
        
        for roi in rois:
            name = roi['name']
            box = roi['box']
            code += f'                {{"name": "{name}", "box": {box}}},\n'
        
        code += '            ]\n'
        code += '        },'
        
        print("\n=== config.py에 붙여넣을 코드 ===")
        print(code)
        print("="*50)
        
        return code


def interactive_roi_setup():
    """대화형 ROI 설정"""
    selector = ROISelector()
    
    print("\n" + "="*50)
    print("  ROI 선택 도구")
    print("="*50)
    
    # NVR 선택
    nvr_id = input("\nNVR ID 입력 (NVR1/NVR2): ").strip()
    if nvr_id not in MONITORS:
        print(f"잘못된 NVR ID: {nvr_id}")
        return
    
    # 채널 선택
    try:
        channel = int(input("채널 번호 입력 (1-16): ").strip())
        if not 1 <= channel <= 16:
            print("채널 번호는 1-16 사이여야 합니다")
            return
    except ValueError:
        print("숫자를 입력하세요")
        return
    
    # ROI 선택
    rois = selector.select_rois(nvr_id, channel)
    
    # config 코드 생성
    if rois:
        selector.generate_config_code(nvr_id, channel, rois)


if __name__ == "__main__":
    interactive_roi_setup()
