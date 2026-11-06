# API 응답 시간 측정 결과

- 측정 시각: 2026-11-03 20:24 (로컬, Windows, Python 3.14.7)
- 방법: `perf/api_latency.py` — 임시 테스트 계정으로 실제 Supabase·Gemini를 호출, 요청 하나의 시작~응답 시간.
  서버를 같은 프로세스에서 호출해서 브라우저↔우리 서버 네트워크 구간은 빠져 있다. 배포(Vercel) 환경에선 콜드 스타트 등으로 더 걸릴 수 있다.
- 범위: 일반 API 13개 + AI API 6개

| 구분 | API | 횟수 | 평균 | 중앙값 | 최소 | 최대 | 비고 |
|---|---|---|---|---|---|---|---|
| AI | `POST /api/roadmap (비교분석)` | 3 | 2.1초 | 976ms | 482ms | 4.7초 | 1회차는 회사 가치 분석 캐시가 없으면 더 걸림 |
| AI | `POST /api/roadmap/learning (추천학습)` | 2 | 5.9초 | 5.9초 | 4.4초 | 7.4초 |  |
| AI | `POST /api/chat (챗봇 공고 검색)` | 3 | 2.4초 | 2.5초 | 2.2초 | 2.5초 |  |
| AI | `POST /api/parse-pdf (PDF 분석)` | 3 | 2.3초 | 1.9초 | 1.9초 | 3.1초 |  |
| AI | `POST /api/match (적합도 계산)` | 2 | 3.6초 | 3.6초 | 3.6초 | 3.7초 | 공고 30건 임베딩 — 1분 간격으로 측정(분당 한도) |
| AI | `GET /api/match/top (추천 공고 조회)` | 10 | 133ms | 126ms | 98ms | 247ms | 저장된 결과 조회만, Gemini 안 부름 |
| 일반 | `GET /user/me` | 10 | 61ms | 61ms | 43ms | 73ms |  |
| 일반 | `GET /user/summary` | 10 | 122ms | 109ms | 104ms | 173ms | DB 조회 4번 |
| 일반 | `PATCH /user/name` | 10 | 128ms | 47ms | 45ms | 844ms |  |
| 일반 | `PUT /user/profile-image` | 10 | 417ms | 255ms | 160ms | 1.6초 | Storage 업로드 + DB 수정 |
| 일반 | `GET /resume` | 10 | 50ms | 47ms | 43ms | 68ms |  |
| 일반 | `GET /resume/{id}` | 10 | 160ms | 163ms | 148ms | 170ms | DB 조회 6번 |
| 일반 | `PUT /resume/{id}` | 10 | 454ms | 455ms | 433ms | 480ms | DB 쓰기 여러 번 + 상세 재조회 |
| 일반 | `GET /jobs (검색)` | 10 | 468ms | 376ms | 369ms | 1.3초 | 회사명 조회 + 공고 조회(12,061건 중) |
| 일반 | `GET /jobs/{id}` | 10 | 52ms | 48ms | 45ms | 69ms |  |
| 일반 | `GET /roadmap/jobs` | 10 | 49ms | 47ms | 45ms | 66ms |  |
| 일반 | `GET /roadmap/{jobId}` | 10 | 47ms | 46ms | 45ms | 54ms |  |
| 일반 | `PATCH /roadmap/{id}/complete` | 10 | 51ms | 49ms | 44ms | 63ms |  |
| 일반 | `DELETE /roadmap/{jobId}` | 10 | 87ms | 85ms | 80ms | 98ms | 첫 회 이후엔 지울 행이 없는 상태 |
