"""
============================================
CCTV 직원 자리 이탈 감지 시스템 - ROI 설정 도구
============================================
관리자가 최초 실행하여 카메라별 ROI(자리) 좌표를 설정하는 도구

사용 방법:
1. python setup_tool.py 실행
2. 메뉴에서 원하는 작업 선택
3. 카메라 RTSP 스트림에서 마우스로 ROI 영역 드래그
4. 설정 완료 후 main.py 실행

키보드 조작:
- SPACE 또는 ENTER: ROI 선택 확정
- C: 선택 취소/다시 그리기
- ESC: ROI 설정 종료
"""

import cv2
import sys
from typing import Optional, Tuple, List
import database as db
import logging

# ============================================
# 로깅 설정
# ============================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ============================================
# 유틸리티 함수
# ============================================
def clear_screen() -> None:
    """콘솔 화면을 지웁니다."""
    import os
    os.system('clear' if os.name != 'nt' else 'cls')


def print_header(title: str) -> None:
    """헤더를 출력합니다."""
    print("\n" + "=" * 50)
    print(f"  {title}")
    print("=" * 50)


def get_frame_from_rtsp(rtsp_url: str, timeout: int = 10) -> Optional[any]:
    """
    RTSP 스트림에서 단일 프레임을 캡처합니다.
    
    Args:
        rtsp_url: RTSP 스트림 URL
        timeout: 연결 타임아웃 (초)
    
    Returns:
        numpy.ndarray 또는 None: 캡처된 프레임
    """
    print(f"\n[INFO] RTSP 스트림 연결 중... ({rtsp_url})")
    
    # OpenCV VideoCapture 설정
    cap = cv2.VideoCapture(rtsp_url)
    
    # 버퍼 크기 최소화 (최신 프레임 획득)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    
    if not cap.isOpened():
        logger.error(f"RTSP 스트림 연결 실패: {rtsp_url}")
        print("[ERROR] RTSP 스트림에 연결할 수 없습니다.")
        print("        URL과 네트워크 연결을 확인해주세요.")
        return None
    
    # 프레임 읽기 (몇 프레임 스킵하여 최신 프레임 획득)
    for _ in range(5):
        ret, frame = cap.read()
    
    cap.release()
    
    if not ret or frame is None:
        logger.error("프레임 읽기 실패")
        print("[ERROR] 프레임을 읽을 수 없습니다.")
        return None
    
    print(f"[INFO] 프레임 캡처 성공 (해상도: {frame.shape[1]}x{frame.shape[0]})")
    return frame


