"""
사람 감지 모듈 - YOLOv8 기반
"""

import numpy as np
from ultralytics import YOLO
from config import DETECTION, CHANNEL_MAPPING
from database import AttendanceDB


class PersonDetector:
    def __init__(self, model_path: str = "yolov8n.pt"):
        self.model = YOLO(model_path)
        self.confidence = DETECTION["confidence_threshold"]
        # COCO 데이터셋에서 person class = 0
        self.person_class = 0
        # DB 연결 (ROI 정보)
        self.db = AttendanceDB()
    
    def _get_confidence_by_roi_size(self, roi: tuple) -> float:
        """
        ROI 크기에 따라 자동으로 신뢰도 결정
        - 작은 ROI: 낮은 신뢰도 (감지율 높임)
        - 큰 ROI: 높은 신뢰도 (오탐 방지)
        """
        if roi is None:
            return self.confidence
        
        x1, y1, x2, y2 = roi
        width = x2 - x1
        height = y2 - y1
        size = max(width, height)  # 긴 쪽 기준
        
        if size < 70:
            return 0.10  # 매우 작은 ROI
        elif size < 100:
            return 0.15  # 작은 ROI
        elif size < 140:
            return 0.25  # 중간 ROI
        elif size < 180:
            return 0.35  # 큰 ROI
        else:
            return 0.45  # 매우 큰 ROI
    
    def detect(self, image: np.ndarray, roi: tuple = None, auto_confidence: bool = True) -> dict:
        """
        이미지에서 사람 감지
        Args:
            image: 전체 이미지
            roi: (x1, y1, x2, y2) ROI 영역, None이면 전체 검사
            auto_confidence: True면 ROI 크기에 따라 자동 신뢰도 적용
        Returns: {
            "detected": bool,
            "count": int,
            "boxes": list of [x1, y1, x2, y2, confidence]
        }
        """
        # ROI 크기 기반 자동 신뢰도
        if auto_confidence and roi:
            conf = self._get_confidence_by_roi_size(roi)
        else:
            conf = self.confidence
        
        # BGR to RGB (mss는 BGRA로 캡처)
        if image.shape[2] == 4:
            image = image[:, :, :3]
        
        # ROI가 지정되면 해당 영역만 잘라냄
        detect_image = image
        offset_x, offset_y = 0, 0
        
        if roi:
            x1, y1, x2, y2 = roi
            # 범위 체크
            h, w = image.shape[:2]
            x1 = max(0, min(x1, w))
            y1 = max(0, min(y1, h))
            x2 = max(0, min(x2, w))
            y2 = max(0, min(y2, h))
            
            if x2 > x1 and y2 > y1:
                detect_image = image[y1:y2, x1:x2]
                offset_x, offset_y = x1, y1
        
        results = self.model(detect_image, verbose=False, conf=conf)
        
        persons = []
        for result in results:
            boxes = result.boxes
            for box in boxes:
                cls = int(box.cls[0])
                if cls == self.person_class:
                    conf = float(box.conf[0])
                    xyxy = box.xyxy[0].tolist()
                    # ROI 오프셋 보정
                    xyxy[0] += offset_x
                    xyxy[1] += offset_y
                    xyxy[2] += offset_x
                    xyxy[3] += offset_y
                    persons.append(xyxy + [conf])
        
        return {
            "detected": len(persons) > 0,
            "count": len(persons),
            "boxes": persons
        }
    
    def detect_with_rois_grouped(self, all_channels: dict, nvr_id: str) -> dict:
        """
        같은 직원의 여러 ROI를 OR 조건으로 처리
        all_channels: {1: image1, 2: image2, ...}
        
        Returns: {
            channel_num: {
                "total_detected": bool,
                "total_count": int,
                "rois": [{"name": "이즈강", "detected": bool, ...}]
            }
        }
        """
        # 1. 모든 채널의 직원 정보 조회
        all_employee_rois = self.db.get_all_employee_rois()
        
        # 2. 직원명별로 그룹화
        from collections import defaultdict
        employee_groups = defaultdict(list)
        
        for roi in all_employee_rois:
            if roi["nvr_id"] == nvr_id and roi["channel"] in all_channels:
                employee_groups[roi["name"]].append(roi)
        
        # 3. 각 직원별로 OR 조건 감지
        employee_results = {}
        
        for name, rois in employee_groups.items():
            detected_any = False
            total_count = 0
            roi_details = []
            
            for roi in rois:
                channel = roi["channel"]
                image = all_channels[channel]
                box = roi["box"]
                
                result = self.detect(image, roi=box)
                
                print(f"    [ROI 감지] {name} (CH{channel}): 사람 {result['count']}명, 감지={result['detected']}, 영역={box}")
                
                # 디버그 이미지 저장
                try:
                    import cv2
                    x1, y1, x2, y2 = box
                    roi_img = image[y1:y2, x1:x2]
                    if roi_img.size > 0:
                        debug_path = f"debug_roi_{nvr_id}_CH{channel}_{name}.jpg"
                        cv2.imwrite(debug_path, roi_img)
                except:
                    pass
                
                roi_details.append({
                    "channel": channel,
                    "detected": result["detected"],
                    "count": result["count"],
                    "box": box
                })
                
                # OR 조건: 하나라도 감지되면 True
                if result["detected"]:
                    detected_any = True
                    total_count += result["count"]
            
            employee_results[name] = {
                "detected": detected_any,
                "count": total_count,
                "rois": roi_details,
                "main_channel": rois[0]["channel"]  # 첫 번째 채널을 메인으로
            }
        
        return employee_results
    
    def detect_with_rois(self, image: np.ndarray, nvr_id: str, channel: int) -> dict:
        """
        ROI 설정에 따라 채널 이미지 감지
        ROI가 설정되어 있으면 각 ROI별로 감지, 없으면 전체 감지
        
        DB에서 ROI 정보를 읽어옴 (우선순위 1)
        DB에 없으면 config.py에서 읽음 (우선순위 2)
        
        Returns: {
            "total_detected": bool,  # 전체적으로 감지 여부
            "total_count": int,      # 전체 감지된 사람 수
            "rois": [                # ROI별 결과
                {
                    "name": "김철수",
                    "detected": bool,
                    "count": int,
                    "box": (x1, y1, x2, y2)
                }
            ]
        }
        """
        # 1. DB에서 ROI 읽기 (우선)
        rois = []
        try:
            db_employees = self.db.get_employees_by_channel(nvr_id, channel)
            if db_employees:
                rois = db_employees
        except Exception as e:
            print(f"[WARN] DB에서 ROI 읽기 실패: {e}, config.py 사용")
        
        # 2. DB에 없으면 config.py에서 읽기 (fallback)
        if not rois:
            channel_config = CHANNEL_MAPPING.get(nvr_id, {}).get(channel, {})
            rois = channel_config.get("rois", [])
        
        if not rois:
            # ROI 설정 없으면 전체 감지
            result = self.detect(image)
            return {
                "total_detected": result["detected"],
                "total_count": result["count"],
                "rois": []
            }
        
        # ROI별 감지
        roi_results = []
        total_count = 0
        
        for i, roi_info in enumerate(rois):
            name = roi_info["name"]
            box = roi_info["box"]
            
            result = self.detect(image, roi=box)
            
            # 디버그 출력
            print(f"    [ROI 감지] {name}: 사람 {result['count']}명, 감지={result['detected']}, 영역={box}")
            
            # 디버그: ROI 이미지 저장 (처음 10개만)
            if i < 10:
                try:
                    import cv2
                    x1, y1, x2, y2 = box
                    roi_img = image[y1:y2, x1:x2]
                    if roi_img.size > 0:
                        debug_path = f"debug_roi_{nvr_id}_CH{channel}_{name}.jpg"
                        cv2.imwrite(debug_path, roi_img)
                        print(f"      → 디버그 이미지 저장: {debug_path}")
                except Exception as e:
                    print(f"      → 디버그 이미지 저장 실패: {e}")
            
            roi_results.append({
                "name": name,
                "detected": result["detected"],
                "count": result["count"],
                "box": box
            })
            total_count += result["count"]
        
        return {
            "total_detected": total_count > 0,
            "total_count": total_count,
            "rois": roi_results
        }
    
    def detect_batch(self, channels: dict, nvr_id: str = None) -> dict:
        """여러 채널 일괄 감지"""
        results = {}
        for channel_num, image in channels.items():
            if nvr_id:
                results[channel_num] = self.detect_with_rois(image, nvr_id, channel_num)
            else:
                # 기존 방식 (하위 호환)
                basic_result = self.detect(image)
                results[channel_num] = {
                    "total_detected": basic_result["detected"],
                    "total_count": basic_result["count"],
                    "rois": []
                }
        return results


if __name__ == "__main__":
    # 테스트
    detector = PersonDetector()
    print("PersonDetector 초기화 완료")
