# Project Structure

## File Organization

```
CCTV/
├── main.py              # Main execution file - multi-threaded monitoring
├── database.py          # Database module - SQLite CRUD operations
├── analyzer.py          # YOLO analysis module - person detection
├── setup_tool.py        # Setup tool - ROI configuration (run first)
├── requirements.txt     # Python dependencies
├── README.md            # User documentation (Korean)
├── WORK_PLAN.md         # Development plan and specifications
├── .cursorrules         # Development guidelines
├── cctv_monitor.db      # SQLite database (auto-generated)
├── logs/                # Log files directory (auto-generated)
│   └── cctv_monitor.log
└── test_*.py            # Test files for various components
```

## Module Responsibilities

### main.py
- **Purpose**: Main entry point for monitoring system
- **Key Classes**:
  - `CameraMonitor`: Thread class for individual camera monitoring
  - `MonitorManager`: Manages all camera threads and lifecycle
- **Responsibilities**:
  - Multi-threaded camera management (up to 30 threads)
  - RTSP connection with auto-reconnect
  - Working hours and lunch break logic
  - 3-minute absence threshold detection
  - Database logging of absence events

### database.py
- **Purpose**: SQLite database abstraction layer
- **Tables**:
  - `users`: Employee information
  - `cameras`: Camera/RTSP configuration
  - `seats`: ROI coordinates and employee assignments
  - `logs`: Absence event records
- **Key Functions**:
  - `init_db()`: Initialize database schema
  - `add_camera()`, `add_user()`, `add_seat()`: Insert operations
  - `get_seats_by_camera()`: Retrieve ROI for specific camera
  - `insert_absence_log()`: Log absence events
  - `get_logs_by_date()`: Query absence records

### analyzer.py
- **Purpose**: YOLOv8 person detection and ROI presence checking
- **Key Components**:
  - `YOLOModelManager`: Singleton pattern for model loading
  - `detect_persons()`: Extract person bounding boxes from frame
  - `calculate_iou()`: Intersection over Union calculation
  - `check_presence()`: Determine seat occupancy status
  - `analyze_frame()`: Combined detection and presence check
- **Detection Logic**:
  - Filter for person class (ID=0) only
  - Confidence threshold: 0.5
  - IoU threshold: 0.1 for presence detection
  - Overlap ratio: 0.3 for lenient detection

### setup_tool.py
- **Purpose**: Interactive configuration tool for initial setup
- **Features**:
  - Add cameras with RTSP URLs
  - Add employees
  - Configure ROI zones using mouse selection
  - Assign employees to seats
  - Test camera connections
  - View current configuration
  - Delete ROI zones
- **UI**: Console-based menu with OpenCV window for ROI selection

## Database Schema

### users
- `id`: Primary key
- `name`: Employee name
- `employee_id`: Employee ID (optional, unique)
- `created_at`: Timestamp

### cameras
- `id`: Primary key
- `name`: Camera name/location
- `rtsp_url`: RTSP stream URL
- `status`: 'active' or 'inactive'
- `created_at`: Timestamp

### seats
- `id`: Primary key
- `camera_id`: Foreign key to cameras
- `user_id`: Foreign key to users (nullable)
- `seat_name`: Optional seat label
- `x1, y1, x2, y2`: ROI bounding box coordinates
- `created_at`: Timestamp

### logs
- `id`: Primary key
- `seat_id`: Foreign key to seats
- `start_time`: Absence start timestamp
- `end_time`: Absence end timestamp (nullable)
- `duration_sec`: Total absence duration in seconds
- `created_at`: Timestamp

## Code Conventions

### Language
- **Documentation**: Korean comments and docstrings
- **Variable names**: English (snake_case)
- **User-facing text**: Korean

### Style Guidelines
- Comprehensive docstrings for all functions
- Type hints for function parameters and returns
- Logging at appropriate levels (DEBUG, INFO, WARNING, ERROR)
- Exception handling with retry logic where appropriate
- Thread-safe operations for shared resources

### Constants
- Defined at module top in UPPER_SNAKE_CASE
- Time settings: `WORK_START_TIME`, `LUNCH_START_TIME`, etc.
- Thresholds: `ABSENCE_THRESHOLD_SEC`, `IOU_THRESHOLD`, etc.
- Limits: `MAX_CAMERAS`, `FRAME_INTERVAL_SEC`, etc.

### Threading
- Daemon threads for camera monitors
- Thread-safe database connections (new connection per operation)
- Singleton YOLO model with lock protection
- Graceful shutdown via stop events
