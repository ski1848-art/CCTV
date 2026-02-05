"""
============================================
CCTV 직원 자리 이탈 감지 시스템 - 메인 실행 파일
============================================
30개 카메라 채널을 멀티스레드로 동시 모니터링

핵심 기능:
- 30채널 병렬 처리 (threading)
- 1 FPS 강제 제한 (CPU 부하 최소화)
- RTSP 끊김 시 무한 재접속 (Auto-reconnect)
- 운영시간(09:30~18:30) 체크
- 점심시간(11:45~12:45) 부재 판정 제외
- 3분(180초) 연속 부재 시 DB 로그 기록

실행 방법:
    python main.py

종료 방법:
    Ctrl+C (SIGINT)
"""

import cv2
import time
import threading
import signal
import sys
import os
from datetime import datetime, time as dt_time
from typing import Dict, List, Optional, Any
import logging
from logging.handlers import TimedRotatingFileHandler

import database as db
import analyzer

# ============================================
# 상수 정의
# ============================================
# 시간 설정
WORK_START_TIME = dt_time(9, 30)    # 운영 시작: 09:30
WORK_END_TIME = dt_time(18, 30)     # 운영 종료: 18:30
LUNCH_START_TIME = dt_time(11, 45)  # 점심 시작: 11:45
LUNCH_END_TIME = dt_time(12, 45)    # 점심 종료: 12:45

# 감지 설정
ABSENCE_THRESHOLD_SEC = 180         # 이탈 판정 기준: 3분 (180초)
FRAME_INTERVAL_SEC = 1.0            # 프레임 간격: 1초 (1 FPS)
RECONNECT_INTERVAL_SEC = 5          # 재접속 간격: 5초

# 스레드 설정
MAX_CAMERAS = 30                    # 최대 카메라 수

