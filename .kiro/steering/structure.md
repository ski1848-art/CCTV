# Project Structure

## File Organization

```
CCTV/
├── main.py              # 메인 실행 - 캡처+감지+추적 통합, 웹 서버 연동
├── capture.py           # 화면 캡처 모듈 - mss로 모니터 캡처 및 4x4 그리드 분할
├── detector.py          # YOLO 감지 모듈 - ROI 기반 사람 감지
├── tracker.py           # 자리비움 추적 모듈 - 부재 시간 계산
├── database.py          # DB 모듈 - SQLite/PostgreSQL CRUD
├── config.py            # 설정 파일 - 모니터, 채널, 감지 설정
├── roi_selector.py      # ROI 선택 도구 - 마우스로 영역 지정
├── requirements.txt     # Python 의존성
├── web/                 # Flask 웹 대시보드
│   └── app.py           # 웹 서버 및 API
├── tools/               # 유틸리티 도구
│   └── update_roi.py    # ROI 업데이트 도구
├── logs/                # 로그 파일 (자동 생성)
├── attendance.db        # SQLite DB (자동 생성)
└── yolov8n.pt           # YOLOv8 Nano 모델
```

## Module Responsibilities

### main.py
- **Purpose**: 메인 진입점 - 캡처+감지+추적 통합 실행
- **Key Classes**:
  - `CCTVMonitor`: 캡처→감지→추적 파이프라인 관리
- **Responsibilities**:
  - 주기적 화면 캡처 (config의 capture_interval)
  - 모든 NVR 채널 일괄 감지
  - 직원별 OR 조건 그룹화 감지
  - 웹 서버 병행 실행 (별도 스레드)
- **CLI Commands**: `python main.py [web|test|capture|detect|preview]`

### capture.py
- **Purpose**: mss 기반 화면 캡처 및 채널 분할
- **Key Class**: `ScreenCapture`
- **Responsibilities**:
  - 모니터별 스크린샷 캡처 (mss)
  - NVR 설정에 따른 region 크롭
  - 4x4 그리드로 16채널 분할
  - 그리드 미리보기 이미지 생성

### detector.py
- **Purpose**: YOLOv8 기반 사람 감지
- **Key Class**: `PersonDetector`
- **Detection Logic**:
  - Person class (ID=0) only
  - ROI 크기별 자동 신뢰도 조정 (작은 ROI → 낮은 threshold)
  - ROI 영역 크롭 후 감지
  - 직원별 여러 ROI를 OR 조건으로 처리

### tracker.py
- **Purpose**: 자리비움 시간 추적 및 DB 기록

### database.py
- **Purpose**: SQLite/PostgreSQL 추상화 레이어
- **Tables**:
  - `employees`: 직원 정보 + ROI 좌표 (nvr_id, channel, name, x1/y1/x2/y2)
  - `absence_records`: 자리비움 기록
  - `daily_stats`: 일별 통계
  - `current_status`: 현재 재석/부재 상태

### config.py
- **Purpose**: 시스템 설정
- **Key Settings**:
  - `MONITORS`: NVR별 모니터 인덱스 및 캡처 영역
  - `GRID_LAYOUT`: 4x4 (16채널) 그리드 설정
  - `CHANNEL_MAPPING`: 채널별 위치/ROI 매핑
  - `DETECTION`: 캡처 주기, 자리비움 기준, 신뢰도 등

### web/app.py
- **Purpose**: Flask 웹 대시보드
- **Features**: 실시간 상태 조회, 직원 관리, CSV 업로드, 통계

## Database Schema

### employees
- `id`: Primary key
- `nvr_id`: NVR 식별자 (NVR1, NVR2)
- `channel`: 채널 번호 (1~16)
- `name`: 직원명
- `department`: 부서
- `employee_group`: 같은 이름 직원 그룹 ID
- `x1, y1, x2, y2`: ROI 좌표 (채널 이미지 내 상대 좌표)
- `active`: 활성 여부

### absence_records
- `nvr_id`, `channel`, `location`
- `start_time`, `end_time`, `duration_seconds`

### daily_stats
- `date`, `nvr_id`, `channel`
- `total_absence_seconds`, `absence_count`

### current_status
- `nvr_id`, `channel`
- `is_present`, `last_seen`, `absence_start`

## Code Conventions

### Language
- **Documentation**: Korean comments and docstrings
- **Variable names**: English (snake_case)
- **User-facing text**: Korean

### Style Guidelines
- Comprehensive docstrings for all functions
- Type hints for function parameters and returns
- Logging at appropriate levels (DEBUG, INFO, WARNING, ERROR)
- Exception handling with retry logic where appropriate
