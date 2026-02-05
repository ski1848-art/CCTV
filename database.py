"""
============================================
CCTV 직원 자리 이탈 감지 시스템 - 데이터베이스 모듈
============================================
SQLite를 사용한 데이터 저장 및 조회 기능 제공

테이블 구조:
- users: 직원 정보
- cameras: CCTV 카메라 정보
- seats: ROI(자리) 좌표 정보
- logs: 이탈 로그 기록
"""

import sqlite3
import os
from datetime import datetime
from typing import List, Tuple, Optional, Dict, Any
import logging

# ============================================
# 상수 정의
# ============================================
DB_PATH = "cctv_monitor.db"  # 데이터베이스 파일 경로

# 로거 설정
logger = logging.getLogger(__name__)


# ============================================
# 데이터베이스 연결 관리
# ============================================
def get_connection() -> sqlite3.Connection:
    """
    SQLite 데이터베이스 연결을 반환합니다.
    
    Returns:
        sqlite3.Connection: 데이터베이스 연결 객체
    
    Note:
        - timeout=30.0: 30개 스레드 동시 접근 시 락 대기 (최대 30초)
        - check_same_thread=False: 멀티스레드 환경에서 안전하게 사용
    """
    conn = sqlite3.connect(DB_PATH, timeout=30.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row  # 딕셔너리 형태로 결과 반환
    return conn


# ============================================
# 테이블 초기화
# ============================================
def init_db() -> None:
    """
    데이터베이스 테이블을 초기화합니다.
    테이블이 없으면 생성하고, 이미 있으면 유지합니다.
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # 직원 정보 테이블
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,                    -- 직원 이름
                employee_id TEXT UNIQUE,               -- 사번 (선택)
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 카메라 정보 테이블
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cameras (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,                    -- 카메라 이름/위치
                rtsp_url TEXT NOT NULL,                -- RTSP 스트림 URL
                status TEXT DEFAULT 'active',          -- 상태 (active/inactive)
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # ROI(자리) 좌표 테이블
        # 하나의 카메라에 여러 자리(ROI)가 있을 수 있음
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS seats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                camera_id INTEGER NOT NULL,            -- 연결된 카메라 ID
                user_id INTEGER,                       -- 배정된 직원 ID (NULL 가능)
                seat_name TEXT,                        -- 자리 이름 (선택)
                x1 INTEGER NOT NULL,                   -- ROI 좌상단 X 좌표
                y1 INTEGER NOT NULL,                   -- ROI 좌상단 Y 좌표
                x2 INTEGER NOT NULL,                   -- ROI 우하단 X 좌표
                y2 INTEGER NOT NULL,                   -- ROI 우하단 Y 좌표
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (camera_id) REFERENCES cameras(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            )
        """)
        
        # 이탈 로그 테이블
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                seat_id INTEGER NOT NULL,              -- 이탈 발생 자리 ID
                start_time TIMESTAMP NOT NULL,         -- 이탈 시작 시간
                end_time TIMESTAMP,                    -- 이탈 종료 시간 (복귀 시)
                duration_sec INTEGER,                  -- 이탈 지속 시간 (초)
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (seat_id) REFERENCES seats(id) ON DELETE CASCADE
            )
        """)
        
        conn.commit()
        logger.info("데이터베이스 초기화 완료")
        
    except sqlite3.Error as e:
        logger.error(f"데이터베이스 초기화 실패: {e}")
        raise
    finally:
        conn.close()


# ============================================
# 직원(Users) 관련 함수
# ============================================
def add_user(name: str, employee_id: Optional[str] = None) -> int:
    """
    새로운 직원을 추가합니다.
    
    Args:
        name: 직원 이름
        employee_id: 사번 (선택)
    
    Returns:
        int: 생성된 직원 ID
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "INSERT INTO users (name, employee_id) VALUES (?, ?)",
            (name, employee_id)
        )
        conn.commit()
        user_id = cursor.lastrowid
        logger.info(f"직원 추가: {name} (ID: {user_id})")
        return user_id
    except sqlite3.IntegrityError:
        logger.warning(f"중복된 사번: {employee_id}")
        raise
    finally:
        conn.close()


def get_all_users() -> List[Dict[str, Any]]:
    """
    모든 직원 목록을 조회합니다.
    
    Returns:
        List[Dict]: 직원 정보 리스트
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT * FROM users ORDER BY name")
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    """
    ID로 직원 정보를 조회합니다.
    
    Args:
        user_id: 직원 ID
    
    Returns:
        Dict 또는 None: 직원 정보
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