# ============================================
# 로깅 설정
# ============================================
def setup_logging() -> logging.Logger:
    """
    로깅을 설정합니다.
    - 콘솔: INFO 레벨
    - 파일: DEBUG 레벨, 일별 로테이션
    
    Returns:
        logging.Logger: 설정된 로거
    """
    # logs 폴더 생성
    log_dir = "logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # 루트 로거 설정
    logger = logging.getLogger()
    logger.setLevel(logging.DEBUG)
    
    # 포맷터
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - [%(threadName)s] %(message)s'
    )
    
    # 콘솔 핸들러 (INFO 레벨)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # 파일 핸들러 (DEBUG 레벨, 일별 로테이션)
    log_file = os.path.join(log_dir, "cctv_monitor.log")
    file_handler = TimedRotatingFileHandler(
        log_file,
        when='midnight',
        interval=1,
        backupCount=30,  # 30일 보관
        encoding='utf-8'
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    return logging.getLogger(__name__)


# 로거 초기화
logger = setup_logging()


# ============================================
# 시간 체크 함수
# ============================================
def is_work_time() -> bool:
    """
    현재 시각이 운영시간(09:30~18:30) 내인지 확인합니다.
    
    Returns:
        bool: 운영시간이면 True
    """
    now = datetime.now().time()
    return WORK_START_TIME <= now <= WORK_END_TIME


def is_lunch_time() -> bool:
    """
    현재 시각이 점심시간(11:45~12:45) 내인지 확인합니다.
    
    Returns:
        bool: 점심시간이면 True
    """
    now = datetime.now().time()
    return LUNCH_START_TIME <= now <= LUNCH_END_TIME


def time_until_work_start() -> float:
    """
    운영 시작까지 남은 시간(초)을 반환합니다.
    이미 운영시간이거나 운영시간이 지났으면 0을 반환합니다.
    
    Returns:
        float: 남은 시간 (초)
    """
    now = datetime.now()
    today_start = datetime.combine(now.date(), WORK_START_TIME)
    
    if now.time() < WORK_START_TIME:
        return (today_start - now).total_seconds()
    return 0


# ============================================
# 카메라 모니터 클래스
# ============================================
class CameraMonitor(threading.Thread):
    """
    개별 카메라를 모니터링하는 스레드 클래스.
    
    각 카메라에 대해:
    1. RTSP 연결 (실패 시 무한 재시도)
    2. 1초 간격으로 프레임 읽기
    3. YOLO로 사람 감지
    4. ROI별 재석/부재 판정
    5. 3분 연속 부재 시 DB 로그 저장
    """
    
    def __init__(self, camera_id: int, camera_name: str, rtsp_url: str):
        """
        카메라 모니터를 초기화합니다.
        
        Args:
            camera_id: 카메라 ID
            camera_name: 카메라 이름
            rtsp_url: RTSP 스트림 URL
        """
        super().__init__(name=f"Camera-{camera_id}")
        self.camera_id = camera_id
        self.camera_name = camera_name
        self.rtsp_url = rtsp_url
        
        # 상태 관리
        self._stop_event = threading.Event()
        self._cap: Optional[cv2.VideoCapture] = None
        
        # ROI 목록 (DB에서 로드)
        self.roi_list: List[Dict[str, Any]] = []
        
        # 부재 타이머: {seat_id: absence_start_time}
        self._absence_timers: Dict[int, Optional[datetime]] = {}
        
        # 이탈 로그 ID: {seat_id: log_id} (종료 시간 업데이트용)
        self._active_logs: Dict[int, Optional[int]] = {}
    
    def stop(self) -> None:
        """스레드 종료를 요청합니다."""
        self._stop_event.set()
    
    def _connect_rtsp(self) -> bool:
        """
        RTSP 스트림에 연결합니다.
        
        Returns:
            bool: 연결 성공 여부
        """
        try:
            # 기존 연결 해제
            if self._cap is not None:
                self._cap.release()
            
            # 새 연결 생성
            self._cap = cv2.VideoCapture(self.rtsp_url)
            
            # 버퍼 크기 최소화 (최신 프레임 획득)
            self._cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            
            # 타임아웃 설정 (OpenCV 4.x 이상)
            # 연결/읽기 타임아웃: 10초
            self._cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 10000)
            self._cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 10000)
            
            if self._cap.isOpened():
                logger.info(f"[{self.camera_name}] RTSP 연결 성공")
                return True
            else:
                logger.warning(f"[{self.camera_name}] RTSP 연결 실패")
                return False
                
        except Exception as e:
            logger.error(f"[{self.camera_name}] RTSP 연결 오류: {e}")
            return False
    
    def _load_roi_list(self) -> None:
        """DB에서 ROI 목록을 로드합니다."""
        try:
            self.roi_list = db.get_seats_by_camera(self.camera_id)
            logger.info(f"[{self.camera_name}] ROI {len(self.roi_list)}개 로드")
            
            # 부재 타이머 초기화
            for roi in self.roi_list:
                self._absence_timers[roi['id']] = None
                self._active_logs[roi['id']] = None
                
        except Exception as e:
            logger.error(f"[{self.camera_name}] ROI 로드 실패: {e}")
            self.roi_list = []
    
    def _process_frame(self, frame) -> None:
        """
        프레임을 처리하여 재석/부재를 판단합니다.
        
        Args:
            frame: OpenCV 프레임
        """
        if not self.roi_list:
            return
        
        try:
            # YOLO 분석
            presence_status, _ = analyzer.analyze_frame(frame, self.roi_list)
            
            now = datetime.now()
            is_lunch = is_lunch_time()
            
            for roi in self.roi_list:
                seat_id = roi['id']
                is_present = presence_status.get(seat_id, False)
                
                # 점심시간에는 부재 타이머 동작하지 않음
                if is_lunch:
                    # 점심시간 진입 시 타이머 일시정지 (리셋하지 않음)
                    continue
                
                if is_present:
                    # 재석: 부재 타이머 리셋
                    if self._absence_timers[seat_id] is not None:
                        # 이전에 부재였다가 복귀한 경우
                        logger.info(f"[{self.camera_name}] 자리 {seat_id}: 복귀")
                        
                        # 활성 로그가 있으면 종료 시간 업데이트
                        if self._active_logs[seat_id] is not None:
                            absence_start = self._absence_timers[seat_id]
                            duration = int((now - absence_start).total_seconds())
                            try:
                                db.update_absence_log_end(
                                    self._active_logs[seat_id],
                                    now,
                                    duration
                                )
                            except Exception as e:
                                logger.error(f"로그 종료 업데이트 실패: {e}")
                            self._active_logs[seat_id] = None
                        
                        self._absence_timers[seat_id] = None
                else:
                    # 부재
                    if self._absence_timers[seat_id] is None:
                        # 부재 시작
                        self._absence_timers[seat_id] = now
                        logger.debug(f"[{self.camera_name}] 자리 {seat_id}: 부재 시작")
                    else:
                        # 부재 지속 시간 계산
                        absence_start = self._absence_timers[seat_id]
                        absence_duration = (now - absence_start).total_seconds()
                        
                        # 3분(180초) 이상 부재 시 로그 저장 (최초 1회)
                        if absence_duration >= ABSENCE_THRESHOLD_SEC:
                            if self._active_logs[seat_id] is None:
                                # 이탈 로그 저장
                                try:
                                    log_id = db.insert_absence_log(
                                        seat_id=seat_id,
                                        start_time=absence_start,
                                        duration_sec=int(absence_duration)
                                    )
                                    self._active_logs[seat_id] = log_id
                                    
                                    user_name = roi.get('user_name') or f"자리 {seat_id}"
                                    logger.warning(
                                        f"[{self.camera_name}] {user_name}: "
                                        f"3분 이상 이탈 감지! (시작: {absence_start.strftime('%H:%M:%S')})"
                                    )
                                except Exception as e:
                                    logger.error(f"이탈 로그 저장 실패: {e}")
                            else:
                                # 이미 로그가 저장된 경우, 주기적으로 지속 시간 업데이트
                                if int(absence_duration) % 60 == 0:  # 1분마다
                                    try:
                                        db.update_absence_log_end(
                                            self._active_logs[seat_id],
                                            now,
                                            int(absence_duration)
                                        )
                                    except Exception as e:
                                        logger.error(f"로그 업데이트 실패: {e}")
                        
        except Exception as e:
            logger.error(f"[{self.camera_name}] 프레임 처리 오류: {e}")
    
    def run(self) -> None:
        """스레드 메인 루프"""
        logger.info(f"[{self.camera_name}] 모니터링 스레드 시작")
        
        # ROI 로드
        self._load_roi_list()
        
        if not self.roi_list:
            logger.warning(f"[{self.camera_name}] ROI가 없습니다. setup_tool.py로 ROI를 설정하세요.")
        
        # 메인 루프
        while not self._stop_event.is_set():
            try:
                # 1. 운영시간 체크
                if not is_work_time():
                    # 운영시간 외: 60초 대기 후 재확인
                    logger.debug(f"[{self.camera_name}] 운영시간 외. 대기 중...")
                    
                    # 모든 부재 타이머 리셋 (운영시간 외 부재는 카운트하지 않음)
                    for seat_id in self._absence_timers:
                        self._absence_timers[seat_id] = None
                        self._active_logs[seat_id] = None
                    
                    # 연결 해제 (리소스 절약)
                    if self._cap is not None:
                        self._cap.release()
                        self._cap = None
                    
                    # 60초 대기 (1초 간격으로 stop 체크)
                    for _ in range(60):
                        if self._stop_event.is_set():
                            break
                        time.sleep(1)
                    continue
                
                # 2. RTSP 연결 확인
                if self._cap is None or not self._cap.isOpened():
                    if not self._connect_rtsp():
                        # 연결 실패: 5초 대기 후 재시도 (무한 재접속)
                        logger.warning(f"[{self.camera_name}] 재접속 대기 중... ({RECONNECT_INTERVAL_SEC}초)")
                        for _ in range(RECONNECT_INTERVAL_SEC):
                            if self._stop_event.is_set():
                                break
                            time.sleep(1)
                        continue
                
                # 3. 프레임 읽기
                ret, frame = self._cap.read()
                
                if not ret or frame is None:
                    # 프레임 읽기 실패: 재연결 시도
                    logger.warning(f"[{self.camera_name}] 프레임 읽기 실패. 재연결 시도...")
                    self._cap.release()
                    self._cap = None
                    continue
                
                # 4. 프레임 처리
                self._process_frame(frame)
                
                # 5. 1 FPS 제한 (1초 대기)
                time.sleep(FRAME_INTERVAL_SEC)
                
            except Exception as e:
                logger.error(f"[{self.camera_name}] 예외 발생: {e}")
                # 예외 발생 시에도 계속 실행 (무인 운영)
                time.sleep(RECONNECT_INTERVAL_SEC)
        
        # 정리
        if self._cap is not None:
            self._cap.release()
        logger.info(f"[{self.camera_name}] 모니터링 스레드 종료")


