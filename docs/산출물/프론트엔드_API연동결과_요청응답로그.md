# API 연동 결과 (요청-응답 로그) — Future Drive

> 산출물 단계: 프론트엔드 · 실행 날짜 2026-12-09 · 원본: 시스템 테스트 실행 중 브라우저가 보낸 요청 전체 (145건)

## 1. 어떻게 기록했나

- 실제 화면(`vite build` 결과)을 실제 브라우저(Playwright, Chromium)로 조작하는 **시스템 테스트 22개(S01~S22)**를 돌리면서, 브라우저가 보낸 요청을 하나도 빼지 않고 기록했다.
- 서버도 실제다. API 5개(core·chat·roadmap·parse-pdf·match)를 배포와 같은 구조로 한 주소에서 띄우고, 실제 Supabase DB와 실제 Gemini를 썼다. 가짜로 바꾼 응답은 없다.
- 기록 내용:
  - 우리 API(`/api/*`): 메서드·경로·상태 코드·걸린 시간·요청 본문·응답 본문(앞부분)
  - Supabase 직접 호출(DB·로그인·파일): 메서드·경로·상태 코드·걸린 시간 (본문은 기록 안 함)
- 걸린 시간 = 브라우저가 요청을 보낸 뒤 응답을 끝까지 받을 때까지. 스트리밍 API는 마지막 조각까지 받은 시간이다.
- 가린 정보: 로그인 토큰·비밀번호·이메일·사용자 id(UUID)·Supabase 프로젝트 주소. 헤더는 기록하지 않았다. 계정은 테스트용 임시 계정이고 실행이 끝난 뒤 지웠다.
- 실행 결과: 시스템 테스트 **22/22 통과** (74초, 2026-12-09 19:46 실행)

## 2. 결과 요약

| 구분 | 요청 수 | 성공(2xx) | 실패 |
|---|---|---|---|
| 우리 API (`/api/*`) | 72 | 72 | 0 |
| Supabase 직접 호출 | 73 | 72 | 1 |
| **합계** | **145** | **144** | **1** |

성공이 아닌 응답:

- S01 `POST /auth/v1/token` → 400 — **의도한 결과** (S01은 틀린 비밀번호로 로그인이 막히는지 확인하는 시나리오)

## 3. 우리 API 엔드포인트별 결과

| 메서드 | 경로 | 호출 화면 | 호출 | 성공 | 평균(ms) | 최대(ms) | 나온 시나리오 |
|---|---|---|---|---|---|---|---|
| GET | `/api/core/user/me` | Dashboard | 2 | 2 | 80 | 106 | S02, S21 |
| GET | `/api/core/user/summary` | Dashboard (오른쪽 요약) | 12 | 12 | 174 | 277 | S02, S03, S06, S08, S11, S15, S17, S18, S19, S20, S21 |
| PATCH | `/api/core/user/name` | MyPage | 2 | 2 | 62 | 67 | S03 |
| PUT | `/api/core/user/profile-image` | MyPage | 1 | 1 | 242 | 242 | S04 |
| GET | `/api/core/resume` | Compare, ResumeList | 5 | 5 | 67 | 95 | S07, S11, S20, S21 |
| GET | `/api/core/resume/{id}` | Resume | 1 | 1 | 128 | 128 | S07 |
| PUT | `/api/core/resume/{id}` | Resume | 1 | 1 | 563 | 563 | S07 |
| GET | `/api/core/jobs` | Compare (목표기업 검색) | 1 | 1 | 364 | 364 | S13 |
| GET | `/api/core/roadmap/jobs` | Dashboard, Compare, RecommendedLearning | 35 | 35 | 97 | 198 | S02, S03, S06, S08, S11, S12, S13, S15, S17, S18, S19, S20, S21 |
| GET | `/api/core/roadmap/{id}` | RecommendedLearning | 1 | 1 | 56 | 56 | S15 |
| DELETE | `/api/core/roadmap/{id}` | Compare | 1 | 1 | 140 | 140 | S20 |
| POST | `/api/chat` | Dashboard (챗봇) | 2 | 2 | 2,620 | 3,674 | S08, S09 |
| GET | `/api/match/top` | Compare (추천 공고) | 2 | 2 | 190 | 200 | S11, S20 |
| POST | `/api/match` | Compare (추천 공고) | 1 | 1 | 2,560 | 2,560 | S14 |
| POST | `/api/parse-pdf` | Resume (PDF 업로드) | 1 | 1 | 2,278 | 2,278 | S07 |
| POST | `/api/roadmap/stream` | Compare (비교분석) | 3 | 3 | 2,243 | 3,401 | S11, S12, S13 |
| POST | `/api/roadmap/learning/stream` | RecommendedLearning | 1 | 1 | 26,212 | 26,212 | S15 |

- `/api/chat`·`/api/parse-pdf`·`/api/match`·`/api/roadmap/*`는 Gemini를 부르는 AI API라 1.5~4초가 걸린다. 추천학습은 기술마다 할 일을 만들고 AI가 계획을 검토하고(기준에 못 미치면 다시 쓰기) 확인하는 과정까지 있어서 26초 정도 걸렸다. 그래서 스트리밍으로 진행 상황과 기술별 결과를 먼저 보여 준다.
- 같은 목표기업을 다시 열면(S12) 비교분석 API는 AI를 다시 부르지 않고 저장된 결과를 돌려준다. 처음 분석(S11) 3,014ms → 다시 열기(S12) 314ms.

### 이번 로그에 나오지 않은 API (26개 중 9개)

시스템 테스트 22개의 흐름에 들어 있지 않은 API다. 다른 테스트에서 따로 확인했다.