# ============================================
# 카메라(Cameras) 관련 함수
# ============================================
def add_camera(name: str, rtsp_url: str) -> int:
    """
    새로운 카메라를 추가합니다.
    
    Args:
        name: 카메라 이름/위치
        rtsp_url: RTSP 스트림 URL
    
    Returns:
        int: 생성된 카메라 ID
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "INSERT INTO cameras (name, rtsp_url) VALUES (?, ?)",
            (name, rtsp_url)
        )
        conn.commit()
        camera_id = cursor.lastrowid
        logger.info(f"카메라 추가: {name} (ID: {camera_id})")
        return camera_id
    finally:
        conn.close()


def get_all_cameras(active_only: bool = True) -> List[Dict[str, Any]]:
    """
    모든 카메라 목록을 조회합니다.
    
    Args:
        active_only: True면 활성 카메라만 조회
    
    Returns:
        List[Dict]: 카메라 정보 리스트
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        if active_only:
            cursor.execute("SELECT * FROM cameras WHERE status = 'active' ORDER BY id")
        else:
            cursor.execute("SELECT * FROM cameras ORDER BY id")
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_camera_by_id(camera_id: int) -> Optional[Dict[str, Any]]:
    """
    ID로 카메라 정보를 조회합니다.
    
    Args:
        camera_id: 카메라 ID
    
    Returns:
        Dict 또는 None: 카메라 정보
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT * FROM cameras WHERE id = ?", (camera_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def update_camera_status(camera_id: int, status: str) -> None:
    """
    카메라 상태를 업데이트합니다.
    
    Args:
        camera_id: 카메라 ID
        status: 새로운 상태 ('active' 또는 'inactive')
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "UPDATE cameras SET status = ? WHERE id = ?",
            (status, camera_id)
        )
        conn.commit()
        logger.info(f"카메라 상태 변경: ID {camera_id} -> {status}")
    finally:
        conn.close()


# ============================================
# ROI/자리(Seats) 관련 함수
# ============================================
def add_seat(
    camera_id: int,
    x1: int, y1: int,
    x2: int, y2: int,
    user_id: Optional[int] = None,
    seat_name: Optional[str] = None
) -> int:
    """
    새로운 ROI(자리)를 추가합니다.
    
    Args:
        camera_id: 카메라 ID
        x1, y1: ROI 좌상단 좌표
        x2, y2: ROI 우하단 좌표
        user_id: 배정할 직원 ID (선택)
        seat_name: 자리 이름 (선택)
    
    Returns:
        int: 생성된 자리 ID
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            """INSERT INTO seats 
               (camera_id, user_id, seat_name, x1, y1, x2, y2) 
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (camera_id, user_id, seat_name, x1, y1, x2, y2)
        )
        conn.commit()
        seat_id = cursor.lastrowid
        logger.info(f"ROI 추가: 카메라 {camera_id}, 좌표 ({x1},{y1})-({x2},{y2}) (ID: {seat_id})")
        return seat_id
    finally:
        conn.close()


def get_seats_by_camera(camera_id: int) -> List[Dict[str, Any]]:
    """
    특정 카메라의 모든 ROI(자리)를 조회합니다.
    
    Args:
        camera_id: 카메라 ID
    
    Returns:
        List[Dict]: ROI 정보 리스트 (직원 이름 포함)
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT s.*, u.name as user_name 
            FROM seats s 
            LEFT JOIN users u ON s.user_id = u.id 
            WHERE s.camera_id = ?
            ORDER BY s.id
        """, (camera_id,))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_all_seats() -> List[Dict[str, Any]]:
    """
    모든 ROI(자리) 목록을 조회합니다.
    
    Returns:
        List[Dict]: 전체 ROI 정보 리스트
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT s.*, c.name as camera_name, u.name as user_name 
            FROM seats s 
            LEFT JOIN cameras c ON s.camera_id = c.id
            LEFT JOIN users u ON s.user_id = u.id 
            ORDER BY s.camera_id, s.id
        """)
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def delete_seat(seat_id: int) -> None:
    """
    ROI(자리)를 삭제합니다.
    
    Args:
        seat_id: 삭제할 자리 ID
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("DELETE FROM seats WHERE id = ?", (seat_id,))
        conn.commit()
        logger.info(f"ROI 삭제: ID {seat_id}")
    finally:
        conn.close()


def update_seat_user(seat_id: int, user_id: Optional[int]) -> None:
    """
    자리에 배정된 직원을 변경합니다.
    
    Args:
        seat_id: 자리 ID
        user_id: 새로 배정할 직원 ID (None이면 배정 해제)
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "UPDATE seats SET user_id = ? WHERE id = ?",
            (user_id, seat_id)
        )
        conn.commit()
        logger.info(f"자리 배정 변경: 자리 {seat_id} -> 직원 {user_id}")
    finally:
        conn.close()


