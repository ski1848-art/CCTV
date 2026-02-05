@echo off
chcp 65001 > nul
echo ========================================
echo   CCTV 모니터링 시스템 시작
echo ========================================
echo.

REM ===== 여기에 Supabase DATABASE_URL을 입력하세요 =====
set DATABASE_URL=postgresql://postgres:비밀번호@db.xxxxx.supabase.co:5432/postgres

cd /d %~dp0
python main.py
pause