| 메서드 | 경로 | 쓰는 화면 | 확인한 곳 |
|---|---|---|---|
| GET | `/api/core/ping` | 없음 (서버 동작 확인용) | — |
| GET | `/api/core/jobs/{job_id}` | 없음 (챗봇은 서버 안에서 공고 상세를 직접 조회) | 통합테스트 `test_core_integration.py` 공고 검색과 상세 |
| PATCH | `/api/core/roadmap/{step_id}/complete` | Compare (공부 계획을 다 끝내면 자동 완료 처리) | 통합테스트 목표기업 체크리스트 조회와 완료 체크 |
| DELETE | `/api/core/user/me` | WithdrawModal (회원 탈퇴) | 통합테스트 `test_withdraw_integration.py` |
| POST | `/api/roadmap` | 없음 (화면은 스트리밍 버전 사용) | 통합테스트 `test_ai_integration.py` 비교분석 |
| POST | `/api/roadmap/learning` | 없음 (화면은 스트리밍 버전 사용) | 통합테스트 `test_ai_integration.py` 추천학습 |
| POST | `/api/roadmap/lesson` | LearningDetail (학습 상세보기 수업 노트) | 단위테스트 `test_lesson.py` (API 호출 포함), 실제 Gemini 수동 확인 (2026-11-16) |
| POST | `/api/chat/study/setup` | Dashboard 챗봇 (직무 준비), Compare (공부 계획 세우기) | 단위테스트 `test_chat_study.py` (API 호출 포함) |
| POST | `/api/chat/study/plan` | Dashboard 챗봇 (직무 준비), Compare (공부 계획 세우기) | 통합테스트 `test_study_plan_integration.py` — 계획 생성·저장 로직을 실제 DB로 (AI만 가짜) |

## 4. Supabase 직접 호출 결과

본인 데이터만 다루는 기능은 화면이 Supabase를 직접 부른다(DB 권한 RLS로 남의 데이터는 막힘).

| 종류 | 메서드 | 경로 | 호출 | 성공 | 평균(ms) | 나온 시나리오 |
|---|---|---|---|---|---|---|
| 로그인 | POST | `/auth/v1/logout` | 1 | 1 | 109 | S22 |
| 로그인 | POST | `/auth/v1/token` | 3 | 2 | 193 | S01, S02, S21 |
| 로그인 | GET | `/auth/v1/user` | 1 | 1 | 70 | S05 |
| DB | DELETE | `/rest/v1/calendar_event` | 2 | 2 | 44 | S16, S18 |
| DB | GET | `/rest/v1/calendar_event` | 16 | 16 | 61 | S02, S15, S16, S17, S18, S20, S21 |
| DB | POST | `/rest/v1/calendar_event` | 2 | 2 | 52 | S16, S18 |
| DB | GET | `/rest/v1/calendar_task` | 4 | 4 | 44 | S18, S21 |
| DB | GET | `/rest/v1/chat_message` | 1 | 1 | 37 | S10 |
| DB | POST | `/rest/v1/chat_message` | 4 | 4 | 38 | S08, S09 |
| DB | GET | `/rest/v1/chat_session` | 2 | 2 | 94 | S02, S21 |
| DB | PATCH | `/rest/v1/chat_session` | 2 | 2 | 33 | S08, S09 |
| DB | POST | `/rest/v1/chat_session` | 1 | 1 | 41 | S08 |
| DB | GET | `/rest/v1/company` | 2 | 2 | 70 | S19 |
| DB | GET | `/rest/v1/job` | 3 | 3 | 533 | S19 |
| DB | GET | `/rest/v1/learning_todo` | 4 | 4 | 42 | S15, S16 |
| DB | PATCH | `/rest/v1/learning_todo` | 1 | 1 | 46 | S17 |
| DB | GET | `/rest/v1/project` | 2 | 2 | 38 | S06, S07 |
| DB | POST | `/rest/v1/project` | 1 | 1 | 53 | S06 |
| DB | POST | `/rest/v1/resume` | 1 | 1 | 37 | S07 |
| DB | GET | `/rest/v1/roadmap_summary` | 2 | 2 | 32 | S11, S12 |
| DB | GET | `/rest/v1/study_plan` | 3 | 3 | 44 | S11, S12, S13 |
| DB | GET | `/rest/v1/techstack` | 4 | 4 | 61 | S06 |
| DB | PATCH | `/rest/v1/user` | 2 | 2 | 49 | S05, S17 |
| DB | GET | `/rest/v1/usercertificate` | 2 | 2 | 52 | S06, S07 |
| DB | GET | `/rest/v1/usertech` | 2 | 2 | 54 | S06, S07 |
| DB | POST | `/rest/v1/usertech` | 3 | 3 | 37 | S06 |
| 파일 | GET | `/storage/v1/object/public/avatars/<uuid>/avatar` | 2 | 2 | 254 | S04, S21 |

- `GET /rest/v1/job`의 206은 "전체 개수와 함께 일부만 보냄"(페이지 나누기) 응답으로 정상이다.
- `POST /auth/v1/token`의 400 1건은 S01(틀린 비밀번호)이다.

## 5. 대표 요청-응답 (엔드포인트별 첫 호출)

응답 본문은 앞부분만 싣는다. 스트리밍 응답(NDJSON)은 한 줄이 한 조각이다.

### 5-1. `GET /api/core/user/me`

- 시나리오: S02 로그인하면 메인에 내 이름과 빈 상태 안내가 보인다
- 호출 화면: Dashboard · 상태: **200** · 걸린 시간: 106ms · 응답 크기: 254바이트

응답 본문:

```json
{"id": "<uuid>", "email": "<email>", "name": "시스템사용자", "birth": null, "address": null, "major": null, "experience": null, "university_id": null, "avatar_url": null, "bio": null, "phone": null, "active_job_id": null}
```

