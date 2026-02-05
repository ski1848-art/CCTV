"""
============================================
CCTV 직원 자리 이탈 감지 시스템 - YOLO 분석 모듈
============================================
YOLOv8 모델을 사용한 사람 감지 및 ROI 기반 재석/부재 판단

주요 기능:
- YOLOv8n 모델 싱글톤 로드 (메모리 효율)
- 프레임에서 사람(Person) 클래스만 감지
- ROI와 감지된 BBox의 IoU 계산
- 재석/부재 상태 판단
"""

import numpy as np
from typing import List, Dict, Tuple, Optional, Any
import logging
import threading

# ============================================
# 상수 정의
# ============================================
PERSON_CLASS_ID = 0          # YOLO 클래스 ID (0 = person)
DEFAULT_CONF_THRESHOLD = 0.5  # 기본 신뢰도 임계값
IOU_THRESHOLD = 0.1          # 재석 판단 IoU 임계값

# 로거 설정
logger = logging.getLogger(__name__)


# ============================================
# YOLO 모델 싱글톤 관리
# ============================================
class YOLOModelManager:
    """
    YOLOv8 모델을 싱글톤으로 관리하는 클래스.
    30개 스레드에서 동시에 사용해도 모델은 1번만 로드됩니다.
    """
    _instance = None
    _model = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def get_model(self):
        """
        YOLO 모델을 반환합니다. 최초 호출 시에만 로드합니다.
        
        Returns:
            YOLO 모델 객체
        """
        if self._model is None:
            with self._lock:
                if self._model is None:
                    self._load_model()
        return self._model
    
    def _load_model(self):
        """YOLOv8n 모델을 로드합니다."""
        try:
            from ultralytics import YOLO
            
            logger.info("YOLOv8n 모델 로딩 시작...")
            # yolov8n.pt (Nano 버전) - 가장 가벼운 모델
            # 최초 실행 시 자동 다운로드됨
            self._model = YOLO("yolov8n.pt")
            logger.info("YOLOv8n 모델 로딩 완료")
            
        except ImportError:
            logger.error("ultralytics 패키지가 설치되지 않았습니다.")
            logger.error("pip install ultralytics 명령으로 설치해주세요.")
            raise
        except Exception as e:
            logger.error(f"모델 로딩 실패: {e}")
            raise


# 전역 모델 매니저 인스턴스
_model_manager = YOLOModelManager()


def load_model():
    """
    YOLO 모델을 로드하고 반환합니다.
    싱글톤 패턴으로 전체 프로그램에서 1회만 로드됩니다.
    
    Returns:
        YOLO 모델 객체
    """
    return _model_manager.get_model()


# ============================================
# 사람 감지 함수
# ============================================
def detect_persons(
    frame: np.ndarray,
    conf_threshold: float = DEFAULT_CONF_THRESHOLD
) -> List[Dict[str, Any]]:
    """
    프레임에서 사람을 감지합니다.
    
    Args:
        frame: OpenCV 프레임 (numpy array, BGR 형식)
        conf_threshold: 신뢰도 임계값 (기본 0.5)
    
    Returns:
        List[Dict]: 감지된 사람 목록
        각 항목: {
            'bbox': (x1, y1, x2, y2),  # 바운딩 박스 좌표
            'confidence': float,        # 신뢰도
            'class_id': int             # 클래스 ID (항상 0)
        }
    """
    model = load_model()
    
    try:
        # YOLO 추론 실행
        # verbose=False: 콘솔 출력 억제
        # classes=[0]: Person 클래스만 감지
        results = model(frame, verbose=False, classes=[PERSON_CLASS_ID])
        
        persons = []
        
        for result in results:
            boxes = result.boxes
            
            if boxes is None:
                continue
            
            for box in boxes:
                # 신뢰도 확인
                conf = float(box.conf[0])
                if conf < conf_threshold:
                    continue
                
                # 바운딩 박스 좌표 추출 (x1, y1, x2, y2)
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                
                persons.append({
                    'bbox': (int(x1), int(y1), int(x2), int(y2)),
                    'confidence': conf,
                    'class_id': PERSON_CLASS_ID
                })
        
        logger.debug(f"감지된 사람 수: {len(persons)}")
        return persons
        
    except Exception as e:
        logger.error(f"YOLO 추론 실패: {e}")
        return []


