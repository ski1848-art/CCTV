# Product Overview

## CCTV 직원 자리 이탈 감지 시스템

Employee absence detection system using ADT Caps (Dahua OEM) NVR cameras with YOLOv8 AI.

### Purpose
Automatically detect when employees leave their seats for more than 3 minutes and log the absence to a database for productivity monitoring.

### Key Features
- Real-time person detection using YOLOv8 AI (1 FPS)
- ROI-based seat occupancy tracking
- Multi-camera support (up to 30 channels simultaneously)
- 24/7 unattended operation with auto-reconnect
- Working hours and lunch break exception handling
- SQLite database logging of absence events

### Target Environment
- Single PC monitoring 30 camera channels
- RTSP stream from Dahua/ADT Caps NVR
- CPU-based inference (GPU optional)
- Designed for office/workplace monitoring

### User Workflow
1. Run `setup_tool.py` to configure cameras and ROI zones
2. Run `main.py` to start monitoring
3. System automatically logs absences exceeding 3 minutes
4. Query database for absence reports and statistics