### 5-2. `GET /api/core/user/summary`

- 시나리오: S02 로그인하면 메인에 내 이름과 빈 상태 안내가 보인다
- 호출 화면: Dashboard (오른쪽 요약) · 상태: **200** · 걸린 시간: 213ms · 응답 크기: 50바이트

응답 본문:

```json
{"skills": [], "projects": [], "certs": [], "career": []}
```

### 5-3. `GET /api/core/roadmap/jobs`

- 시나리오: S02 로그인하면 메인에 내 이름과 빈 상태 안내가 보인다
- 호출 화면: Dashboard, Compare, RecommendedLearning · 상태: **200** · 걸린 시간: 132ms · 응답 크기: 2바이트

응답 본문:

```json
[]
```

### 5-4. `PATCH /api/core/user/name`

- 시나리오: S03 마이페이지에서 이름을 바꾸면 DB와 사이드바에 반영된다
- 호출 화면: MyPage · 상태: **200** · 걸린 시간: 67ms · 응답 크기: 245바이트

요청 본문:

```json
{"name": "테스터"}
```

응답 본문:

```json
{"id": "<uuid>", "email": "<email>", "name": "테스터", "birth": null, "address": null, "major": null, "experience": null, "university_id": null, "avatar_url": null, "bio": null, "phone": null, "active_job_id": null}
```

### 5-5. `PUT /api/core/user/profile-image`

- 시나리오: S04 프로필 사진을 올리면 저장소에 올라가고 주소가 저장된다
- 호출 화면: MyPage · 상태: **200** · 걸린 시간: 242ms

- 요청은 이미지 파일이라 본문을 싣지 않았다. 응답 본문은 브라우저 기록에서 지워져 남기지 못했다. 대신 바로 뒤에 Storage의 `avatars/<uuid>/avatar`를 불러온 요청이 200으로 성공했고, 시스템 테스트가 DB의 `avatar_url` 저장도 확인했다.

### 5-6. `GET /api/core/resume`

- 시나리오: S07 이력서를 만들고 PDF를 올리면 AI가 분석해 채우고 저장된다
- 호출 화면: Compare, ResumeList · 상태: **200** · 걸린 시간: 42ms · 응답 크기: 2바이트

응답 본문:

```json
[]
```

### 5-7. `GET /api/core/resume/131`

- 시나리오: S07 이력서를 만들고 PDF를 올리면 AI가 분석해 채우고 저장된다
- 호출 화면: Resume · 상태: **200** · 걸린 시간: 128ms · 응답 크기: 110바이트

응답 본문:

```json
{"title": "백엔드 지원용", "personal": {}, "education": [], "career": [], "project": [], "license": [], "skills": []}
```

### 5-8. `POST /api/parse-pdf`

- 시나리오: S07 이력서를 만들고 PDF를 올리면 AI가 분석해 채우고 저장된다
- 호출 화면: Resume (PDF 업로드) · 상태: **200** · 걸린 시간: 2,278ms

- 요청은 PDF 파일(multipart)이라 본문을 싣지 않았다. 응답 본문은 화면이 바로 다음 동작으로 넘어가면서 브라우저 기록에서 지워져 남기지 못했다. 대신 바로 뒤의 `PUT /api/core/resume/{id}` 요청 본문에 PDF에서 읽은 값(이름·생년월일·학력·경력)이 그대로 실려 있어 분석 결과가 화면에 들어간 것을 확인할 수 있다.

### 5-9. `PUT /api/core/resume/131`

- 시나리오: S07 이력서를 만들고 PDF를 올리면 AI가 분석해 채우고 저장된다
- 호출 화면: Resume · 상태: **200** · 걸린 시간: 563ms · 응답 크기: 826바이트

요청 본문:

```json
{"personal": {"name": "김테스트", "birth": "2001-03-15", "phone": "010-0000-0000", "address": ""}, "education": [{"period": "2020.03", "periodSub": "2027.02", "title": "강남대학교 / 소프트웨어전공", "note": "3.8"}], "career": [{"period": "2025.07", "periodSub": "2025.12", "title": "퓨처랩 / 백엔드 인턴", "note": "Spring Boot A"}], "project": [{"period": "2026.03", "periodSub": "2026.11", "title": "취업 역량 분석 서비스", "note": "FastAPI"}], "license": [{"period": "2026.06", "periodSub": "한국산업인력공단", "title": "정보처리기사", "note": ""}], "skills": [{"period": "Java", "periodSub": "", "title": "", "note": ""}, {"period": "Spring Boo
… (이하 생략)
```

응답 본문:

```json
{"title": "백엔드 지원용", "personal": {"name": "김테스트", "birth": "2001-03-15", "phone": "010-0000-0000", "address": ""}, "education": [{"note": "3.8", "title": "강남대학교 / 소프트웨어전공", "period": "2020.03", "periodSub": "2027.02"}], "career": [{"note": "Spring Boot A", "title": "퓨처랩 / 백엔드 인턴", "period": "2025.07", "periodSub": "2025.12"}], "project": [{"period": "2026.03", "periodSub": "2026.11", "title": "취업 역량 분석 서비스", "note": "FastAPI"}], "license": [{"period": "2026.06", "periodSub": "한국산업인력공단", "title": "정보처리기사", "note": ""}], "skills": [{"period": "Java", "periodSub": "", "title": "", "note": ""}, {"period": "Spring Boot", "periodSub": "", "title": "", "note": ""}, {"period": "Python", "periodSub":
… (이하 생략)
```

### 5-10. `POST /api/chat`

- 시나리오: S08 챗봇에 공고 3개를 부탁하면 카드 3장과 대화가 저장된다
- 호출 화면: Dashboard (챗봇) · 상태: **200** · 걸린 시간: 3,674ms · 응답 크기: 1,432바이트

