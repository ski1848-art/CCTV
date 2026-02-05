"""
메인 실행 파일 - 캡처 + 감지 + 추적 통합
"""

import time
import threading
from datetime import datetime

from capture import ScreenCapture
from detector import PersonDetector
from tracker import AbsenceTracker
from config import DETECTION, MONITORS


class CCTVMonitor:
    def __init__(self):
        print("[INIT] CCTV 모니터링 시스템 초기화...")
        self.capture = ScreenCapture()
        self.detector = PersonDetector()
        self.tracker = AbsenceTracker()
        self.running = False
        self.interval = DETECTION["capture_interval"]
        print(f"[INIT] 캡처 주기: {self.interval}초")
        print(f"[INIT] 자리비움 기준: {DETECTION['absence_threshold']}초")
        print("[INIT] 초기화 완료!")
    
    def run_once(self):
        """한 번 실행 (캡처 → 감지 → 추적)"""
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] 캡처 시작...")
        
        try:
            # 1. 모든 NVR 캡처
            print(f"  [DEBUG] 캡처 진행 중...")
            all_channels = self.capture.capture_all_channels()
            print(f"  [DEBUG] 캡처 완료: {len(all_channels)}개 NVR")
            
            # 2. 각 NVR별 직원 감지 (OR 조건 그룹화)
            detection_results = {}
            for nvr_id, channels in all_channels.items():
                if not channels:
                    continue
                print(f"  [{nvr_id}] {len(channels)}개 채널 분석 중...")
                
                # 직원별 OR 조건 감지
                print(f"  [DEBUG] {nvr_id} 감지 시작...")
                employee_results = self.detector.detect_with_rois_grouped(channels, nvr_id)
                print(f"  [DEBUG] {nvr_id} 감지 완료: {len(employee_results)}명")
                detection_results[nvr_id] = employee_results
            
            # 3. 추적 처리
            print(f"  [DEBUG] 추적 처리 시작...")
            result = self.tracker.process_all_grouped(detection_results)
            print(f"  [DEBUG] 추적 처리 완료")
            
            # 4. 결과 출력
            self._print_summary(result)
            
            return result
        except Exception as e:
            print(f"  [ERROR] run_once 실패: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    def _print_summary(self, result):
        """결과 요약 출력"""
        print("\n[감지 결과]")
        for nvr_id, channels in result["results"].items():
            for channel, employees_list in channels.items():
                if isinstance(employees_list, list):
                    # 직원별 결과
                    for emp_result in employees_list:
                        status_emoji = "✓" if emp_result["status"] == "present" else "✗"
                        name = emp_result.get("employee_name", "?")
                        detected = emp_result.get("detected", False)
                        count = emp_result.get("count", 0)
                        roi_count = len(emp_result.get("rois", []))
                        print(f"  [{nvr_id} CH{channel}] {status_emoji} {name}: {emp_result['status']} (ROI {roi_count}개 중 감지됨, 사람 {count}명)")
        
        # 자리비움 종료 이벤트
        for event in result["events"]:
            mins = event["duration"] // 60
            name = event.get("employee_name", "")
            name_str = f" ({name})" if name else ""
            print(f"  [복귀] {event['nvr_id']} CH{event['channel']}{name_str} - {mins}분 자리비움 종료")
    
    def start(self):
        """모니터링 시작"""
        self.running = True
        print("\n" + "="*50)
        print("  CCTV 자리비움 모니터링 시작")
        print("  종료하려면 Ctrl+C")
        print("="*50)
        
        while self.running:
            try:
                self.run_once()
                time.sleep(self.interval)
            except KeyboardInterrupt:
                print("\n[STOP] 사용자 중단")
                break
            except Exception as e:
                print(f"[ERROR] {e}")
                time.sleep(5)
        
        self.running = False
        print("[STOP] 모니터링 종료")
    
    def stop(self):
        """모니터링 중지"""
        self.running = False


def run_with_web():
    """웹 서버와 함께 실행"""
    from web.app import app
    
    print("[INIT] 시스템 초기화 중...")
    monitor = CCTVMonitor()
    
    # YOLO 모델 워밍업 (첫 로딩 시간 단축)
    print("[INIT] AI 모델 워밍업...")
    try:
        import numpy as np
        dummy_img = np.zeros((100, 100, 3), dtype=np.uint8)
        monitor.detector.detect(dummy_img)
        print("[INIT] AI 모델 준비 완료!")
    except Exception as e:
        print(f"[WARN] 모델 워밍업 실패 (무시): {e}")
    
    # 웹 서버를 별도 스레드에서 실행
    def run_web_server():
        app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)
    
    web_thread = threading.Thread(target=run_web_server, daemon=True)
    web_thread.start()
    print("\n[WEB] 웹 대시보드: http://localhost:5000")
    
    # 모니터링을 메인 스레드에서 실행
    try:
        monitor.start()
    except KeyboardInterrupt:
        print("\n[STOP] 사용자 중단")
    finally:
        monitor.running = False


