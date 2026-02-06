# Product Overview

## CCTV 직원 자리 이탈 감지 시스템

Employee absence detection system using ADT Caps (Dahua OEM) NVR + 화면 캡쳐 방식 with YOLOv8 AI.

### Purpose
Automatically detect when employees leave their seats for more than 3 minutes and log the absence to a database for productivity monitoring.

### Key Features
- 화면 캡쳐 방식: NVR 뷰가드를 모니터에 전체화면 표시 → mss로 모니터 스크린샷 → 4x4 그리드 분할
- YOLOv8 AI 기반 사람 감지 (ROI별 자동 신뢰도 조정)
- 직원별 여러 ROI를 OR 조건으로 처리 (여러 카메라에 걸쳐 감지)
- Multi-NVR 지원 (듀얼 모니터, 각 모니터에 NVR 뷰가드 전체화면)
- Flask 웹 대시보드 (실시간 상태, 직원 관리, 통계)
- SQLite (로컬) / PostgreSQL (클라우드) 지원

### Target Environment
- Windows PC with 듀얼 모니터
- 각 모니터에 ADT Caps(Dahua) NVR 뷰가드 전체화면 표시
- mss로 모니터별 스크린샷 캡처 (네트워크 RTSP 사용하지 않음)
- CPU-based inference (GPU optional)
- Designed for office/workplace monitoring

### User Workflow
1. NVR 뷰가드를 각 모니터에 전체화면으로 띄움
2. `python main.py preview`로 캡처 영역 확인
3. ROI 설정 (직원 자리 영역 지정)
4. `python main.py`로 모니터링 + 웹 대시보드 시작
5. 시스템이 자동으로 자리비움 감지 및 기록