요청 본문:

```json
{"message": "백엔드 개발자 공고 3개만 추천해줘", "history": []}
```

응답 본문:

```json
{"answer": "사용자님의 보유 기술인 Java, Spring Boot, Python, PostgreSQL 등을 기반으로 백엔드 개발자 공고 3건을 찾았습니다. 아래 카드에서 상세 내용을 확인해 보세요.", "jobs": [{"id": 17172, "company": "와이톤", "title": "백엔드 개발자", "career": "2~5년", "location": "서울시 강남구 선릉로 131길 9 하나빌딩 3층", "due_date": "상시채용", "skills": ["Django", "Python", "TypeScript", "AWS", "Next.js"], "matchedSkills": ["Python", "Java", "PostgreSQL"], "companyTags": ["퇴사율5%이하", "51~300명", "설립4~9년", "보상", "교육"], "url": "https://www.wanted.co.kr/wd/388720"}, {"id": 10683, "company": "제로백데브", "title": "백엔드 개발자 (5년 이상)", "career": "5~11년", "location": "서울 구로구 디지털로31길 62, 아티스포럼 911호", "due_date": "상시채용", "skills": ["AWS", "Git", "Jenkins", "MySQL", "Redis"], "matchedSkills": 
… (이하 생략)
```

### 5-11. `GET /api/match/top?size=10`

- 시나리오: S11 카드를 누르면 그 공고로 비교분석이 만들어진다
- 호출 화면: Compare (추천 공고) · 상태: **200** · 걸린 시간: 200ms · 응답 크기: 2바이트

응답 본문:

```json
[]
```

### 5-12. `POST /api/roadmap/stream`

- 시나리오: S11 카드를 누르면 그 공고로 비교분석이 만들어진다
- 호출 화면: Compare (비교분석) · 상태: **200** · 걸린 시간: 3,014ms · 응답 크기: 6,799바이트

요청 본문:

```json
{"job_id": 17172, "resume_id": 131, "force": false}
```

응답 본문:

```json
{"type": "steps", "steps": [{"id": 2378, "techId": 1, "techName": "Django", "stepOrder": 1, "isCompleted": false}, {"id": 2379, "techId": 3, "techName": "TypeScript", "stepOrder": 2, "isCompleted": false}, {"id": 2380, "techId": 4, "
{"type": "text", "delta": "[한"}
{"type": "text", "delta": " 줄 요약]\n• 보유한 Java·Spring·PostgreSQL 역량은 기본"}
{"type": "text", "delta": " 자격 요건을 충족하지만, 인프라 및 대규모 데이터 처리 경험이 부족해 실무 투"}
{"type": "text", "delta": "입에 어려움이 있을 수 있습니다.\n• 이 공고는 2~5년 경력을 요구하여 신입 지원"}
{"type": "text", "delta": "자는 서류 통과가 어려울 수 있으니, 같은 직무의 주니어 공고를 병행해서"}
… (스트리밍 조각 9개 중 앞 6개)
```

### 5-13. `GET /api/core/jobs?keyword=%EB%8D%B0%EC%9D%B4%ED%84%B0%20%EC%97%94%EC%A7%80%EB%8B%88%EC%96%B4&size=8`

- 시나리오: S13 검색으로 목표기업을 추가하면 비교분석이 만들어진다
- 호출 화면: Compare (목표기업 검색) · 상태: **200** · 걸린 시간: 364ms · 응답 크기: 4,220바이트

응답 본문:

```json
{"items":[{"id":16395,"title":"데이터 엔지니어","category":"518","address":"서울특별시 서초구 강남대로 369 (DF Tower, 7층)","salary":null,"career":"3~8년","is_closed":false,"due_date":null,"url":"https://www.wanted.co.kr/wd/390747","company":{"name":"람다256","industry":"IT, 컨텐츠"},"jobtech":[{"techstack":{"name":"AWS"}},{"techstack":{"name":"Kubernetes"}},{"techstack":{"name":"NoSQL"}},{"techstack":{"name":"Spark"}},{"techstack":{"name":"GCP"}}]},{"id":15062,"title":"데이터 엔지니어","category":"518","address":"서울 강남구 언주로 535, 휴머스온빌딩 10~14층","salary":null,"career":"3~10년","is_closed":false,"due_date":null,"url":"https://www.wanted.co.kr/wd/393305","company":{"name":"휴머스온","industry":"IT, 컨텐츠"},"jobtech":[{"techstack":{"n
… (이하 생략)
```

### 5-14. `POST /api/match`

- 시나리오: S14 추천 공고 찾기를 누르면 내 스펙에 맞는 공고를 계산해 보여준다
- 호출 화면: Compare (추천 공고) · 상태: **200** · 걸린 시간: 2,560ms · 응답 크기: 14,004바이트

요청 본문:

```json
{}
```

응답 본문:

```json
[{"job_id":8413,"title":"DBA","companyName":"스푼랩스","url":"https://www.wanted.co.kr/wd/369573","techNames":["AWS","C++","Java","MySQL","ORM","PostgreSQL","Python","SQL","데이터베이스","자동화 구축"],"matchedTechNames":["Java","PostgreSQL","Python","SQL"],"techScore":0.4,"relevanceScore":0.559,"careerScore":1.0,"totalScore":0.5456},{"job_id":16923,"title":"아트 플랫폼 풀스택 개발자","companyName":"차트(Chaart)","url":"https://www.wanted.co.kr/wd/389506","techNames":["AWS","B2C","Firebase","Flutter","GitHub","Java","Kotlin","PostgreSQL","Spring Boot","소프트웨어 품질"],"matchedTechNames":["Java","PostgreSQL","Spring Boot"],"techScore":0.3,"relevanceScore":0.6117,"careerScore":1.0,"totalScore":0.5141},{"job_id":15457,"title":
… (이하 생략)
```

