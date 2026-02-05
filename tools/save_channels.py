"""채널별 전체 이미지 저장"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from capture import ScreenCapture
import cv2

print("=== NVR2 채널 이미지 저장 ===\n")

cap = ScreenCapture()
img = cap.capture_nvr("NVR2")
channels = cap.split_channels(img)

print(f"총 {len(channels)}개 채널 저장 중...\n")

for ch_num, ch_img in channels.items():
    filename = f"channel_NVR2_CH{ch_num:02d}.jpg"
    cv2.imwrite(filename, ch_img)
    print(f"[OK] {filename} 저장 완료 ({ch_img.shape[1]}x{ch_img.shape[0]})")

print("\n완료! 파일을 확인하여 ROI 좌표를 설정하세요.")
