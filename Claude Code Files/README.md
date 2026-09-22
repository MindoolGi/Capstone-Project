# 원티드 채용공고 수집 스크립트

원티드 공고를 수집해 앱이 실제로 쓰는 Supabase 스키마(`docs/supabase_schema.sql`)의
`company` / `techstack` / `job` / `jobtech` 테이블에 그대로 upsert한다.
(2026-09: 최초 버전은 별도 `job` 테이블 구조 + Gemini 임베딩을 썼는데, 앱 스키마와 안 맞고
임베딩은 매칭 알고리즘에 쓰이지도 않아서 앱 스키마에 맞게 다시 작성함 — `schema.sql`은
삭제하지 않고 참고용으로만 남겨둠.)

## 파일
- `collect_wanted.py` — 수집 메인 스크립트 (실제로 쓰는 것)
- `.env.example` — 환경변수 예시 (`.env` 로 복사 후 값 입력)
- `requirements.txt` — 파이썬 의존성
- `schema.sql` — **더 이상 안 씀** (예전 버전이 쓰던 독립 테이블 구조, 참고용으로만 보존)

## 실행 순서
1. **`docs/supabase_schema.sql` 을 Supabase SQL Editor에서 실행** (이 폴더의 `schema.sql`이
   아니라 저장소 루트 `docs/` 아래 것 — 8번 항목까지 있어야 이 스크립트가 필요로 하는
   `company`/`techstack` unique 제약과 `job`의 신규 컬럼들이 생긴다)
2. `.env.example` → `.env` 복사 후 값 채우기 (Supabase URL/service_role 키만 필요, Gemini 키 불필요)
3. `pip install -r requirements.txt`
4. **구조 먼저 확인**: `python collect_wanted.py --debug-list`
   - 목록 API 원본 JSON이 출력됩니다. 원티드 쪽 API 구조가 바뀌었는지 확인할 때 씁니다.
5. 본 수집: `python collect_wanted.py`

## 차단 방지 (이미 적용됨)
- 요청마다 1.5~3.5초 랜덤 딜레이
- 40건마다 20~40초 긴 휴식
- 429(요청 과다) 응답 시 대기 후 재시도, 실패 시 지수 백오프
- 이미 저장한 공고는 건너뛰어 불필요한 재요청/재임베딩 방지
> 더 안전하게 하려면 `MIN_DELAY`/`MAX_DELAY`/`LONG_PAUSE_*` 값을 키우세요.

## 꼭 알아둘 점
- **엔드포인트는 바뀔 수 있음**: `LIST_URL`/`DETAIL_URL`/파라미터가 안 맞으면
  DevTools(F12 → Network)로 실제 요청을 찾아 교체하세요.
- **연봉(salary) 데이터**: 원티드는 연봉을 대부분 비공개로 둡니다.
  그래서 `salary_min` 은 거의 null 입니다. "연봉 3000 이상" 같은 필터는
  값이 없는 공고를 제외하지 말고 "정보 없음"으로 통과시키는 설계를 권장합니다.
- **모든 직군**: 목록 API에 직군 필터를 걸지 않아 전 직군을 최신순으로 수집합니다.
  단, offset 상한이 있으면 `job_group_id` 별로 나눠 수집해야 더 완전합니다.
- **약관 준수**: 소규모/교육 목적, 딜레이 유지, 수집 데이터 재배포 금지 원칙을 지키세요.
