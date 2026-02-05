# 클라우드 배포 가이드

PC가 꺼져도 웹 관리자 페이지가 24시간 돌아가게 하는 방법입니다.

## 구조

```
[클라우드 서버 - 24시간]
├── 웹 관리자 페이지 (Render)
└── PostgreSQL DB (Supabase)

[로컬 PC - 켜져 있을 때만]
└── CCTV 모니터링 프로그램 → 클라우드 DB에 저장
```

---

## 1단계: Supabase 무료 DB 생성
https://supabase.com → New Project → Connection string 복사

## 2단계: Render 웹 서버 배포
https://render.com → New Web Service → DATABASE_URL 환경변수 설정

## 3단계: 로컬 PC 설정
```powershell
$env:DATABASE_URL = "postgresql://..."
python main.py
```

---

## 비용
- Supabase: 무료 (500MB)
- Render: 무료 (슬립 모드 있음)

---

자세한 내용은 COMPLETE_TEST_GUIDE.md 참조
