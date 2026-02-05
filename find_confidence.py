"""변홍주 CH4에서 1명 감지되는 신뢰도 찾기"""
from capture import ScreenCapture
from detector import PersonDetector

cap = ScreenCapture()
img = cap.capture_nvr('NVR2')
channels = cap.split_channels(img)

roi = (155, 171, 324, 265)  # 변홍주 CH4
ch4 = channels[4]

print("변홍주 CH4 신뢰도별 감지 수")
for conf in [0.50, 0.45, 0.40, 0.35, 0.30, 0.25, 0.20, 0.15, 0.10, 0.05]:
    detector = PersonDetector()
    detector.confidence = conf
    result = detector.detect(ch4, roi=roi)
    mark = "← 1명!" if result['count'] == 1 else ""
    print(f"  {conf}: {result['count']}명 {mark}")
