# API 응답 시간 측정 결과

- 측정 시각: 2026-10-24 04:44 (로컬, Windows, Python 3.14.7)
- 방법: `perf/api_latency.py` — 임시 테스트 계정으로 실제 Supabase·Gemini를 호출, 요청 하나의 시작~응답 시간.
  서버를 같은 프로세스에서 호출해서 브라우저↔우리 서버 네트워크 구간은 빠져 있다. 배포(Vercel) 환경에선 콜드 스타트 등으로 더 걸릴 수 있다.
- 범위: 일반 API 13개 + AI API 6개

| 구분 | API | 횟수 | 평균 | 중앙값 | 최소 | 최대 | 비고 |
|---|---|---|---|---|---|---|---|
| AI | `POST /api/roadmap (비교분석)` | 3 | 16.4초 | 12.0초 | 6.5초 | 30.8초 | 1회차는 회사 가치 분석 캐시가 없으면 더 걸림 · 측정 중 대체 모델 전환 발생 |
| AI | `POST /api/roadmap/learning (추천학습)` | 2 | 14.6초 | 14.6초 | 14.3초 | 14.8초 |  |
| AI | `POST /api/chat (챗봇 공고 검색)` | 3 | 3.0초 | 2.6초 | 2.1초 | 4.3초 |  |
| AI | `POST /api/parse-pdf (PDF 분석)` | 3 | 2.0초 | 2.0초 | 1.8초 | 2.3초 |  |
| AI | `POST /api/match (적합도 계산)` | 2 | 3.1초 | 3.1초 | 2.9초 | 3.2초 | 공고 30건 임베딩 — 1분 간격으로 측정(분당 한도) |
| AI | `GET /api/match/top (추천 공고 조회)` | 10 | 90ms | 89ms | 74ms | 106ms | 저장된 결과 조회만, Gemini 안 부름 |
| 일반 | `GET /user/me` | 10 | 56ms | 55ms | 46ms | 76ms |  |
| 일반 | `GET /user/summary` | 10 | 117ms | 114ms | 101ms | 153ms | DB 조회 4번 |
| 일반 | `PATCH /user/name` | 10 | 50ms | 46ms | 42ms | 82ms |  |
| 일반 | `PUT /user/profile-image` | 10 | 245ms | 200ms | 140ms | 413ms | Storage 업로드 + DB 수정 |
| 일반 | `GET /resume` | 10 | 44ms | 45ms | 41ms | 47ms |  |
| 일반 | `GET /resume/{id}` | 10 | 150ms | 149ms | 143ms | 163ms | DB 조회 6번 |
| 일반 | `PUT /resume/{id}` | 10 | 388ms | 388ms | 368ms | 403ms | DB 쓰기 여러 번 + 상세 재조회 |
| 일반 | `GET /jobs (검색)` | 10 | 433ms | 395ms | 380ms | 807ms | 회사명 조회 + 공고 조회(12,061건 중) |
| 일반 | `GET /jobs/{id}` | 10 | 53ms | 50ms | 46ms | 75ms |  |
| 일반 | `GET /roadmap/jobs` | 10 | 47ms | 48ms | 43ms | 51ms |  |
| 일반 | `GET /roadmap/{jobId}` | 10 | 47ms | 45ms | 41ms | 68ms |  |
| 일반 | `PATCH /roadmap/{id}/complete` | 10 | 50ms | 47ms | 43ms | 78ms |  |
| 일반 | `DELETE /roadmap/{jobId}` | 10 | 46ms | 45ms | 42ms | 58ms | 첫 회 이후엔 지울 행이 없는 상태 |

## 측정 환경 주의 — Gemini 무료 티어

이 측정은 Gemini **무료 티어**에서 했다. 무료 티어는 분당 요청 수·토큰 수 한도가 낮아서, 연달아 호출하면
429(RESOURCE_EXHAUSTED)로 막히거나 응답이 느려질 수 있다. 그래서
- 측정 스크립트는 호출 사이에 쉬고(3~60초), AI API는 2~3회만 쟀다 — 표본이 적어 회차별 편차가 크다.
- 같은 요청이 시간대에 따라 2초~30초로 달라졌다. 다른 시각에 잰 숫자끼리 비교하지 말고, 개선 전후는
  같은 실행 안에서 번갈아 잰 `speed-improvement.md`를 기준으로 볼 것.
- 이번 측정에서 대체 모델 전환은 429가 아니라 응답 지연(12초 초과)으로 일어났다.
- 단위테스트(`tests/`)는 Gemini를 부르지 않아서 이 한도와 무관하다.
