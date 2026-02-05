@echo off
chcp 65001
echo === ROI 자동 설정 도구 ===
echo.
echo 채널 이미지를 확인하고 ROI를 설정합니다.
echo.
echo 1. NVR2 CH1 (이재원, 이주강)
echo 2. NVR2 CH2 (변홍주)
echo 3. NVR2 CH4 (변홍주)
echo.

start "" channel_NVR2_CH01.jpg
start "" channel_NVR2_CH02.jpg
start "" channel_NVR2_CH04.jpg

echo 이미지를 확인하고 좌표를 메모하세요.
echo.
echo 이미지 크기: 480 x 270
echo.
pause

python update_roi.py