# ============================================
# IoU 계산 함수
# ============================================
def calculate_iou(
    box1: Tuple[int, int, int, int],
    box2: Tuple[int, int, int, int]
) -> float:
    """
    두 박스의 IoU(Intersection over Union)를 계산합니다.
    
    IoU = (교집합 넓이) / (합집합 넓이)
    
    Args:
        box1: (x1, y1, x2, y2) 형식의 첫 번째 박스
        box2: (x1, y1, x2, y2) 형식의 두 번째 박스
    
    Returns:
        float: IoU 값 (0.0 ~ 1.0)
    """
    # 박스 좌표 추출
    x1_1, y1_1, x2_1, y2_1 = box1
    x1_2, y1_2, x2_2, y2_2 = box2
    
    # 교집합 영역 계산
    inter_x1 = max(x1_1, x1_2)
    inter_y1 = max(y1_1, y1_2)
    inter_x2 = min(x2_1, x2_2)
    inter_y2 = min(y2_1, y2_2)
    
    # 교집합 넓이 (음수면 겹치지 않음)
    inter_width = max(0, inter_x2 - inter_x1)
    inter_height = max(0, inter_y2 - inter_y1)
    inter_area = inter_width * inter_height
    
    # 각 박스의 넓이
    area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
    area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
    
    # 합집합 넓이
    union_area = area1 + area2 - inter_area
    
    # IoU 계산 (0으로 나누기 방지)
    if union_area <= 0:
        return 0.0
    
    return inter_area / union_area


def calculate_overlap_ratio(
    person_box: Tuple[int, int, int, int],
    roi_box: Tuple[int, int, int, int]
) -> float:
    """
    사람 박스가 ROI 내에 얼마나 포함되어 있는지 계산합니다.
    
    이 방식은 IoU보다 더 관대한 판정을 제공합니다.
    사람이 ROI 안에 부분적으로만 있어도 감지됩니다.
    
    Args:
        person_box: 감지된 사람 바운딩 박스 (x1, y1, x2, y2)
        roi_box: ROI 좌표 (x1, y1, x2, y2)
    
    Returns:
        float: 겹침 비율 (0.0 ~ 1.0)
               사람 박스 중 ROI와 겹치는 비율
    """
    x1_p, y1_p, x2_p, y2_p = person_box
    x1_r, y1_r, x2_r, y2_r = roi_box
    
    # 교집합 영역 계산
    inter_x1 = max(x1_p, x1_r)
    inter_y1 = max(y1_p, y1_r)
    inter_x2 = min(x2_p, x2_r)
    inter_y2 = min(y2_p, y2_r)
    
    # 교집합 넓이
    inter_width = max(0, inter_x2 - inter_x1)
    inter_height = max(0, inter_y2 - inter_y1)
    inter_area = inter_width * inter_height
    
    # 사람 박스 넓이
    person_area = (x2_p - x1_p) * (y2_p - y1_p)
    
    if person_area <= 0:
        return 0.0
    
    return inter_area / person_area


# ============================================
# 재석/부재 판단 함수
# ============================================
def check_presence(
    person_boxes: List[Dict[str, Any]],
    roi_list: List[Dict[str, Any]],
    iou_threshold: float = IOU_THRESHOLD
) -> Dict[int, bool]:
    """
    각 ROI에 대해 재석/부재 상태를 판단합니다.
    
    판단 기준:
    - ROI와 감지된 사람 BBox의 IoU가 threshold 이상이면 "재석"
    - ROI 내에 1명 이상 감지되면 "재석" (오탐 방지)
    - 아무도 감지되지 않으면 "부재"
    
    Args:
        person_boxes: detect_persons()의 반환값 (감지된 사람 목록)
        roi_list: ROI 정보 리스트 (seats 테이블 조회 결과)
                  각 항목: {'id': int, 'x1': int, 'y1': int, 'x2': int, 'y2': int, ...}
        iou_threshold: 재석 판단 IoU 임계값 (기본 0.1)
    
    Returns:
        Dict[int, bool]: {seat_id: is_present} 형태
                         True = 재석, False = 부재
    """
    presence_status = {}
    
    for roi in roi_list:
        seat_id = roi['id']
        roi_box = (roi['x1'], roi['y1'], roi['x2'], roi['y2'])
        
        is_present = False
        
        # 각 감지된 사람에 대해 ROI와의 겹침 확인
        for person in person_boxes:
            person_box = person['bbox']
            
            # IoU 계산
            iou = calculate_iou(person_box, roi_box)
            
            # 추가로 겹침 비율도 계산 (더 관대한 판정)
            overlap = calculate_overlap_ratio(person_box, roi_box)
            
            # IoU 또는 겹침 비율이 임계값 이상이면 재석
            if iou >= iou_threshold or overlap >= 0.3:
                is_present = True
                logger.debug(f"ROI {seat_id}: 재석 (IoU={iou:.2f}, Overlap={overlap:.2f})")
                break
        
        presence_status[seat_id] = is_present
    
    return presence_status


