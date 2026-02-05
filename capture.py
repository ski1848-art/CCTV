"""
화면 캡처 모듈 - 모니터별 캡처 및 채널 분할
"""

import mss
import numpy as np
from PIL import Image
from config import MONITORS, GRID_LAYOUT, CHANNEL_MAPPING


class ScreenCapture:
    def __init__(self):
        # 멀티스레드 이슈 방지: 매번 새로운 mss 객체 생성
        pass
        
    def get_monitor_info(self):
        """모니터 정보 출력"""
        with mss.mss() as sct:
            monitors = sct.monitors
            for i, m in enumerate(monitors):
                print(f"모니터 {i}: {m}")
            return monitors
    
    def capture_monitor(self, monitor_index: int) -> np.ndarray:
        """특정 모니터 전체 캡처"""
        with mss.mss() as sct:
            monitors = sct.monitors
            # mss는 [0]이 전체 화면, [1]부터 개별 모니터
            actual_index = monitor_index + 1
            if actual_index >= len(monitors):
                raise ValueError(f"모니터 {monitor_index} 없음. 사용 가능: 0~{len(monitors)-2}")
            
            monitor = monitors[actual_index]
            screenshot = sct.grab(monitor)
            return np.array(screenshot)
    
    def capture_nvr(self, nvr_id: str) -> np.ndarray:
        """NVR 설정에 따라 캡처 (region 설정 지원)"""
        nvr_config = MONITORS.get(nvr_id)
        if not nvr_config:
            raise ValueError(f"NVR {nvr_id} 설정 없음")
        
        # 전체 모니터 캡처
        full_image = self.capture_monitor(nvr_config["monitor_index"])
        
        # region 설정이 있으면 해당 영역만 잘라냄
        region = nvr_config.get("region")
        if region:
            x, y, w, h = region
            cropped = full_image[y:y+h, x:x+w]
            return cropped
        
        return full_image
    
    def split_channels(self, image: np.ndarray) -> dict:
        """16채널 그리드로 분할"""
        height, width = image.shape[:2]
        rows = GRID_LAYOUT["rows"]
        cols = GRID_LAYOUT["cols"]
        
        cell_height = height // rows
        cell_width = width // cols
        
        channels = {}
        for row in range(rows):
            for col in range(cols):
                channel_num = row * cols + col + 1
                y1 = row * cell_height
                y2 = (row + 1) * cell_height
                x1 = col * cell_width
                x2 = (col + 1) * cell_width
                channels[channel_num] = image[y1:y2, x1:x2]
        
        return channels
    
    def capture_all_channels(self) -> dict:
        """모든 NVR의 모든 채널 캡처"""
        result = {}
        for nvr_id in MONITORS.keys():
            try:
                print(f"    [DEBUG] {nvr_id} 캡처 시작...")
                full_image = self.capture_nvr(nvr_id)
                print(f"    [DEBUG] {nvr_id} 캡처 완료, 이미지 크기: {full_image.shape}")
                channels = self.split_channels(full_image)
                print(f"    [DEBUG] {nvr_id} 채널 분할 완료: {len(channels)}개")
                result[nvr_id] = channels
            except Exception as e:
                print(f"[ERROR] {nvr_id} 캡처 실패: {e}")
                import traceback
                traceback.print_exc()
                result[nvr_id] = {}
        return result
    
    def draw_grid_preview(self, image: np.ndarray, nvr_id: str, save_path: str = None):
        """
        캡처 이미지에 채널 그리드와 번호를 표시
        Args:
            image: 캡처된 전체 이미지
            nvr_id: NVR ID (설정 정보 가져오기용)
            save_path: 저장 경로 (None이면 preview_{nvr_id}.png로 저장)
        """
        from PIL import Image, ImageDraw, ImageFont
        
        # numpy array를 PIL Image로 변환
        if image.shape[2] == 4:  # BGRA
            img = Image.fromarray(image[:, :, :3][:, :, ::-1])  # BGR to RGB
        else:
            img = Image.fromarray(image[:, :, ::-1])
        
        draw = ImageDraw.Draw(img)
        height, width = image.shape[:2]
        rows = GRID_LAYOUT["rows"]
        cols = GRID_LAYOUT["cols"]
        
        cell_height = height // rows
        cell_width = width // cols
        
        # 그리드 라인 색상
        grid_color = (0, 255, 0)  # 초록색
        text_color = (255, 255, 0)  # 노란색
        line_width = 3
        
        # 세로선 그리기
        for col in range(1, cols):
            x = col * cell_width
            draw.line([(x, 0), (x, height)], fill=grid_color, width=line_width)
        
        # 가로선 그리기
        for row in range(1, rows):
            y = row * cell_height
            draw.line([(0, y), (width, y)], fill=grid_color, width=line_width)
        
        # 외곽선 그리기
        draw.rectangle([(0, 0), (width-1, height-1)], outline=grid_color, width=line_width*2)
        
        # 채널 번호와 위치 정보 표시
        try:
            # 폰트 크기 자동 조정
            font_size = max(20, cell_height // 10)
            font = ImageFont.truetype("arial.ttf", font_size)
        except:
            font = ImageFont.load_default()
        
        nvr_config = CHANNEL_MAPPING.get(nvr_id, {})
        
        for row in range(rows):
            for col in range(cols):
                channel_num = row * cols + col + 1
                x_center = col * cell_width + cell_width // 2
                y_top = row * cell_height + 10
                
                # 채널 번호
                ch_text = f"CH {channel_num}"
                bbox = draw.textbbox((0, 0), ch_text, font=font)
                text_width = bbox[2] - bbox[0]
                draw.text((x_center - text_width // 2, y_top), ch_text, 
                         fill=text_color, font=font, stroke_width=2, stroke_fill=(0, 0, 0))
                
                # 위치 정보
                channel_info = nvr_config.get(channel_num, {})
                location = channel_info.get("location", "")
                if location:
                    loc_bbox = draw.textbbox((0, 0), location, font=font)
                    loc_width = loc_bbox[2] - loc_bbox[0]
                    draw.text((x_center - loc_width // 2, y_top + font_size + 5), 
                             location, fill=(255, 255, 255), font=font, 
                             stroke_width=2, stroke_fill=(0, 0, 0))
        
        # 상단에 NVR 정보 표시
        try:
            title_font = ImageFont.truetype("arial.ttf", font_size * 2)
        except:
            title_font = font
        
        nvr_name = MONITORS.get(nvr_id, {}).get("name", nvr_id)
        title = f"{nvr_id} - {nvr_name}"
        title_bbox = draw.textbbox((0, 0), title, font=title_font)
        title_width = title_bbox[2] - title_bbox[0]
        
        # 타이틀 배경
        padding = 20
        draw.rectangle([(width//2 - title_width//2 - padding, 0), 
                       (width//2 + title_width//2 + padding, font_size * 2 + padding)],
                      fill=(0, 0, 0, 200))
        draw.text((width//2 - title_width//2, padding//2), title, 
                 fill=(0, 255, 255), font=title_font, 
                 stroke_width=3, stroke_fill=(0, 0, 0))
        
        # 저장
        if save_path is None:
            save_path = f"preview_{nvr_id}.png"
        
        img.save(save_path)
        print(f"  미리보기 저장: {save_path}")
        return save_path


if __name__ == "__main__":
    # 테스트
    cap = ScreenCapture()
    print("=== 모니터 정보 ===")
    cap.get_monitor_info()
