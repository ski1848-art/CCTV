# Technology Stack

## Core Technologies

### Language & Runtime
- **Python 3.8+** (recommended 3.10+)
- No build system required (interpreted language)

### Key Libraries
- **ultralytics** (≥8.0.0) - YOLOv8 deep learning model
- **mss** - 화면 캡쳐 (모니터별 스크린샷)
- **opencv-python** (≥4.8.0) - 이미지 처리 및 디버그 이미지 저장
- **numpy** (≥1.24.0) - Numerical operations and array processing
- **Pillow** - 이미지 변환 및 그리드 미리보기
- **sqlite3** (built-in) - Database management
- **Flask** - 웹 대시보드

### Architecture
- **화면 캡쳐 방식**: mss로 모니터 스크린샷 → 4x4 그리드 분할 → 채널별 YOLO 감지
- **Event-driven**: Time-based triggers for absence detection (주기적 캡쳐)
- **Singleton pattern**: YOLO model loaded once globally
- **듀얼 모니터**: 모니터별 NVR 뷰가드 전체화면 → 각 모니터를 캡쳐하여 16채널 분할

## Common Commands

### Environment Setup
```bash
# Create virtual environment (recommended)
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

### Running the System
```bash
# 웹 대시보드와 함께 모니터링 시작 (기본)
python main.py

# 웹 대시보드와 함께 실행 (명시적)
python main.py web

# 모니터링만 실행 (웹 없이)
python run_monitoring_only.py

# 웹 대시보드만 실행 (모니터링 없이)
python run_web_only.py

# 종료: Ctrl+C
```

### Database Operations
```bash
# Initialize database (automatic on first run)
python database.py

# Query logs programmatically
python -c "import database as db; from datetime import datetime; print(db.get_logs_by_date(datetime.now()))"
```

### Testing
```bash
# 캡처 테스트 (모니터 정보 + 채널 분할)
python main.py capture

# 감지 테스트 (캡처 + YOLO 감지)
python main.py detect

# 캡처 영역 미리보기 (그리드 표시)
python main.py preview

# 전체 테스트 (캡처 + 감지)
python main.py test
```

### Viewing Logs
```bash
# Real-time log monitoring (PowerShell)
Get-Content logs\cctv_monitor.log -Wait

# Real-time log monitoring (Linux/Mac)
tail -f logs/cctv_monitor.log
```

## Performance Considerations

### Optimization Settings
- **캡쳐 주기**: config.py의 `capture_interval` (기본 60초)
- **YOLOv8n** (Nano) model for minimal CPU usage
- **ROI 크기별 자동 신뢰도 조정**: 작은 ROI → 낮은 threshold, 큰 ROI → 높은 threshold
- 직원별 여러 ROI를 OR 조건으로 처리 (하나라도 감지되면 재석)

### Resource Requirements
- **Minimum**: 8GB RAM, 4-core CPU
- **Recommended**: 16GB RAM, 8-core CPU
- **GPU**: Optional, improves inference speed but not required
- **모니터**: 듀얼 모니터 (NVR 뷰가드 전체화면 표시용)
