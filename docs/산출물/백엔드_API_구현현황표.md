# 설계 대비 API 구현 현황표 — Future Drive

> 산출물 단계: 백엔드 · 기준일 2026-12-09 · 기준 코드: 저장소 `main` (`frontend/api/*.py`)
> 설계 기준: 1학기 API 명세(Notion, 7그룹 27개) · 실제 구현 기준: `docs/api-spec.md`

## 1. 요약

| 구분 | 개수 | 설명 |
|---|---|---|
| 설계한 API | **27** | 1학기 Notion 명세 (Auth 7 · User 6 · Resume 3 · Job 2 · Match 2 · Chat 2 · Roadmap 5) |
| ├ 구현 | **17** | 설계한 기능을 API로 만듦 (경로가 조금 바뀐 것 포함) |
| ├ 대체 구현 | **7** | 기능은 있지만 우리 API 대신 Supabase(Auth SDK·DB 직접 호출)가 처리 |
| ├ 제외 | **3** | 설계를 바꿔서 필요 없어짐 (아이디 폐지, 이메일 변경 불가) |
| └ 미구현 | **0** | — |
| 설계 반영률 | **24 / 27 (88.9%)** | 구현 + 대체 구현. 제외 3개를 빼고 보면 24 / 24 (100%) |
| 설계에 없던 추가 API | **9** | 공부 계획, 학습 상세, 스트리밍, 회원 탈퇴 등 |
| 실제 운영 중인 API 경로 | **26** | 설계분 17 + 추가 9 (API 파일 5개) |

**백엔드 구성**

| API 파일 (FastAPI) | 경로 접두사 | 맡은 일 | 로컬 포트 |
|---|---|---|---|
| `frontend/api/core.py` | `/api/core` | 일반 API (사용자·이력서·공고·로드맵) | 8004 |
| `frontend/api/chat.py` | `/api/chat` | AI 챗봇, 직무 준비 공부 계획 | 8000 |
| `frontend/api/roadmap.py` | `/api/roadmap` | 비교분석, 추천학습, 수업 노트 | 8001 |
| `frontend/api/parse-pdf.py` | `/api/parse-pdf` | 이력서 PDF 분석 | 8002 |
| `frontend/api/match.py` | `/api/match` | 내 스펙에 맞는 추천 공고 | 8003 |

- 배포: 5개 모두 Vercel Python 함수 (`frontend/vercel.json`이 하위 경로를 각 파일로 연결)
- 인증: 모든 보호된 API는 `Authorization: Bearer <Supabase 로그인 토큰>`을 검증해 사용자를 구분
- API 문서(Swagger): FastAPI가 자동으로 만든다. 로컬에서 서버를 켠 뒤 `http://127.0.0.1:<포트>/docs`
- 일반 API 13개는 처음에 Spring Boot(`backend/`)로 만들었다가, Vercel이 Java를 못 돌려서 같은 경로·요청·응답으로 `core.py`에 옮겼다 (2026-10). Spring Boot 코드는 보관 중이고, 두 서버에 같은 요청 13개를 보내 응답이 같은 것을 확인했다.

## 2. 설계 대비 현황 (27개)

상태: ✅ 구현 · 🔁 대체 구현 · ⛔ 제외

### 2-1. Auth API (7) — Supabase Auth 도입으로 우리 API에서 빠짐

| # | 설계 | 상태 | 실제 처리 | 비고 |
|---|---|---|---|---|
| 1 | `POST /auth/login` | 🔁 | Supabase `signInWithPassword` (`Login.jsx`) | 이메일 + 비밀번호 로그인 |
| 2 | `POST /auth/register` | 🔁 | Supabase `signUp` + 인증번호 확인 (`Signup.jsx`) | 가입 시 DB 트리거가 `user` 행 자동 생성 |
| 3 | `GET /auth/check-id` | ⛔ | — | 아이디 개념을 폐지 (이메일이 식별자) |
| 4 | `POST /auth/send-code` | 🔁 | Supabase가 8자리 인증번호 메일 발송 | 별도 메일 서버 불필요 |
| 5 | `POST /auth/verify-code` | 🔁 | Supabase `verifyOtp` | 앱 안에서 인증번호 입력 |
| 6 | `POST /auth/find-id` | ⛔ | — | 아이디 폐지로 찾을 대상이 없음 |
| 7 | `POST /auth/reset-password` | 🔁 | Supabase `resetPasswordForEmail` → `verifyOtp` → `updateUser` (`FindPassword.jsx`) | |