### 5-15. `GET /api/core/roadmap/17172`

- 시나리오: S15 추천학습에서 학습 계획을 생성하면 기술별 할 일이 저장된다
- 호출 화면: RecommendedLearning · 상태: **200** · 걸린 시간: 56ms · 응답 크기: 1,662바이트

응답 본문:

```json
[{"id": 2378, "step_order": 1, "is_completed": false, "techstack": {"name": "Django"}}, {"id": 2379, "step_order": 2, "is_completed": false, "techstack": {"name": "TypeScript"}}, {"id": 2380, "step_order": 3, "is_completed": false, "techstack": {"name": "AWS"}}, {"id": 2381, "step_order": 4, "is_completed": false, "techstack": {"name": "Next.js"}}, {"id": 2382, "step_order": 5, "is_completed": false, "techstack": {"name": "FastAPI"}}, {"id": 2383, "step_order": 6, "is_completed": false, "techstack": {"name": "Git"}}, {"id": 2384, "step_order": 7, "is_completed": false, "techstack": {"name": "GitHub"}}, {"id": 2385, "step_order": 8, "is_completed": false, "techstack": {"name": "Kubernetes"}},
… (이하 생략)
```

### 5-16. `POST /api/roadmap/learning/stream`

- 시나리오: S15 추천학습에서 학습 계획을 생성하면 기술별 할 일이 저장된다
- 호출 화면: RecommendedLearning · 상태: **200** · 걸린 시간: 26,212ms · 응답 크기: 21,967바이트

요청 본문:

```json
{"job_id": 17172, "depth": "project"}
```

응답 본문:

```json
{"type": "status", "message": "공고 업무에 맞춘 공통 과제를 정하고 있어요"}
{"type": "status", "message": "기술별 학습 계획을 만들고 있어요"}
{"type": "suggestions", "certificates": ["SQL개발자(SQLD)", "AWS 공인 클라우드 실무자"], "projects": ["Python과 Airflow를 활용해 광고 매체 API 데이터를 수집하고 BigQuery에 적재하는 파이프라인 구축 프로젝트", "NestJS와 PostgreSQL을 사용해 이커머스 상품 주문 및 재고 상태를 처리하는 이벤트 기반의 시스템 설계 프로젝트"
{"type": "tech", "techName": "RDBMS", "stages": [{"stage": "학습", "todos": ["(2일) 광고 성과 데이터 정규화 및 관계형 스키마 구조 이해"]}, {"stage": "실습", "todos": ["(2일) PostgreSQL에서 광고 매체별 성과 테이블 및 인덱스 생성"]}, {"stage": "과제", "todos": ["(2일) 공통 과제용 광고 성과 데
{"type": "tech", "techName": "모델링", "stages": [{"stage": "학습", "todos": ["(2일) 시계열 데이터 모델링 기법 및 조회 성능 최적화 학습"]}, {"stage": "실습", "todos": ["(2일) 광고 성과 필드(캠페인, 클릭, 전환 등)를 포함한 엔티티 설계"]}, {"stage": "과제", "todos": ["(2일) 공통 과제 데이터 파이프라인의
{"type": "tech", "techName": "API", "stages": [{"stage": "학습", "todos": ["(2일) RESTful API 설계 원칙 및 HTTP 상태 코드 학습"]}, {"stage": "실습", "todos": ["(2일) 외부 매체 데이터 수집을 위한 Mock API 인터페이스 구현"]}, {"stage": "과제", "todos": ["(2일) 광고 매체별 데이터 수집
… (스트리밍 조각 12개 중 앞 6개)
```

### 5-17. `DELETE /api/core/roadmap/17172`

- 시나리오: S20 목표기업을 삭제하면 학습 할 일과 일정까지 지워진다
- 호출 화면: Compare · 상태: **200** · 걸린 시간: 140ms

## 6. 전체 호출 기록 (시간순)

