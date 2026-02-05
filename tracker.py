"""
자리비움 추적 모듈 - 감지 결과를 기반으로 상태 관리
"""

from datetime import datetime
from typing import Dict
from config import DETECTION, CHANNEL_MAPPING
from database import AttendanceDB


class AbsenceTracker:
    def __init__(self):
        self.db = AttendanceDB()
        self.absence_threshold = DETECTION["absence_threshold"]
        # 채널별 연속 부재 카운트 (threshold 도달 전까지)
        self.absence_counter: Dict[str, Dict[int, int]] = {}
        # 캡처 간격
        self.interval = DETECTION["capture_interval"]
    
    def _get_location(self, nvr_id: str, channel: int) -> str:
        """채널의 위치 정보 반환"""
        mapping = CHANNEL_MAPPING.get(nvr_id, {})
        channel_info = mapping.get(channel, {})
        return channel_info.get("location", "")
    
    def process_detection(self, nvr_id: str, channel: int, detected: bool) -> Dict:
        """
        감지 결과 처리
        Returns: {
            "status": "present" | "absent" | "away_started",
            "absence_seconds": int (현재 부재 시간),
            "event": dict or None (자리비움 종료 이벤트)
        }
        """
        # 카운터 초기화
        if nvr_id not in self.absence_counter:
            self.absence_counter[nvr_id] = {}
        if channel not in self.absence_counter[nvr_id]:
            self.absence_counter[nvr_id][channel] = 0
        
        location = self._get_location(nvr_id, channel)
        
        if detected:
            # 사람 감지됨 - 카운터 리셋
            prev_count = self.absence_counter[nvr_id][channel]
            self.absence_counter[nvr_id][channel] = 0
            
            # DB 업데이트 (복귀 처리)
            event = self.db.update_status(nvr_id, channel, True, location)
            
            return {
                "status": "present",
                "absence_seconds": 0,
                "event": event  # 자리비움 종료 시 기록 반환
            }
        else:
            # 사람 미감지 - 카운터 증가
            self.absence_counter[nvr_id][channel] += self.interval
            absence_seconds = self.absence_counter[nvr_id][channel]
            
            if absence_seconds >= self.absence_threshold:
                # threshold 도달 - 자리비움으로 기록
                self.db.update_status(nvr_id, channel, False, location)
                return {
                    "status": "absent",
                    "absence_seconds": absence_seconds,
                    "event": None
                }
            else:
                # 아직 threshold 미도달
                return {
                    "status": "away_started",
                    "absence_seconds": absence_seconds,
                    "event": None
                }
    
    def process_all(self, detection_results: Dict) -> Dict:
        """
        모든 NVR/채널 감지 결과 처리
        detection_results: {
            "NVR1": {
                1: {"total_detected": bool, "total_count": int, "rois": [...]}, 
                2: {...}, 
                ...
            },
            "NVR2": {...}
        }
        """
        results = {}
        events = []
        
        for nvr_id, channels in detection_results.items():
            results[nvr_id] = {}
            for channel, detection in channels.items():
                # ROI가 있으면 ROI별 처리, 없으면 전체 처리
                if detection.get("rois"):
                    # ROI별 처리
                    roi_results = []
                    for roi_info in detection["rois"]:
                        # ROI별로 개별 추적 (nvr_id + channel + roi_name을 키로 사용)
                        roi_key = f"{nvr_id}_CH{channel}_{roi_info['name']}"
                        result = self.process_detection(
                            nvr_id, channel, roi_info["detected"]
                        )
                        result["roi_name"] = roi_info["name"]
                        result["detected"] = roi_info["detected"]  # 감지 여부 추가
                        result["count"] = roi_info["count"]  # 사람 수 추가
                        roi_results.append(result)
                        
                        if result["event"]:
                            event = result["event"].copy()
                            event["roi_name"] = roi_info["name"]
                            events.append(event)
                    
                    results[nvr_id][channel] = {
                        "has_rois": True,
                        "total_detected": detection["total_detected"],
                        "total_count": detection["total_count"],
                        "rois": roi_results
                    }
                else:
                    # 전체 채널 처리 (기존 방식)
                    result = self.process_detection(
                        nvr_id, channel, detection["total_detected"]
                    )
                    results[nvr_id][channel] = result
                    
                    if result["event"]:
                        events.append(result["event"])
        
        return {
            "results": results,
            "events": events,
            "timestamp": datetime.now().isoformat()
        }
    
    def process_all_grouped(self, detection_results: Dict) -> Dict:
        """
        직원별 OR 조건 감지 결과 처리
        detection_results: {
            "NVR1": {
                "이즈강": {"detected": bool, "count": int, "main_channel": 1, "rois": [...]},
                "변홍주": {...}
            },
            "NVR2": {...}
        }
        """
        results = {}
        events = []
        
        for nvr_id, employees in detection_results.items():
            results[nvr_id] = {}
            
            for employee_name, detection in employees.items():
                main_channel = detection["main_channel"]
                detected = detection["detected"]
                
                # 직원별 추적 (메인 채널 기준으로 저장)
                location = self._get_location(nvr_id, main_channel)
                
                result = self.process_detection(
                    nvr_id, main_channel, detected
                )
                result["employee_name"] = employee_name
                result["detected"] = detected
                result["count"] = detection["count"]
                result["rois"] = detection["rois"]
                
                # 결과 저장 (직원명을 키로)
                if main_channel not in results[nvr_id]:
                    results[nvr_id][main_channel] = []
                
                results[nvr_id][main_channel].append(result)
                
                if result["event"]:
                    event = result["event"].copy()
                    event["employee_name"] = employee_name
                    events.append(event)
        
        return {
            "results": results,
            "events": events,
            "timestamp": datetime.now().isoformat()
        }
    
    def get_summary(self) -> Dict:
        """현재 상태 요약"""
        status = self.db.get_current_status()
        daily = self.db.get_daily_stats()
        
        present_count = sum(1 for s in status if s["is_present"])
        absent_count = len(status) - present_count
        
        return {
            "total_channels": len(status),
            "present": present_count,
            "absent": absent_count,
            "current_status": status,
            "daily_stats": daily
        }


if __name__ == "__main__":
    tracker = AbsenceTracker()
    print("AbsenceTracker 초기화 완료")
