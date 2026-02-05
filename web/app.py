"""
웹 대시보드 - Flask 기반
로컬/클라우드 둘 다 지원
"""

import sys
import os

# 상위 디렉토리를 path에 추가 (로컬 실행용)
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

from flask import Flask, render_template, jsonify, request, send_file
from datetime import date, datetime
import csv
import io
from database import AttendanceDB
from config import WEB, CHANNEL_MAPPING

app = Flask(__name__)
db = AttendanceDB()


@app.route('/')
def index():
    """메인 대시보드"""
    return render_template('index.html')


@app.route('/api/status')
def api_status():
    """현재 상태 API (등록된 직원만, OR 조건)"""
    status = db.get_current_status()
    
    # 모든 직원 ROI 정보 가져오기
    all_rois = db.get_all_employee_rois()
    
    # 직원명별로 그룹화
    from collections import defaultdict
    employee_status_map = defaultdict(lambda: {"channels": [], "is_present": None})
    
    for roi in all_rois:
        name = roi["name"]
        nvr_id = roi["nvr_id"]
        channel = roi["channel"]
        
        # 해당 채널 상태 찾기
        channel_status = next((s for s in status if s["nvr_id"] == nvr_id and s["channel"] == channel), None)
        
        if channel_status:
            employee_status_map[name]["channels"].append({
                "nvr_id": nvr_id,
                "channel": channel,
                "is_present": channel_status["is_present"],
                "last_seen": channel_status["last_seen"],
                "absence_start": channel_status["absence_start"]
            })
    
    # 직원별 OR 조건 적용
    result = []
    for name, emp_data in employee_status_map.items():
        # OR 조건: 하나라도 present면 present
        is_present = any(ch["is_present"] for ch in emp_data["channels"])
        
        # 메인 채널 (첫 번째)
        main_ch = emp_data["channels"][0] if emp_data["channels"] else {}
        
        mapping = CHANNEL_MAPPING.get(main_ch.get("nvr_id", ""), {}).get(main_ch.get("channel", 0), {})
        
        result.append({
            "nvr_id": main_ch.get("nvr_id", ""),
            "channel": main_ch.get("channel", 0),
            "employee_name": name,
            "is_present": is_present,
            "last_seen": main_ch.get("last_seen"),
            "absence_start": main_ch.get("absence_start"),
            "location": mapping.get("location", ""),
            "roi_count": len(emp_data["channels"])
        })
    
    return jsonify({
        "status": result,
        "timestamp": datetime.now().isoformat()
    })


@app.route('/api/daily')
@app.route('/api/daily/<date_str>')
def api_daily(date_str=None):
    """일별 통계 API (직원별로 그룹화, 등록 시점 이후만)"""
    if date_str:
        target_date = date.fromisoformat(date_str)
    else:
        target_date = date.today()
    
    all_employees = db.get_all_employees()
    
    # 직원별로 그룹화 (등록 시점 고려)
    from collections import defaultdict
    employee_stats = defaultdict(lambda: {
        "total_absence_seconds": 0,
        "absence_count": 0,
        "channels": [],
        "locations": set(),
        "created_at": None
    })
    
    # 직원별 등록 시점 및 채널 정보 수집
    for emp in all_employees:
        name = emp["name"]
        if employee_stats[name]["created_at"] is None:
            employee_stats[name]["created_at"] = emp["created_at"]
        employee_stats[name]["channels"].append(f"{emp['nvr_id']}-CH{emp['channel']}")
        employee_stats[name]["locations"].add(emp.get("department", "") or "")
    
    # 직원별 자리비움 기록 조회 (등록 시점 이후만)
    for name, data in employee_stats.items():
        # 해당 직원의 모든 ROI 조회
        emp_rois = [e for e in all_employees if e["name"] == name]
        
        total_seconds = 0
        total_count = 0
        
        for emp in emp_rois:
            # 해당 채널의 자리비움 기록 조회 (등록 시점 이후)
            created_at = emp.get("created_at")
            if created_at:
                # 등록일 이후의 기록만 조회
                history = db.get_absence_history(
                    nvr_id=emp["nvr_id"],
                    channel=emp["channel"],
                    start_date=target_date,
                    end_date=target_date
                )
                
                # 등록 시점 이후 기록만 필터링
                for record in history:
                    record_time = record.get("start_time", "")
                    if record_time:
                        # 문자열 비교로 시간 체크
                        if str(record_time) >= str(created_at):
                            total_seconds += record.get("duration_seconds", 0) or 0
                            total_count += 1
        
        employee_stats[name]["total_absence_seconds"] = total_seconds
        employee_stats[name]["absence_count"] = total_count
    
    # 결과 정리
    result_stats = []
    for name, data in employee_stats.items():
        result_stats.append({
            "employee_name": name,
            "total_absence_seconds": data["total_absence_seconds"],
            "absence_count": data["absence_count"],
            "channels": ", ".join(set(data["channels"])),
            "location": ", ".join(data["locations"]) if data["locations"] else ""
        })
    
    # 이름순 정렬
    result_stats.sort(key=lambda x: x["employee_name"])
    
    return jsonify({
        "date": target_date.isoformat(),
        "stats": result_stats
    })


