# 📋 작업 계획서: CCTV 직원 자리 이탈 감지 시스템

## 📅 프로젝트 정보
- **프로젝트명**: 직원 자리 이탈 감지 및 생산성 넛지 시스템
- **작성일**: 2026-02-03
- **목표**: ADT 캡스 NVR 활용 30채널 실시간 모니터링

---

## 🔢 개발 단계별 계획

### Phase 1: 환경 구성
| 순서 | 작업 | 산출물 | 예상 소요 |
|------|------|--------|-----------|
| 1-1 | 의존성 정의 | `requirements.txt` | 5분 |
| 1-2 | DB 스키마 설계 및 구현 | `database.py` | 15분 |

### Phase 2: 도구 개발
| 순서 | 작업 | 산출물 | 예상 소요 |
|------|------|--------|-----------|
| 2-1 | ROI 설정 도구 개발 | `setup_tool.py` | 20분 |
| 2-2 | YOLO 분석 모듈 개발 | `analyzer.py` | 20분 |

### Phase 3: 메인 시스템
| 순서 | 작업 | 산출물 | 예상 소요 |
|------|------|--------|-----------|
| 3-1 | 멀티스레드 관리자 개발 | `main.py` | 30분 |
| 3-2 | Auto-reconnect 구현 | `main.py` | 포함 |
| 3-3 | 운영시간/점심시간 예외처리 | `main.py` | 포함 |

### Phase 4: 문서화
| 순서 | 작업 | 산출물 | 예상 소요 |
|------|------|--------|-----------|
| 4-1 | 사용자 가이드 작성 | `README.md` | 15분 |

---

## 📁 파일별 상세 구현 계획

### 1. `requirements.txt`
```
ultralytics>=8.0.0    # YOLOv8 모델
opencv-python>=4.8.0  # 영상 처리
numpy>=1.24.0         # 배열 연산
```

### 2. `database.py`
**목적**: SQLite DB 초기화 및 CRUD 함수 제공

**함수 목록**:
| 함수명 | 설명 |
|--------|------|
| `init_db()` | 테이블 생성 (users, cameras, seats, logs) |
| `add_user(name, employee_id)` | 직원 추가 |
| `add_camera(name, rtsp_url)` | 카메라 추가 |
| `add_seat(camera_id, user_id, x1, y1, x2, y2)` | ROI 좌표 저장 |
| `get_all_cameras()` | 전체 카메라 목록 조회 |
| `get_seats_by_camera(camera_id)` | 카메라별 ROI 조회 |
| `insert_absence_log(seat_id, start_time, end_time, duration)` | 이탈 로그 저장 |

**테이블 스키마**:
```sql
users (id, name, employee_id)
cameras (id, name, rtsp_url, status)
seats (id, camera_id, user_id, x1, y1, x2, y2)
logs (id, seat_id, start_time, end_time, duration_sec)
```

### 3. `setup_tool.py`
**목적**: 관리자가 최초 실행하여 ROI(자리) 좌표 설정

**동작 흐름**:
1. 카메라 선택 (목록 출력)
2. RTSP 스트림에서 1프레임 캡처
3. `cv2.selectROI()`로 사각형 드래그
4. 직원 선택 (목록 출력)
5. `seats` 테이블에 좌표 저장
6. 추가 ROI 설정 여부 확인 → 반복 또는 종료

**UI 요소**:
- 콘솔 기반 메뉴
- OpenCV 창에 현재 ROI 표시

### 4. `analyzer.py`
**목적**: YOLO 모델 로드 및 사람 감지 로직

**함수 목록**:
| 함수명 | 설명 |
|--------|------|
| `load_model()` | YOLOv8n 모델 싱글톤 로드 |
| `detect_persons(frame, conf_threshold)` | 프레임에서 사람 BBox 추출 |
| `calculate_iou(box1, box2)` | 두 박스의 IoU 계산 |
| `check_presence(person_boxes, roi_list)` | ROI별 재석/부재 판정 |

**주요 로직**:
- Person 클래스(0)만 필터링
- Confidence 0.5 이상만 사용
- IoU 0.1 이상이면 해당 ROI에 "재석"

### 5. `main.py`
**목적**: 30채널 멀티스레드 관리 및 메인 실행

**클래스/함수 목록**:
| 이름 | 설명 |
|------|------|
| `CameraMonitor` | 개별 카메라 모니터링 스레드 클래스 |
| `is_work_time()` | 운영시간(09:30~18:30) 체크 |
| `is_lunch_time()` | 점심시간(11:45~12:45) 체크 |
| `main()` | 메인 진입점 |

**CameraMonitor 동작 흐름**:
```
while True:
    1. RTSP 연결 시도 (실패 시 5초 대기 후 재시도)
    2. 운영시간 체크 → 외이면 60초 sleep
    3. 1초 대기 (1 FPS 제한)
    4. 프레임 읽기 → YOLO 추론
    5. ROI별 재석/부재 판정
    6. 점심시간이면 부재 타이머 일시정지
    7. 3분 연속 부재 → DB 로그 저장
```

**예외 처리**:
- 연결 끊김 → 자동 재연결
- 프레임 읽기 실패 → 스킵
- 예상치 못한 에러 → 로그 후 계속 실행

---

## 🔧 기술적 고려사항

### 성능 최적화
| 항목 | 방법 |
|------|------|
| YOLO 모델 | 전역 1회 로드 (싱글톤) |
| FPS 제한 | `time.sleep(1)` + 타임스탬프 체크 |
| 메모리 | 프레임 버퍼 미사용, 즉시 처리 |
| CPU | Sub-stream 사용으로 해상도 최소화 |

### 안정성
| 항목 | 방법 |
|------|------|
| RTSP 끊김 | 5초 간격 무한 재접속 |
| 스레드 크래시 | try-except로 자동 복구 |
| DB 오류 | 3회 재시도 후 스킵 |

---

## ✅ 완료 기준 (Definition of Done)

1. [ ] 5개 파일 모두 작성 완료
2. [ ] 모든 함수에 한글 주석 포함
3. [ ] 문법 오류 없음 (Python 3.8+ 호환)
4. [ ] RTSP 연결 테스트 가능한 상태
5. [ ] README.md에 실행 방법 명시

---

## ⚠️ 사용자 준비사항 (미리 보기)

개발 완료 후 사용자가 준비해야 할 항목:
1. **NVR 계정 정보**: RTSP 접속용 ID/PW
2. **카메라 채널 정보**: 각 채널 번호 및 위치
3. **직원 목록**: 자리 배치도와 매칭할 직원 정보
4. **Python 환경**: Python 3.8 이상 설치

(상세 내용은 README.md에서 안내)