# ============================================
# 이탈 로그(Logs) 관련 함수
# ============================================
def insert_absence_log(
    seat_id: int,
    start_time: datetime,
    end_time: Optional[datetime] = None,
    duration_sec: Optional[int] = None
) -> int:
    """
    이탈 로그를 저장합니다.
    
    Args:
        seat_id: 자리 ID
        start_time: 이탈 시작 시간
        end_time: 이탈 종료 시간 (선택)
        duration_sec: 이탈 지속 시간 (초)
    
    Returns:
        int: 생성된 로그 ID
    
    Raises:
        sqlite3.Error: 3회 재시도 후에도 저장 실패 시
    """
    import time
    
    max_retries = 3
    last_error = None
    
    for attempt in range(max_retries):
        conn = None
        try:
            conn = get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO logs 
                   (seat_id, start_time, end_time, duration_sec) 
                   VALUES (?, ?, ?, ?)""",
                (seat_id, start_time.isoformat(), 
                 end_time.isoformat() if end_time else None, 
                 duration_sec)
            )
            conn.commit()
            log_id = cursor.lastrowid
            logger.info(f"이탈 로그 저장: 자리 {seat_id}, 시작 {start_time}, 지속 {duration_sec}초")
            return log_id
        except sqlite3.Error as e:
            last_error = e
            logger.error(f"이탈 로그 저장 실패 (시도 {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                time.sleep(0.1)  # 재시도 전 짧은 대기
        finally:
            if conn:
                conn.close()
    
    # 모든 재시도 실패
    raise last_error


def update_absence_log_end(log_id: int, end_time: datetime, duration_sec: int) -> None:
    """
    이탈 로그의 종료 시간을 업데이트합니다.
    
    Args:
        log_id: 로그 ID
        end_time: 이탈 종료 시간
        duration_sec: 총 이탈 지속 시간 (초)
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "UPDATE logs SET end_time = ?, duration_sec = ? WHERE id = ?",
            (end_time.isoformat(), duration_sec, log_id)
        )
        conn.commit()
        logger.info(f"이탈 로그 종료 업데이트: ID {log_id}, 종료 {end_time}")
    finally:
        conn.close()


def get_logs_by_date(date: datetime) -> List[Dict[str, Any]]:
    """
    특정 날짜의 이탈 로그를 조회합니다.
    
    Args:
        date: 조회할 날짜
    
    Returns:
        List[Dict]: 이탈 로그 리스트
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    date_str = date.strftime("%Y-%m-%d")
    
    try:
        cursor.execute("""
            SELECT l.*, s.seat_name, u.name as user_name, c.name as camera_name
            FROM logs l
            JOIN seats s ON l.seat_id = s.id
            LEFT JOIN users u ON s.user_id = u.id
            LEFT JOIN cameras c ON s.camera_id = c.id
            WHERE date(l.start_time) = ?
            ORDER BY l.start_time DESC
        """, (date_str,))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def get_logs_by_user(user_id: int, limit: int = 100) -> List[Dict[str, Any]]:
    """
    특정 직원의 이탈 로그를 조회합니다.
    
    Args:
        user_id: 직원 ID
        limit: 최대 조회 개수
    
    Returns:
        List[Dict]: 이탈 로그 리스트
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT l.*, s.seat_name, c.name as camera_name
            FROM logs l
            JOIN seats s ON l.seat_id = s.id
            LEFT JOIN cameras c ON s.camera_id = c.id
            WHERE s.user_id = ?
            ORDER BY l.start_time DESC
            LIMIT ?
        """, (user_id, limit))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


# ============================================
# 유틸리티 함수
# ============================================
def get_statistics(date: Optional[datetime] = None) -> Dict[str, Any]:
    """
    통계 정보를 조회합니다.
    
    Args:
        date: 특정 날짜 (None이면 전체 기간)
    
    Returns:
        Dict: 통계 정보
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        if date:
            date_str = date.strftime("%Y-%m-%d")
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_logs,
                    SUM(duration_sec) as total_duration,
                    AVG(duration_sec) as avg_duration,
                    MAX(duration_sec) as max_duration
                FROM logs
                WHERE date(start_time) = ?
            """, (date_str,))
        else:
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_logs,
                    SUM(duration_sec) as total_duration,
                    AVG(duration_sec) as avg_duration,
                    MAX(duration_sec) as max_duration
                FROM logs
            """)
        
        row = cursor.fetchone()
        return dict(row) if row else {}
    finally:
        conn.close()


# ============================================
# 메인 실행 (테스트용)
# ============================================
if __name__ == "__main__":
    # 로깅 설정
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # DB 초기화 테스트
    print("데이터베이스 초기화 중...")
    init_db()
    print("데이터베이스 초기화 완료!")
    
    # 테스트 데이터 확인
    print(f"\n현재 카메라 수: {len(get_all_cameras(active_only=False))}")
    print(f"현재 직원 수: {len(get_all_users())}")
    print(f"현재 ROI 수: {len(get_all_seats())}")