| # | 시각 | 시나리오 | 종류 | 메서드 | 경로 | 상태 | ms |
|---|---|---|---|---|---|---|---|
| 1 | 19:47:10 | S01 | 로그인 | POST | `/auth/v1/token?…` | 400 | 155 |
| 2 | 19:47:11 | S02 | 로그인 | POST | `/auth/v1/token?…` | 200 | 154 |
| 3 | 19:47:12 | S02 | API | GET | `/api/core/user/me` | 200 | 106 |
| 4 | 19:47:12 | S02 | API | GET | `/api/core/user/summary` | 200 | 213 |
| 5 | 19:47:12 | S02 | API | GET | `/api/core/roadmap/jobs` | 200 | 132 |
| 6 | 19:47:12 | S02 | DB | GET | `/rest/v1/calendar_event?…` | 200 | 123 |
| 7 | 19:47:12 | S02 | DB | GET | `/rest/v1/chat_session?…` | 200 | 132 |
| 8 | 19:47:12 | S02 | DB | GET | `/rest/v1/calendar_event?…` | 200 | 113 |
| 9 | 19:47:12 | S03 | API | GET | `/api/core/user/summary` | 200 | 145 |
| 10 | 19:47:12 | S03 | API | GET | `/api/core/roadmap/jobs` | 200 | 88 |
| 11 | 19:47:12 | S03 | API | PATCH | `/api/core/user/name` | 200 | 67 |
| 12 | 19:47:13 | S03 | API | PATCH | `/api/core/user/name` | 200 | 58 |
| 13 | 19:47:13 | S04 | API | PUT | `/api/core/user/profile-image` | 200 | 242 |
| 14 | 19:47:13 | S04 | 파일 | GET | `/storage/v1/object/public/avatars/<uuid>/avatar?…` | 200 | 466 |
| 15 | 19:47:14 | S05 | 로그인 | GET | `/auth/v1/user` | 200 | 70 |
| 16 | 19:47:14 | S05 | DB | PATCH | `/rest/v1/user?…` | 204 | 67 |
| 17 | 19:47:14 | S06 | API | GET | `/api/core/user/summary` | 200 | 124 |
| 18 | 19:47:14 | S06 | API | GET | `/api/core/roadmap/jobs` | 200 | 49 |
| 19 | 19:47:14 | S06 | DB | GET | `/rest/v1/usertech?…` | 200 | 68 |
| 20 | 19:47:14 | S06 | DB | GET | `/rest/v1/project?…` | 200 | 38 |
| 21 | 19:47:14 | S06 | DB | GET | `/rest/v1/techstack?…` | 200 | 68 |
| 22 | 19:47:14 | S06 | DB | GET | `/rest/v1/usercertificate?…` | 200 | 68 |
| 23 | 19:47:14 | S06 | DB | GET | `/rest/v1/techstack?…` | 200 | 41 |
| 24 | 19:47:14 | S06 | DB | POST | `/rest/v1/usertech?…` | 201 | 41 |
| 25 | 19:47:15 | S06 | DB | GET | `/rest/v1/techstack?…` | 200 | 41 |
| 26 | 19:47:15 | S06 | DB | POST | `/rest/v1/usertech?…` | 201 | 41 |
| 27 | 19:47:15 | S06 | DB | GET | `/rest/v1/techstack?…` | 200 | 94 |
| 28 | 19:47:15 | S06 | DB | POST | `/rest/v1/usertech?…` | 201 | 29 |
| 29 | 19:47:15 | S06 | DB | POST | `/rest/v1/project?…` | 201 | 53 |
| 30 | 19:47:16 | S06 | API | GET | `/api/core/user/summary` | 200 | 114 |
| 31 | 19:47:16 | S06 | API | GET | `/api/core/roadmap/jobs` | 200 | 66 |
| 32 | 19:47:16 | S07 | API | GET | `/api/core/resume` | 200 | 42 |
| 33 | 19:47:16 | S07 | DB | POST | `/rest/v1/resume?…` | 201 | 37 |
| 34 | 19:47:16 | S07 | API | GET | `/api/core/resume/131` | 200 | 128 |
| 35 | 19:47:16 | S07 | DB | GET | `/rest/v1/usercertificate?…` | 200 | 37 |
| 36 | 19:47:16 | S07 | DB | GET | `/rest/v1/project?…` | 200 | 38 |
| 37 | 19:47:16 | S07 | DB | GET | `/rest/v1/usertech?…` | 200 | 41 |
| 38 | 19:47:16 | S07 | API | POST | `/api/parse-pdf` | 200 | 2278 |
| 39 | 19:47:19 | S07 | API | PUT | `/api/core/resume/131` | 200 | 563 |
| 40 | 19:47:20 | S08 | API | GET | `/api/core/user/summary` | 200 | 120 |
| 41 | 19:47:20 | S08 | API | GET | `/api/core/roadmap/jobs` | 200 | 47 |
| 42 | 19:47:20 | S08 | DB | POST | `/rest/v1/chat_session?…` | 201 | 41 |
| 43 | 19:47:20 | S08 | DB | POST | `/rest/v1/chat_message` | 201 | 50 |
| 44 | 19:47:20 | S08 | API | POST | `/api/chat` | 200 | 3674 |
| 45 | 19:47:24 | S08 | DB | POST | `/rest/v1/chat_message?…` | 201 | 38 |
| 46 | 19:47:24 | S08 | DB | PATCH | `/rest/v1/chat_session?…` | 204 | 38 |
| 47 | 19:47:24 | S09 | DB | POST | `/rest/v1/chat_message` | 201 | 33 |
| 48 | 19:47:24 | S09 | API | POST | `/api/chat` | 200 | 1565 |
| 49 | 19:47:25 | S09 | DB | POST | `/rest/v1/chat_message?…` | 201 | 32 |
| 50 | 19:47:25 | S09 | DB | PATCH | `/rest/v1/chat_session?…` | 204 | 28 |
| 51 | 19:47:26 | S10 | DB | GET | `/rest/v1/chat_message?…` | 200 | 37 |
| 52 | 19:47:26 | S11 | API | GET | `/api/match/top?…` | 200 | 200 |
| 53 | 19:47:26 | S11 | API | GET | `/api/core/resume` | 200 | 95 |
| 54 | 19:47:26 | S11 | API | GET | `/api/core/roadmap/jobs` | 200 | 98 |
| 55 | 19:47:26 | S11 | API | GET | `/api/core/user/summary` | 200 | 213 |
| 56 | 19:47:26 | S11 | API | GET | `/api/core/roadmap/jobs` | 200 | 150 |
| 57 | 19:47:26 | S11 | API | GET | `/api/core/roadmap/jobs` | 200 | 198 |
| 58 | 19:47:26 | S11 | API | GET | `/api/core/roadmap/jobs` | 200 | 175 |
| 59 | 19:47:26 | S11 | DB | GET | `/rest/v1/roadmap_summary?…` | 200 | 39 |
| 60 | 19:47:26 | S11 | DB | GET | `/rest/v1/study_plan?…` | 200 | 55 |
| 61 | 19:47:26 | S11 | API | GET | `/api/core/resume` | 200 | 73 |
| 62 | 19:47:26 | S11 | API | POST | `/api/roadmap/stream` | 200 | 3014 |
| 63 | 19:47:26 | S11 | API | GET | `/api/core/roadmap/jobs` | 200 | 116 |
| 64 | 19:47:27 | S11 | API | GET | `/api/core/roadmap/jobs` | 200 | 64 |
| 65 | 19:47:27 | S11 | API | GET | `/api/core/roadmap/jobs` | 200 | 60 |
| 66 | 19:47:29 | S11 | API | GET | `/api/core/roadmap/jobs` | 200 | 72 |
| 67 | 19:47:30 | S11 | API | GET | `/api/core/roadmap/jobs` | 200 | 53 |
| 68 | 19:47:30 | S12 | DB | GET | `/rest/v1/study_plan?…` | 200 | 29 |
| 69 | 19:47:30 | S12 | DB | GET | `/rest/v1/roadmap_summary?…` | 200 | 26 |
| 70 | 19:47:30 | S12 | API | POST | `/api/roadmap/stream` | 200 | 314 |
| 71 | 19:47:31 | S12 | API | GET | `/api/core/roadmap/jobs` | 200 | 60 |
| 72 | 19:47:31 | S12 | API | GET | `/api/core/roadmap/jobs` | 200 | 186 |
| 73 | 19:47:31 | S12 | API | GET | `/api/core/roadmap/jobs` | 200 | 170 |
| 74 | 19:47:31 | S12 | API | GET | `/api/core/roadmap/jobs` | 200 | 83 |
| 75 | 19:47:31 | S13 | API | GET | `/api/core/jobs?…` | 200 | 364 |
| 76 | 19:47:32 | S13 | API | POST | `/api/roadmap/stream` | 200 | 3401 |
| 77 | 19:47:32 | S13 | API | GET | `/api/core/roadmap/jobs` | 200 | 54 |
| 78 | 19:47:32 | S13 | DB | GET | `/rest/v1/study_plan?…` | 200 | 48 |
| 79 | 19:47:32 | S13 | API | GET | `/api/core/roadmap/jobs` | 200 | 58 |
| 80 | 19:47:35 | S13 | API | GET | `/api/core/roadmap/jobs` | 200 | 54 |
| 81 | 19:47:35 | S13 | API | GET | `/api/core/roadmap/jobs` | 200 | 80 |
| 82 | 19:47:36 | S14 | API | POST | `/api/match` | 200 | 2560 |
| 83 | 19:47:39 | S15 | API | GET | `/api/core/roadmap/jobs` | 200 | 73 |
| 84 | 19:47:39 | S15 | API | GET | `/api/core/user/summary` | 200 | 148 |
| 85 | 19:47:39 | S15 | API | GET | `/api/core/roadmap/jobs` | 200 | 142 |
| 86 | 19:47:39 | S15 | API | GET | `/api/core/roadmap/17172` | 200 | 56 |
| 87 | 19:47:39 | S15 | DB | GET | `/rest/v1/learning_todo?…` | 200 | 49 |
| 88 | 19:47:39 | S15 | DB | GET | `/rest/v1/learning_todo?…` | 200 | 47 |
| 89 | 19:47:39 | S15 | API | POST | `/api/roadmap/learning/stream` | 200 | 26212 |
| 90 | 19:48:05 | S15 | DB | GET | `/rest/v1/calendar_event?…` | 200 | 53 |
| 91 | 19:48:06 | S16 | DB | DELETE | `/rest/v1/calendar_event?…` | 204 | 44 |
| 92 | 19:48:06 | S16 | DB | POST | `/rest/v1/calendar_event?…` | 201 | 56 |
| 93 | 19:48:06 | S16 | DB | GET | `/rest/v1/calendar_event?…` | 200 | 34 |
| 94 | 19:48:06 | S16 | DB | GET | `/rest/v1/learning_todo?…` | 200 | 32 |
| 95 | 19:48:06 | S16 | DB | GET | `/rest/v1/calendar_event?…` | 200 | 70 |
| 96 | 19:48:06 | S16 | DB | GET | `/rest/v1/calendar_event?…` | 200 | 65 |
| 97 | 19:48:06 | S16 | DB | GET | `/rest/v1/learning_todo?…` | 200 | 39 |
| 98 | 19:48:06 | S17 | API | GET | `/api/core/user/summary` | 200 | 193 |
| 99 | 19:48:06 | S17 | API | GET | `/api/core/roadmap/jobs` | 200 | 92 |
| 100 | 19:48:06 | S17 | DB | PATCH | `/rest/v1/user?…` | 204 | 31 |
| 101 | 19:48:06 | S17 | DB | PATCH | `/rest/v1/learning_todo?…` | 204 | 46 |
| 102 | 19:48:06 | S17 | DB | GET | `/rest/v1/calendar_event?…` | 200 | 34 |
| 103 | 19:48:07 | S18 | API | GET | `/api/core/user/summary` | 200 | 227 |
| 104 | 19:48:07 | S18 | API | GET | `/api/core/roadmap/jobs` | 200 | 72 |
| 105 | 19:48:07 | S18 | DB | GET | `/rest/v1/calendar_event?…` | 200 | 79 |
| 106 | 19:48:07 | S18 | DB | GET | `/rest/v1/calendar_task?…` | 200 | 58 |
| 107 | 19:48:07 | S18 | DB | POST | `/rest/v1/calendar_event` | 201 | 48 |
| 108 | 19:48:07 | S18 | DB | GET | `/rest/v1/calendar_event?…` | 200 | 28 |
| 109 | 19:48:07 | S18 | DB | GET | `/rest/v1/calendar_event?…` | 200 | 30 |
| 110 | 19:48:07 | S18 | DB | GET | `/rest/v1/calendar_task?…` | 200 | 30 |
| 111 | 19:48:07 | S18 | DB | DELETE | `/rest/v1/calendar_event?…` | 204 | 43 |
| 112 | 19:48:07 | S18 | DB | GET | `/rest/v1/calendar_event?…` | 200 | 41 |
| 113 | 19:48:07 | S18 | DB | GET | `/rest/v1/calendar_event?…` | 200 | 30 |
| 114 | 19:48:07 | S18 | DB | GET | `/rest/v1/calendar_task?…` | 200 | 29 |
| 115 | 19:48:07 | S19 | API | GET | `/api/core/user/summary` | 200 | 171 |
| 116 | 19:48:07 | S19 | API | GET | `/api/core/roadmap/jobs` | 200 | 139 |
| 117 | 19:48:07 | S19 | DB | GET | `/rest/v1/job?…` | 206 | 554 |
| 118 | 19:48:08 | S19 | DB | GET | `/rest/v1/company?…` | 200 | 75 |
| 119 | 19:48:08 | S19 | DB | GET | `/rest/v1/job?…` | 206 | 653 |
| 120 | 19:48:09 | S19 | DB | GET | `/rest/v1/company?…` | 200 | 65 |
| 121 | 19:48:09 | S19 | DB | GET | `/rest/v1/job?…` | 200 | 391 |
| 122 | 19:48:10 | S20 | API | GET | `/api/match/top?…` | 200 | 179 |
| 123 | 19:48:10 | S20 | API | GET | `/api/core/resume` | 200 | 78 |
| 124 | 19:48:10 | S20 | API | GET | `/api/core/roadmap/jobs` | 200 | 80 |
| 125 | 19:48:10 | S20 | API | GET | `/api/core/user/summary` | 200 | 277 |
| 126 | 19:48:10 | S20 | API | GET | `/api/core/roadmap/jobs` | 200 | 130 |
| 127 | 19:48:10 | S20 | API | GET | `/api/core/roadmap/jobs` | 200 | 137 |
| 128 | 19:48:10 | S20 | API | DELETE | `/api/core/roadmap/17172` | 200 | 140 |
| 129 | 19:48:10 | S20 | API | GET | `/api/core/roadmap/jobs` | 200 | 53 |
| 130 | 19:48:10 | S20 | DB | GET | `/rest/v1/calendar_event?…` | 200 | 23 |
| 131 | 19:48:10 | S20 | API | GET | `/api/core/roadmap/jobs` | 200 | 57 |
| 132 | 19:48:12 | S21 | 로그인 | POST | `/auth/v1/token?…` | 200 | 271 |
| 133 | 19:48:12 | S21 | API | GET | `/api/core/user/me` | 200 | 53 |
| 134 | 19:48:12 | S21 | API | GET | `/api/core/user/summary` | 200 | 145 |
| 135 | 19:48:12 | S21 | API | GET | `/api/core/roadmap/jobs` | 200 | 62 |
| 136 | 19:48:12 | S21 | DB | GET | `/rest/v1/calendar_event?…` | 200 | 58 |
| 137 | 19:48:12 | S21 | DB | GET | `/rest/v1/calendar_event?…` | 200 | 77 |
| 138 | 19:48:12 | S21 | DB | GET | `/rest/v1/calendar_task?…` | 200 | 61 |
| 139 | 19:48:12 | S21 | DB | GET | `/rest/v1/chat_session?…` | 200 | 57 |
| 140 | 19:48:12 | S21 | API | GET | `/api/core/roadmap/jobs` | 200 | 111 |
| 141 | 19:48:12 | S21 | 파일 | GET | `/storage/v1/object/public/avatars/<uuid>/avatar?…` | 200 | 43 |
| 142 | 19:48:12 | S21 | API | GET | `/api/core/roadmap/jobs` | 200 | 128 |
| 143 | 19:48:12 | S21 | DB | GET | `/rest/v1/calendar_event?…` | 200 | 113 |
| 144 | 19:48:12 | S21 | API | GET | `/api/core/resume` | 200 | 47 |
| 145 | 19:48:12 | S22 | 로그인 | POST | `/auth/v1/logout?…` | 204 | 109 |