def select_roi_interactive(frame, existing_rois: List[dict] = None) -> Optional[Tuple[int, int, int, int]]:
    """
    OpenCV를 사용하여 사용자가 ROI를 선택하도록 합니다.
    
    Args:
        frame: 원본 프레임
        existing_rois: 기존 ROI 목록 (화면에 표시용)
    
    Returns:
        Tuple[x1, y1, x2, y2] 또는 None: 선택된 ROI 좌표
    """
    # 기존 ROI를 프레임에 표시
    display_frame = frame.copy()
    
    if existing_rois:
        for roi in existing_rois:
            x1, y1, x2, y2 = roi['x1'], roi['y1'], roi['x2'], roi['y2']
            # 기존 ROI는 녹색으로 표시
            cv2.rectangle(display_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            # 직원 이름 또는 자리 이름 표시
            label = roi.get('user_name') or roi.get('seat_name') or f"자리 {roi['id']}"
            cv2.putText(display_frame, label, (x1, y1 - 10), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    
    # 안내 메시지 표시
    cv2.putText(display_frame, "Drag to select ROI / SPACE: Confirm / ESC: Cancel", 
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
    
    # ROI 선택 (selectROI 사용)
    window_name = "ROI Selection - SPACE: Confirm, ESC: Cancel"
    
    print("\n[안내] OpenCV 창에서 마우스로 ROI 영역을 드래그하세요.")
    print("       SPACE 또는 ENTER: 선택 확정")
    print("       C: 다시 선택")
    print("       ESC: 취소")
    
    # ROI 선택 실행
    roi = cv2.selectROI(window_name, display_frame, fromCenter=False, showCrosshair=True)
    cv2.destroyAllWindows()
    
    # ROI가 선택되지 않았거나 ESC로 취소된 경우
    x, y, w, h = roi
    if w == 0 or h == 0:
        print("[INFO] ROI 선택이 취소되었습니다.")
        return None
    
    # (x, y, w, h) -> (x1, y1, x2, y2) 변환
    x1, y1 = x, y
    x2, y2 = x + w, y + h
    
    print(f"[INFO] ROI 선택됨: ({x1}, {y1}) - ({x2}, {y2})")
    return (x1, y1, x2, y2)


# ============================================
# 메뉴 함수
# ============================================
def menu_add_camera() -> None:
    """카메라 추가 메뉴"""
    print_header("카메라 추가")
    
    print("\n[안내] Dahua/ADT Caps NVR RTSP URL 형식:")
    print("       rtsp://사용자:비밀번호@IP:554/cam/realmonitor?channel=채널번호&subtype=1")
    print("       (subtype=0: 메인스트림, subtype=1: 서브스트림)")
    
    name = input("\n카메라 이름 (예: 1층 사무실): ").strip()
    if not name:
        print("[ERROR] 카메라 이름을 입력해주세요.")
        return
    
    rtsp_url = input("RTSP URL: ").strip()
    if not rtsp_url:
        print("[ERROR] RTSP URL을 입력해주세요.")
        return
    
    # RTSP 연결 테스트
    print("\n[INFO] RTSP 연결 테스트 중...")
    frame = get_frame_from_rtsp(rtsp_url)
    
    if frame is None:
        confirm = input("\n연결 실패. 그래도 저장하시겠습니까? (y/n): ").strip().lower()
        if confirm != 'y':
            return
    
    # DB에 저장
    try:
        camera_id = db.add_camera(name, rtsp_url)
        print(f"\n[SUCCESS] 카메라가 추가되었습니다. (ID: {camera_id})")
    except Exception as e:
        print(f"[ERROR] 카메라 추가 실패: {e}")


def menu_add_user() -> None:
    """직원 추가 메뉴"""
    print_header("직원 추가")
    
    name = input("\n직원 이름: ").strip()
    if not name:
        print("[ERROR] 직원 이름을 입력해주세요.")
        return
    
    employee_id = input("사번 (선택, 엔터로 건너뛰기): ").strip() or None
    
    try:
        user_id = db.add_user(name, employee_id)
        print(f"\n[SUCCESS] 직원이 추가되었습니다. (ID: {user_id})")
    except Exception as e:
        print(f"[ERROR] 직원 추가 실패: {e}")


def menu_setup_roi() -> None:
    """ROI 설정 메뉴 (핵심 기능)"""
    print_header("ROI(자리) 설정")
    
    # 카메라 목록 조회
    cameras = db.get_all_cameras(active_only=False)
    if not cameras:
        print("\n[WARNING] 등록된 카메라가 없습니다.")
        print("          먼저 '1. 카메라 추가' 메뉴에서 카메라를 등록해주세요.")
        return
    
    # 카메라 목록 출력
    print("\n[등록된 카메라 목록]")
    for cam in cameras:
        seats = db.get_seats_by_camera(cam['id'])
        print(f"  {cam['id']}. {cam['name']} (ROI {len(seats)}개)")
    
    # 카메라 선택
    try:
        camera_id = int(input("\nROI를 설정할 카메라 ID: ").strip())
    except ValueError:
        print("[ERROR] 올바른 카메라 ID를 입력해주세요.")
        return
    
    camera = db.get_camera_by_id(camera_id)
    if not camera:
        print("[ERROR] 존재하지 않는 카메라 ID입니다.")
        return
    
    # RTSP에서 프레임 캡처
    frame = get_frame_from_rtsp(camera['rtsp_url'])
    if frame is None:
        return
    
    # 기존 ROI 조회
    existing_rois = db.get_seats_by_camera(camera_id)
    
    # ROI 설정 루프
    while True:
        print(f"\n현재 '{camera['name']}' 카메라의 ROI: {len(existing_rois)}개")
        
        # ROI 선택
        roi_coords = select_roi_interactive(frame, existing_rois)
        
        if roi_coords is None:
            break
        
        x1, y1, x2, y2 = roi_coords
        
        # 직원 배정 (선택)
        users = db.get_all_users()
        user_id = None
        seat_name = None
        
        if users:
            print("\n[직원 목록]")
            print("  0. 직원 배정 안함")
            for user in users:
                print(f"  {user['id']}. {user['name']}")
            
            try:
                selected = int(input("\n배정할 직원 ID (0: 배정 안함): ").strip())
                if selected > 0:
                    user_id = selected
            except ValueError:
                pass
        
        # 자리 이름 입력 (선택)
        seat_name = input("자리 이름 (선택, 엔터로 건너뛰기): ").strip() or None
        
        # DB에 저장
        try:
            seat_id = db.add_seat(
                camera_id=camera_id,
                x1=x1, y1=y1, x2=x2, y2=y2,
                user_id=user_id,
                seat_name=seat_name
            )
            print(f"\n[SUCCESS] ROI가 저장되었습니다. (ID: {seat_id})")
            
            # 목록 갱신
            existing_rois = db.get_seats_by_camera(camera_id)
            
        except Exception as e:
            print(f"[ERROR] ROI 저장 실패: {e}")
        
        # 추가 설정 여부
        more = input("\n같은 카메라에 ROI를 더 추가하시겠습니까? (y/n): ").strip().lower()
        if more != 'y':
            break


def menu_view_status() -> None:
    """현재 설정 상태 조회"""
    print_header("현재 설정 상태")
    
    # 카메라 목록
    cameras = db.get_all_cameras(active_only=False)
    print(f"\n[카메라] 총 {len(cameras)}개")
    for cam in cameras:
        status_icon = "✓" if cam['status'] == 'active' else "✗"
        print(f"  {status_icon} {cam['id']}. {cam['name']}")
    
    # 직원 목록
    users = db.get_all_users()
    print(f"\n[직원] 총 {len(users)}명")
    for user in users:
        print(f"  - {user['id']}. {user['name']} ({user['employee_id'] or 'N/A'})")
    
    # ROI 목록
    seats = db.get_all_seats()
    print(f"\n[ROI/자리] 총 {len(seats)}개")
    for seat in seats:
        user_info = f"→ {seat['user_name']}" if seat['user_name'] else "(미배정)"
        camera_info = seat.get('camera_name', f"카메라 {seat['camera_id']}")
        print(f"  - {seat['id']}. [{camera_info}] {seat.get('seat_name') or '이름없음'} {user_info}")
        print(f"       좌표: ({seat['x1']}, {seat['y1']}) - ({seat['x2']}, {seat['y2']})")


def menu_delete_roi() -> None:
    """ROI 삭제 메뉴"""
    print_header("ROI 삭제")
    
    seats = db.get_all_seats()
    if not seats:
        print("\n[WARNING] 등록된 ROI가 없습니다.")
        return
    
    print("\n[등록된 ROI 목록]")
    for seat in seats:
        camera_info = seat.get('camera_name', f"카메라 {seat['camera_id']}")
        print(f"  {seat['id']}. [{camera_info}] {seat.get('seat_name') or '이름없음'}")
    
    try:
        seat_id = int(input("\n삭제할 ROI ID: ").strip())
    except ValueError:
        print("[ERROR] 올바른 ROI ID를 입력해주세요.")
        return
    
    confirm = input(f"정말 ROI {seat_id}를 삭제하시겠습니까? (y/n): ").strip().lower()
    if confirm == 'y':
        try:
            db.delete_seat(seat_id)
            print(f"\n[SUCCESS] ROI {seat_id}가 삭제되었습니다.")
        except Exception as e:
            print(f"[ERROR] 삭제 실패: {e}")


def menu_test_camera() -> None:
    """카메라 연결 테스트"""
    print_header("카메라 연결 테스트")
    
    cameras = db.get_all_cameras(active_only=False)
    if not cameras:
        print("\n[WARNING] 등록된 카메라가 없습니다.")
        return
    
    print("\n[등록된 카메라 목록]")
    for cam in cameras:
        print(f"  {cam['id']}. {cam['name']}")
    
    try:
        camera_id = int(input("\n테스트할 카메라 ID: ").strip())
    except ValueError:
        print("[ERROR] 올바른 카메라 ID를 입력해주세요.")
        return
    
    camera = db.get_camera_by_id(camera_id)
    if not camera:
        print("[ERROR] 존재하지 않는 카메라 ID입니다.")
        return
    
    # RTSP에서 프레임 캡처
    frame = get_frame_from_rtsp(camera['rtsp_url'])
    if frame is None:
        return
    
    # 기존 ROI 표시
    existing_rois = db.get_seats_by_camera(camera_id)
    
    for roi in existing_rois:
        x1, y1, x2, y2 = roi['x1'], roi['y1'], roi['x2'], roi['y2']
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        label = roi.get('user_name') or roi.get('seat_name') or f"자리 {roi['id']}"
        cv2.putText(frame, label, (x1, y1 - 10), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
    
    # 프레임 표시
    window_name = f"Test: {camera['name']} - Press any key to close"
    cv2.imshow(window_name, frame)
    print("\n[INFO] 아무 키나 누르면 창이 닫힙니다.")
    cv2.waitKey(0)
    cv2.destroyAllWindows()


# ============================================
# 메인 메뉴
# ============================================
def main_menu() -> None:
    """메인 메뉴를 표시하고 사용자 입력을 처리합니다."""
    
    # DB 초기화
    db.init_db()
    
    while True:
        print_header("CCTV 자리 이탈 감지 시스템 - 설정 도구")
        
        print("\n[메뉴]")
        print("  1. 카메라 추가")
        print("  2. 직원 추가")
        print("  3. ROI(자리) 설정  ★ 핵심 기능")
        print("  4. 현재 설정 상태 보기")
        print("  5. ROI 삭제")
        print("  6. 카메라 연결 테스트")
        print("  0. 종료")
        
        choice = input("\n선택: ").strip()
        
        if choice == '1':
            menu_add_camera()
        elif choice == '2':
            menu_add_user()
        elif choice == '3':
            menu_setup_roi()
        elif choice == '4':
            menu_view_status()
        elif choice == '5':
            menu_delete_roi()
        elif choice == '6':
            menu_test_camera()
        elif choice == '0':
            print("\n[INFO] 설정 도구를 종료합니다.")
            print("       main.py를 실행하여 모니터링을 시작하세요.")
            break
        else:
            print("\n[ERROR] 올바른 메뉴 번호를 입력해주세요.")
        
        input("\n[Enter를 눌러 계속...]")


# ============================================
# 메인 실행
# ============================================
if __name__ == "__main__":
    try:
        main_menu()
    except KeyboardInterrupt:
        print("\n\n[INFO] 사용자에 의해 종료되었습니다.")
        sys.exit(0)
