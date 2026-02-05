"""
웹 서버만 실행 (모니터링 없이)
"""
from web.app import app

if __name__ == "__main__":
    print("[WEB] 웹 대시보드 시작...")
    print("  - 모니터링: http://localhost:5000")
    print("  - 관리자: http://localhost:5000/admin")
    app.run(host='0.0.0.0', port=5000, debug=False)