@app.route('/api/history')
def api_history():
    """자리비움 이력 API"""
    history = db.get_absence_history()
    return jsonify({"history": history})


# ===== 관리자 페이지 =====

@app.route('/admin')
def admin():
    """관리자 페이지"""
    return render_template('admin.html')


@app.route('/api/admin/employees')
def api_admin_employees():
    """전체 직원 목록 조회"""
    active_only = request.args.get('active', 'true').lower() == 'true'
    employees = db.get_all_employees(active_only=active_only)
    return jsonify({"employees": employees})


@app.route('/api/admin/employees', methods=['POST'])
def api_admin_add_employee():
    """직원 추가"""
    data = request.json
    
    try:
        employee_id = db.add_employee(
            nvr_id=data['nvr_id'],
            channel=int(data['channel']),
            name=data['name'],
            x1=int(data['x1']),
            y1=int(data['y1']),
            x2=int(data['x2']),
            y2=int(data['y2']),
            department=data.get('department', '')
        )
        return jsonify({"success": True, "id": employee_id})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@app.route('/api/admin/employees/<int:employee_id>', methods=['PUT'])
def api_admin_update_employee(employee_id):
    """직원 정보 수정"""
    data = request.json
    
    try:
        success = db.update_employee(employee_id, **data)
        return jsonify({"success": success})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@app.route('/api/admin/employees/<int:employee_id>', methods=['DELETE'])
def api_admin_delete_employee(employee_id):
    """직원 삭제"""
    soft_delete = request.args.get('soft', 'true').lower() == 'true'
    
    try:
        success = db.delete_employee(employee_id, soft_delete=soft_delete)
        return jsonify({"success": success})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@app.route('/api/admin/employees/csv/export')
def api_admin_export_csv():
    """CSV 내보내기"""
    employees = db.get_all_employees(active_only=True)
    
    # CSV 생성
    output = io.StringIO()
    writer = csv.writer(output)
    
    # 헤더
    writer.writerow(['NVR', '채널', '직원명', '부서', 'x1', 'y1', 'x2', 'y2'])
    
    # 데이터
    for emp in employees:
        writer.writerow([
            emp['nvr_id'],
            emp['channel'],
            emp['name'],
            emp['department'] or '',
            emp['x1'],
            emp['y1'],
            emp['x2'],
            emp['y2']
        ])
    
    # 파일로 전송
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8-sig')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'employees_{datetime.now().strftime("%Y%m%d")}.csv'
    )