def test_capture():
    """캡처 테스트"""
    print("=== 캡처 테스트 ===")
    cap = ScreenCapture()
    
    print("\n모니터 정보:")
    cap.get_monitor_info()
    
    print("\n캡처 테스트 (NVR1)...")
    try:
        img = cap.capture_nvr("NVR1")
        print(f"  캡처 성공: {img.shape}")
        channels = cap.split_channels(img)
        print(f"  채널 분할: {len(channels)}개")
        for ch, ch_img in list(channels.items())[:3]:
            print(f"    CH{ch}: {ch_img.shape}")
    except Exception as e:
        print(f"  실패: {e}")


def test_detection():
    """감지 테스트"""
    print("\n=== 감지 테스트 ===")
    cap = ScreenCapture()
    det = PersonDetector()
    
    try:
        img = cap.capture_nvr("NVR1")
        channels = cap.split_channels(img)
        
        print("채널별 사람 감지:")
        for ch_num, ch_img in channels.items():
            result = det.detect(ch_img)
            status = "O" if result["detected"] else "X"
            print(f"  CH{ch_num:2d}: {status} ({result['count']}명)")
    except Exception as e:
        print(f"  실패: {e}")


def test_preview():
    """캡처 영역 미리보기 (그리드 표시)"""
    print("=== 캡처 영역 미리보기 ===")
    cap = ScreenCapture()
    
    print("\n모니터 정보:")
    cap.get_monitor_info()
    
    print("\n각 NVR 캡처 영역을 그리드와 함께 이미지로 저장합니다...")
    
    for nvr_id in MONITORS.keys():
        try:
            print(f"\n[{nvr_id}] 캡처 중...")
            img = cap.capture_nvr(nvr_id)
            print(f"  캡처 성공: {img.shape}")
            
            save_path = cap.draw_grid_preview(img, nvr_id)
            print(f"  ✓ 완료!")
            
        except Exception as e:
            print(f"  실패: {e}")
    
    print("\n미리보기 이미지를 확인하세요:")
    for nvr_id in MONITORS.keys():
        print(f"  - preview_{nvr_id}.png")
    print("\n캡스 뷰가드를 각 모니터에 전체화면으로 띄우고")
    print("채널 위치가 맞는지 확인하세요!")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        cmd = sys.argv[1]
        if cmd == "test":
            test_capture()
            test_detection()
        elif cmd == "web":
            run_with_web()
        elif cmd == "capture":
            test_capture()
        elif cmd == "detect":
            test_detection()
        elif cmd == "preview":
            test_preview()
        else:
            print(f"알 수 없는 명령: {cmd}")
            print("사용법: python main.py [test|web|capture|detect|preview]")
            print("  test    - 캡처 + 감지 테스트")
            print("  web     - 웹 대시보드와 함께 실행")
            print("  capture - 캡처만 테스트")
            print("  detect  - 감지만 테스트")
            print("  preview - 캡처 영역 미리보기 (그리드 표시)")
    else:
        # 기본: 웹과 함께 실행
        run_with_web()
