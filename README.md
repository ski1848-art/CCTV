# 📹 CCTV 직원 자리 이탈 감지 시스템

ADT 캡스(Dahua OEM) NVR을 활용한 **직원 자리 이탈 감지 및 생산성 넛지 시스템**입니다.

## 🎯 시스템 개요

- **목적**: 직원이 자리를 3분 이상 비우면 자동 감지하여 DB에 기록
- **방식**: YOLOv8 AI로 1초마다 사람 감지 → ROI(자리) 기반 재석/부재 판단
- **규모**: 일반 PC 1대로 30채널 동시 모니터링 가능
- **운영**: 24시간 무인 운영 (자동 재접속, 운영시간/점심시간 예외 처리)

---

## ⚡ 빠른 시작 가이드

### Step 1: 환경 준비
```bash
# 가상환경 생성 (권장)
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# 패키지 설치
pip install -r requirements.txt
```

### Step 2: 초기 설정
```bash
# 설정 도구 실행
python setup_tool.py
```
1. 카메라 추가 (RTSP URL 입력)
2. 직원 추가 (선택)
3. ROI(자리) 설정 (마우스로 드래그)

### Step 3: 모니터링 시작
```bash
python main.py
```

---

## 📋 사용자 준비사항 (중요!)

시스템을 사용하기 전에 아래 항목을 준비해주세요.

### 1️⃣ NVR 계정 정보

| 항목 | 설명 | 예시 |
|------|------|------|
| **IP 주소** | NVR의 네트워크 IP | `192.168.1.100` |
| **포트** | RTSP 포트 (기본 554) | `554` |
| **사용자 ID** | NVR 로그인 계정 | `admin` |
| **비밀번호** | NVR 로그인 비밀번호 | `password123` |

> ⚠️ **보안 주의**: 관리자 계정 대신 RTSP 전용 읽기 전용 계정을 만들어 사용하는 것을 권장합니다.

### 2️⃣ 카메라 채널 정보

각 카메라의 채널 번호와 위치를 파악해주세요.

| 채널 번호 | 위치/설명 | 모니터링 대상 |
|-----------|-----------|---------------|
| 1 | 1층 사무실 A | 자리 1~5 |
| 2 | 1층 사무실 B | 자리 6~10 |
| ... | ... | ... |

### 3️⃣ RTSP URL 형식

ADT 캡스(Dahua) NVR의 RTSP URL 형식:

```
rtsp://[사용자]:[비밀번호]@[IP]:[포트]/cam/realmonitor?channel=[채널번호]&subtype=[스트림타입]
```

**파라미터 설명:**
- `channel`: 카메라 채널 번호 (1, 2, 3, ...)
- `subtype`: 스트림 타입
  - `0`: 메인 스트림 (고화질, 고부하)
  - `1`: **서브 스트림 (저화질, 권장!)** ⭐

**예시:**
```
rtsp://admin:pass1234@192.168.1.100:554/cam/realmonitor?channel=1&subtype=1
```

> 💡 **성능 팁**: 반드시 `subtype=1` (서브스트림)을 사용하세요. 메인스트림 사용 시 CPU 부하가 급증합니다.

### 4️⃣ 직원 목록 (선택)

ROI에 직원을 배정하면 로그에 직원 이름이 기록됩니다.

| 이름 | 사번 | 자리 위치 |
|------|------|-----------|
| 홍길동 | EMP001 | 1층 A-1 |
| 김철수 | EMP002 | 1층 A-2 |
| ... | ... | ... |

### 5️⃣ PC 환경 요구사항

| 항목 | 최소 사양 | 권장 사양 |
|------|-----------|-----------|
| OS | Windows 10 / Linux | Windows 10/11 |
| Python | 3.8 이상 | 3.10 이상 |
| RAM | 8GB | 16GB |
| CPU | 4코어 | 8코어 |
| 네트워크 | 100Mbps | 1Gbps |

> ⚠️ **GPU 참고**: GPU가 있으면 YOLO 추론이 빨라지지만, 없어도 CPU로 충분히 동작합니다 (1 FPS 제한).

---

## 📁 파일 구조

