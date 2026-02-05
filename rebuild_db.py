# -*- coding: utf-8 -*-
import sqlite3
import os

DB_PATH = "attendance.db"

# 1. 백업
if os.path.exists(DB_PATH):
    import shutil
    shutil.copy(DB_PATH, "attendance_backup.db")
    print("Database backed up to attendance_backup.db")

# 2. 기존 DB 삭제
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)
    print("Old database removed")

# 3. 새로운 DB 생성
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# employees 테이블 생성 (올바른 순서로)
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

# absence_records 테이블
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

# daily_stats 테이블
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

# current_status 테이블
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

conn.commit()
conn.close()

print("New database created successfully!")
print("\nYou can now run reset_employees.py to add employees")
