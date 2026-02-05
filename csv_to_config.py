"""
CSV 파일에서 직원 정보를 읽어 config.py 자동 생성
"""

import csv
from collections import defaultdict

def load_employees_from_csv(csv_path="employees.csv"):
    """
    CSV에서 직원 정보 로드
    
    CSV 형식:
    NVR,채널,직원명,부서,x1,y1,x2,y2
    NVR1,1,김철수,개발팀,100,50,300,250
    """
    employees = defaultdict(lambda: defaultdict(list))
    
    try:
        with open(csv_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                nvr = row['NVR'].strip()
                channel = int(row['채널'])
                name = row['직원명'].strip()
                dept = row.get('부서', '').strip()
                
                x1 = int(row['x1'])
                y1 = int(row['y1'])
                x2 = int(row['x2'])
                y2 = int(row['y2'])
                
                # 부서 정보가 있으면 이름에 포함
                display_name = f"{name}" if not dept else f"{name}({dept})"
                
                employees[nvr][channel].append({
                    'name': display_name,
                    'box': (x1, y1, x2, y2)
                })
        
        print(f"✓ CSV 로드 완료: {len(employees)} NVR, 총 {sum(len(ch) for nvr in employees.values() for ch in nvr.values())}명")
        return employees
        
    except FileNotFoundError:
        print(f"❌ {csv_path} 파일을 찾을 수 없습니다.")
        return {}
    except Exception as e:
        print(f"❌ CSV 로드 오류: {e}")
        return {}


def generate_channel_mapping_code(employees):
    """CHANNEL_MAPPING 코드 생성"""
    code_lines = []
    code_lines.append("CHANNEL_MAPPING = {")
    
    for nvr_id in sorted(employees.keys()):
        code_lines.append(f'    "{nvr_id}": {{')
        
        channels = employees[nvr_id]
        
        # 1-16 채널 모두 생성
        for ch_num in range(1, 17):
            rois = channels.get(ch_num, [])
            
            if rois:
                # ROI가 있는 채널
                # 첫 번째 ROI의 이름으로 location 추측 (층수 정보 있으면)
                code_lines.append(f'        {ch_num}: {{')
                code_lines.append(f'            "location": "층수",  # TODO: 수정 필요')
                code_lines.append(f'            "description": "",')
                code_lines.append(f'            "rois": [')
                
                for roi in rois:
                    name = roi['name']
                    box = roi['box']
                    code_lines.append(f'                {{"name": "{name}", "box": {box}}},')
                
                code_lines.append('            ]')
                code_lines.append('        },')
            else:
                # ROI 없는 채널 (기본값)
                code_lines.append(f'        {ch_num}: {{"location": "", "description": "", "rois": []}},')
        
        code_lines.append('    },')
    
    code_lines.append('}')
    
    return '\n'.join(code_lines)


def update_config_py(csv_path="employees.csv", backup=True):
    """config.py 업데이트"""
    employees = load_employees_from_csv(csv_path)
    
    if not employees:
        print("CSV에서 직원 정보를 불러오지 못했습니다.")
        return
    
    # CHANNEL_MAPPING 코드 생성
    mapping_code = generate_channel_mapping_code(employees)
    
    # config.py 읽기
    try:
        with open('config.py', 'r', encoding='utf-8') as f:
            content = f.read()
    except FileNotFoundError:
        print("❌ config.py 파일을 찾을 수 없습니다.")
        return
    
    # 백업
    if backup:
        with open('config.py.backup', 'w', encoding='utf-8') as f:
            f.write(content)
        print("✓ config.py.backup 생성됨")
    
    # CHANNEL_MAPPING 부분 교체
    import re
    
    # CHANNEL_MAPPING = { ... } 찾기
    pattern = r'CHANNEL_MAPPING\s*=\s*\{[^}]*(?:\{[^}]*\}[^}]*)*\}'
    
    if re.search(pattern, content):
        new_content = re.sub(pattern, mapping_code, content, flags=re.DOTALL)
        
        # 저장
        with open('config.py', 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        print("✓ config.py 업데이트 완료!")
        print("\n생성된 CHANNEL_MAPPING 미리보기:")
        print("="*60)
        print(mapping_code[:500] + "..." if len(mapping_code) > 500 else mapping_code)
        print("="*60)
    else:
        print("❌ config.py에서 CHANNEL_MAPPING을 찾을 수 없습니다.")
        print("\n생성된 코드를 수동으로 복사하세요:")
        print("="*60)
        print(mapping_code)
        print("="*60)


def print_statistics(csv_path="employees.csv"):
    """통계 출력"""
    employees = load_employees_from_csv(csv_path)
    
    if not employees:
        return
    
    print("\n" + "="*60)
    print("  직원 배치 통계")
    print("="*60)
    
    total = 0
    for nvr_id in sorted(employees.keys()):
        channels = employees[nvr_id]
        nvr_total = sum(len(rois) for rois in channels.values())
        total += nvr_total
        
        print(f"\n{nvr_id}: 총 {nvr_total}명")
        for ch_num in sorted(channels.keys()):
            rois = channels[ch_num]
            names = [roi['name'] for roi in rois]
            print(f"  CH{ch_num:2d}: {len(rois)}명 - {', '.join(names)}")
    
    print(f"\n총 직원 수: {total}명")
    print("="*60)


if __name__ == "__main__":
    import sys
    
    print("\n" + "="*60)
    print("  CSV → config.py 자동 변환 도구")
    print("="*60)
    
    csv_file = "employees.csv"
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "stats":
            # 통계만 출력
            print_statistics(csv_file)
        elif sys.argv[1] == "preview":
            # 미리보기만
            employees = load_employees_from_csv(csv_file)
            if employees:
                mapping_code = generate_channel_mapping_code(employees)
                print("\n생성될 코드 미리보기:")
                print("="*60)
                print(mapping_code)
                print("="*60)
        else:
            csv_file = sys.argv[1]
            update_config_py(csv_file)
    else:
        # 기본: config.py 업데이트
        print(f"\n'{csv_file}' 파일을 읽어 config.py를 업데이트합니다.")
        confirm = input("계속하시겠습니까? (y/N): ").strip().lower()
        
        if confirm == 'y':
            update_config_py(csv_file)
            print_statistics(csv_file)
        else:
            print("취소되었습니다.")