# ============================================
# 메인 관리자 클래스
# ============================================
class MonitorManager:
    """
    전체 카메라 모니터링을 관리하는 클래스.
    
    - 카메라 스레드 생성 및 관리
    - 종료 시그널 처리
    """
    
    def __init__(self):
        self.monitors: List[CameraMonitor] = []
        self._running = False
    
    def start(self) -> None:
        """모니터링을 시작합니다."""
        logger.info("=" * 50)
        logger.info("  CCTV 직원 자리 이탈 감지 시스템")
        logger.info("=" * 50)
        
        # DB 초기화
        logger.info("데이터베이스 초기화 중...")
        db.init_db()
        
        # YOLO 모델 사전 로드
        logger.info("YOLO 모델 로드 중...")
        try:
            analyzer.load_model()
            logger.info("YOLO 모델 로드 완료")
        except Exception as e:
            logger.error(f"YOLO 모델 로드 실패: {e}")
            logger.error("ultralytics 패키지 설치 확인: pip install ultralytics")
            return
        
        # 카메라 목록 로드
        cameras = db.get_all_cameras(active_only=True)
        
        if not cameras:
            logger.warning("등록된 카메라가 없습니다!")
            logger.warning("setup_tool.py를 실행하여 카메라를 등록하세요.")
            return
        
        logger.info(f"활성 카메라: {len(cameras)}개")
        
        # 최대 카메라 수 제한
        if len(cameras) > MAX_CAMERAS:
            logger.warning(f"카메라 수가 {MAX_CAMERAS}개를 초과합니다. 처음 {MAX_CAMERAS}개만 모니터링합니다.")
            cameras = cameras[:MAX_CAMERAS]
        
        # 운영시간 체크
        if not is_work_time():
            wait_time = time_until_work_start()
            if wait_time > 0:
                logger.info(f"운영시간(09:30) 전입니다. 스레드 시작은 하되 대기 상태로 진입합니다.")
        
        # 카메라 모니터 스레드 생성 및 시작
        self._running = True
        
        for camera in cameras:
            monitor = CameraMonitor(
                camera_id=camera['id'],
                camera_name=camera['name'],
                rtsp_url=camera['rtsp_url']
            )
            monitor.daemon = True  # 메인 스레드 종료 시 함께 종료
            monitor.start()
            self.monitors.append(monitor)
            
            # 스레드 시작 간격 (동시 접속 부하 분산)
            time.sleep(0.1)
        
        logger.info(f"모니터링 스레드 {len(self.monitors)}개 시작됨")
        logger.info("종료하려면 Ctrl+C를 누르세요.")
    
    def stop(self) -> None:
        """모니터링을 종료합니다."""
        logger.info("모니터링 종료 중...")
        self._running = False
        
        # 모든 모니터 스레드 종료 요청
        for monitor in self.monitors:
            monitor.stop()
        
        # 스레드 종료 대기 (최대 10초)
        for monitor in self.monitors:
            monitor.join(timeout=10)
        
        logger.info("모든 모니터링 스레드 종료됨")
    
    def wait(self) -> None:
        """메인 스레드가 종료될 때까지 대기합니다."""
        try:
            while self._running:
                # 상태 출력 (5분마다)
                time.sleep(300)
                if self._running:
                    active_count = sum(1 for m in self.monitors if m.is_alive())
                    logger.info(f"상태: {active_count}/{len(self.monitors)} 스레드 활성")
        except KeyboardInterrupt:
            pass


# ============================================
# 시그널 핸들러
# ============================================
_manager: Optional[MonitorManager] = None


def signal_handler(signum, frame):
    """SIGINT/SIGTERM 시그널 핸들러"""
    logger.info("\n종료 시그널 수신...")
    if _manager is not None:
        _manager.stop()
    sys.exit(0)


# ============================================
# 메인 함수
# ============================================
def main():
    """메인 진입점"""
    global _manager
    
    # 시그널 핸들러 등록
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # 매니저 생성 및 시작
    _manager = MonitorManager()
    _manager.start()
    
    # 카메라가 없으면 종료
    if not _manager.monitors:
        return
    
    # 메인 스레드 대기
    _manager.wait()


# ============================================
# 실행
# ============================================
if __name__ == "__main__":
    main()
