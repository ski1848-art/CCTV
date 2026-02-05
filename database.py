"""
데이터베이스 모듈 - 자리비움 기록 저장
SQLite (로컬) / PostgreSQL (클라우드) 둘 다 지원
"""

import os
from datetime import datetime, date
from typing import Optional, List, Dict
from config import DATABASE


class AttendanceDB:
    def __init__(self, db_url: str = None):
        """
        db_url: PostgreSQL URL 또는 SQLite 파일 경로
        환경변수 DATABASE_URL이 있으면 PostgreSQL, 없으면 SQLite 사용
        """
        self.db_url = db_url or os.environ.get("DATABASE_URL") or DATABASE.get("path", "attendance.db")
        self.is_postgres = self.db_url.startswith("postgres")
        
        if self.is_postgres:
            import psycopg2
            # Render/Heroku는 postgres:// 사용, psycopg2는 postgresql:// 필요
            if self.db_url.startswith("postgres://"):
                self.db_url = self.db_url.replace("postgres://", "postgresql://", 1)
            print(f"[DB] PostgreSQL 연결: {self.db_url[:30]}...")
        else:
            import sqlite3
            print(f"[DB] SQLite 연결: {self.db_url}")
        
        self.init_db()
    
    def get_conn(self):
        if self.is_postgres:
            import psycopg2
            return psycopg2.connect(self.db_url)
        else:
            import sqlite3
            return sqlite3.connect(self.db_url, check_same_thread=False)
    
    def execute(self, cursor, query: str, params: tuple = None):
        """DB 종류에 맞게 쿼리 실행 (? -> %s 변환)"""
        if self.is_postgres:
            query = query.replace("?", "%s")
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
    
    def init_db(self):
        """테이블 생성 및 마이그레이션"""
        conn = self.get_conn()
        cursor = conn.cursor()
        
        if self.is_postgres:
            # PostgreSQL용 테이블 생성
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS absence_records (
                    id SERIAL PRIMARY KEY,
                    nvr_id TEXT NOT NULL,
                    channel INTEGER NOT NULL,
                    location TEXT,
                    start_time TIMESTAMP NOT NULL,
                    end_time TIMESTAMP,
                    duration_seconds INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS daily_stats (
                    id SERIAL PRIMARY KEY,
                    date DATE NOT NULL,
                    nvr_id TEXT NOT NULL,
                    channel INTEGER NOT NULL,
                    location TEXT,
                    total_absence_seconds INTEGER DEFAULT 0,
                    absence_count INTEGER DEFAULT 0,
                    UNIQUE(date, nvr_id, channel)
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS current_status (
                    nvr_id TEXT NOT NULL,
                    channel INTEGER NOT NULL,
                    is_present BOOLEAN DEFAULT TRUE,
                    last_seen TIMESTAMP,
                    absence_start TIMESTAMP,
                    PRIMARY KEY (nvr_id, channel)
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS employees (
                    id SERIAL PRIMARY KEY,
                    nvr_id TEXT NOT NULL,
                    channel INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    department TEXT,
                    employee_group TEXT,
                    x1 INTEGER NOT NULL,
                    y1 INTEGER NOT NULL,
                    x2 INTEGER NOT NULL,
                    y2 INTEGER NOT NULL,
                    active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
        else:
            # SQLite용 테이블 생성
            # employee_group 컬럼 추가 (기존 테이블에 없을 경우)
            try:
                cursor.execute("SELECT employee_group FROM employees LIMIT 1")
            except Exception:
                try:
                    cursor.execute("ALTER TABLE employees ADD COLUMN employee_group TEXT")
                    print("[DB] employee_group 컬럼 추가됨")
                    conn.commit()
                except Exception:
                    pass
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS absence_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nvr_id TEXT NOT NULL,
                    channel INTEGER NOT NULL,
                    location TEXT,
                    start_time DATETIME NOT NULL,
                    end_time DATETIME,
                    duration_seconds INTEGER,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS daily_stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date DATE NOT NULL,
                    nvr_id TEXT NOT NULL,
                    channel INTEGER NOT NULL,
                    location TEXT,
                    total_absence_seconds INTEGER DEFAULT 0,
                    absence_count INTEGER DEFAULT 0,
                    UNIQUE(date, nvr_id, channel)
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS current_status (
                    nvr_id TEXT NOT NULL,
                    channel INTEGER NOT NULL,
                    is_present BOOLEAN DEFAULT 1,
                    last_seen DATETIME,
                    absence_start DATETIME,
                    PRIMARY KEY (nvr_id, channel)
                )
            """)
            
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS employees (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nvr_id TEXT NOT NULL,
                    channel INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    department TEXT,
                    employee_group TEXT,
                    x1 INTEGER NOT NULL,
                    y1 INTEGER NOT NULL,
                    x2 INTEGER NOT NULL,
                    y2 INTEGER NOT NULL,
                    active BOOLEAN DEFAULT 1,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
        
        conn.commit()
        conn.close()
    
    def update_status(self, nvr_id: str, channel: int, is_present: bool, 
                      location: str = "") -> Optional[Dict]:
        """
        상태 업데이트 및 자리비움 기록
        Returns: 자리비움 종료 시 기록 정보, 아니면 None
        """
        conn = self.get_conn()
        cursor = conn.cursor()
        now = datetime.now()
        result = None
        
        # 현재 상태 조회
        self.execute(cursor, """
            SELECT is_present, absence_start FROM current_status
            WHERE nvr_id = ? AND channel = ?
        """, (nvr_id, channel))
        row = cursor.fetchone()
        
        if row is None:
            # 첫 기록
            self.execute(cursor, """
                INSERT INTO current_status (nvr_id, channel, is_present, last_seen)
                VALUES (?, ?, ?, ?)
            """, (nvr_id, channel, is_present, now if is_present else None))
        else:
            prev_present, absence_start = row
            
            if prev_present and not is_present:
                # 자리 비움 시작
                is_present_val = False if self.is_postgres else 0
                self.execute(cursor, """
                    UPDATE current_status 
                    SET is_present = ?, absence_start = ?
                    WHERE nvr_id = ? AND channel = ?
                """, (is_present_val, now, nvr_id, channel))
                
            elif not prev_present and is_present:
                # 자리로 복귀
                if absence_start:
                    if isinstance(absence_start, str):
                        absence_start = datetime.fromisoformat(absence_start)
                    duration = int((now - absence_start).total_seconds())
                    
                    # 자리비움 기록 저장
                    self.execute(cursor, """
                        INSERT INTO absence_records 
                        (nvr_id, channel, location, start_time, end_time, duration_seconds)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (nvr_id, channel, location, absence_start, now, duration))
                    
                    # 일별 통계 업데이트
                    today = date.today()
                    if self.is_postgres:
                        cursor.execute("""
                            INSERT INTO daily_stats (date, nvr_id, channel, location, 
                                                    total_absence_seconds, absence_count)
                            VALUES (%s, %s, %s, %s, %s, 1)
                            ON CONFLICT(date, nvr_id, channel) DO UPDATE SET
                                total_absence_seconds = daily_stats.total_absence_seconds + %s,
                                absence_count = daily_stats.absence_count + 1
                        """, (today, nvr_id, channel, location, duration, duration))
                    else:
                        cursor.execute("""
                            INSERT INTO daily_stats (date, nvr_id, channel, location, 
                                                    total_absence_seconds, absence_count)
                            VALUES (?, ?, ?, ?, ?, 1)
                            ON CONFLICT(date, nvr_id, channel) DO UPDATE SET
                                total_absence_seconds = total_absence_seconds + ?,
                                absence_count = absence_count + 1
                        """, (today, nvr_id, channel, location, duration, duration))
                    
                    result = {
                        "nvr_id": nvr_id,
                        "channel": channel,
                        "duration": duration,
                        "start": absence_start,
                        "end": now
                    }
                
                is_present_val = True if self.is_postgres else 1
                self.execute(cursor, """
                    UPDATE current_status 
                    SET is_present = ?, last_seen = ?, absence_start = NULL
                    WHERE nvr_id = ? AND channel = ?
                """, (is_present_val, now, nvr_id, channel))
            
            elif is_present:
                # 계속 자리에 있음 - last_seen 업데이트
                self.execute(cursor, """
                    UPDATE current_status SET last_seen = ?
                    WHERE nvr_id = ? AND channel = ?
                """, (now, nvr_id, channel))
        
        conn.commit()
        conn.close()
        return result
    
    def get_current_status(self) -> List[Dict]:
        """현재 모든 채널 상태 조회"""
        conn = self.get_conn()
        cursor = conn.cursor()
        self.execute(cursor, """
            SELECT nvr_id, channel, is_present, last_seen, absence_start
            FROM current_status ORDER BY nvr_id, channel
        """)
        rows = cursor.fetchall()
        conn.close()
        
        return [{
            "nvr_id": r[0],
            "channel": r[1],
            "is_present": bool(r[2]),
            "last_seen": str(r[3]) if r[3] else None,
            "absence_start": str(r[4]) if r[4] else None
        } for r in rows]
    
    def get_daily_stats(self, target_date: date = None) -> List[Dict]:
        """일별 통계 조회"""
        if target_date is None:
            target_date = date.today()
        
        conn = self.get_conn()
        cursor = conn.cursor()
        self.execute(cursor, """
            SELECT nvr_id, channel, location, total_absence_seconds, absence_count
            FROM daily_stats WHERE date = ?
            ORDER BY nvr_id, channel
        """, (target_date,))
        rows = cursor.fetchall()
        conn.close()
        
        return [{
            "nvr_id": r[0],
            "channel": r[1],
            "location": r[2],
            "total_absence_seconds": r[3],
            "absence_count": r[4],
            "total_minutes": round(r[3] / 60, 1) if r[3] else 0
        } for r in rows]
    
    def get_absence_history(self, nvr_id: str = None, channel: int = None,
                           start_date: date = None, end_date: date = None) -> List[Dict]:
        """자리비움 이력 조회"""
        conn = self.get_conn()
        cursor = conn.cursor()
        
        query = "SELECT * FROM absence_records WHERE 1=1"
        params = []
        
        if nvr_id:
            query += " AND nvr_id = ?"
            params.append(nvr_id)
        if channel:
            query += " AND channel = ?"
            params.append(channel)
        if start_date:
            if self.is_postgres:
                query += " AND start_time::date >= ?"
            else:
                query += " AND date(start_time) >= ?"
            params.append(start_date)
        if end_date:
            if self.is_postgres:
                query += " AND start_time::date <= ?"
            else:
                query += " AND date(start_time) <= ?"
            params.append(end_date)
        
        query += " ORDER BY start_time DESC LIMIT 100"
        
        self.execute(cursor, query, tuple(params) if params else None)
        rows = cursor.fetchall()
        conn.close()
        
        return [{
            "id": r[0],
            "nvr_id": r[1],
            "channel": r[2],
            "location": r[3],
            "start_time": str(r[4]) if r[4] else None,
            "end_time": str(r[5]) if r[5] else None,
            "duration_seconds": r[6]
        } for r in rows]


    # ===== 직원 관리 =====
    
    def get_all_employees(self, active_only=True) -> List[Dict]:
        """모든 직원 정보 조회"""
        conn = self.get_conn()
        cursor = conn.cursor()
        
        query = "SELECT * FROM employees"
        if active_only:
            active_val = "TRUE" if self.is_postgres else "1"
            query += f" WHERE active = {active_val}"
        query += " ORDER BY nvr_id, channel, id"
        
        self.execute(cursor, query)
        rows = cursor.fetchall()
        conn.close()
        
        return [{
            "id": r[0],
            "nvr_id": r[1],
            "channel": r[2],
            "name": r[3],
            "department": r[4],
            "employee_group": r[5],
            "x1": r[6],
            "y1": r[7],
            "x2": r[8],
            "y2": r[9],
            "active": bool(r[10]),
            "created_at": str(r[11]) if r[11] else None,
            "updated_at": str(r[12]) if r[12] else None
        } for r in rows]
    
    def add_employee(self, nvr_id: str, channel: int, name: str, 
                    x1: int, y1: int, x2: int, y2: int, department: str = "") -> int:
        """직원 추가 (같은 이름은 같은 그룹으로)"""
        conn = self.get_conn()
        cursor = conn.cursor()
        
        # 같은 이름의 기존 직원 조회
        self.execute(cursor, "SELECT employee_group FROM employees WHERE name = ? LIMIT 1", (name,))
        existing = cursor.fetchone()
        
        if existing and existing[0]:
            employee_group = existing[0]
        else:
            # 새 그룹 생성
            import uuid
            employee_group = f"group_{uuid.uuid4().hex[:8]}"
        
        if self.is_postgres:
            self.execute(cursor, """
                INSERT INTO employees (nvr_id, channel, name, department, employee_group, x1, y1, x2, y2, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING id
            """, (nvr_id, channel, name, department, employee_group, x1, y1, x2, y2, datetime.now()))
            employee_id = cursor.fetchone()[0]
        else:
            self.execute(cursor, """
                INSERT INTO employees (nvr_id, channel, name, department, employee_group, x1, y1, x2, y2, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (nvr_id, channel, name, department, employee_group, x1, y1, x2, y2, datetime.now()))
            employee_id = cursor.lastrowid
        
        conn.commit()
        conn.close()
        
        return employee_id
    
    def update_employee(self, employee_id: int, **kwargs) -> bool:
        """직원 정보 수정"""
        allowed_fields = ['nvr_id', 'channel', 'name', 'department', 'employee_group',
                         'x1', 'y1', 'x2', 'y2', 'active']
        
        updates = []
        values = []
        
        for key, value in kwargs.items():
            if key in allowed_fields:
                updates.append(f"{key} = ?")
                values.append(value)
        
        if not updates:
            return False
        
        updates.append("updated_at = CURRENT_TIMESTAMP")
        values.append(employee_id)
        
        conn = self.get_conn()
        cursor = conn.cursor()
        
        query = f"UPDATE employees SET {', '.join(updates)} WHERE id = ?"
        self.execute(cursor, query, tuple(values))
        
        affected = cursor.rowcount
        conn.commit()
        conn.close()
        
        return affected > 0
    
    def delete_employee(self, employee_id: int, soft_delete=True) -> bool:
        """직원 삭제 (기본: soft delete)"""
        conn = self.get_conn()
        cursor = conn.cursor()
        
        if soft_delete:
            active_val = "FALSE" if self.is_postgres else "0"
            self.execute(cursor, f"""
                UPDATE employees SET active = {active_val}, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (employee_id,))
        else:
            self.execute(cursor, "DELETE FROM employees WHERE id = ?", (employee_id,))
        
        affected = cursor.rowcount
        conn.commit()
        conn.close()
        
        return affected > 0
    
    def get_employees_by_channel(self, nvr_id: str, channel: int) -> List[Dict]:
        """특정 채널의 직원 목록"""
        conn = self.get_conn()
        cursor = conn.cursor()
        
        active_val = "TRUE" if self.is_postgres else "1"
        self.execute(cursor, f"""
            SELECT * FROM employees 
            WHERE nvr_id = ? AND channel = ? AND active = {active_val}
            ORDER BY employee_group, id
        """, (nvr_id, channel))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [{
            "id": r[0],
            "name": r[3],
            "department": r[4],
            "employee_group": r[5],
            "box": (r[6], r[7], r[8], r[9])
        } for r in rows]
    
    def get_all_employee_rois(self, name: str = None) -> List[Dict]:
        """직원의 모든 ROI 조회 (여러 채널에 걸쳐있을 수 있음)"""
        conn = self.get_conn()
        cursor = conn.cursor()
        
        active_val = "TRUE" if self.is_postgres else "1"
        
        if name:
            self.execute(cursor, f"""
                SELECT * FROM employees 
                WHERE name = ? AND active = {active_val}
                ORDER BY nvr_id, channel, id
            """, (name,))
        else:
            self.execute(cursor, f"""
                SELECT * FROM employees 
                WHERE active = {active_val}
                ORDER BY name, nvr_id, channel, id
            """)
        
        rows = cursor.fetchall()
        conn.close()
        
        return [{
            "id": r[0],
            "nvr_id": r[1],
            "channel": r[2],
            "name": r[3],
            "department": r[4],
            "employee_group": r[5],
            "box": (r[6], r[7], r[8], r[9])
        } for r in rows]
    
    def bulk_insert_employees(self, employees: List[Dict]) -> int:
        """대량 직원 정보 삽입 (CSV 업로드용, 같은 이름은 같은 그룹)"""
        conn = self.get_conn()
        cursor = conn.cursor()
        
        # 이름별 그룹 매핑 생성
        import uuid
        name_to_group = {}
        
        count = 0
        for emp in employees:
            try:
                name = emp['name']
                
                # 이미 매핑된 그룹이 있으면 사용, 없으면 생성
                if name not in name_to_group:
                    # 기존 직원 조회
                    self.execute(cursor, "SELECT employee_group FROM employees WHERE name = ? LIMIT 1", (name,))
                    existing = cursor.fetchone()
                    
                    if existing and existing[0]:
                        name_to_group[name] = existing[0]
                    else:
                        name_to_group[name] = f"group_{uuid.uuid4().hex[:8]}"
                
                self.execute(cursor, """
                    INSERT INTO employees (nvr_id, channel, name, department, employee_group, x1, y1, x2, y2)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    emp['nvr_id'], emp['channel'], name, 
                    emp.get('department', ''),
                    name_to_group[name],
                    emp['x1'], emp['y1'], emp['x2'], emp['y2']
                ))
                count += 1
            except Exception as e:
                print(f"직원 추가 실패: {emp.get('name', '?')} - {e}")
        
        conn.commit()
        conn.close()
        
        return count
    
    def clear_all_employees(self):
        """모든 직원 정보 삭제 (재설정용)"""
        conn = self.get_conn()
        cursor = conn.cursor()
        self.execute(cursor, "DELETE FROM employees")
        conn.commit()
        conn.close()


if __name__ == "__main__":
    db = AttendanceDB()
    print("DB 초기화 완료")
