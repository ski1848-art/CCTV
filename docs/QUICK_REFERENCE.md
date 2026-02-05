# CCTV 모니터링 시스템 빠른 참조 가이드

## 🚀 빠른 실행

```bash
# 웹 대시보드만
python run_web_only.py

# 모니터링 + 웹
python main.py web

# 테스트
python test_nvr2.py
```

---

## 📋 자주 사용하는 명령어

```bash
python check_roi.py          # 직원 정보 확인
python save_channels.py      # 채널 이미지 저장
python visualize_roi.py      # ROI 시각화
python coordinate_helper.py  # ROI 재설정
```

---

## ⚙️ 설정 변경 (config.py)

```python
DETECTION = {
    "confidence_threshold": 0.15,  # 신뢰도
    "capture_interval": 60,        # 캡처 주기(초)
    "absence_threshold": 60,       # 자리비움 기준(초)
}
```

---

## 🌐 API 엔드포인트

- `GET /api/status` - 현재 상태
- `GET /api/daily` - 일별 통계
- `GET /api/history` - 자리비움 이력

---

자세한 내용은 COMPLETE_TEST_GUIDE.md 참조