```
CCTV/
├── requirements.txt    # 의존성 목록
├── database.py        # DB 모듈 (SQLite)
├── setup_tool.py      # 초기 설정 도구 ★ 먼저 실행
├── analyzer.py        # YOLO 분석 모듈
├── main.py            # 메인 실행 파일
├── cctv_monitor.db    # SQLite DB (자동 생성)
├── logs/              # 로그 파일 폴더 (자동 생성)
│   └── cctv_monitor.log
├── .cursorrules       # 개발 룰스
├── WORK_PLAN.md       # 작업 계획서
└── README.md          # 이 파일
```

---

## 🔧 설정 도구 사용법 (setup_tool.py)

### 메뉴 구성
```
[메뉴]
  1. 카메라 추가        - RTSP URL 등록
  2. 직원 추가          - 직원 정보 등록
  3. ROI(자리) 설정     - ★ 핵심 기능
  4. 현재 설정 상태 보기 - 등록된 정보 확인
  5. ROI 삭제           - 잘못 설정한 ROI 제거
  6. 카메라 연결 테스트  - RTSP 연결 확인
  0. 종료
```

### ROI 설정 방법
1. 메뉴에서 `3`을 선택
2. 설정할 카메라 선택
3. OpenCV 창에서 **마우스로 자리 영역을 드래그**
4. `SPACE` 또는 `ENTER`로 확정
5. 직원 배정 (선택)
6. 추가 ROI 설정 여부 선택

---

## ⏰ 운영 시간 설정

| 항목 | 시간 | 동작 |
|------|------|------|
| 운영시간 | 09:30 ~ 18:30 | 정상 모니터링 |
| 점심시간 | 11:45 ~ 12:45 | 부재 판정 제외 |
| 운영시간 외 | 18:30 ~ 09:30 | 분석 중단 (대기) |

> 시간 변경이 필요하면 `main.py` 상단의 상수를 수정하세요.

---

## 📊 데이터베이스 구조

### logs 테이블 (이탈 기록)
| 컬럼 | 타입 | 설명 |
|------|------|------|
| id | INTEGER | 로그 ID |
| seat_id | INTEGER | 자리 ID |
| start_time | TIMESTAMP | 이탈 시작 시간 |
| end_time | TIMESTAMP | 복귀 시간 |
| duration_sec | INTEGER | 이탈 지속 시간 (초) |

### 데이터 조회 예시
```python
import database as db

# 오늘 이탈 로그 조회
from datetime import datetime
logs = db.get_logs_by_date(datetime.now())

for log in logs:
    print(f"{log['user_name']}: {log['start_time']} ~ {log['end_time']} ({log['duration_sec']}초)")
```

---

## 🚨 문제 해결

### RTSP 연결 실패
1. **IP/포트 확인**: NVR에서 RTSP 포트(554)가 열려있는지 확인
2. **계정 확인**: 사용자 ID/비밀번호가 정확한지 확인
3. **방화벽 확인**: PC 방화벽에서 NVR IP 허용
4. **VLC 테스트**: VLC 미디어 플레이어에서 RTSP URL 테스트

### YOLO 모델 다운로드 실패
```bash
# 수동 다운로드
pip install ultralytics --upgrade
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
```

### 메모리 부족
- 카메라 수 줄이기 (MAX_CAMERAS 상수 조정)
- 서브스트림(subtype=1) 사용 확인
- 다른 프로그램 종료

---

## 📝 로그 확인

```bash
# 실시간 로그 확인 (Windows PowerShell)
Get-Content logs\cctv_monitor.log -Wait

# 실시간 로그 확인 (Linux/Mac)
tail -f logs/cctv_monitor.log
```

### 로그 레벨
- `INFO`: 연결 성공, 이탈 감지 등 주요 이벤트
- `WARNING`: 연결 실패, 재접속 시도 등
- `ERROR`: 예외 발생

---

## 🔄 업데이트 및 유지보수

### 카메라 추가/삭제
`setup_tool.py` 실행 후 메뉴에서 설정

### ROI 재설정
1. `setup_tool.py` → `5. ROI 삭제`로 기존 ROI 제거
2. `3. ROI(자리) 설정`으로 재설정

### 시스템 재시작
```bash
# main.py 실행 중인 터미널에서 Ctrl+C로 종료
# 다시 실행
python main.py
```

---

## 📞 지원

문제가 발생하면:
1. `logs/cctv_monitor.log` 파일 확인
2. 에러 메시지 캡처
3. NVR 설정 및 네트워크 환경 정보 준비

---

## 📜 라이선스

이 프로젝트는 내부 업무용으로 개발되었습니다.