### 2-2. User API (6)

| # | 설계 | 상태 | 실제 경로 | 비고 |
|---|---|---|---|---|
| 8 | `GET /user/summary` | ✅ | `GET /api/core/user/summary` | 사이드바 요약 (스펙·자격증·프로젝트·커리어) |
| 9 | `GET /user/me` | ✅ | `GET /api/core/user/me` | |
| 10 | `PATCH /user/name` | ✅ | `PATCH /api/core/user/name` | |
| 11 | `PATCH /user/email` | ⛔ | — | 이메일은 로그인 식별자라 변경 기능을 두지 않음 (화면에 표시만) |
| 12 | `PATCH /user/password` | 🔁 | Supabase `updateUser` (`FindPassword.jsx` 재사용) | 로그인 상태 비밀번호 변경도 인증번호 확인 후 변경 |
| 13 | `PUT /user/profile-image` | ✅ | `PUT /api/core/user/profile-image` | Supabase Storage `avatars`에 저장 |

### 2-3. Resume API (3)

| # | 설계 | 상태 | 실제 경로 | 비고 |
|---|---|---|---|---|
| 14 | `GET /resume` | ✅ | `GET /api/core/resume` | 이력서 여러 개 지원으로 목록 조회가 됨 |
| 15 | `PUT /resume` | ✅ | `PUT /api/core/resume/{resume_id}` | 이력서 여러 개 → 경로에 id 추가. 저장 전 이력서 소유 확인 |
| 16 | `POST /resume/parse-pdf` | ✅ | `POST /api/parse-pdf` | PyMuPDF + Gemini. 스캔본(글자 없는 PDF)은 422로 안내 |

### 2-4. Job API (2)

| # | 설계 | 상태 | 실제 경로 | 비고 |
|---|---|---|---|---|
| 17 | `GET /jobs?category&address&salary&keyword` | ✅ | `GET /api/core/jobs` | `salary`는 "비공개(NULL) 또는 N 이상"으로 거름 · `page`/`size` 추가 |
| 18 | `GET /jobs/{job_id}` | ✅ | `GET /api/core/jobs/{job_id}` | |

### 2-5. Match API (2)

| # | 설계 | 상태 | 실제 경로 | 비고 |
|---|---|---|---|---|
| 19 | `POST /match` | ✅ | `POST /api/match` | 적합도 계산 후 `matchresult` 저장 |
| 20 | `GET /match/top?size` | ✅ | `GET /api/match/top` | 저장된 결과 조회 |

- 설계 당시엔 두 API의 이름과 역할이 서로 바뀌어 있었는데, 구현하면서 바로잡았다.
- 계산식도 바뀌었다. 합격자소서 데이터가 없어서 "기술 일치 50% + 공고 본문 관련성 35% + 경력 15%"로 다시 짰다.
- 점수는 화면에 보여 주지 않는다. 정렬 순서로만 쓰고, 화면엔 "내 스펙과 일치: Java, Python"처럼 겹치는 기술 이름만 보여 준다.

### 2-6. Chat API (2)

| # | 설계 | 상태 | 실제 경로 | 비고 |
|---|---|---|---|---|
| 21 | `POST /chat` | ✅ | `POST /api/chat` | Gemini 함수 호출 + 공고 검색(제목 키워드 + 벡터 검색). SSE 스트리밍은 적용 안 함 (답이 1~2문장이라 효과가 작음) |
| 22 | `GET /chat/history?session_id` | 🔁 | Supabase `chat_session`·`chat_message` 직접 조회 (`Dashboard.jsx`) | 본인 대화만 보이게 DB 권한(RLS)으로 막음 |

### 2-7. Roadmap API (5)

