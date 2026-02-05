"""
설정 파일 - 모니터, 채널, 감지 설정
"""

# 모니터별 캡처 영역 (x, y, width, height)
# 실제 환경에 맞게 조정 필요
MONITORS = {
    "NVR1": {
        "name": "6층/7층/서버실",
        "monitor_index": 0,  # 첫 번째 모니터
        "region": None,  # None이면 전체 모니터 캡처
    },
    "NVR2": {
        "name": "8층",
        "monitor_index": 1,  # 두 번째 모니터
        "region": (0, 0, 1920, 1080),  # 전체 화면 (1920x1080, 채널당 270)
    }
}

# 16채널 그리드 레이아웃 (4x4)
GRID_LAYOUT = {
    "rows": 4,
    "cols": 4,
    "total_channels": 16
}

# 채널별 위치 매핑 및 ROI(관심영역) 설정
# ROI: 각 직원 자리의 좌표 (x1, y1, x2, y2) - 채널 이미지 내 상대 좌표
# roi가 없으면 채널 전체를 검사
CHANNEL_MAPPING = {
    "NVR1": {
        1: {
            "location": "6층", 
            "description": "",
            "rois": []  # 예: [{"name": "김철수", "box": (100, 50, 300, 250)}]
        },
        2: {"location": "6층", "description": "", "rois": []},
        3: {"location": "6층", "description": "", "rois": []},
        3: {"location": "6층", "description": "", "rois": []},
        4: {"location": "6층", "description": "", "rois": []},
        5: {"location": "6층", "description": "", "rois": []},
        6: {"location": "6층", "description": "", "rois": []},
        7: {"location": "7층", "description": "", "rois": []},
        8: {"location": "7층", "description": "", "rois": []},
        9: {"location": "7층", "description": "", "rois": []},
        10: {"location": "7층", "description": "", "rois": []},
        11: {"location": "7층", "description": "", "rois": []},
        12: {"location": "7층", "description": "", "rois": []},
        13: {"location": "서버실", "description": "", "rois": []},
        14: {"location": "서버실", "description": "", "rois": []},
        15: {"location": "", "description": "미사용", "rois": []},
        16: {"location": "", "description": "미사용", "rois": []},
    },
    "NVR2": {
        1: {"location": "8층", "description": "", "rois": []},
        2: {"location": "8층", "description": "", "rois": []},
        3: {"location": "8층", "description": "", "rois": []},
        4: {"location": "8층", "description": "", "rois": []},
        5: {"location": "8층", "description": "", "rois": []},
        6: {"location": "8층", "description": "", "rois": []},
        7: {"location": "8층", "description": "", "rois": []},
        8: {"location": "8층", "description": "", "rois": []},
        9: {"location": "8층", "description": "", "rois": []},
        10: {"location": "8층", "description": "", "rois": []},
        11: {"location": "8층", "description": "", "rois": []},
        12: {"location": "8층", "description": "", "rois": []},
        13: {"location": "8층", "description": "", "rois": []},
        14: {"location": "8층", "description": "", "rois": []},
        15: {"location": "8층", "description": "", "rois": []},
        16: {"location": "8층", "description": "", "rois": []},
    }
}

# 감지 설정
DETECTION = {
    "capture_interval": 60,  # 캡처 주기 (초)
    "absence_threshold": 60,  # 자리비움 판단 기준 (초) - 1분 (테스트용)
    "confidence_threshold": 0.10,  # YOLO 감지 신뢰도 (낮춤 - CCTV 화질용)
}

# 데이터베이스
# 환경변수 DATABASE_URL이 있으면 PostgreSQL, 없으면 SQLite 사용
import os
DATABASE = {
    "path": os.environ.get("DATABASE_URL", "attendance.db")
}

# 웹 서버
WEB = {
    "host": "0.0.0.0",
    "port": 5000,
    "debug": False  # 디버그 모드 끔 (재시작 방지)
}
