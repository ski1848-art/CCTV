"""
모니터링만 실행 (웹 서버 없이)
"""
from main import CCTVMonitor

if __name__ == "__main__":
    print("[INIT] 모니터링 시스템 시작...")
    monitor = CCTVMonitor()
    
    try:
        monitor.start()
    except KeyboardInterrupt:
        print("\n[STOP] 사용자 중단")
    finally:
        monitor.running = False