@app.route('/api/admin/employees/csv/import', methods=['POST'])
def api_admin_import_csv():
    """CSV 가져오기"""
    if 'file' not in request.files:
        return jsonify({"success": False, "error": "파일이 없습니다"}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({"success": False, "error": "파일이 선택되지 않았습니다"}), 400
    
    try:
        # CSV 파싱
        stream = io.StringIO(file.stream.read().decode('utf-8-sig'))
        reader = csv.DictReader(stream)
        
        employees = []
        for row in reader:
            employees.append({
                'nvr_id': row['NVR'].strip(),
                'channel': int(row['채널']),
                'name': row['직원명'].strip(),
                'department': row.get('부서', '').strip(),
                'x1': int(row['x1']),
                'y1': int(row['y1']),
                'x2': int(row['x2']),
                'y2': int(row['y2'])
            })
        
        # 기존 데이터 삭제 여부
        if request.form.get('replace', 'false').lower() == 'true':
            db.clear_all_employees()
        
        # 대량 삽입
        count = db.bulk_insert_employees(employees)
        
        return jsonify({"success": True, "count": count})
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@app.route('/api/admin/config/generate', methods=['POST'])
def api_admin_generate_config():
    """config.py 자동 생성 (DB → config.py)"""
    try:
        # DB에서 직원 정보 읽기
        employees = db.get_all_employees(active_only=True)
        
        # NVR/채널별로 그룹화
        from collections import defaultdict
        grouped = defaultdict(lambda: defaultdict(list))
        
        for emp in employees:
            grouped[emp['nvr_id']][emp['channel']].append({
                'name': emp['name'],
                'box': (emp['x1'], emp['y1'], emp['x2'], emp['y2'])
            })
        
        # CHANNEL_MAPPING 코드 생성
        code_lines = ["CHANNEL_MAPPING = {"]
        
        for nvr_id in ['NVR1', 'NVR2']:  # 순서 보장
            if nvr_id in grouped:
                code_lines.append(f'    "{nvr_id}": {{')
                
                for ch in range(1, 17):
                    rois = grouped[nvr_id].get(ch, [])
                    
                    if rois:
                        code_lines.append(f'        {ch}: {{')
                        code_lines.append(f'            "location": "층수",')
                        code_lines.append(f'            "description": "",')
                        code_lines.append(f'            "rois": [')
                        
                        for roi in rois:
                            code_lines.append(f'                {{"name": "{roi["name"]}", "box": {roi["box"]}}},')
                        
                        code_lines.append('            ]')
                        code_lines.append('        },')
                    else:
                        code_lines.append(f'        {ch}: {{"location": "", "description": "", "rois": []}},')
                
                code_lines.append('    },')
        
        code_lines.append('}')
        
        config_code = '\n'.join(code_lines)
        
        return jsonify({
            "success": True,
            "code": config_code,
            "count": len(employees)
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@app.route('/api/admin/channel-image/<nvr_id>/<int:channel>')
def api_admin_channel_image(nvr_id, channel):
    """채널 이미지 제공 (좌표 선택용)"""
    try:
        sys.path.insert(0, '..')
        from capture import ScreenCapture
        
        cap = ScreenCapture()
        full_image = cap.capture_nvr(nvr_id)
        channels = cap.split_channels(full_image)
        
        if channel not in channels:
            return jsonify({"success": False, "error": "채널 없음"}), 404
        
        channel_img = channels[channel]
        
        # OpenCV 이미지를 JPEG로 인코딩
        import cv2
        _, buffer = cv2.imencode('.jpg', channel_img)
        
        # BytesIO로 전송
        from io import BytesIO
        return send_file(
            BytesIO(buffer.tobytes()),
            mimetype='image/jpeg'
        )
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


def run_web():
    """웹 서버 실행"""
    app.run(
        host=WEB["host"],
        port=WEB["port"],
        debug=WEB["debug"],
        threaded=True
    )


if __name__ == "__main__":
    run_web()