| # | 설계 | 상태 | 실제 경로 | 비고 |
|---|---|---|---|---|
| 23 | `POST /roadmap` | ✅ | `POST /api/roadmap` (+ 스트리밍 `POST /api/roadmap/stream`) | 비교분석: 부족한 기술 + AI 코멘트 |
| 24 | `GET /roadmap/jobs` | ✅ | `GET /api/core/roadmap/jobs` | 목표기업 목록 |
| 25 | `GET /roadmap/{job_id}` | ✅ | `GET /api/core/roadmap/{job_id}` | |
| 26 | `PATCH /roadmap/{id}/complete` | ✅ | `PATCH /api/core/roadmap/{step_id}/complete` | |
| 27 | `DELETE /roadmap/{job_id}` | ✅ | `DELETE /api/core/roadmap/{job_id}` | 할 일·학습 일정·공부 계획·분석 코멘트까지 같이 삭제 |

## 3. 설계에 없던 추가 API (9개)

| # | 경로 | 파일 | 추가 이유 |
|---|---|---|---|
| A1 | `GET /api/core/ping` | core.py | 서버 동작 확인용 |
| A2 | `GET /api/core/resume/{resume_id}` | core.py | 이력서를 여러 개 두게 되면서 한 개 상세 조회가 필요 |
| A3 | `DELETE /api/core/user/me` | core.py | 회원 탈퇴. 비밀번호를 다시 확인한 뒤 계정과 개인 데이터 전부 삭제 |
| A4 | `POST /api/roadmap/stream` | roadmap.py | 비교분석 스트리밍. 체크리스트를 먼저 보내고 AI 설명은 써지는 대로 보냄 |
| A5 | `POST /api/roadmap/learning` | roadmap.py | 추천학습: 부족한 기술마다 단계별 학습 할 일 생성 |
| A6 | `POST /api/roadmap/learning/stream` | roadmap.py | 추천학습 스트리밍 (기술 하나가 끝날 때마다 전송) |
| A7 | `POST /api/roadmap/lesson` | roadmap.py | 학습 상세보기: 할 일(차시) 하나의 수업 노트 생성 |
| A8 | `POST /api/chat/study/setup` | chat.py | 직무 준비: 고른 항목으로 공부 시간·시험 일정 입력 칸 구성 (AI·DB 안 씀) |
| A9 | `POST /api/chat/study/plan` | chat.py | 공부 계획 생성 → 할 일·캘린더 일정 저장 |

## 4. 의도적으로 API를 만들지 않은 기능 (Supabase 직접 호출)

"본인 데이터를 읽고 쓰기만 하는 기능"은 별도 API 없이 화면이 Supabase를 직접 부른다. 다른 사용자의 데이터는 DB 권한(RLS)이 막는다. 이 권한은 통합테스트에서 두 번째 계정으로 남의 데이터를 읽고·고치고·지우게 시켜서 확인했다.

| 기능 | 화면 | 테이블 |
|---|---|---|
| 회원가입·로그인·비밀번호 재설정 | Signup / Login / FindPassword | Supabase Auth |
| 경력 수정 (프로젝트·자격증·기술 마스터 풀) | SpecPool | project, usertech, usercertificate, techstack, certificate |
| 이력서 생성·이름 변경·삭제 | ResumeList, MyPage | resume |
| 생년월일·자기소개 변경 | MyPage, Dashboard | user |
| 채팅 기록 (대화방·메시지) | Dashboard | chat_session, chat_message |
| 추천학습·공부 계획 조회와 완료 체크 | RecommendedLearning, TodayChecklist, LearningDetail | learning_todo, study_plan |
| 캘린더 일정·할 일 | Calendar, TodayChecklist | calendar_event, calendar_task |
| 비교분석 코멘트 조회 | Compare | roadmap_summary |
| 현재 목표기업 저장 | Dashboard | user.active_job_id |
| 채용공고 DB (관리자 탭) | AdminJobs | job, company |

## 5. 아직 남은 것

| 항목 | 상태 | 비고 |
|---|---|---|
| 스캔본 이력서 PDF의 글자 인식(OCR) | 보류 | 지금은 "글자를 읽을 수 없는 PDF"라고 안내만 함 |
| 챗봇 답변 스트리밍(SSE) | 적용 안 함 | 시간 대부분이 공고 검색이라 효과가 작음. 비교분석·추천학습에는 스트리밍 적용 |
| Spring Boot 버전 배포 | 하지 않음 | `backend/`에 보관. `springApi.js`의 주소 한 줄로 되돌릴 수 있음 |
