# Technology Stack

## Core Technologies

### Language & Runtime
- **Python 3.8+** (recommended 3.10+)
- No build system required (interpreted language)

### Key Libraries
- **ultralytics** (≥8.0.0) - YOLOv8 deep learning model
- **opencv-python** (≥4.8.0) - Video processing and RTSP streaming
- **numpy** (≥1.24.0) - Numerical operations and array processing
- **sqlite3** (built-in) - Database management

### Architecture
- **Multi-threaded**: One thread per camera (up to 30 concurrent)
- **Event-driven**: Time-based triggers for absence detection
- **Singleton pattern**: YOLO model loaded once globally
- **Auto-reconnect**: Resilient RTSP connection handling

## Common Commands

### Environment Setup
```bash
# Create virtual environment (recommended)
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

### Running the System
```bash
# Initial setup (configure cameras and ROI)
python setup_tool.py

# Start monitoring
python main.py

# Stop monitoring
# Press Ctrl+C in terminal
```

### Database Operations
```bash
# Initialize database (automatic on first run)
python database.py

# Query logs programmatically
python -c "import database as db; from datetime import datetime; print(db.get_logs_by_date(datetime.now()))"
```

### Testing
```bash
# Test YOLO analyzer module
python analyzer.py

# Test database module
python database.py

# Individual test files
python test_rtsp_connection.py
python test_default_accounts.py
```

### Viewing Logs
```bash
# Real-time log monitoring (PowerShell)
Get-Content logs\cctv_monitor.log -Wait

# Real-time log monitoring (Linux/Mac)
tail -f logs/cctv_monitor.log
```

## Performance Considerations

### Optimization Settings
- Use **substream** (subtype=1) not mainstream for RTSP
- **1 FPS limit** enforced via `time.sleep(1)`
- **YOLOv8n** (Nano) model for minimal CPU usage
- **Buffer size = 1** for latest frame acquisition
- Thread-safe singleton YOLO model loading

### Resource Requirements
- **Minimum**: 8GB RAM, 4-core CPU, 100Mbps network
- **Recommended**: 16GB RAM, 8-core CPU, 1Gbps network
- **GPU**: Optional, improves inference speed but not required