def analyze_frame(
    frame: np.ndarray,
    roi_list: List[Dict[str, Any]],
    conf_threshold: float = DEFAULT_CONF_THRESHOLD,
    iou_threshold: float = IOU_THRESHOLD
) -> Tuple[Dict[int, bool], List[Dict[str, Any]]]:
    """
    프레임을 분석하여 각 ROI의 재석/부재 상태를 반환합니다.
    
    이 함수는 detect_persons()와 check_presence()를 결합한 편의 함수입니다.
    
    Args:
        frame: OpenCV 프레임 (numpy array, BGR 형식)
        roi_list: ROI 정보 리스트
        conf_threshold: 사람 감지 신뢰도 임계값
        iou_threshold: 재석 판단 IoU 임계값
    
    Returns:
        Tuple[Dict[int, bool], List[Dict]]:
            - 첫 번째: {seat_id: is_present} 재석 상태
            - 두 번째: 감지된 사람 목록 (디버깅/시각화용)
    """
    # 사람 감지
    persons = detect_persons(frame, conf_threshold)
    
    # 재석/부재 판단
    presence = check_presence(persons, roi_list, iou_threshold)
    
    return presence, persons


# ============================================
# 시각화 함수 (디버깅용)
# ============================================
def draw_detection_result(
    frame: np.ndarray,
    persons: List[Dict[str, Any]],
    roi_list: List[Dict[str, Any]],
    presence_status: Dict[int, bool]
) -> np.ndarray:
    """
    프레임에 감지 결과를 시각화합니다.
    
    - 감지된 사람: 파란색 박스
    - 재석 ROI: 녹색 박스
    - 부재 ROI: 빨간색 박스
    
    Args:
        frame: 원본 프레임
        persons: 감지된 사람 목록
        roi_list: ROI 정보 리스트
        presence_status: 재석 상태 딕셔너리
    
    Returns:
        numpy.ndarray: 시각화된 프레임
    """
    import cv2
    
    result = frame.copy()
    
    # 감지된 사람 그리기 (파란색)
    for person in persons:
        x1, y1, x2, y2 = person['bbox']
        conf = person['confidence']
        cv2.rectangle(result, (x1, y1), (x2, y2), (255, 0, 0), 2)
        cv2.putText(result, f"Person {conf:.2f}", (x1, y1 - 5),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)
    
    # ROI 그리기
    for roi in roi_list:
        seat_id = roi['id']
        x1, y1, x2, y2 = roi['x1'], roi['y1'], roi['x2'], roi['y2']
        is_present = presence_status.get(seat_id, False)
        
        # 재석: 녹색, 부재: 빨간색
        color = (0, 255, 0) if is_present else (0, 0, 255)
        status_text = "Present" if is_present else "Absent"
        
        cv2.rectangle(result, (x1, y1), (x2, y2), color, 2)
        
        # 라벨 표시
        label = roi.get('user_name') or roi.get('seat_name') or f"Seat {seat_id}"
        cv2.putText(result, f"{label}: {status_text}", (x1, y1 - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    
    return result


# ============================================
# 테스트 코드
# ============================================
if __name__ == "__main__":
    import cv2
    
    # 로깅 설정
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("=" * 50)
    print("  YOLO 분석 모듈 테스트")
    print("=" * 50)
    
    # 모델 로드 테스트
    print("\n[1] 모델 로드 테스트...")
    model = load_model()
    print(f"    모델 로드 성공: {type(model)}")
    
    # 샘플 이미지로 테스트 (웹캠 또는 이미지 파일)
    print("\n[2] 웹캠 테스트 (ESC로 종료)...")
    
    cap = cv2.VideoCapture(0)  # 웹캠
    if not cap.isOpened():
        print("    웹캠 연결 실패. 테스트 건너뜀.")
    else:
        # 테스트용 가상 ROI (화면 중앙)
        ret, frame = cap.read()
        if ret:
            h, w = frame.shape[:2]
            test_roi = [{
                'id': 1,
                'x1': w // 4,
                'y1': h // 4,
                'x2': 3 * w // 4,
                'y2': 3 * h // 4,
                'seat_name': 'Test ROI'
            }]
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # 분석
                presence, persons = analyze_frame(frame, test_roi)
                
                # 시각화
                result = draw_detection_result(frame, persons, test_roi, presence)
                
                # 상태 표시
                status = "재석" if presence.get(1, False) else "부재"
                cv2.putText(result, f"Status: {status} | Persons: {len(persons)}", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
                
                cv2.imshow("YOLO Test", result)
                
                if cv2.waitKey(1) & 0xFF == 27:  # ESC
                    break
        
        cap.release()
        cv2.destroyAllWindows()
    
    print("\n테스트 완료!")
