# CCTV 자리비움 모니터링 시스템

캡스 뷰가드 화면을 캡처하여 임직원 자리비움을 자동 감지하는 시스템

## 구조

```
CCTV/
├── config.py      # 설정 (모니터, 채널 매핑)
├── capture.py     # 화면 캡처
├── detector.py    # YOLO 사람 감지
├── tracker.py     # 자리비움 추적
├── database.py    # SQLite DB
├── main.py        # 메인 실행
└── web/           # 웹 대시보드
```

## 설치

```bash
pip install -r requirements.txt
```

## 사전 준비

1. 캡스 뷰가드 2개 창을 각 모니터에 전체화면으로 띄움
   - 모니터 1: NVR1 (6층/7층/서버실)
   - 모니터 2: NVR2 (8층)

2. `config.py`에서 모니터 인덱스 확인/수정

## 실행

```bash
# 1. ROI(직원 자리) 좌표 설정
python roi_selector.py
# → 마우스로 드래그해서 각 직원 자리 영역 선택
# → 생성된 코드를 config.py에 붙여넣기

# 2. 캡처 영역 미리보기 (그리드와 채널 번호 표시)
python main.py preview

# 3. 캡처만 테스트
python main.py capture

# 4. 테스트 (캡처 + 감지)
python main.py test

# 5. 웹 대시보드와 함께 실행
python main.py web

# 또는 그냥 실행 (기본: 웹과 함께)
python main.py
```

## 웹 대시보드

### 모니터링 페이지
http://localhost:5000

- 실시간 자리 현황
- 일별 자리비움 통계
- ROI별 개별 직원 추적

### 관리자 페이지 ⚙️
http://localhost:5000/admin

- **직원 관리**: 추가/수정/삭제
- **CSV 업로드**: 60명도 한 번에 등록
- **CSV 다운로드**: 백업 및 수정
- **실시간 적용**: DB 업데이트 시 즉시 반영

## 설정

`config.py`에서 조정:

- `MONITORS`: 모니터 인덱스
- `CHANNEL_MAPPING`: 채널별 위치/직원 매핑
- `DETECTION.capture_interval`: 캡처 주기 (기본 60초)
- `DETECTION.absence_threshold`: 자리비움 기준 (기본 600초 = 10분)

## ROI(관심영역) 설정

한 채널에 여러 직원이 보이는 경우, 각 직원 자리 영역을 지정할 수 있습니다.

### ROI 설정 방법

1. **ROI 선택 도구 실행**
```bash
python roi_selector.py
```

2. **NVR ID와 채널 번호 입력**
   - 예: NVR1, 채널 3

3. **마우스로 영역 선택**
   - 직원 자리를 마우스로 드래그
   - 'n' 키 누르고 이름 입력 (예: 김철수)
   - 여러 명이면 반복

4. **완료**
   - 'q' 키: 저장 및 종료
   - 생성된 코드를 `config.py`에 복사

### 설정 예시

```python
CHANNEL_MAPPING = {
    "NVR1": {
        3: {
            "location": "6층",
            "description": "",
            "rois": [
                {"name": "김철수", "box": (50, 30, 250, 300)},
                {"name": "이영희", "box": (270, 30, 470, 300)},
                {"name": "박민수", "box": (490, 30, 620, 300)},
            ]
        },
        # ROI 없는 채널은 전체 검사
        4: {"location": "6층", "description": "", "rois": []},
    }
}
```

ROI를 설정하면 **각 직원별로 개별 자리비움 추적**이 가능합니다!

## 🌟 웹 관리자로 간편하게 관리 (추천!)

### 방법 1: 웹에서 직원 추가

1. 웹 브라우저에서 http://localhost:5000/admin 접속
2. **"+ 직원 추가"** 버튼 클릭
3. NVR, 채널, 직원명, 좌표 입력
4. 저장

### 방법 2: CSV로 대량 등록 (60명 한번에!)

1. **좌표 확인 도구 사용**
   ```bash
   python coordinate_helper.py
   ```
   - 각 채널의 직원 자리를 클릭해서 좌표 확인
   - 'c' 키를 눌러 CSV 형식으로 복사

2. **Excel에서 정리**
   - `employees.csv` 파일 열기
   - 복사한 좌표 붙여넣기
   - 직원명, 부서 수정

3. **웹에서 업로드**
   - http://localhost:5000/admin 접속
   - **"📥 CSV 가져오기"** 버튼
   - 파일 선택 → 업로드

4. **완료!**
   - DB에 저장됨
   - 즉시 모니터링 시작

### 방법 3: CSV 명령어로 직접 적용

```bash
python csv_to_config.py        # CSV → DB 자동 적용
python csv_to_config.py stats  # 통계 확인
```

### 장점

- ✅ **웹에서 모든 관리**: 코드 수정 불필요
- ✅ **즉시 반영**: DB 업데이트 시 실시간 적용
- ✅ **CSV 백업**: 언제든 다운로드/업로드
- ✅ **유지보수 쉬움**: 자리이동, 퇴사, 입사 → 웹에서 클릭 몇 번
- ✅ **대량 관리**: 60명도 CSV로 한 번에
