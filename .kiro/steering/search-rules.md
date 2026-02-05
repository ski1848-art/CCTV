# 검색 규칙

## grepSearch 도구 한계
- grepSearch는 결과가 50개로 제한되어 일부만 반환될 수 있음
- 검색 결과가 불완전할 수 있으므로 "전부 확인했다"고 단정하지 말 것

## 전체 검색이 필요할 때
코드베이스 전체에서 특정 패턴을 찾아야 할 때는 **bash grep 사용**:

```bash
# 기본 형식
grep -rn "검색어" --include="*.확장자" <프로젝트경로>

# 예시
grep -rn "MaxAdView" --include="*.dart" ./lib/
grep -rn "useState" --include="*.tsx" ./src/
grep -rn "def " --include="*.py" ./app/
```

## 사용 시점
- "모든 사용처 찾기" 요청 시
- 리팩토링 전 영향 범위 파악 시
- 특정 패턴이 어디서 쓰이는지 확인할 때
- 검색 결과가 예상보다 적을 때 교차 검증용