시나리오 이름:

- S01 틀린 비밀번호로는 로그인되지 않는다
- S02 로그인하면 메인에 내 이름과 빈 상태 안내가 보인다
- S03 마이페이지에서 이름을 바꾸면 DB와 사이드바에 반영된다
- S04 프로필 사진을 올리면 저장소에 올라가고 주소가 저장된다
- S05 사이드바에서 자기소개를 저장하면 DB에 반영된다
- S06 경력 수정에서 기술과 프로젝트를 추가하면 마스터 풀에 저장된다
- S07 이력서를 만들고 PDF를 올리면 AI가 분석해 채우고 저장된다
- S08 챗봇에 공고 3개를 부탁하면 카드 3장과 대화가 저장된다
- S09 챗봇에 첫 번째 공고의 자격 요건을 물으면 답한다
- S10 채팅 기록을 다시 열면 대화와 카드가 복원된다
- S11 카드를 누르면 그 공고로 비교분석이 만들어진다
- S12 비교분석을 다시 열면 저장된 결과를 바로 보여준다
- S13 검색으로 목표기업을 추가하면 비교분석이 만들어진다
- S14 추천 공고 찾기를 누르면 내 스펙에 맞는 공고를 계산해 보여준다
- S15 추천학습에서 학습 계획을 생성하면 기술별 할 일이 저장된다
- S16 캘린더에 학습 일정을 넣으면 오늘부터 일정이 생긴다
- S17 오늘 할 학습을 체크하면 할 일이 완료로 저장된다
- S18 캘린더에 일반 일정을 추가하고 삭제할 수 있다
- S19 채용공고 DB에서 검색하고 경력 조건으로 거를 수 있다
- S20 목표기업을 삭제하면 학습 할 일과 일정까지 지워진다
- S21 휴대폰 화면에서는 하단 탭으로 이동한다
- S22 로그아웃하면 로그인 화면으로 가고 새로고침해도 로그인이 풀려 있다
