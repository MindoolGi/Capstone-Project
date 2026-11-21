# Future Drive — 프로젝트 컨텍스트

이 문서는 Claude Code(VS Code 확장/CLI)가 이 저장소에서 작업할 때 자동으로 읽는 프로젝트 컨텍스트입니다.
발표자료(PPT), ERD, Notion API 명세서, 그리고 개발 중 논의된 설계 결정사항을 반영합니다.

> **이미지 자료 안내**: 이 파일은 자동으로 읽히지만, 아래 이미지 파일들은 자동으로 보이지 않습니다.
> 화면 UI를 실제로 구현/수정할 때는 채팅에서 `@docs/ui-mockups/06_main-page.png` 처럼 필요한 파일을
> 직접 언급해서 보여줘야 합니다.
> - `docs/erd.png` — ERD 다이어그램
> - `docs/ui-mockups/00_storyboard.png` — 화면 흐름도
> - `docs/ui-mockups/01_login.png` ~ `16_ai-chatbot-matching.png` — 16개 화면 목업 (파일명에 화면 번호·이름 포함)

## 0. 작업 기록(DEVLOG.md) 규칙 — 필수 (2026-10-13 추가)

Claude Code로 이 저장소에서 작업할 때는 **사용자의 요청(질문) 하나를 처리할 때마다 저장소 루트의
`DEVLOG.md` 맨 아래에 항목을 하나 추가한다.** 코드를 안 고친 질문(설명/조사만 한 경우)도 기록한다.

- **시각**: 추측하지 말고 작업 시점에 실제 시각을 조회해서 적는다 (PowerShell `Get-Date -Format "yyyy-MM-dd HH:mm"`).
- **형식** (기존 항목과 동일하게):
  ```
  ## YYYY-MM-DD HH:MM — 한 줄 제목

  **질문**
  > 사용자 요청 원문 그대로(이미지 첨부 등은 괄호로 설명)

  **답변 요약**
  - 무엇을 왜 그렇게 했는지, 원인/결정/트레이드오프, 남은 주의점
  - 검증: 빌드/테스트/실제 화면 확인 여부 — 확인 못 한 건 못 했다고 적는다

  **수정 내용**
  - `파일 경로` — 무엇을 바꿨는지 (수정 없으면 "없음")
  ```
- 질문은 원문 그대로, 답변은 핵심 위주로 요약한다(답변 전문을 복사하지 않음).
- 같은 요청 안에서 추가로 고친 게 있으면 새 항목을 만들지 말고 그 항목에 덧붙인다.
- API 키·비밀번호·토큰·개인정보(`.env` 내용 등)는 절대 적지 않는다.
- 이 CLAUDE.md(설계/현재 상태 문서)와 역할이 다르다: CLAUDE.md는 "지금 어떻게 되어 있는가",
  DEVLOG.md는 "언제 누가 무엇을 요청해서 어떻게 바뀌었는가"의 시간순 기록. 둘 다 갱신해야 할 때는 둘 다 한다.

## 1. 프로젝트 개요

- **프로젝트명**: Future Drive
- **작품명**: AI 기반 취업 역량 분석 및 직무 추천 시스템
- **팀원**: 정민수(202104329), 김현중(202104183) — 강남대학교 ICT융합공학부 소프트웨어전공
- **졸업 예정**: 2027년 2월

**핵심 가치제안**: 단순 채용공고 목록 제공이 아니라, 채용공고 크롤링 + 합격자소서 기반 AI 매칭으로 사용자에게
부족한 역량을 짚어주고, 학습 로드맵과 To-Do-List를 자동 생성해 재방문을 유도하는 서비스.

**기존 서비스 대비 차별점** (링커리어/사람인/잡코리아):
- 스펙 비교 대상: 합격자소서 + AI 판단 기반 (타사는 유저평균/지원자데이터/합격자데이터)
- To-Do-List 자동 생성 기능이 타사에는 없음 (재방문 유도 핵심 기능)
- **2026-11-16 재확인**(공지·기사 원문 + 사이트): 비교 기준은 링커리어 = 같은 공고를 본 유저 평균, 사람인 = 지원자 평균(입사지원 AI리포트),
  잡코리아 = 합격 이력서 170만 건(커리어첵첵 AI가이드)으로 위와 같음. 공고에 맞춘 학습 계획·캘린더를 만들어 주는 곳은 없음. 사람인 "AI 커리어 진단"
  (부족한 점 + 교육 콘텐츠, 2024-05 기사)은 지금 사이트에서 메뉴를 못 찾음(적성검사·자소서 진단·모의면접만). 출처는 전시 근거 보고서(claude.ai 문서) 1·2장.

## 2. 기술 스택

| 영역 | 계획 | 실제(현재) | 비고 |
|---|---|---|---|
| 프론트엔드 | React | React + Vite | 구현 진행 중 |
| 백엔드 | Spring Boot (Java) | **13개 구현 후 FastAPI(`frontend/api/core.py`)로 이전** (2026-10) | User/Job/Resume/Roadmap CRUD. Vercel이 Java를 못 돌려서 같은 13개를 Python으로 옮겨 Vercel 한 곳에 배포. Spring Boot 코드는 `backend/`에 보관(되돌리기 가능), `docs/api-spec.md` 참고 |
| AI 서버 | Python (FastAPI) | **6개 엔드포인트 구현** (2026-10) | Vercel Python 함수(`frontend/api/*.py`)로 챗봇·로드맵생성·추천학습·PDF파싱·적합도계산 담당 |
| DB | PostgreSQL(Supabase) + pgvector | 동일 | 17개 테이블(3번 항목 참고) |
| AI/LLM | (미정, OpenAI 검토) | **Google Gemini (gemini-3.1-flash-lite)** | 비용 효율(무료 티어 有) + 이미 PoC 검증됨. preview 모델이므로 최종 제출 전 정식(GA) 버전 확인 필요 |
| 크롤링 | Selenium + BeautifulSoup (HTML 파싱) | **Playwright(스크린샷) + PaddleOCR(한국어 OCR)** | 대부분의 채용공고가 이미지로만 되어 있어 HTML 파싱이 불가능해 방식 변경 |
| 이력서 파싱 | PyMuPDF / Tesseract OCR | PyMuPDF + **PaddleOCR** | Tesseract에서 PaddleOCR로 변경 |
| 인증 | (미정) | **Supabase Auth (이메일 로그인, 8자리 인증번호(OTP) 기반 인증/재설정)** | 최종 변경 (2026-09) — 아래 5번 항목 참고. 실제 구현은 링크 클릭이 아니라 앱 내 인증번호 입력 방식 |

## 3. DB 스키마 (17개 테이블) — Supabase Auth 연동 구조로 전면 개편 (2026-09)

> ⚠️ 기존 `docs/erd.png`(발표 당시 ERD)는 **구버전**입니다. 아래 구조가 최종본이며,
> 실제 생성 SQL은 `docs/supabase_schema.sql` 참고. ERD 다이어그램 이미지는 추후 재작성 예정.

- `university` — 대학교 정보 (id, name)
- `user` — 사용자 **프로필** 정보. **`id`는 Supabase `auth.users.id`와 동일한 UUID**
  (FK, `ON DELETE CASCADE`). 로그인 정보(이메일 인증, 비밀번호)는 전부 **Supabase Auth**가 관리하며,
  `email`은 `auth.users`와 동기화되는 **캐시 컬럼**(트리거로 자동 반영, 상세는 5번 항목 참고).
  - 컬럼: `id`(uuid, PK/FK), `email`, `name`, `birth`, `address`, `major`, `experience`, `university_id`,
    `avatar_url`(프로필 사진 URL), `bio`(자기소개, 2026-09 추가) — 둘 다 초기 테이블 생성 이후 `alter table`로
    추가됨 (`docs/supabase_schema.sql` 6~7번 항목 참고)
  - ~~`login_id`~~, ~~`password`~~, ~~`sub_email`~~ — **전부 삭제됨** (더 이상 사용하지 않음)
- `resume` — 이력서 문서. `user_id`는 uuid. `title`(이력서 이름), `is_default`(기본 이력서 여부, 2026-09
  추가) 컬럼 보유. `parsed_data`(JSONB)에는 `personal`/`education`/`career` 섹션만 저장 —
  `project`/`license`/`skills`는 아래 마스터 풀 + 중간테이블에서 실시간으로 읽어온다(9번 항목의
  "마스터 풀 + 부분집합" 구조 참고).
- `project` — **유저당 공유되는 프로젝트 마스터 풀** (embedding vector(1024), `start_date`/`end_date`
  텍스트 컬럼 2026-09 추가). `user_id`는 uuid.
- `certificate` / `usercertificate` — 자격증 정보 및 사용자↔자격증 중간 테이블(마스터 풀, M:N).
  `usercertificate.user_id`는 uuid. `usercertificate`에 `issuer`/`grade` 컬럼과 `acquired_date`(text로
  타입 변경) 추가됨(2026-09).
- `techstack` / `usertech` — 기술 스택 및 사용자↔기술스택 중간 테이블(마스터 풀, M:N).
  `usertech.user_id`는 uuid. `usertech.level`(수준/설명) 컬럼 추가됨(2026-09).
- `resume_project` / `resume_usertech` / `resume_usercertificate` — **이력서↔마스터 풀 중간테이블**
  (2026-09 추가). 각 이력서가 마스터 풀의 어떤 항목을 포함할지 선택만 하고 데이터는 복제하지 않는다.
  `resume_project`는 `project.id`를 FK로 걸어 `on delete cascade`라 풀에서 삭제하면 자동으로 딸려
  빠지지만, `resume_usertech`/`resume_usercertificate`는 `techstack_id`/`certificate_id`를 참조해서
  자동 cascade가 없어 앱에서 직접 삭제해줘야 함(`SpecPool.jsx`의 삭제 핸들러 참고).
- `company` — 회사 정보
- `job` — 채용공고
- `jobtech` — 공고↔기술스택 중간 테이블 (M:N)
- `acceptedprofile` — 이름은 "합격자 자소서"지만 실제 내용은 합격자소서 스크래핑이 아니라
  **공고 description + company_tags를 Gemini로 분석해 "이 회사/직무가 중시하는 가치"를 합성한
  결과**(저작권 리스크 회피, 2026-09 결정). `roadmap.py`가 공고당 한 번만 합성해서 캐싱(2026-10
  완성, 6번 항목 참고). `content`(text) + `embedding vector(1024)`, `job_id`로 Job에 직접 연결.
- `matchresult` — 매칭 결과/점수 (tech_score, project_score, cert_score, edu_score, total_score, reason). `user_id`는 uuid.
- `roadmap` — 단계별 학습 로드맵 (user_id, job_id, tech_id 3개 FK, step_order, is_completed). `user_id`는 uuid.
- `chat_session` / `chat_message` — AI 챗봇 채팅 기록 (2026-10 추가, `docs/supabase_schema.sql` 13번 항목).
  대화방 1개 = `chat_session`, 그 안의 질문/답변 = `chat_message`(role: `user`/`ai`). 사용자가 직접
  삭제하기 전까지 보관, 대화방 삭제 시 메시지는 cascade. 저장은 프론트가 직접 함(본인 것만 RLS).
- `roadmap_summary` — 로드맵의 Gemini 자연어 설명 저장용 (2026-10 추가, `docs/supabase_schema.sql`
  14번 항목). `(user_id, job_id)` 기준 1행(`roadmap`처럼 기술 1건당 1행이 아님). 쓰기는
  `frontend/api/roadmap.py`가 service_role로 upsert, 읽기는 `Compare.jsx`가 본인 것만(RLS select).
- `learning_todo` — "추천학습" 체크리스트 (2026-10 추가, `docs/supabase_schema.sql` 16번 항목).
  `roadmap`이 뽑은 부족한 기술마다 Gemini가 만든 구체적 학습 할 일 2~4개씩(여러 행). 쓰기는
  `frontend/api/roadmap.py`(`POST /api/roadmap/learning`)가 service_role로, 조회/완료토글은
  `RecommendedLearning.jsx`가 `roadmap`과 같은 패턴으로 본인 것만(RLS all) 직접 한다.
- `calendar_event` — 캘린더 일정 (2026-10-13 추가, `docs/supabase_schema.sql` 20번 항목). `event_date`(date),
  `start_time`/`end_time`(time, 종료는 선택), `title`, `summary`(간단한 요약, 선택). `Calendar.jsx`가 본인 것만
  (RLS all) 직접 조회/추가/삭제. **추천학습 연동(2026-10-24)**: `learning_todo_id`(nullable, `on delete cascade`,
  docs/supabase_schema.sql 22번) 컬럼으로 추천학습 할 일과 연결 — 학습 계획을 다시 생성하면 그 일정도 같이 지워진다.
- `study_plan` — 챗봇 "직무 준비" 공부 계획(2026-11-04, docs/supabase_schema.sql 27번). 목표기업(공고) 없이 목표 직무(`goal`)로
  만드는 계획이라, `learning_todo.job_id`를 nullable로 바꾸고 `learning_todo.study_plan_id`로 묶는다(둘 중 하나는 있어야 함 — check
  제약). 공부 요일(`weekdays`, 0=일)·`skip_holidays`는 밀린 학습 자동 미루기가 같은 규칙으로 다시 배치하려고 저장. 시험 접수·시험일
  일정은 할 일이 아니라 `calendar_event.study_plan_id`로 직접 연결. 계획을 지우면 할 일·일정이 cascade로 같이 지워진다.
  같은 번호에서 `learning_todo`/`calendar_event` 쓰기 정책을 "연결한 계획·할 일도 내 것"까지 확인하게 강화(24번과 같은 구멍 예방).
  **29번(2026-11-04)**: 비교분석에서 기술 하나로 세우는 계획용으로 `study_plan.job_id`(공고, cascade)·`item_name`(기술 이름)·`overview`(계획 설명),
  `learning_todo.detail`(할 일 설명) 추가. 이 계획의 할 일은 `learning_todo.job_id`가 비어 있고 공고는 계획(`study_plan.job_id`)에 있다 —
  공고 기준으로 거를 땐 `learningAgenda.js`의 `todoJobId`(할 일 job_id → 없으면 계획 job_id)를 쓸 것.
- 자격증 시험 일정용 테이블은 **없다** — 사용자가 공부 계획 입력 칸에 원서접수 시작/마감·시험일·합격 발표를 직접 넣고(시행 기관 공지 확인),
  그게 `calendar_event`(`study_plan_id`)가 된다(2026-11-04 사용자 결정). 공식 일정 DB(`cert_exam_schedule`)·Q-Net 공공데이터 API 연동은 한 번
  만들었다가 이 결정으로 뺐다 — 나중에 필요하면 공공데이터포털 "한국산업인력공단_국가자격 시험일정 조회 서비스"(data.go.kr 15074408) 참고.
- `learning_todo.guide`(jsonb, 31번, 2026-11-16) — "학습 상세보기"에서 할 일(차시)을 처음 열 때 `roadmap.py`가 만든 수업 노트를 저장
  (다음부턴 재사용). 쓰기는 service_role만. 칸이 없는 DB에선 매번 새로 만들고 저장만 안 함. **실제 DB 적용 여부 미확인.**
- `chat_message.widget`(jsonb, 27번) — 챗봇 답변에 붙는 버튼/입력 칸(직무 준비 항목 선택·공부 시간 입력·계획 요약) 저장.
- `calendar_task` — 캘린더 "할 일"(구글 캘린더 Tasks 같은 체크리스트, 2026-11-04, docs/supabase_schema.sql 28번). `task_date`(date),
  `due_time`(time, 선택 — 비우면 하루 할 일), `title`, `details`(메모, 선택), `is_completed`/`completed_at`. 사용자가 직접 만든 것만 담고
  (추천학습 할 일 `learning_todo`와 별개), 목표기업과 무관. `Calendar.jsx`·`TodayChecklist.jsx`가 본인 것만(RLS all) 직접 조회/추가/체크/삭제
  (`frontend/src/calendarTasks.js`). 테이블이 없는 DB에선 할 일 칸만 숨기고 나머지는 그대로.

**관계 요약**:
- 1:N — University→User, Company→Job, User→Resume/Project, Job→AcceptedProfile, User/Job→MatchResult, User/Job/TechStack→RoadMap
- N:M(중간테이블 경유) — User↔Certificate(UserCertificate), User↔TechStack(UserTech), Job↔TechStack(JobTech)
- **auth.users(Supabase) → public.user**: 1:1, `user.id = auth.users.id`. 트리거로 자동 생성/동기화 (5번 항목 참고).

ERD 다이어그램 이미지는 `docs/erd.png` 참고 (첨부, 구버전 — 재작성 필요).

## 4. API 명세 (7그룹 27개 — Notion 보드 기준)

> ⚠️ **이 섹션은 1학기 기획 단계 계획이라 구버전이다.** 실제 구현된 API(Spring Boot + FastAPI
> 2개 서버로 역할이 나뉨, 2026-10 기준)는 `docs/api-spec.md` 참고 — 그쪽이 최신 실제 구현 기준.

**Auth API — Supabase Auth 도입으로 대부분 삭제 (2026-09 변경)**
> 원래 계획된 7개(`login`, `register`, `check-id`, `send-code`, `verify-code`, `find-id`, `reset-password`)는
> 전부 폐기. 로그인/회원가입/비밀번호 찾기·재설정은 **프론트엔드가 Supabase JS SDK로 직접 처리**한다
> (`signUp`, `signInWithPassword`, `resetPasswordForEmail`, `verifyOtp`, `resend`, `updateUser` — 이메일 인증/
> 재설정은 **Supabase 내장 8자리 인증번호(OTP)를 앱 안에서 입력**하는 방식. Spring Boot는 이 흐름에 관여하지 않는다.
> Spring Boot의 인증 역할은 **Supabase가 발급한 JWT 검증**뿐이다 — User/Resume/Job/Match/Chat/Roadmap 등
> 보호된 API 호출 시 `Authorization` 헤더의 토큰을 검증해 사용자를 식별한다.

**User API (6)**: `GET /user/summary`, `GET /user/me`, `PATCH /user/name`, `PATCH /user/email`, `PATCH /user/password`, `PUT /user/profile-image`

**Resume API (3)**: `GET /resume`, `PUT /resume`, `POST /resume/parse-pdf`

**Job API (2)**: `GET /jobs?category={}&address={}&salary={}&keyword={}`, `GET /jobs/{job_id}`

**Match API (2)** — 1학기 기획 당시 계획, 구버전: `POST /match`(적합도 TOP N 조회), `GET /match/top?size={size}`(적합도 계산)
> ⚠️ 이름/라우트 스왑 이슈까지 있던 구버전. **실제로는 `frontend/api/match.py`(FastAPI)로
> 구현됨 — `POST /api/match`가 계산, `GET /api/match/top`이 TOP N 조회로 이름이 바로잡혔고,
> 공식 자체도 재설계됨(6번 항목 참고). `docs/api-spec.md`가 최신.

**Chat API (2)**: `POST /chat`(SSE 스트리밍 적용 예정 — 방학 중 계획에 추가됨), `GET /chat/history?session_id={}`

**Roadmap API (5)**: `POST /roadmap`, `GET /roadmap/jobs`, `GET /roadmap/{job_id}`, `PATCH /roadmap/{id}/complete`, `DELETE /roadmap/{job_id}`

## 5. 인증(로그인/회원가입) 설계 결정 — 중요 (2026-09 최종 확정)

**최종 결정: Supabase Auth 사용 + 이메일 로그인.** 아이디(username) 개념은 폐지한다.
로그인/회원가입/비밀번호 찾기·재설정/비밀번호 변경을 전부 **Supabase Auth 내장 기능**으로 처리하고,
Spring Boot는 이 흐름에 관여하지 않는다 (JWT 검증만 담당).

> ℹ️ 이 결정은 두 차례 방향 전환을 거쳤다: ① 처음엔 "완전 자체 인증(B안, 아이디 유지)"로 확정했으나,
> ② 조원과 재상의한 결과 "개발 속도 확보 + 매칭 시스템에 집중"을 위해 Supabase Auth로 최종 변경,
> 동시에 아이디 방식도 폐지하고 이메일 로그인으로 단순화했다. **아래 내용이 최종본이다.**

- **로그인 방식**: 아이디(username) 폐지, **이메일 + 비밀번호**로 로그인.
  - "아이디 찾기" 화면·API는 삭제 (이메일이 곧 식별자라 찾을 대상이 없음).
- **구현 방식**: 프론트엔드(React)가 **Supabase JS SDK를 직접 호출**해서 인증을 처리한다. (구현 위치:
  `frontend/src/pages/Signup.jsx`, `Login.jsx`, `FindPassword.jsx`, `frontend/src/supabaseClient.js`)
  - 회원가입: `supabase.auth.signUp({ email, password, options: { data: { name, birth } } })` →
    Supabase가 이메일로 **8자리 인증번호**를 발송 → 사용자가 앱 화면(Signup.jsx)에 직접 입력 →
    `supabase.auth.verifyOtp({ email, token, type: 'signup' })`로 검증(5분 TTL, 재발송은 `resend` 사용).
    검증 성공 시 임시 세션이 생기고, `user` 테이블에 이름/생년월일을 채워 넣은 뒤 로그아웃하고
    로그인 화면으로 보낸다.
  - 로그인: `supabase.auth.signInWithPassword({ email, password })` → 성공 시 Supabase가 JWT(access/refresh
    token) 발급.
  - 비밀번호 찾기: `supabase.auth.resetPasswordForEmail(email)` → 이메일로 **8자리 인증번호** 발송 →
    앱 화면(FindPassword.jsx)에서 입력 → `supabase.auth.verifyOtp({ email, token, type: 'recovery' })`로
    검증 → 새 비밀번호 입력 → `supabase.auth.updateUser({ password })`로 변경 → 로그아웃 후 로그인 화면으로.
  - 로그인 상태에서 비밀번호 변경도 **같은 FindPassword 화면/흐름을 재사용**한다 (App.jsx가
    `findPasswordFrom`으로 로그인 전/후 진입을 구분해서 뒤로가기 시 로그아웃 여부를 다르게 처리).
  - **이메일 인증/비밀번호 재설정은 링크 클릭이 아니라 Supabase 내장 8자리 인증번호(OTP)를 앱 안에서
    입력하는 방식**이다. (자체 커스텀 인증번호 시스템을 만든 것은 아니고, Supabase의 기본 OTP 발급/검증
    기능을 그대로 사용 — 링크 방식 대신 OTP 방식을 택한 것)
  - Spring Boot는 로그인/회원가입 API를 갖지 않는다. 대신 User/Resume/Job/Match/Chat/Roadmap 등
    **보호된 API 호출 시 `Authorization` 헤더로 전달된 Supabase JWT를 검증**해 사용자를 식별한다
    (Supabase 프로젝트의 JWT 시크릿/JWKS로 서명 검증). — **구현 완료 (2026-10)**, `docs/api-spec.md` 참고.
- **DB 연동**: `user` 테이블의 `id`를 Supabase `auth.users.id`와 동일한 UUID로 사용한다.
  - 회원가입(= `auth.users` INSERT) 시 Postgres 트리거가 `public.user`에 프로필 행을 자동 생성.
  - `user.email`은 `auth.users.email`과 동기화되는 **캐시 컬럼**으로 유지한다 (이메일 변경 시 트리거로
    자동 반영) — 매번 Supabase 쪽을 조회하지 않고 우리 DB에서 바로 이메일을 꺼내 쓰기 위함.
  - 트리거/함수 SQL은 `docs/supabase_schema.sql` 참고.
- **최종 변경 근거**:
  1. 비밀번호 해싱, JWT 서명/발급/재발급(refresh) 로직을 팀이 직접 구현할 필요가 없어짐 — 검증된 서비스에
     위임, 보안 리스크·개발 시간 감소.
  2. 캡스톤 일정상 로그인/회원가입보다 **취업 역량 매칭 시스템(핵심 기능)**에 시간을 쓰는 게 우선순위가 높음.
  3. 이메일 로그인으로 바꾸면서 아이디↔이메일 매핑, "아이디 찾기" 커스텀 로직이 통째로 불필요해짐 —
     구조가 가장 단순해짐.
  4. OTP 기반 인증/재설정도 Supabase 기본 기능이라, 이메일 발송 서버(SMTP) 구성이 따로 필요 없음.
- **트레이드오프(인지하고 감수하기로 함)**:
  - "아이디 찾기" 기능/화면 자체가 사라짐 (16개 → 15개 화면).
  - "우리가 인증을 직접 구현했다"는 포트폴리오 포인트는 약해짐.
  - 이메일 변경 시 `public.user.email` 캐시가 어긋나지 않도록 트리거 동기화를 반드시 유지해야 함.

## 6. 매칭 알고리즘

> ⚠️ **아래 가중합 공식은 1학기 산출물을 위한 임시 버전이지, 확정된 최종 스펙이 아니다** (2026-09
> 재확인). "서류 통과 확률"을 이 코사인 유사도 기반 가중합 하나로 정확히 예측할 수 있다고 보기는
> 어렵다는 걸 팀도 인지하고 있고, 1학기엔 일단 뭐라도 동작하는 결과물을 내기 위해 이 방식으로
> 정했을 뿐이다. 나중에 재검토될 수 있으니, 이 문서(과거 대화 포함)에서 이 공식을 본떠 그대로
> 구현하거나 "이게 확정 스펙이다"라고 단정하지 말 것.
>
> **"적합도 점수"조차 사용자에게 노출하지 않기로 최종 결정 (2026-09)** — 처음엔 "합격 확률" 대신
> "적합도/유사도 점수"로 표현 수위만 낮추는 안을 검토했으나, 그것도 결국 근거 없는 숫자를
> 그럴듯하게 보여주는 것뿐이라 팀 논의 끝에 **점수 자체를 화면에 안 보여주는 쪽으로 최종 확정**.
> 아래 `total_score`/`tech_score`등은 **공고 정렬(추천 순서) 용도의 내부 지표로만** 쓰고, 사용자
> 화면에는 절대 숫자로 노출하지 말 것 — 대신 아래 "3단계"에 정리된 "AI 정성 진단 + 로드맵"이
> 사용자에게 보여주는 결과물이다. (예외: 로드맵/To-Do 완료율 같은 **실제 집계값**은 예측이 아니라
> 사실이라 그대로 보여줘도 된다는 원칙 자체는 유지 — 다만 이전에 있던 "예상 달성률" 도넛차트는
> 실제 집계 로직 없이 고정값(75%)만 박아둔 목업이라 2026-09에 화면에서 제거함. 나중에 로드맵/
> To-Do 완료율을 실제로 계산하게 되면 그때 다시 만들 것.)

**1단계 — 조건 필터링**: OpenAI/Gemini로 자연어 질문에서 조건 추출 → DB 필터링
- AI 챗봇에 자연어로 질문 → `category`(직무), `address`(거주지 인접순), `salary`(연봉)를 최소조건으로 필터링,
  나머지는 `keyword`로 처리. 경력(`experience`)은 필터링 단계에서만 사용하고 점수화하지 않음.

**2단계 — 적합도 계산** (가중합) — ⚠️ 아래는 **1학기 기획 당시 계획(구버전)**. acceptedprofile
(합격자소서)이 2026-10 기준 0건이라 `project_score`/`cert_score`를 이 공식대로 계산할
방법이 없다는 게 확인돼서, 실제 구현(`frontend/api/match.py`)은 다르게 재설계됨 —
아래 "Match API 재설계" 박스 참고.
```
total_score = tech_score×0.50 + project_score×0.30 + cert_score×0.10 + edu_score×0.10
```
- `tech_score`: JobTech vs UserTech 키워드 정확 매칭
- `project_score`: BM25×0.4 + SentenceTransformer 임베딩 유사도×0.6 (사용자 프로젝트 설명 vs 합격자소서 프로젝트 내용)
- `cert_score`: 카테고리 매칭 + NLP 유사도
- `edu_score`: 학력·전공 키워드 매칭

> **Match API 재설계 (2026-10, 실제 구현 기준)** — acceptedprofile 0건 문제로 위 공식을
> 버리고 실제로 있는 데이터만으로 다시 짰다:
> ```
> total_score = tech_score×0.50 + relevance_score×0.35 + career_score×0.15
> ```
> - `tech_score`: 원안과 동일(JobTech vs UserTech)
> - `relevance_score`: 내 프로젝트 설명 vs **공고 자체의 description** 임베딩 코사인 유사도
>   (여러 프로젝트 중 최댓값) — 원안의 "합격자소서와의 유사도"를 "공고와의 관련성"으로
>   재정의(데이터가 없어서). Gemini `gemini-embedding-001` 사용, 1024차원.
> - `career_score`: 공고 요구 경력("신입"/"N~M년"/"N년 이상") vs 이력서 경력사항 합산 연차,
>   규칙 기반 파싱
> - `cert_score`는 뺐음 — 대체할 신호가 마땅치 않아서
>
> `POST /api/match`(계산, matchresult 테이블에 저장) / `GET /api/match/top?size=`(조회) —
> 원래 계획(4번 항목)에 있던 이름/라우트 스왑 문제도 이 과정에서 바로잡힘. 점수는 여전히
> 화면에 노출 안 함(아래 3단계 원칙 그대로 유지) — 공고 정렬용 내부 지표로만 사용.

**3단계 — 사용자에게 실제로 보여주는 결과물: 점수가 아니라 AI 정성 진단 + 로드맵 — 2026-09 최종 결정**
- "합격률 예측"이라는 목표 자체를 폐기한다. 라벨(합격/불합격) 데이터가 없어서 애초에 이 프로젝트
  범위에서 실현 불가능한 목표였다는 걸 팀이 확인함.
- 대신 핵심 가치제안(1번 항목 "부족한 역량을 짚어주고 로드맵·To-Do-List를 자동 생성")에 집중한다.
  위 `total_score` 등은 어떤 공고를 먼저 보여줄지 **정렬 순서를 정하는 내부 지표**로만 쓰고,
  숫자 자체는 화면에 노출 안 함(위 경고 박스 참고).
- 목표 기업/직무를 고르면(이미 기획에 있던 "취업 로드맵 → 목표기업 설정" 화면 재사용) → 그 공고의
  `jobtech`(요구 기술)·`company_tags`와 유저의 마스터 풀(`usertech`/`project`/`usercertificate`)을
  비교해 **부족한 항목을 뽑고** → Gemini가 그걸 자연어 설명(+ `acceptedprofile`의 "회사가 중시하는
  가치" 분석 결과)과 함께 **로드맵/To-Do-List**(`roadmap` 테이블)로 만들어준다.
  예: "Python·SQL은 갖추셨고, Docker 경험이 부족해 보여요. 정보처리기사도 도움이 될 것 같아요."
- **이 흐름 구현 완료 (2026-10)**: `frontend/api/roadmap.py`(FastAPI + Gemini)가 생성을,
  Spring Boot(`backend/`)가 조회/완료처리/삭제를, `Roadmap.jsx`가 화면을 맡는다(8번 항목 참고).
  자격증 추천은 `roadmap` 테이블에 `cert_id` 컬럼이 없어 범위 밖(스키마 확장 필요해지면 나중에).
  Match API(적합도 랭킹)는 2026-10에 공식을 재설계해서 구현 완료(아래 참고) — 이 로드맵 기능
  자체는 그것과 무관하게 jobtech/usertech 비교만으로 독립적으로 동작한다.
- **`acceptedprofile` 채움 (2026-10 완성)** — 처음엔 "합격자소서가 0건이라 반영 안 함"으로
  남겨뒀던 부분인데, 애초에 저작권 리스크 때문에 실제 합격자소서를 스크래핑할 생각은 없었고
  (`docs/supabase_schema.sql` 9번 항목에 2026-09에 이미 적어둔 설계), 대신 "공고 description +
  company_tags를 Gemini로 분석해서 그 회사/직무가 실제로 중시하는 가치를 합성해 넣는다"는
  계획이었던 걸 이제 구현함. 공고당 한 번만 합성해서 `acceptedprofile.content`/`.embedding`에
  캐싱(이미 있으면 재사용, 12,061건 전체를 미리 다 돌리지 않고 실제로 목표기업으로 고르는
  공고에 대해서만 그때그때 채움)하고, 그 내용을 로드맵 설명 프롬프트에 끼워 넣어서 "기술 몇 개
  겹치는지"가 아니라 "이 회사가 중시하는 가치에 비춰 지원자가 어떻게 보이는지"까지 설명하게
  바뀜 — 실제 테스트 계정으로 생성해보니 "시리즈B 투자받은 성장기 스타트업이라 능동적·자기주도적
  인재를 중시한다" 같은 내용을 company_tags(`연봉업계평균이상`/`퇴사율5%이하`/`설립4~9년` 등)에서
  실제로 추론해냄. 여러 유저가 같은 공고를 목표로 잡아도 캐시가 공유되는 것까지 확인함
  (2번째 호출부턴 Gemini 합성 호출 자체를 생략해서 응답이 훨씬 빨라짐).
  **바로 이어서 2단계 확장 (2026-10)**: ① 캐싱 범위를 공고 단위 → **회사 단위**로 넓힘 —
  크롤링 기준 평균 공고/회사가 4.33건이라, 같은 회사의 다른 공고에 이미 분석이 있으면 그대로
  재사용(Gemini 재호출 없음)하고, 그 회사가 처음이면 같은 회사의 다른 공고 설명까지 최대 3건
  같이 모아서 더 안정적으로 합성함. 실제 테스트로 같은 회사 공고 2건의 `acceptedprofile.content`가
  완전히 동일하게 나오는 것(재사용 확인) + 두 번째 공고 호출이 훨씬 빨라지는 것(12초 vs 38초)
  둘 다 확인함. ② `user.bio`(자기소개)/`project`(프로젝트 설명)를 로드맵 설명 프롬프트에 같이
  넘겨서, "이 회사가 중시하는 가치를 더 잘 드러내려면 자기소개·프로젝트 설명을 이렇게
  보완해보라"는 구체적인 문장 제안까지 하게 만듦 — 실제 테스트로 "단순히 CRUD를 구현한 것을
  넘어, 팀원들과 API 설계 과정에서 의견 차이를 어떻게 조율했는지 구체적 사례를 추가해보라" 같은
  제안이 실제로 나오는 것 확인. 이걸로 "스펙(기술) 비교"를 넘어 "자소서/프로젝트 서술 코칭"까지
  영역이 넓어짐.

**이력서 여러 개 지원 — "마스터 풀 + 부분집합 선택" 구조로 최종 결정 (2026-09, 팀 논의 후 확정)**
> ℹ️ 이것도 방향 전환이 있었다: ① 처음엔 "유저당 이력서 1개, project_score는 평균 대신 최댓값
> (best-match)으로 계산해서 여러 이력서 없이도 정확도 문제를 해결" 쪽으로 정했으나, ② 팀원과
> 상의 후 "실제 제출하는 이력서 단위로 합격률을 다르게 봐야 한다"는 이유로 다중 이력서 지원으로
> 최종 변경. **아래 내용이 최종본이다.**

- `project`/`usertech`/`usercertificate`는 여전히 **유저당 하나의 "마스터 풀"**로 관리한다(진짜 보유
  스펙 전체). 이력서(`resume`)는 유저당 여러 개 가질 수 있고, 각 이력서는 그 마스터 풀에서 **어떤
  항목을 포함할지 부분집합만 선택**한다 — `resume_project`/`resume_usertech`/`resume_usercertificate`
  중간테이블로 연결(데이터 복제 안 함). 스키마: `docs/supabase_schema.sql` 11번 항목.
- 매칭 점수(`tech_score`/`project_score`/`cert_score`)는 **유저 전체 마스터 풀이 아니라, 그 이력서에
  포함된 부분집합만** 기준으로 계산해야 한다 — 그래야 "이 이력서를 냈을 때의 합격률"이라는 의미가
  성립한다. (마스터 풀 전체 기준으로 "최댓값 매칭"하는 방식은 폐기됨.)
- **추가 계획(나중에, 매칭 파이프라인 생긴 뒤)**: 지금 편집 중인 이력서에는 없지만 마스터 풀에는
  있는 항목을 추가하면 점수가 오를 경우 추천해주는 기능. 이건 매칭 점수 계산이 실제로 동작해야
  판단 가능해서 Spring Boot/FastAPI 파이프라인이 먼저 있어야 함 — 지금은 "부분집합 선택" 구조만
  만들어두고, 추천 로직은 보류.
- `tech_score`(키워드 정확 매칭)는 "공고가 요구하는 기술을 이 이력서가 가졌는지"만 보므로, 이력서에
  포함 안 한 무관한 기술이 있어도 점수엔 영향 없음(마스터 풀 전체를 봐도 이력서 부분집합을 봐도
  이 계산 자체는 동일).
- **프론트엔드 구현 완료 (2026-09)**: 이 구조는 매칭 파이프라인과 무관하게 프론트엔드에서 이미 동작한다.
  `SpecPool.jsx`("경력 수정")가 마스터 풀 CRUD, `ResumeList.jsx`(이력서 목록)가 이력서 생성/이름변경/삭제,
  `Resume.jsx`가 각 이력서의 부분집합 선택(+ 마스터 풀에서 항목을 그대로 "가져오기")을 담당한다.
  단, 아직 "이 이력서를 내면 점수가 오른다" 같은 추천 로직은 매칭 파이프라인이 없어서 동작하지 않음.

**연봉(salary) 처리 — 2026-09 결정, 아직 미구현**
- 원티드 등 대부분의 채용공고가 연봉을 비공개로 둬서 `job.salary`가 NULL인 경우가 대부분이다
  (한국 채용시장 전반의 구조적 특성 — 크롤링 소스를 바꿔도 해결 안 됨).
- `total_score` 계산엔 애초에 연봉이 안 들어가서 핵심 매칭 로직에는 영향 없음. 다만 필터링
  단계에서 "연봉 N 이상" 조건을 곧이곧대로 걸면(`WHERE salary >= N`) NULL 공고가 전부 걸러져
  사라지므로, 실제 구현 시 `WHERE salary IS NULL OR salary >= N`처럼 **비공개 공고를 제외하지
  않는 방식**으로 필터링해야 한다.
- **추가 계획(완성도 개선용, 우선순위 낮음)**: 연봉 미공개 공고에 AI/통계 추정치를 보여주는 기능.
  같은 직무·경력·지역 조건의 공개된 공고가 충분하면 그 평균/중앙값을 쓰고, 표본이 부족하면
  Gemini로 범위를 추정 — 화면엔 반드시 "AI 추정 연봉"이라고 명시해서 실제 공개값과 헷갈리지
  않게 한다. **Spring Boot/FastAPI 기본 매칭 파이프라인이 먼저 돌아간 뒤에 착수할 것** (핵심
  차별점인 역량 갭 분석·로드맵 기능이 우선순위가 더 높음).

## 7. UI/UX — 15개 화면 (일부 팝업 포함, 2026-09 Supabase Auth 전환으로 15개로 조정)

화면 개수보다 **기능·디자인 완성도 중심**으로 본다 (원래 PPT 기준 16개였으나, Supabase Auth 도입으로
"아이디 찾기" 화면이 삭제되어 15개로 조정됨).

1. 로그인(이메일) 2. ~~아이디 찾기~~ (삭제됨) 3. 비밀번호 찾기(이메일 입력 → 인증번호 발송) 4. 비밀번호
재설정(인증번호 확인 후 새 비밀번호 입력) 5. 회원가입(이메일 기반) 6. 메인페이지(AI챗봇+TO-DO+스펙카드)
7. 마이페이지 8. 프로필 사진 편집 9. 이름 변경 10. 이메일 변경 11. 생년월일 수정 12. 비밀번호 변경(로그인 상태)
13. 이력서 수정·제출(PDF 업로드) 14. 취업 로드맵 15. AI 챗봇 및 TO-DO LIST 16. AI 챗봇(매칭 알고리즘 상세)

> 번호는 기존 목업 파일명과의 대응을 위해 그대로 유지 (2번 결번). 실제 화면 수는 15개.

## 8. 현재 저장소 구조 및 진행 상황 (2026-09 기준)

```
Capstone-Project/
├── AI/
│   ├── capture.py       # Playwright로 잡코리아 공고 상세를 스크린샷(Captures/N.jpg)
│   ├── ocr_engine.py    # PaddleOCR로 스크린샷에서 한글 텍스트 추출 → results.txt
│   └── analysis.py      # Gemini로 results.txt를 정제된 마크다운(analysis.md)으로 변환
├── Claude Code Files/
│   ├── collect_wanted.py         # 원티드(Wanted) 채용공고 크롤러 — company/techstack/job/jobtech에 직접 적재
│   └── backfill_company_tags.py  # 이미 수집된 job 행의 company_tags 백필용 1회성 스크립트
├── eval/                # 챗봇 RAGAS 평가(개발용 오프라인, 2026-10-14) — ragas_chatbot.py + chatbot_testset.json.
│                        #   ragas==0.4.3 고정, 판정 LLM은 Gemini OpenAI 호환 엔드포인트. 결과(eval/results/)는 gitignore.
│                        #   점수는 내부 품질 지표라 6번 "점수 비노출" 원칙과 무관. chat()의 trace 인자가 근거/호출 인자를 넘겨줌
│                        #   eval/retrieval/(2026-11-06): 공고 검색 정확도 — 키워드/벡터/RRF 상위 5개를 모아 사람이 0/1/2 채점 →
│                        #   P@5·NDCG@5·kappa. 채점 시트·순위 스냅샷(runs.json)은 커밋 대상(재실행하면 채점 무효). 설계: docs/research/
├── dev-start.ps1 / dev_all.py  # 로컬 서버 6개 실행 — 기본은 창 하나(dev_all.py, 줄마다 [chat]·[core] 이름표, Ctrl+C로 전부 끔, 2026-11-08),
│                    #   `.\dev-start.ps1 -Separate`면 예전처럼 서버마다 창. 서비스를 늘리면 SERVERS·Start-DevWindow·vite 프록시 셋 다 맞출 것
├── frontend/            # React + Vite — Vercel 배포(Root Directory = frontend)
│   ├── api/chat.py      # AI 챗봇 API(FastAPI + Gemini 자동 함수호출, Vercel Python 함수). POST /api/chat —
│   │                    #   취업 컨설턴트 역할, 공고 질문이면 search_jobs로 job 테이블을 조회해 최대 10개 나열
│   ├── requirements.txt # api/chat.py 의존성 (Vercel이 이걸 보고 설치)
│   │                    #   pymupdf는 1.x 고정 — 2.x는 onnxruntime 등을 끌고 와 함수 500MB 한도 초과(2026-11-16)
│   ├── vercel.json      # /api/chat/*, /api/roadmap/*, /api/match/* 하위 경로를 각 함수로 rewrite — Vercel은 api/x.py를
│   │                    #   /api/x 하나에만 연결해서, 없으면 /api/roadmap/learning 등이 배포에서만 404(2026-10-14)
│   │                    #   functions.excludeFiles로 node_modules·src 등을 Python 함수 번들에서 뺀다(2026-11-16)
│   └── src/
│       ├── supabaseClient.js   # Supabase 클라이언트 초기화 (.env 필요, frontend/.env.example 참고)
│       ├── App.jsx              # 세션 상태(undefined/null/객체) 기반 라우팅
│       ├── components/icons.jsx
│       └── pages/
│           ├── Start                              # 로그인 전 첫 화면(배경 + "지금 시작하기" → Login), 2026-10-14
│           ├── Login, Signup, FindPassword       # 인증 (Supabase Auth)
│           ├── Dashboard                          # 메인페이지 + 좌측 메뉴 + 우측 사이드바
│           ├── MyPage                             # 마이페이지 (프로필/경력 수정/이력서 진입점)
│           ├── SpecPool                           # "경력 수정" — 마스터 풀(프로젝트/자격증/기술) CRUD
│           ├── ResumeList                         # 이력서 목록 (생성/이름변경/삭제)
│           ├── Resume                             # 이력서 한 개 편집 (마스터 풀에서 "가져오기" 지원)
│           └── AdminJobs                          # "채용공고 DB" — 크롤링된 채용공고 검색/필터 관리자 탭
```

**동작 확인됨**: capture → OCR → Gemini 분석 파이프라인 end-to-end로 실제 채용공고(웹젠 예시)에 대해 검증됨.
원티드 크롤러(`collect_wanted.py`)로 채용공고 12,061건을 실제 DB(`company`/`job`/`jobtech`/`techstack`)에
수집 완료 (2026-09) — 더 이상 "URL 1개씩 수동 입력하는 PoC 수준"이 아님.

**채용공고 최신화 (2026-11-08, 9/23 이후 첫 재수집)** — 순서: ① `Claude Code Files/refresh_wanted.py`(원티드 진행 중 목록 전체와 비교 →
목록에 없는 공고를 상세 API로 20건 표본 확인 후 `--apply`로 `is_closed=true`·`status='close'`, 지우지 않음 — 목표기업·채팅 카드가 가리키므로.
되돌리기 목록 `closed_YYYY-MM-DD.json`) ② `collect_wanted.py`(새 공고만, 4~5시간) ③ `backfill_jobtech.py`(먼저 `--dry-run`/`--sample 5`로 엉뚱한
단어가 걸리는지 확인 — 수집 때 원티드 태그로 사전에 "협업" 같은 일반 단어가 새로 들어옴, 걸리면 STOPWORDS에 추가) ④ `backfill_job_embedding.py`
(**프로젝트 루트에서** 실행, 무료 키는 하루 1,000건). 결과: 5,852건 마감, 5,185건 추가 → 전체 17,248건(진행 중 약 11,400), jobtech +19,362건(564건 빔).
임베딩은 무료 키로 960건(하루 한도) → 11/9 조원 유료 키(실행 환경 변수로만 넘김, .env 미저장)로 나머지 4,227건 7분 — 전체 17,248건 빈 임베딩 0. **최신화 후 점검(11/9)**: pytest 353·통합 34·E2E 11·시스템 22 전부 통과, 실제 검색 5개(신입·지역·벡터) 마감 공고 0건·신입 조건 위반 0건, 새 공고 빈 값 0건, 진행 중 jobtech 96.7%. 시스템 테스트 2개는 테스트 쪽 수정: S11 카드 가운데 클릭이 원티드 링크 줄에 걸림 → 제목 클릭, S22 새로고침하면 로그인 화면에 머무는 게 navHistory 이후 정상. E2E `test_chat_card_compare.py`(3개) 추가.
마감 공고는 챗봇 검색·`match_jobs`·추천 공고·공고 검색 API에서 빠진다. 평가(eval/retrieval·RAGAS)를 다시 돌리면 이전 결과와 직접 비교 불가(RAGAS job_detail의 11411은 마감).
**전시회(11/18) 대비 마감 임박 공고 정리(11/9)**: `Claude Code Files/close_due_jobs.py --before 2026-11-19 --apply` — 진행 중이면서 마감일이 11/18 이전인 553건(그중 314건은 마감일이 이미 지남 — 예전 수집분이라 DB 마감일이 갱신 안 된 듯)을 `is_closed=true`로만 바꿈(status는 그대로라 원티드에서 내려간 공고와 구분, 되돌리기 `--restore close_due_2026-11-19.json`). 진행 중 10,843 / 마감 6,405. 마감일 없는 상시 채용(약 9,990건)은 그대로.
크롤러가 0년/0년 공고를 "신입" 대신 "0년(신입)"으로 저장하게 고침(신입 필터가 연차 0 시작 규칙이라).

**jobtech 커버리지 문제 발견 + 보정 (2026-10)**: 원티드 API의 `skill_tags` 필드(jobtech의
유일한 원천)를 회사가 안 채운 공고가 많아서, 실제로는 12,061건 중 25.8%(3,111건)만
jobtech가 있었다 — `description`엔 기술이 명시돼 있어도 구조화된 필드만 비어서 생긴
문제(크롤러 버그 아님, `raw.job.skill_tags` 원본까지 확인함). `Claude Code Files/
backfill_jobtech.py`로 jobtech가 0건인 공고만 골라 description을 techstack 사전(997개)과
매칭해서 보정 — 기존에 있던 jobtech는 전혀 안 건드림(원티드 원본이 본문에 없는 내용을
담은 경우도 있어서 덮어쓰면 위험). 결과: 커버리지 25.8% → 약 98.8%(145건만 여전히 빔).

**프론트엔드 진행 상황 (2026-09 기준)**:
- **로그인 화면 디자인 개편 (2026-11-12, 사용자 "살짝 구식 느낌")**: 시작 화면 사진 위 반투명 유리 카드(420px), "FD" 로고 + Future Drive,
  라벨·아이콘 붙은 입력칸(포커스 시 청록 테두리), "비밀번호 찾기"는 비밀번호 라벨 옆, 큰 원형 화살표 버튼 → 글자 있는 가로 버튼(로딩 중 회전 표시),
  오류는 빨간 안내 상자, 아래 "아직 계정이 없으신가요? 회원가입". 클래스를 전부 `login-` 접두사로 바꿈 — 예전 `Login.css`의 `.field`/`.links`/
  `.submit-button`이 회원가입 화면에도 섞여 적용되고 있어서, 회원가입이 받아쓰던 `.links` 값은 `Signup.css`로 옮김(회원가입·비밀번호 찾기 화면 모양은
  그대로라 로그인과 디자인이 다름). 테스트가 쓰는 안내 문구("이메일"/"비밀번호" 포함)·"로그인" 버튼 이름·`.form-error`는 유지.
  **회원가입도 같은 모양(2026-11-17, 사용자 "배경이 바뀌지 말고 로그인처럼 열리게")**: App.jsx가 회원가입에도 같은 자리에 `IntroBackdrop`을 깔아
  (Fragment 첫 번째 — 배경 요소가 재사용돼 안 깜빡임) 카드만 새로 열리고, `Signup.jsx`는 Login.css의 `.login-` 클래스 + 회원가입 전용 `.signup-`
  (Signup.css: 인증번호 버튼·비밀번호 규칙·생년월일·안내 문구)를 쓴다. 비밀번호 찾기는 아직 예전 모양이라 Signup.css의 `.signup-card`/`.field` 등은 지우면 안 됨.
- **메인 화면·전체 디자인 개편 1차 (2026-11-12, 사용자 "메인 화면도 세련되게, 모든 페이지")**: ① 기준값(`index.css`) — 강조색을 청록 하나로
  (라벤더 `--accent` 자리는 옅은 청록, 체크는 진한 청록), 가운데 크림색 패널(`--panel-cream`)도 흰색, 글자·테두리는 차가운 회색 계열, `--brand`/`--brand-soft`/
  `--focus-ring`/`--danger`/`--radius-*` 추가(변수 이름은 예전 그대로라 다른 화면이 자동으로 따라옴, 다크 모드 값도 같이). ② 메인 틀(`Dashboard.jsx/.css`) —
  "FD" 로고(예전 180px 원형 `/logo.png`는 이 PC에 `frontend/public`이 없어 빈 원), 메뉴에 선 아이콘(`components/uiIcons.jsx`) + 펼침은 옅은 청록 면,
  "MENU" → "메뉴", 다크 모드·로그아웃·회원 탈퇴는 구분선 아래 목록, 채팅 첫 화면 "무엇을 도와드릴까요?" + 추천 질문 3개(누르면 입력칸에 채움), 입력칸·보내기
  버튼을 테두리 상자 하나로, 오른쪽 요약 소제목은 이모지·검은 막대 대신 청록 아이콘, 빈 상태는 점선 대신 옅은 면, 프로필 사진 없으면 이름 첫 글자, 날짜 없는
  프로젝트의 "? — 진행중" 숨김, 양쪽 패널 420/400 → 320/380px. 챗봇 버튼은 파랑 → 청록, 채팅 화면 밖에서만 보이고 누르면 채팅으로(예전엔 눌러도 동작 없음).
  ③ 마이페이지 "MYPAGE" → 왼쪽 "마이페이지" 제목, 회색 줄 → 테두리 카드. 테스트가 쓰던 이모지 소제목("🎯 목표 기업" 등)은 글자만으로 바꿈(e2e·system).
  남은 것: 회원가입·비밀번호 찾기, 이력서·추천학습 상세·캘린더 하루 보기 등 하위 화면별 세부, 직접 박힌 색(라벤더 흔적) 정리.
  **디자인 포인트(같은 날, 사용자 "강남대 홈페이지처럼 상단 일자 포인트 + 다른 포인트도, 별로면 되돌려 달라")**: 전부 `frontend/src/accents.css` 한 파일 —
  ① 화면 맨 위 5px 청록 그라데이션 띠(`body::before`, 시작·로그인 포함) ② 화면 제목(`.roadmap-title`·`.mypage-title`·`.admin-jobs-title`) 밑 짧은 청록 밑줄
  ③ 구역 소제목(오른쪽 요약·`.roadmap-section-title`) 뒤로 이어지는 가는 선 ④ 지금 메뉴 왼쪽 청록 세로 띠 ⑤ 모바일 선택 탭 위 청록 띠.
  **되돌리기: `main.jsx`의 `import './accents.css'` 한 줄 삭제**(다른 CSS는 안 건드림).
  **사이드바 색·로고 (2026-11-17, 사용자 지정)**: 메인 화면 양쪽 사이드바(왼쪽 메뉴·오른쪽 요약·탭바 화면 메뉴 목록) 바탕 = `index.css`의 `--sidebar-bg`
  `#E6E6FA`(라벤더 — 처음 #FFDAB9였다가 같은 날 변경, 다크 모드는 패널색 그대로), 사이드바 안에선 `--surface-muted`·`--border`를 반투명 흰색·`--sidebar-border`로 덮어씀.
  좌상단·탭바 화면 로고는 "FD" 상자 대신 `frontend/src/assets/FutureDriveLogo.png`(원본 `Image Files/FutureDriveLogo.png`에서 여백만 자름, 이름 글자 포함이라 옆 글자는 뺌).
  로그인·회원가입 카드는 아직 "FD".
- 로그인/회원가입/비밀번호 찾기·변경은 Supabase Auth로 **실제 동작**함:
  `Login.jsx`(이메일+비밀번호), `Signup.jsx`(OTP 인증 후 가입 + `user` 테이블에 이름/생년월일 저장),
  `FindPassword.jsx`(OTP 인증 후 비밀번호 재설정, 로그인 상태에서의 "비밀번호 변경"도 동일 화면 재사용).
- MyPage: 프로필 사진(Supabase Storage 업로드)·이름·생년월일·자기소개(bio) 변경 전부 실제 DB 연동됨.
  **이메일은 표시만 하고 변경 불가**(로그인 식별자라 API도 아직 없음).
- **경력 수정(`SpecPool.jsx`)**: 프로젝트/자격증/기술 마스터 풀을 추가·수정·삭제하는 화면. 목록은
  제목만 보이고 클릭하면 상세(취득일/발급기관/등급, 시작일/종료일, 수준/설명 등) 입력폼이 펼쳐짐.
  `techstack`/`certificate`는 공유 어휘 테이블이라 update 권한이 없어서 "있으면 재사용/없으면 생성"
  패턴(`getOrCreateId`)만 쓰고 절대 직접 update 안 함.
- **이력서 여러 개(`ResumeList.jsx` + `Resume.jsx`)**: 이력서를 여러 개 만들 수 있고, 각 이력서 편집
  화면에서 프로젝트/자격증/기술 섹션마다 "가져오기" 드롭다운으로 마스터 풀 항목을 그대로 추가할 수
  있음. 프로젝트/자격증/기술은 항상 마스터 풀+중간테이블에서 실시간으로 읽어오고, `personal`/
  `education`/`career`만 `resume.parsed_data`에 저장.
- **Dashboard 사이드바**: "목표 기업 / 내 커리어 / 내 스펙 / 내 자격증 / 내 프로젝트" 순으로 실제 DB
  데이터를 보여줌 — 내 스펙(`usertech`)·내 자격증(`usercertificate`)·내 프로젝트(`project`)는 마스터
  풀에서, 내 커리어는 기본 이력서(`resume.is_default`, 없으면 가장 먼저 만든 이력서)의
  `parsed_data.career`에서 가져옴. 데이터가 없으면 "경력 수정/이력서 업로드에서 추가해보세요" 버튼이
  뜨고 클릭하면 해당 화면으로 이동. **목표 기업**은 별도 저장 테이블이 없어서(여전히 미구현), 취업
  로드맵 화면에서 가장 최근에 만든 로드맵의 공고를 그대로 보여줌(2026-10) — 클릭하면 로드맵 화면으로.
  예전에 있던 고정값(75%) "예상 달성률" 도넛차트와 더미 Contact(SNS) 목록은 실제 데이터가 없는
  목업이라 제거함.
- **회원 탈퇴 (2026-11-08, 사용자 요청)**: 사이드바 로그아웃 아래 "회원 탈퇴"(로그아웃과 같은 알약 버튼)(데스크톱·모바일 메뉴 공용 `sidebarFooter`, 처음엔 마이페이지 맨 아래였다가 사용자 요청으로 옮김) → 창(`pages/WithdrawModal.jsx`)(경고 + 비밀번호 + "모든 데이터가 지워지는 것을 확인" 체크) →
  `DELETE /api/core/user/me`(core.py 전용, Spring Boot엔 없음)가 토큰 + **비밀번호 재확인**(틀리면 403) 후 프로필 사진(Storage `avatars/<uid>/avatar`)을
  지우고 service_role로 Auth 계정을 삭제 → `public.user`와 개인 테이블 전부가 FK `on delete cascade`로 같이 지워진다(스키마의 user_id FK가 전부 cascade인 것
  확인). 공유 사전(techstack/certificate)·공고·acceptedprofile은 남음. 성공하면 프론트가 `signOut({scope:'local'})` → 첫 화면. core.py가 이제
  `SUPABASE_SERVICE_KEY`도 씀(Vercel엔 이미 있음). 테스트: 단위 4개(`tests/test_core.py`), 실제 DB 통합 1개(`tests/integration/test_withdraw_integration.py` —
  9개 테이블·사진 삭제, 남은 토큰 401, 다른 사용자 영향 없음). 화면은 브라우저 미확인.
- **채용공고 DB(`AdminJobs.jsx`)**: 크롤링된 12,000여 건의 채용공고를 검색/필터/페이지네이션으로
  둘러보는 관리자용 탭.
- **AI 챗봇 + 채팅 기록 (2026-10)**: 메인 화면 채팅이 `frontend/api/chat.py`에 연결됨. 배포에선
  Vercel Python 함수(`/api/chat`, 키는 Vercel 환경 변수 `GEMINI_API_KEY`/`SUPABASE_URL`/
  `SUPABASE_SERVICE_KEY`), 로컬에선 `python frontend/api/chat.py`(8000번) + vite `/api` 프록시.
  Gemini/service_role 키는 절대 `VITE_` 환경 변수로 넣지 말 것(브라우저 번들에 노출됨). 좌측 패널 "채팅 기록"에서 새 채팅/대화 열기/삭제. 프론트가 Supabase 로그인
  토큰을 `Authorization` 헤더로 보내고 서버가 `auth.get_user`로 검증. 대화 맥락은 프론트가 `history`로
  매 요청마다 넘겨주는 무상태(stateless) 구조. 원래 계획된 Spring Boot `/chat` API 대신 일단 FastAPI가
  직접 받는 형태 — SSE 스트리밍은 아직 미적용.
  **버그 수정(2026-10)**: 로그인 확인(`_verify_user`)만 하고 그 uid로 사용자 프로필(기술/
  프로젝트/자격증/경력)을 조회하는 로직이 아예 없어서, "내 기술 요약해줘" 같은 질문에
  답을 못 하던 버그가 있었음(실사용 중 발견) — 매 요청마다 프로필을 조회해 시스템
  프롬프트에 끼워 넣도록 고침. "나한테 맞는 공고 찾아줘"처럼 조건 없는 질문도 보유
  기술로 자동 검색하게 됨.
  **공고 추천 카드 UI (2026-10)**: 챗봇이 공고를 추천할 때 텍스트로 나열하던 걸 경력 수정
  (SpecPool) 블록과 같은 느낌의 카드로 바꿈 — 공고명이 대제목, 본문엔 회사/경력/지역, url,
  "내 스펙과 일치: ..."(보유 기술과 겹치는 실제 기술명 — 숫자 점수 아니라 CLAUDE.md 6번
  원칙과 안 부딪힘), `company_tags`(회사 성향, 원티드 원본 그대로)를 보여준다. 구현: Gemini가
  호출하는 `search_jobs()` 함수는 시그니처를 Gemini가 그대로 들여다보기 때문에 uid 같은 인자를
  몰래 추가할 수 없어서, `contextvars`로 "이번 요청의 보유 기술명"을 넘기고 "방금 찾은 공고
  원본(카드용)"을 받아오는 방식을 씀(`_request_ctx`/`_last_jobs`) — 동시 요청에도 안 섞임.
  시스템 프롬프트도 "공고는 카드로 따로 보여주니 텍스트로 나열하지 말고 1~2문장만 쓰라"고
  바꿨다. `ChatResponse`에 `jobs` 필드가 추가됐다.
  **카드 영속화 버그 수정(2026-10)**: 처음엔 `chat_message`에 텍스트만 저장해서 카드는 그
  턴에만 보이고 채팅 기록을 다시 열면 사라졌었다(로드맵 설명과 같은 종류의 문제, 사용자
  피드백으로 발견) — `chat_message.jobs`(jsonb) 컬럼 추가해서 AI 답변 저장할 때 같이
  넣고, 채팅 기록을 다시 열 때 복원하도록 고침(`docs/supabase_schema.sql` 15번 항목).
  **신입 필터 0건 버그 수정(2026-10-14)**: `search_jobs`의 신입 필터가 `career = '신입'`이었는데,
  원티드 `job.career`엔 "신입"이라는 값이 한 건도 없고 "0~1년"/"0년 이상"처럼 연차 범위만 있어서
  신입 조건이 붙으면 항상 0건이었다(사용자 보고: "네트워크 엔지니어 공고를 찾아달라니까 안 나와").
  게다가 Gemini가 사용자가 말하지도 않은 "신입"/"서울"을 프로필로 추측해 채워 넣고 있었다. 신입 =
  `career like '0%'`, 경력 = 그 반대로 바꾸고, 시스템 프롬프트/docstring에 "직접 말한 조건만 넣으라"고 명시.
  같은 날 지역 필터도 수정 — Gemini가 여러 지역을 `"서울, 경기"` 문자열 하나로 넘기는데 통째로
  `address ilike '%서울, 경기%'`로 찾아서 0건이었다. `_split_locations`가 쉼표/공백으로 나누고 "권/지역/
  특별시/도" 같은 접미사를 떼서 지역별 OR로 검색하며, "경기"/"수도권"은 주소에 도 이름 없이 시로만 적힌
  경우("성남시 …")까지 잡도록 주요 시 이름으로 펼친다(`_REGION_ALIASES`).
  **공고 검색은 제목만 본다 (2026-10-14)**: 원래는 제목 결과가 10건 미만이면 본문(description)
  매칭으로 채웠는데, 본문엔 "네트워크"/"인프라" 같은 단어가 흔해서 "백엔드 엔지니어(Python)" 같은
  무관한 공고가 섞였다 — 사용자 결정으로 "적더라도 진짜 관련 공고만" 보여주도록 본문 검색을 제거.
  대신 "네트워크엔지니어"처럼 붙여 쓴 검색어도 띄어쓴 제목에 걸리도록 `_clean_keyword`가 직무
  접미사(엔지니어/개발자/관리자 등) 앞에 와일드카드를 넣는다.
  **기본 5개 + 카드 클릭 → 비교분석 (2026-10-24, 사용자 요청)**: 개수를 말하지 않으면 공고 카드를 10개가
  아니라 **5개**(`DEFAULT_JOBS`, 최대는 `MAX_JOBS`=10) 보여준다. 카드(또는 제목)를 누르면 원티드로 가는 대신
  그 공고를 목표기업으로 삼아 비교분석 화면으로 이동해 바로 분석을 시작한다(`ChatJobCards`의 `onPickJob` =
  사이드바 선택 바와 같은 `handlePickTarget`/`openJobId` 흐름). 처음 보는 공고면 `Compare.jsx`의 `openTarget`이
  검색해서 추가할 때처럼 기본 이력서 기준으로 새로 분석한다. 원티드 공고 페이지는 카드 아래 url 텍스트
  링크로만 열린다(카드 안 링크/버튼은 stopPropagation).
  **공고 상세 질문 — RAG 1단계 (2026-10-28)**: "두 번째 공고 자격 요건 알려줘", "그 공고 복지 어때?", "첫 번째랑 세 번째
  비교해줘"처럼 공고 내용을 물으면 Gemini가 `get_job_detail(job_id)`로 그 공고 본문(원티드 원본 `raw.job.detail`의 소개·업무·자격·
  우대·복지, 없으면 description을 머리글로 나눔)을 가져와 그것만 근거로 답한다. 이전 답변의 카드는 history 텍스트에 id가 없어서
  프론트가 AI 턴마다 카드의 id·회사·제목(`history[].jobs`)을 같이 보내고, 서버가 최근 3개 목록을 시스템 프롬프트 "[화면에 보여준
  공고 카드]"에 넣는다(AI 답변 본문에 붙이면 형식을 흉내 낼까 봐 분리). **조회 가능한 공고 = 보여준 카드 + 이번 턴에 search_jobs가
  찾은 공고뿐** — 실제 테스트에서 카드가 없는데 "두 번째 공고"를 `job_id=2`로 불러 무관한 공고를 가져온 일이 있어 코드로 막음.
  같은 테스트에서 `search_jobs`의 career/location이 필수 인자라 Gemini가 빼고 부르면 호출이 실패해 카드 0장이던 기존 약점도 발견 →
  기본값("")을 줌. 연봉은 1,000건 중 10건이 본문에 금액이 있어서 "없을 거라고 넘겨짚지 말고 조회하라"고 명시. 벡터 검색은 아직
  없음(2단계 후보: `job.embedding` + pgvector RPC). RAGAS 테스트셋에 `job_detail` 6문항 추가(`reference_detail`로 조회한 job_id 비교) —
  실제 Gemini로 6문항×2회 12/12 맞는 공고 조회, 기존 검색·일반 문항 16개 중 15개 그대로(1개는 프로필 없이 돌려서 생긴 차이).
  남은 점이던 "같은 공고 후속 질문(\"신입도 돼?\")에 다시 조회하지 않고 이전 답변으로 답함"은 2026-11-04 코드로 막음: `referenced_job_ids`가 질문이 가리키는 카드(순서 번호·회사 이름·"그 공고"는 앞 질문이 가리킨 공고)를 찾고 `prefetch_job_details`가 상세를 미리 조회해 시스템 프롬프트 "[미리 조회한 공고 상세]"에 붙임(trace엔 `by: "server"`로 기록). 실제 Gemini로 "그 공고 신입도 돼?" → 미리 조회한 공고(경력 5~20년)로 "신입은 어렵다" 확인. 문항의 공고 id는 재크롤링하면 다시 골라야 함.
  **RAG 2단계 — 벡터 검색 (2026-11-03 착수, 진행 중)**: 제목 키워드로만 찾아서 제목에 없는 표현("데이터로 서비스 개선하는 일")은 못 찾던
  문제. `job.embedding vector(1024)` + `match_jobs` RPC(docs/supabase_schema.sql 25번 — 신입/경력·지역 조건은 키워드 검색과 같은 규칙,
  service_role만 실행). 처음엔 HNSW 인덱스를 안 만들었는데(필터가 좁으면 0건 우려) 백필 후 재 보니 캐시가 비면 4.8초·statement timeout
  실패까지 나서 26번에서 HNSW(halfvec 식 인덱스) + `hnsw.iterative_scan = relaxed_order`(pgvector 0.8+)로 보완. 공고 임베딩은
  `Claude Code Files/backfill_job_embedding.py`(제목+주요 업무+자격 요건+우대 사항만, 회사 소개·복지 제외, 최대 2000자,
  gemini-embedding-001 RETRIEVAL_DOCUMENT, 빈 것만 채워서 이어하기 가능 — 새 크롤링 후에도 재실행). `search_jobs`에 `query`(일 내용을 풀어
  쓴 문장) 인자를 추가해 제목 키워드 결과와 벡터 결과를 RRF로 합침(`_rrf_merge`), 컬럼/함수가 없거나 임베딩이 실패하면 키워드 결과만(예전과 동일).
  **완료(2026-11-04)**: 25·26번 SQL 적용, 백필 12,061건 전부(선불 충전 후 `--tpm 300000`으로 약 13분), 검색 90~200ms(좁은 조건 최대 4.2초),
  `VECTOR_MIN_SIMILARITY = 0.65`. RAGAS 전후(`docs/test-results/rag-vector-search.md`): 제목에 없는 표현 7문항 공고 찾은 문항 6/7 → 7/7,
  기존 검색 11문항은 새로 들어온 공고가 전부 관련 공고(회귀 없음). 문항이 적고 1회씩이라 점수 평균 차이보다 실제 공고 비교가 근거.
  한계: 맞는 공고가 거의 없는 질문엔 무관한 공고가 0.65를 넘기도 함("소 키우는 일" → "자산관리 팀장" 0.684). 아직 커밋 안 함.
  **검색 정확도 평가 → 벡터 가중치 2배 (2026-11-06)**: `eval/retrieval/`에서 질의 30개 × 키워드/벡터/RRF 상위 5개를 Claude가 0/1/2로 채점(274개)하고
  사람(김현중)이 무작위 50줄로 확인(단순 일치 90%, kappa 0.458 — 점수가 2점에 몰려 kappa가 낮게 나옴). 키워드 결과가 관련도순이 아니라 최신순이라
  1:1 RRF가 무관한 공고("게임 클라이언트" → "게임 마케터")를 섞었다. 개선안 4개(벡터만 / 키워드 후보 벡터 재정렬 / 가중 RRF / BM25+벡터)를 오프라인 비교 →
  앞의 셋이 같은 결과라 구조를 덜 바꾸는 가중 RRF(`VECTOR_WEIGHT = 2.0`) 적용: 딱 맞는 공고 비율 74.7% → 88.0%(13승 2패, p=0.007). BM25(한글 2글자 토큰)는 84.7%로
  이득 없음(1학기 계획 BM25를 검색에 써 본 결과). "부산 신입 개발자"·"서울 신입 DBA" 결과 1개는 기준값 탓이 아니라 실제로 맞는 공고가 1개뿐(2026-11-07 확인 — 기준값 낮추면 CS·영업 공고만 늚). 근거 논문·원문 확인: docs/research/.
  RAGAS 전체 33문항은 `.env`의 `EVAL_USER_ID`(프로필 채운 평가용 계정)로 돌림 — 프로필 문항 answer_relevancy 0.147 → 0.768, 전체 tool_call 1.000.
  그 실행에서 Gemini가 검색어에 "엔지니어"만 따로 넣어 무관한 "○○ 엔지니어" 공고가 섞이는 걸 발견 → `_drop_generic_keywords`(다른 검색어가 있으면 직무 접미사만 있는 검색어 제외).
  무료 티어였을 땐 임베딩 **하루 1,000건**(묶음 안 공고 1건 = 요청 1건,
  태평양 자정=한국 17시 초기화) + 분당 30,000토큰이라 전체는 약 12일 — 챗봇 질문 임베딩도 같은 하루 한도를 쓰므로 백필은 `--limit 900` 정도로.
  2026-11-04엔 이 키의 프로젝트가 **402 "prepayment credits are depleted"**(선불 크레딧 소진)로 임베딩뿐 아니라 챗봇·비교분석 등 Gemini
  호출 전부 실패 — AI Studio 결제 설정 확인 필요. 백필 스크립트는 하루 한도·402면 헛돌지 않고 안내 후 종료.
  RAGAS 준비 완료(semantic-01~07 문항, `--no-vector`/`--id-prefix`, context_relevance 근거에 주요 업무 300자 추가 — 이전 결과와 직접 비교 불가).
  배포 시 주의: Vercel 챗봇도 질문마다 임베딩 1회(유료 크레딧 차감), 새로 크롤링한 공고는 백필을 다시 돌려야 벡터 검색에 걸림.
  RAGAS 채점 결과(py310, 2026-10-28): job_detail 6문항 tool_call_accuracy 1.000, faithfulness 0.900, answer_relevancy 0.511 — relevancy가 낮은
  2문항은 "어느 공고인지 되물음"(정상 동작)과 "프로필이 없어 비교 불가"(EVAL_USER_ID 미설정)라 지표 특성상 0점, 실제 오답은 아님.
  **직무 준비 → 공부 계획 → 캘린더 (2026-11-04, 사용자 요청)**: "백엔드 개발자가 되고 싶은데 뭘 해야 해?"처럼 목표 직무를 말하면
  Gemini가 `analyze_role_requirements`로 그 직무 공고(제목 키워드 100건 + 벡터 50건)의 `jobtech`와 **자격 요건·우대 사항 구간**의
  자격증 이름(`extract_certificates` — 이름 목록 + "OO기사/관리사" 끝말 규칙, 공고에 적힌 것만. 2026-11-17 보정: 끝말은 이름에 붙어 있어야 하고
  ("홍보 기사" 제외), 앞말이 "경험"·"산업" 같은 일반 단어면 버림, 공인회계사·세무사·공인노무사는 이름 목록으로(영문 CPA는 마케팅 지표라 제외),
  자격증 기준은 기술 10%와 별도로 살펴본 공고의 5% 이상·최소 2건 `ROLE_MIN_CERT_SHARE`)을 공고 수로 세고, 이미 가진 기술·자격증은
  빼서 버튼(`role_options` 위젯)으로 보여준다("N건 중 M건에 적힘"은 실제 집계라 6번 원칙과 안 부딪힘). 고르고 "선택 완료" →
  `POST /api/chat/study/setup`(Gemini·DB 없음)이 공부 시간과 자격증 시험 일정을 묻는 답 + 입력 칸(`study_setup`: 요일·시간·시작일·공휴일,
  자격증마다 원서접수 시작/마감·시험일·합격 발표를 **사용자가 직접 입력**, 전부 선택 — 날짜 순서는 `examDateProblem`이 확인) →
  "공부 계획 만들기" → `POST /api/chat/study/plan`이
  Gemini로 항목별 단계 할 일(앞에 기간, 시험 있으면 공부 가능 일수 안에)을 만들어 `study_plan`+`learning_todo`에 저장 → 프론트
  `studySchedule.js`가 시험이 빠른 항목부터 배치(모자라면 기간 축소, 그래도 모자라면 하루에 여러 개, 시험 전 공부일 0이면 경고)하고
  시험 접수 시작/마감·시험·합격 발표를 일정으로 만들어 `calendar_event`에 넣는다(`studyPlanApi.js`, 실패하면 계획째 삭제) → 요약 카드
  (`study_done`: 캘린더/오늘 할 학습 바로가기, 계획 삭제). 위젯은 `chat_message.widget`에 저장되고 제출하면 읽기 전용. 이 계획의 학습
  일정은 목표기업이 없어서 "현재 목표기업"을 골라도 캘린더·오늘 할 학습에 항상 보이고("🧭 직무 준비 · 목표 직무"로 묶음), 밀린 학습
  자동 미루기는 계획에서 고른 요일 규칙으로 다시 배치한다. 시험 날짜는 챗봇이 말하거나 지어내지 않고 사용자가 입력한 값만 쓴다.
  실제 공고로 확인: 네트워크 엔지니어 41건 → CCNA·CCNP 6건, 네트워크관리사 4건 / 백엔드 100건 → AWS 48, Python 37, 정보처리기사 3건.
  Gemini 계획은 CCNA "공부 가능 18일"에 할 일 기간 합 18일로 맞춰 나옴. 27번 SQL은 실제 DB에 적용됨(2026-11-04 확인 — 테이블·컬럼·
  job_id nullable. 시험 일정 테이블을 빼기 전 버전으로 적용해서 안 쓰는 `cert_exam_schedule` 빈 테이블이 남아 있을 수 있음). **실제 화면·저장 흐름은 미확인**.
  테스트: `tests/test_chat_study.py`(23), `frontend/src/studySchedule.test.js`(18) + catch-up/agenda 각 1개.
  카드의 "내 스펙과 일치"는 `jobtech` ∩ `usertech`(마스터 풀) 기술명 비교(2026-11-17부터 비교분석과 같은 `_tech_key` — 대소문자·공백·점·
  하이픈 무시, "aws"="AWS", "NodeJS"="Node.js". 추천 공고 match.py의 `tech_score`·`matchedTechNames`도 같은 규칙)라, 등록한 기술이 0개면 항상
  비어 있다 — 그때는 "일치하는 기술이 없어요" 대신 "등록된 기술이 없어서 비교할 수 없어요 + 경력 수정
  바로가기"를 보여준다(Dashboard의 `careerSkills`로 판단, 2026-10-14). 자격증은 공고 쪽에 구조화된
  자격증 데이터가 없어서 비교 대상이 아님.
- **이력서 PDF 업로드 파싱 (2026-10)**: `Resume.jsx`/`MyPage.jsx`의 "UPLOAD FILE" 버튼이
  `frontend/api/parse-pdf.py`(PyMuPDF + Gemini)에 연결됨 — 편집 중인 이력서에 업로드하면 파싱 결과가
  draft에 병합되고(저장 버튼 눌러야 반영), 마이페이지 메인의 업로드는 새 이력서를 만들고 바로 그
  화면으로 들어가며 자동 분석. 스캔본(텍스트 레이어 없는 PDF)은 아직 미지원.
- **취업 로드맵 → 비교분석 (2026-10)**: 원래 `Roadmap.jsx`("목표기업 설정") 하나가 공고 검색부터
  갭 분석·Gemini 설명(`frontend/api/roadmap.py`)·체크리스트까지 전부 떠맡고 있었다.
  **설명 영속화 버그 수정**: Gemini 설명이 DB에 저장 안 되고 생성 응답에만 있어서, 로드맵을
  다시 열 때마다 사라져 보기만 할 때도 매번 재생성(Gemini 재호출)해야 했음 — 사용자가 "분석을
  맨날 다시해야 하는데" 발견. `roadmap_summary` 테이블(위 3번 항목) 추가해서 생성할 때마다
  저장하고, 다시 열 때 복원하도록 고침. 실제 테스트 계정으로 저장/본인조회/타인조회차단(RLS)까지
  확인함.
  **목표기업 설정/비교분석 분리 시도 → 재통합 (2026-10)**: 장기적으로 ①목표기업 설정(공고 선택)
  ②비교분석(자세한 비교) ③추천학습(학습 목표+To-Do 생성, 조원이 추가한 `Calendar.jsx`와 연동한
  날짜별 학습 계획까지) 세 메뉴로 나눌 계획이어서, 처음엔 ①(검색/선택만 하는 `Roadmap.jsx`)과
  ②(분석·체크리스트, 새 `Compare.jsx`)를 분리해봤는데, 막상 써보니 ①이 "고르면 바로 ②로
  넘기기만" 할 뿐 그 자체로는 할 일이 없어서(사용자 피드백 "이러면 목표기업 설정이 있을 필요가
  없어보여") **`Roadmap.jsx`를 아예 지우고 다시 `Compare.jsx`(="비교분석") 하나로 합침** — 검색
  해서 새로 추가하는 것도, 기존 걸 다시 보는 것도 전부 "비교분석" 메뉴 하나에서 한다.
  **사이드바 "🎯 목표 기업" 선택 바 (2026-10)**: 처음엔 사이드바에 검색창을 따로 띄우는
  "변경" 버튼으로 만들었는데, 사용자가 "그게 아니라 비교분석 상단에 있는 선택 바처럼, 이미
  생성해둔 목표기업들 중에서 고르게 해달라"고 구체적으로 정정함 — 그래서 새 공고 검색/추가는
  "비교분석" 화면("+ 목표 기업 추가")의 역할로만 남기고, 사이드바는 Dashboard.jsx가 이미
  생성된 목표기업 목록을 직접 불러와 `<select>`(비교분석 상단 드롭다운과 같은 패턴)로 보여주는
  것으로 바꿈 — 고르면 그 즉시 비교분석 화면이 그 공고를 열어서 보여준다(`Compare.jsx`에
  `openJobId` prop 추가, "소비" 패턴으로 중복 오픈 방지). 검색/생성 로직은 한때
  `useJobSearch.js`/`roadmapApi.js`로 분리해서 사이드바와 공유했었는데, 사이드바가 검색
  자체를 더 이상 안 하게 되면서 쓰는 곳이 `Compare.jsx` 하나뿐이 됐음 — 안 쓰는 분리 모듈을
  남겨두지 않고 다시 `Compare.jsx` 안으로 합침(필요해지면 그때 다시 분리). ③(추천학습)은
  아래에서 착수.
  **목표기업관리 화면 추가 (2026-10)**: 비교분석에서도 활성 목표기업 하나는 "삭제" 버튼으로
  지울 수 있지만, 여러 개를 한눈에 보면서 정리하려면 매번 드롭다운으로 바꿔가며 들어가야 해서
  불편했다(사용자 요청) — `TargetManager.jsx` 신설. 목표기업 전체를 ResumeList.jsx와 같은
  행(row) + 원형 삭제 버튼 리스트로 보여주고, 각 행을 누르면 그 공고의 비교분석으로 바로
  이동한다(사이드바 선택 바와 같은 `handlePickTarget`/`openJobId` 흐름 재사용). "취업
  로드맵" 메뉴에 "목표기업관리" 항목 추가. 패널/상단바는 `Roadmap.css` 재사용, 목록 스타일만
  `TargetManager.css`로 새로 추가.
  **③ 추천학습 착수 (2026-10)**: `RecommendedLearning.jsx` + `POST /api/roadmap/learning` 신설.
  비교분석(`roadmap` 테이블)이 "무엇이 부족한지"를 뽑으면, 여기는 그 각 기술마다 Gemini가
  "어떻게" 공부하면 좋을지 구체적인 할 일을 2~4개씩 만들어 `learning_todo` 테이블(신규,
  docs/supabase_schema.sql 16번 항목)에 저장 — 기술별로 묶어서 체크리스트로 보여주고 완료
  토글 가능(`roadmap`과 같은 패턴, 프론트가 RLS로 본인 것만 직접 CRUD). 비교분석을 먼저
  돌려서 `roadmap`에 부족한 기술이 있어야 생성 가능 — 여기서 갭 분석을 다시 하지 않음.
  **캘린더(조원이 추가한 `Calendar.jsx`) 연동은 범위 밖으로 미룸** — Calendar.jsx 자체가
  아직 일정을 코드에 고정값(`EVENTS` 상수)으로만 담고 있고 저장용 DB 테이블이 없어서,
  연동하려면 그 테이블부터 새로 만들어야 해서 범위가 커짐(사용자와 상의 후 다음 단계로
  분리, "천천히 할 수 있는 만큼" 원칙). 실제 테스트 계정으로 생성→저장→본인조회→완료토글→
  타인조회차단(RLS)→재생성 시 교체까지 전부 확인함.
  → (2026-10-13) 캘린더 쪽 선행조건은 해결됨: `calendar_event` 테이블이 생기고 `Calendar.jsx`가
  고정값 대신 DB 일정을 쓰며, 날짜를 누르면 24시간 타임라인 모달에서 일정 추가(시간+제목+요약)/
  삭제 가능. 추천학습 → 캘린더 연동 자체는 여전히 미착수.
  새 스키마는 필요 없었음 — 기존 `roadmap`/`roadmap_summary` 테이블 재사용.
  **추천학습 프롬프트 품질 개선 (2026-10)** — 실제 생성된 데이터(`물류 담당자` 공고 기준)를
  직접 확인해보니, 할 일 2~4개가 전부 같은 레벨로 나란히 나열돼서 "계획"이라기보다 할 일
  목록처럼 보였고, "링크드인에서 타겟 기업 10곳 팔로우하기"처럼 결과물이 안 남는 수동적인
  항목도 섞여 있었다(사용자 피드백: "뭔가 좀 별로인거 같아"). `LEARNING_PLAN_SYSTEM_PROMPT`를
  "1)기초 개념 → 2)손 실습 → 3)작은 결과물 만들기" 3단계 순서로 쓰고 각 할 일에 대략적
  소요 기간(예: "(2~3일)")을 붙이도록, 프로그래밍 기술은 생활코딩/공식 문서 같은 실제
  리소스를 짚어주되 확실하지 않은 강의명은 지어내지 말라고 지시하도록 고침 — 날짜까지
  맞춘 진짜 일정은 아니지만(캘린더 연동은 여전히 범위 밖), 단계와 기간 감이라도 보이게
  하는 수준. job_id 2263("물류 담당자")으로 재생성 테스트해서 16개 기술 전부 커버 +
  단계/기간 반영 확인.
  **자격증/프로젝트 추천 추가 (2026-10)** — 사용자 요청: "결국 이력서를 회사가
  합격할만하게 만들어줘야하는데 회사별 관련 자격증이나 프로젝트 경험을 생성하자." 처음엔
  "회사별로 자격증/프로젝트 몇 개가 필요한지" 개수 기반으로 가려 했으나, `job` 테이블에
  `jobtech` 같은 공고↔자격증 구조화 데이터가 아예 없고(확인 완료) 실제 합격 데이터도 없어서
  "개수"를 제시하면 매칭 알고리즘 때와 같은 "근거 없는 수치" 문제가 재발한다고 판단 —
  **개수 대신 질적 제안**으로 방향을 확정(6번 항목 원칙과 일관). `learning_todo`에
  `category`(`'tech'`/`'certificate'`/`'project'`, 기본값 `'tech'`라 기존 행은 그대로
  호환) 컬럼만 추가(docs/supabase_schema.sql 18번 항목, `tech_id`는 이미 nullable이라
  스키마 확장 최소화). `generate_learning_plan`이 기존 기술 할 일 생성에 더해,
  `acceptedprofile`(이 회사/직무가 중시하는 가치 — 비교분석이 이미 합성해둔 걸 캐시로
  재사용, Gemini 재호출 없음)을 근거로 `_generate_cert_project_suggestions`가 자격증/
  프로젝트 아이디어를 각 1~3개씩 제안(`CERT_PROJECT_SYSTEM_PROMPT` — "실제로 존재하는
  이름만", "도움이 될 수 있다" 수준으로만 쓰고 개수/점수를 근거처럼 제시하지 말라고
  명시). `RecommendedLearning.jsx`가 기술 체크리스트 밑에 "🎓 추천 자격증"/"🚀 추천
  프로젝트 경험" 섹션을 추가로 보여줌(같은 체크/토글 UX).
  **과목별 블록 화면 + 학습 계획 세분화 (2026-10)** — 할 일이 기술당 2~4개일 땐 전부
  펼쳐서 한 화면에 보여줘도 괜찮았는데, 사용자가 "한번에 다 표시하지말고 각 과목별로
  블록을 만들어서 해당 블록 누르면 추천학습이 나오도록" + "좀 더 세분화하여 학습
  목표를 짜주자"고 동시에 요청 — 두 가지를 같이 반영함. ① `LEARNING_PLAN_SYSTEM_PROMPT`를
  "기초 개념 잡기" 하나로 뭉뚱그리지 말고 "변수와 타입 이해하기", "조건문/반복문
  연습하기"처럼 더 작은 단위로 쪼개서 기술당 2~4개 → **4~6개**로 늘림(job_id 2263로
  재테스트, 16개 기술 전부 4개씩 생성 확인). ② `RecommendedLearning.jsx`를
  `Compare.jsx`(비교분석)의 "목표기업 목록 → 클릭 → 상세" 패턴과 똑같이 재구성 —
  기술명/"추천 자격증"/"추천 프로젝트 경험" 각각을 블록(`.roadmap-target-*` 클래스
  재사용, "N/M 완료" 집계도 같이 표시)으로 먼저 보여주고, `activeGroupKey`로 블록
  하나를 선택해야 그 체크리스트가 열리는 목록↔상세 2단계 구조로 바꿈. 더 이상 안 쓰는
  `.learning-group`/`.learning-group-title` CSS는 같이 제거.
  **추천학습도 목표기업 블록으로 진입하게 변경 (2026-10)** — 바로 위 항목에서 과목
  블록은 만들었지만 목표기업(공고)은 여전히 상단 드롭다운(`.roadmap-select`)으로
  골랐는데, 사용자가 "추천학습도 비교분석처럼 공고별로 블록 만들어서 들어가도록"
  요청 — `RecommendedLearning.jsx`를 Compare.jsx와 완전히 같은 2단계 구조(목표기업
  블록 목록 → 클릭 → 그 안에서 과목 블록 목록 → 클릭 → 체크리스트)로 재구성. 이제
  "뒤로"가 체크리스트→과목 블록→목표기업 블록→Dashboard 순으로 한 단계씩만 올라간다.
  더 이상 아무 데서도 안 쓰는 `.roadmap-select` CSS(Roadmap.css)는 같이 제거.
  **비교분석을 열 때마다 자동으로 다시 분석 (2026-10)** — 사용자가 "내 스펙에 AWS가
  있는데 비교분석에서는 AWS를 인식못하는 버그가 있어"라고 보고 — 조사해보니 techstack
  사전엔 "AWS" 중복 행이 없어서(자바/Java 때와 같은 이름 불일치 문제는 아님) 실제
  원인은 캐시였다: 목표기업을 열면 그동안(비교분석을 처음 돌린 뒤 "경력 수정"에서
  나중에 추가한 기술 등은 전혀 반영 안 된) 예전 `roadmap`/`roadmap_summary` 캐시만
  그대로 보여주고 있었다. 같은 메시지에서 "매번 다시 분석을 누르기 귀찮은데 매번
  들어갈때마다 분석하게 해주라"는 요청도 같이 왔는데, 이게 사실상 위 버그의 해결책과
  같다 — `Compare.jsx`의 `openTarget`이 캐시를 읽던 걸 그만두고, resume_id만 가볍게
  조회한 뒤 그 값으로 `generate()`(=`POST /api/roadmap` 재호출)를 매번 자동으로
  부르도록 변경. 이렇게 하면 "들어갈 때마다 매번 Gemini를 다시 부른다"는 뜻이라 매번
  약간의 지연 + 비용이 들지만, 사용자가 명시적으로 요청한 트레이드오프.
  **부작용 방지**: `generate_roadmap`이 원래 재생성할 때마다 완료 체크(`is_completed`)를
  전부 초기화했는데, 그대로 두면 목표기업을 열 때마다 체크 표시가 사라지는 심각한
  회귀가 생긴다 — 삭제 전에 기존 완료된 `tech_id` 목록을 먼저 조회해뒀다가, 같은
  기술이 새 갭 목록에도 있으면 완료 상태를 그대로 이어가도록 고쳐서 방지함(테스트로
  확인: 기술 추가 시 갭에서 빠지는 것 + 다른 기술의 완료 체크가 재분석 후에도 유지되는
  것 둘 다 통과).
  **비교분석 UI 개편(2026-10)** — 처음엔 "+ 목표 기업 추가" 버튼을 눌러야만 검색창이 펼쳐지고,
  기존 목표기업들은 상단 드롭다운(`.roadmap-select`)으로만 전환 가능했는데, 사용자가 화면
  스크린샷에 직접 영역을 표시해가며 "검색창을 상시 노출하고, 그 밑에 목표기업 목록이 항상
  보이게" 바꿔달라고 요청 — 토글(`addOpen`)과 드롭다운을 없애고, 상단바 바로 아래에
  "새 목표기업 추가"(검색창, 결과 클릭 시 바로 분석 생성) 섹션과 "목표기업 목록"(이미 만들어둔
  목표기업을 전부 나열) 섹션을 둘 다 항상 보이도록 재배치함. 목록 행 스타일은
  `TargetManager.jsx`(목표기업관리 화면)의 `.target-manager-*` 클래스를 그대로 재사용.
  **목표기업 목록 클릭 시 동작도 세 번 반복해서 다듬었다**: ①처음엔 상세를 그 아래 페이지
  흐름 안에 인라인으로 펼쳤는데, 화면 진입 시 자동으로도 펼쳐져서 사용자가 "이 부분은
  안 나오게 하고 블록을 눌러야 들어가게 해달라"고 정정 → 자동 열기를 없애고 클릭해야만
  열리게 고침. ②그 다음엔 화면 전체를 덮는 모달(`.roadmap-modal-backdrop`/`.roadmap-modal`,
  MyPage.jsx의 아바타 모달과 같은 패턴)로 띄웠는데, 사용자가 "팝업창처럼 뜨는 게 아니라
  비교분석 창처럼 새로운 창으로 들어가게, 내 경력·이력서 이런 것처럼"이라고 재차 정정 →
  **최종적으로 모달을 없애고, `ResumeList.jsx`→`Resume.jsx`(목록→편집 전체 화면 전환)와
  같은 패턴으로 재구현**: `activeJobId`가 있으면 컴포넌트가 검색/목록 화면 대신 상세분석
  화면 전체를 렌더링하는 완전한 화면 전환 방식으로 확정. 상세 화면의 "뒤로"는 목록으로,
  목록 화면의 "뒤로"는 Dashboard로 나간다 — 2단계 뒤로가기 계층 구조.
  **`TargetManager.jsx`(목표기업관리 화면) 삭제 (2026-10)** — 비교분석이 위처럼 "목표기업
  목록"을 항상 보여주는 화면으로 바뀌면서, 목록 전체를 보여주는 게 역할인 목표기업관리
  화면과 완전히 겹치게 됐다(사용자 피드백: "이러면 목표기업설정이랑 또 겹치니까 그냥
  없애고 목표기업블록 옆에 x표시로 삭제하는거 만들어서 합치자") — `TargetManager.jsx`/
  `TargetManager.css`와 "취업 로드맵" 메뉴의 "목표기업관리" 항목을 삭제하고, 그 화면의
  유일한 추가 기능이던 "삭제(×)" 버튼만 비교분석의 "목표기업 목록" 각 행에 합침
  (`.target-manager-*` 클래스는 `Roadmap.css`의 `.roadmap-target-*`로 옮겨서 재사용).
- **모바일 레이아웃 (2026-10)**: 원래는 3단 그리드를 `useFitScale`(zoom)로 통째로 축소만 해서
  폰에선 글자가 너무 작고 깨져 보였다. 화면 폭 768px 이하(`useIsMobile.js`, PC에서 창을 줄여도
  동일)에선 `Dashboard.jsx`가 `.dashboard` 대신 `.m-shell`을 그린다 — 하단 탭바 "요약 / 챗봇 /
  메뉴"(왼쪽부터)가 각각 데스크톱의 오른쪽 패널 / 가운데 채팅 / 왼쪽 패널에 대응하고, 맨 왼쪽에
  "캘린더" 탭(메뉴 > TO-DO LIST > 캘린더의 바로가기, 메뉴 쪽 항목도 그대로 유지)이 하나 더 있음(같은 JSX 조각 재사용, 기능
  동일). 하위 화면(마이페이지·비교분석 등)은 "메뉴" 탭 안에서 열리고, 채팅 기록은 챗봇 탭 헤더의
  버튼으로 하단 시트로 연다. 탭들은 언마운트하지 않고 `hidden`으로만 숨기지만(채팅 스크롤
  등 유지), 탭바의 "메뉴"를 누르면 언제나 메뉴 목록부터 보여준다 — 다른 탭에 다녀왔을 때 아까 보던
  하위 화면이 다시 뜨는 게 헷갈린다는 피드백으로 변경(2026-10-13). 그래서 하위 화면에서 편집 중이던
  내용은 다른 탭에 다녀오면 사라진다. 이 폭에선 `useFitScale`이 축소를 안 하고(배율 1), 각 페이지 CSS의
  `@media (max-width: 768px)`가 여백/폭을 맞춘다. FAB(`ChatbotButton`)는 모바일에선 안 그림.
  **→ 2026-11-12 zoom 축소 폐지(사용자 "창을 줄이면 글자가 전체적으로 작아진다")**: `useFitScale`(1600px 미만이면 `.dashboard`에 zoom, 1280px에서
  80%·1024px에서 64%)을 지우고 폭에 따라 배치를 바꾼다 — 1280px 이상 3단(양쪽 폭 `clamp`로 창에 맞춤), 1024~1279px은 메뉴+가운데 2단이고
  오른쪽 요약은 화면 오른쪽 "요약" 세로 탭(또는 메뉴 > 간단 요약)으로 여는 서랍(`summaryOpen`, Esc·배경·×로 닫힘, 화면 이동하면 닫힘),
  **1023px 이하는 탭바 화면**(`useIsMobile.js`의 `COMPACT_QUERY`, 예전 768px에서 넓힘 — 휴대폰용 여백 조정은 여전히 `MOBILE_QUERY` 768px).
  글자 크기는 어느 폭에서나 그대로(1600/1366/1280/1150/900/390px에서 제목 26px·zoom 1 확인). E2E·시스템 테스트는 1440px(3단)·390px라 영향 없음.
- **목표기업별 이력서 연결 (2026-10 추가)** — 11번 항목("마스터 풀 + 부분집합" 이력서
  구조)에서 "매칭 점수는 이력서 부분집합 기준으로 계산해야 하는데, 매칭 파이프라인이
  먼저 있어야 해서 보류"라고 적어뒀던 부분을 드디어 완성(사용자 요청: "저 목표기업별로
  이력서를 연결할 수 있도록하자"). `roadmap_summary`에 `resume_id`(nullable) 컬럼을
  추가(docs/supabase_schema.sql 17번 항목)하고, `POST /api/roadmap`이 `resume_id`를
  받으면 `_gap_analysis`가 유저 전체 `usertech`가 아니라 그 이력서의 부분집합
  (`resume_usertech`)만 기준으로 갭을 계산하도록 고침 — "이 이력서를 냈을 때" 기준의
  분석이 드디어 의미대로 동작함. `resume_id`를 안 주면(이력서가 없는 유저 등) 기존처럼
  전체 마스터 풀을 보는 하위 호환 동작. 서버(`_resolve_resume_id`)가 넘어온 resume_id가
  진짜 그 유저 소유인지 확인(service_role은 RLS를 안 타서 직접 막아야 함). `Compare.jsx`
  에 이력서 드롭다운(기본 이력서 자동 선택, 없으면 "전체 보유 스펙")을 추가해서 새
  목표기업 추가 시/상세분석 화면에서 공유하고, 상세 화면에서 바꾸면 그 즉시 재분석됨.
  **(2026-10-14 보정)** 단, "학습 추천"(roadmap 행)은 이력서가 아니라 **마스터 풀에도 없는**
  기술만 뽑는다 — 내 스펙엔 있는데 이력서에만 빠진 기술까지 "배우라"고 떠서 사용자 보고로
  고침. 그런 기술은 `missingInResume`로 따로 돌려주고 "이력서에 추가해보세요" 안내만 한다.
  기술명 비교도 id 외에 대소문자/공백/점/하이픈 무시한 키(`_tech_key`)로 같이 함.
- 라우팅 라이브러리 없음 — `App.jsx`가 세션 유무로 Login/Signup/FindPassword/Dashboard를 state로 전환,
  `Dashboard.jsx` 내부는 `view` state로 mypage/career/admin-jobs/home을 전환. 예전엔 그래서 브라우저 뒤로가기가 사이트 밖으로 나갔는데,
  **2026-11-08 `frontend/src/navHistory.js`로 해결**(react-router 대신 — state 구조는 그대로 두고 방문 기록 스택만 맞춤):
  화면 state가 바뀌면 `history.pushState`로 스냅샷(`{i, owner, a, v, 'v.compare', ...}`)을 한 칸 쌓고, `popstate`(뒤로가기)면 꺼낸 칸대로
  각 화면 state를 되돌린다. 화면마다 `useNavLayer(key, value, restore, {def, guard, ready})` 한 줄 — 층: `a`(App 로그인 전 화면) /
  `v`(Dashboard 메뉴 화면) / `v.compare`·`v.compare.d`(비교분석 공고 상세·공부계획) / `v.learning`·`v.learning.g`(추천학습 목표기업·과목) /
  `v.mypage`(이력서 목록·편집, 편집 중이면 확인창 — 취소하면 다시 쌓아 제자리). 점(.)은 부모-자식(부모가 바뀌면 자식 키를 지움).
  앱 안 "뒤로" 버튼처럼 바로 아래 칸과 같은 화면으로 가면 push 대신 `history.back()` → 앱 버튼과 브라우저 뒤로가기가 스택 하나를 씀
  (탭 안 기록은 sessionStorage에 저장해 비교). `v` 키 칸엔 사용자 id(owner)를 넣어 다른 계정·로그아웃 전 기록은 건너뛰고(로그아웃 시
  지금 칸에서 지움), 새로고침하면 지금 칸 위치로 복원(비교분석 상세는 openTarget이 저장된 분석 재사용). 모바일 탭 전환·모달은 쌓지 않음.
  E2E `tests/e2e/test_back_navigation.py`(4개: 뒤로/앞으로, 앱 뒤로 버튼과 같은 스택, 새로고침 유지, 로그아웃 후 뒤로) — 스택 쌓기를 끄면
  3개 실패 확인. 경력 수정·캘린더 하루 보기 등 화면 안 펼침/모달은 대상 아님.

**미착수**: 이력서 PDF 스캔본 OCR. 그 외 Spring Boot 백엔드·FastAPI AI 서버(Match API 포함)는
2026-10 기준 19개 엔드포인트 구현 완료(`docs/api-spec.md` 참고). DB(Supabase)는
Auth·프로필(user)·Storage(avatars)·마스터 풀/이력서/로드맵/채팅 구조까지 완료.

**프론트 ↔ Spring Boot 연결 (2026-10)** — 원래는 Spring Boot 13개 API가 구현만 돼 있고
프론트는 전부 Supabase를 직접 호출하고 있었다(발표 자료에 "이 화면은 이 API를 쓴다"고 붙이려다
발견). 이름/프로필 사진 변경, 사용자 요약, 이력서 목록·상세·저장, 공고 검색, 로드맵 목록·스텝
조회·완료 토글·삭제를 Spring Boot 호출로 바꿈(`frontend/src/springApi.js`, vite `/spring` 프록시
→ `:8080`, `dev-start.ps1`에 Spring Boot 창 추가 — 이제 6개). **Spring Boot는 배포 전이라 로컬에서만
동작**하고, 배포된 Vercel 사이트에선 이 기능들이 깨진다 — 발표는 로컬 데모로 하기로 함(사용자 결정).
대응하는 API가 없는 것(경력 수정, 채팅 기록, learning_todo, 이력서 생성/이름변경/삭제, 생년월일/
자기소개, roadmap_summary 조회)은 Supabase 직접 호출 그대로. 이력서 저장 시 기술명 별칭 정규화는
프론트가 미리 해서 보낸다(Spring Boot엔 `techAliases.js`가 없음). `match.py`(Match API)는 이어서
비교분석 화면에 연결함(아래 문단).

**비교분석 "내 스펙에 맞는 추천 공고" — match.py 화면 연결 (2026-10)** — 매칭 알고리즘을
만들어두고 어느 화면에서도 안 쓰고 있어서(발표 때 "매칭은 어디서 보여요?"에 답할 수 없음)
`Compare.jsx` 목록 화면에 추천 공고 섹션을 붙였다. 들어올 땐 `GET /api/match/top`(저장된
결과)만 읽고, "추천 공고 찾기/다시 찾기" 버튼을 눌러야 `POST /api/match`로 새로 계산한다.
누르면 바로 목표기업으로 추가(=비교분석 생성). 점수는 여전히 안 보여주고 정렬 순서로만 쓰고,
대신 "내 스펙과 일치: Java, Python"(응답의 `matchedTechNames`)을 보여준다. 연결하면서
match.py 자체의 문제 2개도 고침: ① 필터 없이 부르면 "가장 최근 공고 30개"만 점수를 매겨서
내 스펙과 상관없는 공고만 후보가 됐음 → jobtech로 내 기술이 겹치는 공고를 먼저 후보로
뽑도록(`candidate_job_ids`) 변경. ② 공고마다 DB 조회 + 임베딩을 1건씩 따로 불러서 느렸고,
본문 전체를 30건 한꺼번에 임베딩하면 Gemini 무료 티어 분당 토큰 한도(429)에 걸림(실제
테스트에서 발생) → 본문 조회는 한 쿼리로 합치고, 임베딩은 한 번에 묶어 보내되 본문 앞
1000자만 쓰고(`embed_many`), 그래도 429가 나면 에러 없이 관련성 점수만 중립값(0.5)으로 두고
기술/경력 점수로 정렬하게 함(발표 중 한도에 걸려도 화면이 안 깨지게). 1분 안에 연달아
누르면 이 대체 경로를 탄다.

**Spring Boot 13개 → FastAPI(`core.py`) 이전 (2026-10)** — 위처럼 프론트를 Spring Boot에
연결했더니 "배포 사이트에선 안 됨" 문제가 남았다. Vercel은 Java를 못 돌려서 Spring Boot만
Render 같은 곳에 따로 올려야 했는데(Vercel+Render 2곳 배포, Render 무료는 15분 무사용 시
잠듦), 조원 의견("배포를 같이 못 한다")과 상의 끝에 **같은 13개를 FastAPI로 옮겨 Vercel 한
곳에서 배포**하기로 함(사용자 결정, "혹시 모르니 Spring Boot는 냅두고"). `frontend/api/core.py`가
Spring Boot와 경로·요청·응답을 1:1로 똑같이 구현(`/api/core` 접두사만 추가), 인증도 같은
방식(사용자 토큰을 PostgREST에 그대로 실어 RLS 적용). 임시 테스트 계정을 만들어 13개 전부를
Spring Boot와 core.py에 똑같이 보내서 응답이 전부 동일한 것 확인 후 계정 삭제. 프론트는
`springApi.js`의 `API_BASE` 한 줄만 바뀌었고, 그 값을 `'/spring'`으로 되돌리면 Spring Boot로
복귀. `dev-start.ps1`은 Spring Boot 대신 core.py(8004)를 띄우고 Spring Boot 줄은 주석으로 남김.
배포용으로 `frontend/vercel.json`에 `/api/core/*` → `core.py` rewrite 추가(배포 후 실제 동작은
아직 미확인). **트레이드오프**: 1학기 계획/발표 자료의 "Spring Boot 백엔드"와 달라짐 — 발표에선
"Vercel이 Java를 지원하지 않아 배포 단순화를 위해 Python으로 통합"으로 설명.

**SpecPool(마스터 풀) CRUD는 의도적으로 백엔드 API를 안 만듦 (2026-10 검토 후 결정)** — 한때
Spring Boot에 `/spec/*` 12개 엔드포인트를 실제로 구현했었는데, "본인 데이터 단순 CRUD +
RLS로 이미 권한 보장"이라는 전형적인 BaaS 직접 호출 케이스라 백엔드 API를 하나 더 씌울
이유가 없다고 판단해 삭제함. `SpecPool.jsx`가 Supabase를 직접 호출하는 지금 구조가 오히려
정석 — `docs/api-spec.md` 참고.

**AI API 속도 개선 (2026-10-24)** — 단계별로 재보니 시간의 대부분은 Gemini 응답 대기였고(우리 코드+DB는
0.3초 미만), 같은 요청이 2초~30초로 들쭉날쭉했다(preview 모델 서버 상태). 그래서 ① 비교분석은 목표기업을
열 때마다 무조건 재분석하던 것을, **입력 지문(`roadmap_summary.input_hash`: 공고 요구 기술·내 기술·이력서·
자기소개·프로젝트·회사 가치 분석·프롬프트의 sha256)이 같으면 Gemini 없이 저장된 결과를 재사용**하도록
바꿈("AWS를 인식 못 함" 문제가 다시 생기지 않게, 스펙이 하나라도 바뀌면 지문이 달라져 재분석). "다시
분석하기" 버튼은 `force: true`로 항상 새로 분석. `input_hash` 컬럼(docs/supabase_schema.sql 21번)이 없는
DB에서도 깨지지 않고 예전처럼 매번 분석함. ② 추천학습의 Gemini 2회 호출(학습 계획, 자격증·프로젝트 제안)을
동시에. ③ 회사 가치 분석(acceptedprofile)의 임베딩은 어디서도 안 읽어서 생성하지 않음(-0.8초, 컬럼은 null).
④ 대체 모델 전환 기준 25초 → 12초. 단위테스트 `tests/test_roadmap_speed.py` 12개 추가.
**개선 전후 (`perf/speed_ab.py` → `docs/test-results/speed-improvement.md`, 같은 시간에 번갈아 3회)**: 비교분석
다시 열기 6.02초 → 0.27초(95% 단축), 추천학습 22.25초 → 12.58초(43% 단축), 회사 첫 분석 임베딩 0.55초 제거.
측정 중 기본 모델이 12초를 넘겨 대체 모델로 전환된 회차도 있었음. 커버리지 49% → 56%.

**비교분석 COMMENT 개편 (2026-10-24, 사용자 피드백 "설명이 너무 빈약")** — 예전 프롬프트가 "3~5문장"이라 응원
문장 위주로 두루뭉술했다. `SYSTEM_PROMPT`를 항목별 형식으로 바꿈: [한 줄 요약] → [이미 갖춘 강점](회사 가치와 연결)
→ [우선 보완할 기술](중요한 순 2~3개 + 이유) → [이력서·자기소개 보완] → [추천 자격증](실제 이름만, 단정 금지)
→ [추천 프로젝트 경험]("• " 문장, 마크다운 금지). 자기소개·프로젝트·이력서 누락 기술이 하나도 없으면
`_resume_section_note`가 "그 항목은 쓰지 말라"를 프롬프트에 붙인다(규칙만으로는 모델이 자기소개를 지어내 조언한
사례가 있었음). 화면은 `frontend/src/commentSections.js`가 [제목] 줄을 소제목으로 나눠 그림(예전 한 문단 형식도
그대로 표시). 프롬프트가 입력 지문에 들어가 있어서 기존 코멘트는 다음에 열 때 새 형식으로 자동 재생성된다.
추천학습의 자격증·프로젝트 제안은 여전히 별도 생성이라 코멘트의 추천과 문구가 다를 수 있음.

**AI 생성물 품질 점검·보완 (2026-10-25, 사용자 요청 "거짓으로 꾸미거나 쓸모없는지 확인")** — 실제 생성물을 입력과 대조
(`docs/test-results/ai-quality-review.md`). 고친 것: ① 학습 계획에서 모델이 "Linux/UNIX"처럼 기술을 합쳐 쓰면 이름이 안 맞아 할 일이
조용히 버려지던 버그(한화 공고 12개 중 9개 소실) → `_match_plan_tech`가 합친 이름을 나눠 매칭 ② 학습 계획 입력에 공고 업무·자격
발췌(`_job_context`, "[주요 업무]"부터 1200자)를 넣어 약어를 문맥대로(HCI = 하이퍼컨버지드 인프라) ③ 비교분석·자격증 제안에 공고
요구 경력과 이력서 합산 연차(`_career_years`)를 넣어 경력 차이를 말하고 신입에게 CCIE·PMP를 안 권하게(입력 지문에도 포함) ④ 업무와
연결 안 보이는 원티드 기술 태그는 정당화하지 말고 그렇다고 말하라는 규칙 ⑤ [우선 보완할 기술]에서 부족한 기술 이름이 없는 줄은
코드로 제거(`_drop_invented_gap_lines`). 무관한 기술의 "필요 이유" 지어내기는 2026-11-04 코드로 막음(`_unlisted_in_job`: 업무·자격·우대 본문에 이름이 없는 요구 기술을 골라 프롬프트에 알리고, `_replace_unlisted_gap_lines`가 [우선 보완할 기술]에서 그 기술만 다룬 줄을 정해진 문장으로 교체 — 짧은 이름 C·Go는 단어 경계로 비교(`_mentions`), 같은 이유로 `_drop_invented_gap_lines`가 "C"를 "CISCO" 줄에서 잘못 찾던 버그도 고침. 에스넷 네트워크 엔지니어 공고로 실제 확인). 남은 문제(프롬프트로만 막혀서 가끔 재발): 자격 요건(외국어
등)을 갖췄다고 가정하기. pytest 169개.

**추천학습 → 과제 중심 단계형 학습 계획 (2026-11-07, 사용자 "학습 계획이 너무 부실해 보여" → 논문 조사 → "이렇게 만들어보자")** —
`roadmap.py` 추천학습이 0 내 프로필(`_learner_profile`: 보유 기술 + `usertech.level` + 프로젝트 + 경력, 예전엔 안 넘김) → 1 공고 업무를 본뜬 **공통 과제**
(`ANCHOR_PROJECT_PROMPT`, `_check_anchor`가 기술 이름 맞추기·빠진 기술 표시) → 2 출발 수준(`RELATED_TECHS` 관련 기술 보유 시 "기초 생략", 규칙) → 3 순서(과제 구성요소 순,
`_order_techs`) → 4 기술별 학습→실습→**과제** 단계, 할 일마다 목표·왜 필요한가·산출물·완료 기준(`learning_todo.detail`) → 5 코드 검사(`_validate_plan`) + 기준표 판정
(`LEARNING_JUDGE_PROMPT`, 공고 연결·수준·구체성 중 최저 7 미만이면) 피드백 붙여 1회 다시 쓰기(다시 쓴 게 검사에서 더 나쁘면 버림) → 6 **검증된 공식 문서 링크**(`LEARNING_RESOURCES` 54개,
2026-11-07 접속 확인 — 모델은 자료 이름을 안 씀). 공통 과제는 `category='project'`, `stage='공통 과제'` 한 줄(구성요소는 detail), 화면은 "🎯 공통 과제" 블록 + 할 일 아래 설명·자료 링크,
생성 중 단계 메시지(`status` 이벤트). 스키마 변경 없음(29번 detail 칸 사용, 없으면 설명 없이 저장). 근거·출처: docs/research/ 6절(GenMentor·PlanGlow·PathBuilder·Abu-Rasheed·Frej).
Gemini 호출 2회 → 3~5회. **평가(`eval/learning/`)**: 공고 8개·가정 프로필로 예전 vs 새 — 자동 지표 2일 이하 41→100%, 산출물·완료 기준 0→100%; 기준표(Claude, 블라인드) 평균 2.95→4.16(8/8, p=0.008), 1차엔 일정 현실성·수준 적합이 유의하지 않고 총 기간 46→26일 → **2차(같은 날)**: 순서를 기술 계층(도구→언어→프레임워크→데이터→배포)+선수 관계 표(`TECH_PREREQS`)로, 단계별 최소 시간(`MIN_TODO_HOURS`/`STUDY_MIN_HOURS`, 경험값), 판정에 time 기준 추가(빠듯하면 나눠서 늘리기), 다시 쓰다 빠진 기술은 처음 계획에서 채움 → 총 30일, 기준표 4.32(일정 4.00·순서 4.25·수준 3.88 모두 유의). 채점자 편향 가능 — 사람 확인 필요(`eval/learning/README.md`). 테스트 `tests/test_learning_plan_v2.py`(27), 기존 테스트는 새 LLM 단계를 끄고(`skip_plan_review_steps`) 그대로, AI 통합 13개 실제 DB 통과.
실제 Gemini로 FinOps 공고 1건 확인(판정이 목록 밖 도구를 권해서 프롬프트 보완, 다시 쓰다 "과제" 단계가 빠져서 재검사 추가). **기준표(6-4) 전후 평가·브라우저 화면은 아직**.
챗봇·비교분석 "공부 계획"(`chat.py`)은 예전 형식 그대로.

**학습 계획: 내용 먼저, 기간은 시간으로 (2026-11-07, 사용자 "막막해 보여" → "전체 학습이 너무 줄었다" → "기간을 정해두고 분배하지 말고 학습 계획을 만들고 그에 따른 기간을")** —
공부 계획(`chat.py`)·추천학습(`roadmap.py`) 둘 다: 모델이 먼저 공고 업무에 쓰이는 하위 주제를 빠짐없이 떠올려 주제마다 "이해하기"·"직접 해 보기" 할 일을 쓰고, 할 일마다
**걸리는 시간(hours)**을 추정(기준: 개념 2~3시간, 실습 3~4시간, 기능 4~8시간 나눠서). **기간은 코드가 계산** — hours ÷ 하루 공부 시간(공부 계획은 입력한 시간대,
추천학습은 2시간) → 할 일 앞 "(N일)"(`apply_study_hours`/`_apply_hours`), 합 = 전체 기간. 개수·기간 상한 없음. 2일 넘는 할 일만 "시간 합을 유지하며" 나누게 1회 다시 쓰기
(`_split_long_todos` — 다시 쓴 총 일수가 80% 미만이면 버림, 추천학습은 `_validate_plan`의 긴 할 일 검사 → 기존 다시 쓰기). 거쳐 온 실패: ① "할 일 최대 2일 + 10~20개"로 했더니
모델이 최솟값·1일로 맞춰 34일 → 11일 ② "기간 줄이지 말라"는 기준이 없어 무효 ③ 시간 추정만 시키니 20시간(7개)으로 내용이 빈약 → 하위 주제 빠짐없이 + 시간 기준을 넣어
32시간 → 나눠서 10개·20일(빅밸류 AWS, 실제 Gemini). FinOps 추천학습 9개·18일, 전부 2일 이하. 화면: 캘린더 일정·하루 보기·오늘 할 학습에 할 일 설명(detail) 표시
(`LearningTodoDetail`, 칸 없으면 빼고 조회), 비교분석 공부계획 단계 접기(안 끝난 첫 단계만 펼침). 기본 할 일도 하루 분량. pytest 335, Vitest 86, vite build 성공,
브라우저 화면 미확인. 같은 입력이어도 실행마다 분량이 달라짐(모델 판단). 조원 코드(chat.py 공부 계획·CompareStudyPlans.jsx·Calendar.jsx·learningAgenda.js) 수정이라 공유 필요.

**학습 상세보기 — 차시별 수업 노트 (2026-11-16, 사용자 "공부 계획이 너무 단촐해, 선생님·교수님처럼 상세하게 / 프로젝트도 무엇을 어떻게 /
좌측 메뉴에 학습 상세보기")** — 캘린더엔 "AWS 핵심 클라우드 개념 및 주요 서비스 구성 파악 (3/4일차)"처럼 제목만 떠서 그날 할 일이 막연했다.
메뉴 "취업 로드맵 > 학습 상세보기"(`pages/LearningDetail.jsx`): 과목 목록(공부 계획·직무 준비·추천학습의 할 일을 과목별로 — `learningCourses.js`
`buildCourses`) → 강의 계획표(단계별 n차시, 체크) → 차시 수업 노트. 수업 노트는 `POST /api/roadmap/lesson`(`roadmap.py` `generate_lesson`)이
처음 열 때 한 번 만들어 `learning_todo.guide`(31번)에 저장: 학습 목표·왜 배우나·수업 진행표(분 합 = 그 할 일의 캘린더 공부 시간, 코드가 맞춤)·
따라 하기(단계별 방법·명령 예시·확인 방법)·핵심 개념·프로젝트 설계(프로젝트/과제 단계만 — 기능·구성·폴더·진행 순서·README·면접 소개,
같은 과목에서 이미 정한 프로젝트를 이어감)·결과물과 완료 기준·스스로 점검(면접 질문)·자주 막히는 점·다음 차시·찾아볼 키워드. 프롬프트에
강의 계획표 전체·앞뒤 차시·계획 설명·공고 업무·내 보유 기술을 넣어 수업이 이어지게 함. 자료 링크는 `LEARNING_RESOURCES`에서 코드가 붙이고
모델이 쓴 외부 URL은 지움(localhost는 둠). 과목 이름 규칙(기술 → 계획 기술 → 일정 제목 "이름:" → 종류)은 `_lesson_item_name`과 `todoItemName`이 같아야 함.
캘린더(날짜 목록·하루 보기)·오늘 할 일·비교분석 공부계획·추천학습의 할 일에 "📖 수업 노트" 바로가기(`openLesson` → `openTodoId` 소비 패턴).
뒤로가기 층 `v.lessons`(과목)·`v.lessons.t`(차시). 같은 날 공부 계획 프롬프트(`chat.py`)도 "핵심 개념·주요 서비스·파악" 같은 막연한 제목을 금지하고
미니 프로젝트 단계는 프로젝트 하나(이름·한 줄)를 정해 계획 설명에 "미니 프로젝트: …" 줄로 붙이게 함. 실제 Gemini(무DB, 가정 컨텍스트)로
AWS 학습 차시 5.6초·프로젝트 차시 5.7초 확인. 테스트: `tests/test_lesson.py`(13), `learningCourses.test.js`(7). **31번 SQL 실제 DB 적용·브라우저 화면 미확인.**
**삭제 (2026-11-17, 사용자 "학습 상세보기에서 공부항목들을 임의로 삭제, 캘린더·체크리스트에서도 빠지게")**: 과목 목록의 ×·강의 계획표의 "🗑 과목 삭제"(과목 통째로),
차시 줄 끝 ×·수업 노트의 "🗑 이 차시 삭제"(차시 하나), 확인창 후 `learningCourses.js`의 `deleteLearningTodos`가 `learning_todo`를 지운다(본인 것만, RLS) →
캘린더 학습 일정은 DB가 같이 지움(22번 cascade) → 캘린더·오늘 할 일·사이드바·비교분석 공부계획은 `CALENDAR_CHANGED`로 다시 읽어 빠짐. 공부 계획의 할 일이
하나도 안 남으면 계획째 지워(`emptiedPlanIds`) 계획에 붙은 시험 일정·빈 공부계획 카드도 정리, 여러 과목이 섞인 챗봇 계획에서 자격증 과목만 지우면 그 자격증의
시험 일정만 제목으로 골라 지운다(`examEventTitles` — `studySchedule.buildExamEvents`와 같은 제목 형식, 바꾸면 둘 다). 추천학습 할 일은 추천학습 "다시 생성하기"를
누르면 다시 생긴다. 테스트: Vitest +3(`learningCourses.test.js`), E2E `tests/e2e/test_lesson_delete.py`(3개: 차시 삭제 → 할 일·일정 DB 삭제 + 체크리스트에서 빠짐,
과목 삭제 → 빈 계획 삭제, 섞인 계획에서 자격증 과목만 → 그 시험 일정만 삭제·계획 유지) — 전체 E2E 18개 통과.

**목표 깊이 선택 + 도달 수준 표시 (2026-11-08, 사용자 "2번까지 하자")** — 사람 채점(eval/learning)에서 "Java를 저렇게 빨리 다 공부해서 할 수 있나?
실전으로 딥하게 가면 빡세지 않나" 지적: 계획이 어디까지 가는지 안 밝혀서 '다 배운다'처럼 보였다. 추천학습·공부 계획(챗봇 직무 준비·비교분석 공부 계획 세우기)
둘 다 ① 깊이 선택 — 맛보기(`basic`)/과제 완성(`project`, 기본)/실무 대비(`job`), `LEARNING_DEPTHS`(roadmap.py·chat.py 같은 값, 프롬프트에 "[목표 깊이]" 줄),
요청 `depth`(RoadmapRequest·StudyPlanRequest, 이상한 값은 project) ② 도달 수준 — 모델이 outcome("이 계획을 마치면")·beyond("실무 수준까지 더 필요한 것")를
쓰고, 추천학습은 공통 과제 설명(detail) 맨 위, 공부 계획은 계획 설명(`study_plan.overview`) 아래 줄로 붙인다(모델이 안 주면 예전처럼 설명만). 맛보기는
"과제" 단계 검사를 건너뜀. 화면: `pages/DepthPicker.jsx`(칩 3개) — StudySetup("어디까지 공부할까요?"), 추천학습 생성/다시 생성 옆. 스키마 변경 없음.
실제 Gemini(빅밸류 백엔드 12218, 가정 프로필): 추천학습 맛보기 28일 · 과제 완성 38일 · 실무 대비 40일, 공부 계획 Java 맛보기 14일 · 실무 대비 22일 —
과제 완성과 실무 대비 차이가 작고(1회 실행), 실무 대비 outcome이 "안정적인 서비스 운영을 시작할 수 있다"처럼 조금 과장되기도 함. 진행 속도로 기간 조정(3번)은 보류.
pytest 349, Vitest 86, vite build 성공, 브라우저 화면 미확인.

**추천학습 → 캘린더 연동 (2026-10-24)** — 핵심 가치("To-Do로 재방문 유도")를 위해, 추천학습 화면(목표기업 안)의
"📅 캘린더에 학습 일정 넣기"가 설정 창(`LearningScheduleModal.jsx`)을 띄운다: 넣을 기술 선택(기본 전부), 시작일(기본
내일), 매일 공부 시간(기본 20:00~22:00), 주말·공휴일 포함 여부 → 미리보기("할 일 19개 · 50일 · 10/25~12/13") → 확정.
할 일 문구 앞 기간("(2일)", 범위면 큰 쪽, 주는 7일, 없으면 1일)만큼 공부하는 날마다 `calendar_event`를 만든다
("Docker: Minikube 환경 구축 (1/2일차)"), 완료한 할 일은 제외, 다시 넣으면 그 목표기업의 예전 학습 일정을 교체.
날짜 배치는 순수 함수 `frontend/src/learningSchedule.js`(Vitest 9개). 캘린더는 학습 일정을 색으로 구분하고 체크박스를
붙여 체크하면 `learning_todo.is_completed`가 바뀐다(같은 할 일의 여러 날짜가 함께, 추천학습 화면과 양방향 동기화 —
둘 다 같은 행을 봄). 추천학습 할 일 옆엔 "📅 10/26~10/27" 날짜 표시, "일정 빼기" 버튼. 학습 계획 "다시 생성하기"는
예전 할 일이 지워지면서 일정도 cascade로 지워진다고 확인창을 띄운다. 연결 칸이 없는 DB에선 안내만 띄우고 캘린더의
일반 일정은 그대로 보인다. 전부 프론트가 Supabase를 본인 것만(RLS) 직접 호출 — 새 API 없음.
**밀린 학습 자동 미루기(같은 날, 사용자 요청 "오늘 할 일을 못하면 다음 날로 미뤄서 전체 일정이 뒤로 밀리게")**: 할 일은
여러 날짜에 걸치고 완료는 할 일 단위라, **마지막 날이 지났는데 완료 안 된 할 일**만 밀린 것으로 본다(3일짜리의 1일차가
지난 건 정상). 그 할 일의 마지막 날부터 뒤의 미완료 학습 일정을 오늘부터 다시 이어 배치(완료한 할 일은 그대로, 주말
포함 여부는 기존 일정에서 추론) — 규칙은 `learningSchedule.js`의 `planCatchUp`(Vitest 6개), 실행은 `learningCatchUp.js`
(대시보드·캘린더를 열 때 하루 한 번, id 단위 update), 캘린더에 "밀린 학습 N개 → 오늘부터 다시 배치" 안내. 실제
Supabase에서 사용자 권한(RLS)으로 일정 넣기·완료 연동·자동 미루기·다른 사용자 차단·계획 재생성 시 cascade 삭제 확인.

**"오늘 할 학습" 체크리스트 (2026-10-24)** — 메뉴 "TO-DO LIST > 체크리스트"는 화면이 없는 자리표시였는데, 이걸
`TodayChecklist.jsx`로 채움: 오늘 날짜의 학습 일정(캘린더에 넣은 것)을 목표기업별 체크리스트 + 진행률("3개 중 1개 완료"),
내일부터 일주일 미리보기, 일정이 없으면 추천학습 바로가기. 메인 화면 오른쪽 사이드바 맨 위에도 "📋 오늘 할 학습"
요약(`TodayLearningSummary`: 진행률 + 최대 3개 바로 체크 + 체크리스트 열기) — 들어오자마자 오늘 할 일이 보이게(재방문
유도). 조회/묶기/체크는 `frontend/src/learningAgenda.js`(묶기 함수 Vitest 6개)가 맡고, 체크는 `learning_todo.is_completed`
한 칸이라 캘린더·추천학습·체크리스트·사이드바가 모두 같은 상태(`calendar-events-changed` 이벤트로 서로 새로고침).
체크리스트를 열 때도 밀린 학습 자동 미루기를 먼저 실행. DB 변경 없음, 새 API 없음(본인 것만 RLS로 직접 조회).

**비교분석 "공부 계획 세우기" + "공부계획" 화면 (2026-11-04, 사용자 요청 "부족한 기술 체크를 누르면 공부 계획 세우기로, 공부계획 버튼에
세운 항목을 세세히 설명과 함께")** — "이러한 학습을 추천해요"의 부족한 기술(roadmap 행)은 체크박스 대신 "📘 공부 계획 세우기" 버튼. 누르면
챗봇 직무 준비와 같은 입력 칸(`ChatStudyWidgets.jsx`의 `StudySetup`: 요일·시간·시작일·공휴일)이 창으로 뜨고, `POST /api/chat/study/plan`에
`jobId`를 넘겨 그 공고 업무에 맞춘 단계별 할 일 + 계획 설명(overview) + 할 일 설명(detail)을 만들어 캘린더에 넣는다(29번 SQL 필요). 계획이 있는
기술은 "공부 중 2/6"·"계획 보기", 같은 기술로 다시 세우면 교체. 하단 "다시 분석하기·삭제" 옆 "📘 공부계획" 버튼이 이 공고의 계획 목록
(`CompareStudyPlans.jsx`의 `JobStudyPlanList`: 진행률, 날짜·요일·시간, 계획 설명, n단계별 할 일 + 설명 + 캘린더 날짜, 체크, 캘린더 보기·다시
세우기·삭제)으로 바꾼다. 체크박스가 없어진 대신 **로드맵 완료(완료율)는 계획의 할 일을 다 끝냈는지로 자동으로 맞춘다**(`jobStudyPlans.js`의
`completionUpdates` — 계획 없는 기술은 예전 값 유지). 이 계획의 학습 일정은 오늘 할 학습·캘린더에서 그 공고의 추천학습과 같은 묶음(현재
목표기업 필터도 같게). 목표기업 삭제 시 core.py(+ Spring Boot)가 이 공고의 계획도 지운다. 실제 Gemini로 한 번 생성해 보니(공고 "디지털엑스 ·
Software Engineer (React Native)", Docker) 계획 설명이 공고 업무와 연결되고 할 일마다 100~150자 설명이 나옴. 28·29번은 실제 DB에 적용됨
(2026-11-05) — 임시 계정 A·B로 확인 13/13 통과: 할 일 추가·범위 조회·체크, B는 A의 할 일 조회/체크/대리 추가 불가(RLS), 계획에 공고·기술·설명 저장,
할 일 설명 저장 + job_id 비움, 공부계획 화면 쿼리(계획→할 일→일정), 오늘 할 학습 쿼리에서 계획의 공고, B는 A 계획 못 봄, 다시 세우면 예전 계획·일정
교체, 목표기업 삭제 시 계획 삭제(계정은 지움). 같은 확인을 다시 돌릴 수 있게 `tests/integration/test_study_plan_integration.py`(5개, Gemini만
가짜)로 남김 — 29번 칸 존재, 저장·화면 쿼리, 교체, 남의 계획에 할 일·일정 붙이기 차단(27번 ④), 목표기업 삭제 시 그 공고 계획만 삭제.
**브라우저 화면 자체는 아직 미확인.**
**추천학습 화면에도 공부 계획 표시 (2026-11-07, 사용자 보고 "학습계획 만들면 추천학습 탭에 생성이 안됨")**: `RecommendedLearning.jsx`가 할 일을
`learning_todo.job_id`로만 찾아서 공부 계획 할 일(job_id 비고 공고는 `study_plan.job_id`)이 빠졌고, 추천학습을 아직 안 만든 공고는 "아직 안 만들었어요"만 떠서
가려졌다. `study_plan!inner(job_id, item_name)`로 따로 읽어 "📘 기술 공부 계획" 블록(맨 앞)으로 보여주고, 체크는 같은 행이라 캘린더·공부계획 화면과 맞는다.
추천학습 다시 생성·캘린더 넣기/빼기는 예전처럼 추천학습 할 일만 다룬다(계획 수정·삭제는 비교분석 "공부계획"에서). 실제 DB 계획 1건으로 조회 0개 → 5개 확인, 화면은 미확인.

**캘린더 할 일(체크리스트) (2026-11-04, 사용자 요청 "일정추가 말고 체크리스트 추가 기능도, 구글캘린더 Tasks 같은 느낌")** — 시간이 정해진
일정과 별개로 날짜에 붙는 할 일(`calendar_task`, 28번 SQL). 캘린더 칸엔 "○ 제목"/"✓ 제목"(완료는 줄 긋기), 날짜 상세엔 할 일 목록 + 제목만
적고 Enter로 바로 추가, 하루 보기엔 "+ 할 일" 버튼과 일정/할 일 전환 탭(시간·메모 선택). 시간 없는 할 일은 타임라인 위 "✅ 할 일" 줄에, 시간 있는
건 그 시간 행에. 정렬은 안 한 것 → 시간 없는 것 → 시간순(완료는 아래로). 체크리스트 화면(제목 "오늘 할 일"로 바꿈) 맨 위 "✅ 내 할 일"에 오늘 것 +
지난 날짜인데 안 한 것("11/3 · 지남", 자동으로 옮기진 않음) + 빠른 추가, "다가오는 일정"에도 섞어 보여줌. 사이드바 "📋 오늘 할 학습" 요약은
그대로(학습만). 공용 조각: `calendarTasks.js`(조회/추가/체크/삭제 + 순수 함수, Vitest), `pages/CalendarTaskItem.jsx`(한 줄·빠른 추가). 새 API 없음.

**현재 목표기업 (2026-10-24, 사용자 요청 "공고마다 일정 todolist가 다르니 목표기업으로 관리하자")** — 사이드바
"🎯 목표 기업" 선택 바를 "현재 목표기업" 선택으로 바꿈: 고르면 화면 이동 없이 그 아래 "📋 오늘 할 학습"·체크리스트·
캘린더의 **학습 일정이 그 기업 것만** 보인다(직접 넣은 일반 일정은 캘린더에 항상 보임). 비교분석은 옆 "비교분석 →"
버튼으로 연다(예전엔 고르는 즉시 비교분석으로 이동). 고른 값은 `user.active_job_id`(docs/supabase_schema.sql 23번)에
저장해서 다른 기기에서도 유지, 비었거나 목표기업에서 지웠으면 가장 최근 목표기업. 컬럼이 없는 DB에서도 이번 접속
동안은 동작(저장만 안 됨). 거르는 건 `buildAgenda(rows, today, jobId)`(Vitest +1) — 목표기업을 바꿔도 다시 조회하지
않고 불러온 행을 화면에서만 다시 거른다. 밀린 학습 자동 미루기는 기업 구분 없이 전체 계획에 계속 적용.
캘린더 칸이 학습 제목으로 빽빽해서(사용자 피드백), 칸에는 **대제목(":" 앞 기술명)만** 쓰고 같은 날 같은 과목은 칩
하나로 합친다(`learningSchedule.js`의 `calendarChips`, Vitest +2). 자세한 할 일·체크는 칸 아래 그날 목록과 하루 보기에서.
목표기업 삭제(`DELETE /api/core/roadmap/{job_id}`)는 `roadmap`과 함께 그 공고의 `learning_todo`도 지운다(캘린더 학습 일정은
cascade) — 예전엔 roadmap만 지워서 할 일·일정이 남았다(2026-10-25 사용자 보고, Spring Boot 쪽도 같게). 비교분석이 목표기업 목록을
다시 읽을 때 `targets-changed`(`learningAgenda.js`의 `TARGETS_CHANGED`)를 보내 사이드바가 새로고침 없이 바로 맞춘다.
비교분석 체크리스트는 배울 기술(gap, 체크=학습 완료)만이 아니라 **이미 가진 요구 기술도 체크된 채 "보유" 배지로** 보여준다
(응답의 `ownedTechs`, 이력서에 빠졌으면 "보유 · 이력서에 없음", 2026-10-25 사용자 요청). 보유 항목은 내 스펙에서 오므로 여기선 못 바꾸고,
"로드맵 완료율"은 여전히 배울 기술 기준.

**스트리밍 (2026-10-24)** — 비교분석·추천학습 화면이 `POST /api/roadmap/stream`, `/api/roadmap/learning/stream`
(NDJSON, `frontend/src/ndjsonStream.js`로 읽음)을 쓴다. 비교분석은 체크리스트를 Gemini 없이 먼저(0.3초) 보내고
설명을 써지는 대로, 추천학습은 기술 하나가 끝날 때마다(프롬프트를 "기술 하나당 JSON 한 줄" 형식인
`LEARNING_PLAN_STREAM_PROMPT`로) 보낸다 → 첫 내용 표시 2.1초→0.3초, 3.6초→1.4초(`docs/test-results/streaming.md`).
스트리밍 중 항목은 DB 저장 전이라 임시 id(`tmp-`)로 체크 불가, `done`에서 진짜 목록으로 교체. 기존 한 번에 받는
API는 테스트·측정용으로 유지(`generate_roadmap`/`generate_learning_plan`이 같은 이벤트 생성기를 모아 씀). 챗봇은 답이
1~2문장이고 시간 대부분이 공고 검색이라 효과가 없어 제외. **대체 모델 주의**: `gemini-3-flash`는 무료 티어 하루
20회라 테스트 중 소진됨 → 대체 모델이 429/과부하로 실패하면 에러 대신 기본 모델을 시간 제한 없이 끝까지 기다리고
10분간 대체 모델을 안 씀(chat/roadmap/parse-pdf 공통, 스트리밍은 이미 보낸 기본 모델 요청을 계속 기다림). 첫
조각이 가끔 20~30초 늦게 오는 현상(측정)이 있어 스트리밍에도 "첫 조각 12초" 전환 장치가 있다. 테스트:
`tests/test_streaming.py`(13개), `test_gemini_fallback.py` +9개, `frontend/src/ndjsonStream.test.js`(5개).

**Gemini 사용량 한도 팝업 (2026-11-03, 사용자 요청)** — 한도(429)를 다 쓰면 예전엔 "생성에 실패했어요"만 떠서 언제 다시 쓸지 몰랐다. chat/roadmap/parse-pdf.py의 `_quota_info`가 오류의 quotaId로 하루/분당 한도를 구분해 다시 쓸 수 있는 시각을 계산(하루 = 미국 태평양 자정 = 한국 오후 5시, 서머타임 중 4시 — Windows엔 tzdata가 없어 서머타임 규칙을 직접 계산 / 분당 = retryDelay, 없으면 60초)하고 429 + `{detail, quota: {kind, retryAt}}`로 돌려준다(스트리밍은 error 이벤트에 quota). 프론트는 `aiQuota.js`의 `reportQuota`가 이벤트를 보내고 Dashboard에 하나 띄운 `AiQuotaModal`이 "내일 오후 5시 이후에 다시 시도" / 분당이면 1초씩 줄어드는 남은 시간을 보여준다(챗봇·비교분석·추천학습·PDF). match.py는 원래 한도에 걸려도 관련성 점수만 중립값으로 두고 계속 계산해서 대상 아님. 무료 키는 서비스 전체 공용이라 한 명이 다 쓰면 모두에게 뜸 — 나중에 유료 키로 바꿔도 코드는 그대로. 실제 429는 일부러 못 내서 가짜 오류로만 테스트(`tests/test_quota.py` 23개, Vitest `aiQuota.test.js` 7개 + `ndjsonStream.test.js` +2), 실제 팝업 화면은 미확인.

**단위테스트 (2026-10-24 착수)** — 다음 발표(트러블슈팅 + 단위테스트) 준비. AI한테 질문해서 답을
보는 건 "평가"(RAGAS, `eval/`)이고, 단위테스트는 **우리 코드의 규칙/분기만** 검사한다 — 실제
Supabase/Gemini는 절대 안 부르고 monkeypatch로 가짜를 끼운다(인터넷/.env 없이 1~2초).
- Python: `tests/`(pytest, 190개 — 2026-10-28 기준) — `test_match.py`(점수 공식: 기술/경력/관련성, 임베딩 일괄 호출·
  429 대체), `test_chat_search.py`(검색어 정리, 지역 분리, 카드 개수 count), `test_chat_detail.py`(공고 상세: 구간 나누기,
  보여준 공고만 조회, 카드 목록 프롬프트, 예전 요청 형식 호환), `test_gemini_fallback.py`
  (503/504 → 대체 모델, 1분 유지, 400은 숨기지 않음 — chat/roadmap/parse-pdf 3개 파일 전부),
  `test_core.py`(입력 정리, 로드맵 집계, 사이드바 요약, 연봉 NULL 포함 필터, 토큰 검증),
  `test_roadmap_helpers.py`(기술명 비교 키, Gemini JSON 파싱). 커버리지 49%(frontend/api 전체 기준).
  실행: `pip install -r frontend/requirements.txt -r tests/requirements.txt` →
  `python -m pytest tests` (커버리지: `--cov=frontend/api`).
  **이 PC(정민수)는 Anaconda `py310` 환경(Python 3.10)을 쓴다 (2026-10-28)** — 전역 Python 대신. 서버·테스트·RAGAS 평가 의존성
  전부 설치돼 있고, `conda activate py310` 후 `python ...` / `.\dev-start.ps1`(활성 환경의 python 경로를 새 창에 넘김, `$env:FD_PYTHON`로
  직접 지정도 가능). **주의**: 이 PC는 Windows Application Control이 pip로 받은 일부 DLL을 막는다(임시 폴더 venv의 pandas, py310에 pip로 받은
  `jiter`) — 그러면 그 패키지만 `conda install -n py310 <패키지>`로 바꿔 깔면 된다(jiter는 그렇게 해결). 코드엔 3.11 이상 전용 문법이 없음(확인함).
  **두 번째 PC(`Desktop\GitHub Project\Capstone-Project`, 2026-11-04)**는 처음엔 `z310`이었으나 2026-11-14 기준 z310은 비어 있고
  `py310`에 서버·테스트 의존성이 있다(Playwright는 없음 → `--ignore=tests/system`). 아래는 예전 메모: 환경 이름이 `z310`(Python 3.10)이고 서버·테스트 의존성 + E2E용
  Playwright·Chromium(2026-11-12)만 설치함(RAGAS용 `eval/` 의존성은 아직 없음). PATH의 `python`은 Microsoft Store 바로가기라 `conda activate z310` 또는
  `$env:FD_PYTHON = "$env:USERPROFILE\anaconda3\envs\z310\python.exe"`로 지정해야 하고, PowerShell 실행 정책이 기본(Restricted)이면
  `npm`(npm.ps1)·`dev-start.ps1`이 막혀서 `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`가 필요하다. Git은 미설치.
- 프론트: `frontend/src/techAliases.test.js`(Vitest 6개, "자바"→"Java" 회귀) — `cd frontend; npm test`.
- 다수가 실제 겪은 버그의 **회귀 테스트**라 10번 트러블슈팅 항목과 짝을 이룬다.
- **"했다는 증거" (2026-10-24, 사용자 지적: "그냥 했다고만 하면 한지 안한지 어케알아")**:
  ① `.github/workflows/tests.yml` — main 푸시/PR마다 GitHub 서버가 pytest + Vitest를 돌려 Actions
  탭에 날짜·커밋·로그와 함께 남김(API 키 없이 도는 것을 .env 없는 복사본으로 미리 확인).
  ② `docs/test-results/` — 원본 실행 출력(`pytest.txt`, `vitest.txt`)과 **버그 재주입 실험**
  (`bug-injection.md`: 고쳤던 버그 3개를 복사본에 다시 넣으면 해당 테스트가 2~3개씩 실패, 복구하면
  전부 통과). 테스트를 추가/수정하면 이 폴더의 출력도 다시 저장할 것.
- **성능 지표 — API 응답 시간 (2026-10-24)**: `perf/api_latency.py`(임시 계정, 실제 Supabase·Gemini,
  서버를 같은 프로세스에서 호출해 브라우저↔서버 구간 제외) → `docs/test-results/api-latency.md`.
  **(2026-11-03 재측정)** 아래 숫자는 속도 개선 전 값이라 `api-latency-before.md`로 보관하고, 지금 코드로 다시 잼: 비교분석 16.4→2.1초
  (처음 4.7초, 다시 열기 0.5~1.0초), 추천학습 14.6→5.9초, 손대지 않은 챗봇 2.4초·PDF 2.3초·적합도 3.6초·일반 API 47~468ms는 비슷.
  날짜가 달라 Gemini 상태 차이도 섞임 — 순수 개선 효과는 같은 시간대 A/B인 `speed-improvement.md` 기준.
  일반 API 13개는 평균 44~433ms(대부분 50ms 안팎, 이력서 저장·공고 검색만 ~0.4초), AI는 PDF 분석 2.0초·
  챗봇 3.0초·적합도 계산 3.1초·추천학습 14.6초·비교분석 평균 16.4초(최대 30.8초 — 측정 중 기본 모델이
  25초 안에 답을 못 해 대체 모델로 전환된 회차, 이 전환이 없던 때는 279초까지 걸렸음).
- **통합테스트 (2026-10-25)**: `tests/integration/`(15개) — 실제 Supabase에 임시 계정 A·B를 만들어 core.py API(프로필·사진·이력서·
  사이드바 요약·공고 검색/연봉 NULL·목표기업 체크/삭제 → 할 일·캘린더 일정 cascade)와 RLS(B가 A의 목표기업·할 일·일정·이력서·프로필을
  읽기/수정/삭제 못 함)를 검사하고 계정을 지운다. Gemini는 안 부름(생성 결과 행을 직접 넣음). `RUN_INTEGRATION=1`일 때만 돌고 평소·CI에선
  skip(키 필요). 실행: `$env:RUN_INTEGRATION=1; python -m pytest tests/integration -v`. 오늘 고친 삭제 버그를 다시 넣으면 해당 테스트가 실패하는
  것도 확인. **첫 실행에서 실제 구멍 발견**: 이력서 연결 테이블(`resume_project`/`resume_usertech`/`resume_usercertificate`) RLS가 "행 주인=나"만
  봐서 B가 A의 이력서 id로 행을 저장할 수 있었음(A 화면엔 안 보이지만 기본키 때문에 A가 그 기술을 못 넣게 될 수도) → core.py·Spring Boot
  저장 API가 먼저 이력서 소유를 확인(404) + DB 정책 강화(docs/supabase_schema.sql 24번, 2026-10-25 실제 DB에 적용 완료) → 15개 전부 통과
  (`docs/test-results/integration.txt`).
  **AI 서버 통합테스트 (2026-10-31, 사용자 "AI 쪽이 메인인데 AI도 테스트해야지")**: `tests/integration/test_ai_integration.py`(13개) — DB는 실제,
  Gemini만 가짜(프롬프트 종류별로 정해진 답, 호출 기록). 회사 가치 분석이 이미 캐시된 공고를 골라 공유 테이블에 안 씀. 비교분석(부족한 기술 계산·
  보유/이력서 누락 구분·자기소개·프로젝트·경력이 프롬프트에 들어가는지·지어낸 역량 줄 삭제·저장), 같은 입력이면 AI 재호출 없음·force는 새로,
  스펙 추가 시 재분석 + 완료 체크 유지, 남의 resume_id 무시, 스트리밍 저장, 추천학습 저장(합친 기술명·목록 밖 기술·자격증/프로젝트), 챗봇(DB 프로필이
  프롬프트에 들어감, 실제 DB 검색: 신입·서울 조건, 보여준 공고만 상세 조회), 추천 공고(임베딩만 가짜, 계산·저장·조회 순서), PDF 분석(실제 PDF 글자
  추출, 빈 파일 400·스캔본 422·비로그인 401). **실제 버그 발견**: 새로 만든 이력서는 저장 전까지 `parsed_data`가 null인데 chat.py·match.py가 그걸
  가정 안 해서 챗봇은 내 스펙 전체를 모른 채 답하고(에러를 삼켜 티가 안 남), 추천 공고는 계산 자체가 실패(당시 실제 이력서 5개 중 2개가 이 상태)
  → 수정 + 단위 회귀 테스트 2개. 커버리지: 단위만 69%, 단위+통합 **87%**(AI 서버 roadmap 71→83, chat 70→85, match 54→86, parse-pdf 67→89%).- **E2E (2026-10-31)**: `tests/e2e/`(4개) — Playwright(Chromium)로 실제 화면을 눌러 보고 화면·DB 둘 다 확인: 로그인 후 내 이름·빈 상태 안내,
  사이드바 "오늘 할 학습" 체크 → `learning_todo` 저장, 캘린더 칸은 과목명 칩 하나·아래 목록엔 전체 제목, 비교분석에서 목표기업 삭제 → 새로고침
  없이 사이드바·오늘 할 학습에서 사라지고 DB 할 일·일정도 삭제. 사용자의 개발 서버와 안 부딪히게 **전용 포트**(화면 4199 = 방금 `vite build`한
  dist 정적 서빙, core.py 18004)를 쓰고 브라우저의 `/api/core/*`만 그쪽으로 돌림(Gemini API는 빈 응답으로 막음 — 생성 결과 행을 직접 넣음).
  테스트마다 임시 계정을 만들고 지움. `RUN_E2E=1`일 때만 실행(평소·CI skip). 실행: `$env:RUN_E2E=1; python -m pytest tests/e2e -v`
  (처음 한 번 `pip install -r tests/requirements-e2e.txt; python -m playwright install chromium`, 화면 보려면 `$env:E2E_HEADED=1`).
  사이드바 갱신 이벤트 한 줄을 지우면 삭제 테스트가 실패하는 것 확인(`docs/test-results/e2e.txt`). 임시 계정 도우미는 `tests/live_helpers.py`
  (통합테스트와 공용). → 단위(192) → 통합(28) → E2E(4) 테스트 피라미드 완성. (2026-11-05 기준 단위+통합 277개 전부 통과 — 통합에 공부 계획 5개 추가)
- **시스템 테스트 (2026-11-02, 사용자 "시스템 테스트까지 다 하자" — 학교 산출물 "시스템 테스트 결과서(개수/진행률)")**: `tests/system/`(22개) — E2E와 달리
  **AI를 막지 않고** 서비스 전체를 실제로: 화면(dist)과 API 5개(chat/roadmap/parse-pdf/match/core)를 Vercel처럼 한 주소(전용 포트 4299)에서 서빙하고,
  실제 Supabase + 실제 Gemini로 한 사용자가 로그인 → 프로필·사진·자기소개 → 경력 수정 → 이력서 PDF 분석 → 챗봇 공고 3개·상세 질문·기록 복원 →
  카드 클릭 비교분석·재열기(재사용)·검색 추가·추천 공고 → 추천학습 생성 → 캘린더 일정 넣기 → 오늘 할 학습 체크 → 일반 일정 → 채용공고 DB 필터 →
  목표기업 삭제 → 모바일 탭 → 로그아웃까지 순서대로(S01~S22). AI 답은 문장 대신 화면 표시 + DB 저장 + 규칙(카드 개수·코멘트 형식 등)으로 판정.
  `RUN_SYSTEM=1`일 때만(약 1분 10초, Gemini 10여 회), `SYSTEM_BASE_URL`로 배포 사이트도 가능, `SYSTEM_SHOT_DIR`이면 실패 화면 저장.
  회원가입·비밀번호 찾기·변경은 이메일 인증번호가 필요해 수동 항목(M01~M03, 미실시). 결과서 `docs/test-results/시스템테스트_결과서.md`.
  **찾은 버그 2건**(단위·통합·E2E 전부 통과 상태에서): ① 채용공고 DB "신입" 필터 항상 0건(`AdminJobs.jsx`가 `ilike '신입'` — 챗봇은 10-14에
  고쳤는데 이 화면은 그대로) → 연차 0 시작 규칙 ② 목표기업 삭제 후 `roadmap_summary`가 남음(삭제 API 누락 + 본인 삭제 권한 없음) → core.py·Spring Boot +
  `docs/supabase_schema.sql` 30번(작성 당시 25번, 실제 DB 적용 완료 — 2026-11-04 임시 계정으로 본인 삭제 동작 확인). 1차 실행 21/22(`system-before-sql25.txt`) → 적용 후 재실행 **22/22**(`system.txt`, 1분 51초).

**전시회 (2026-11-18~19, 통과)** — 산출물은 claude.ai에 있음(저장소엔 없음): 전시 보드(Slides, A4 가로 8장) https://claude.ai/artifact/5F1rZnJFZAUbzQpBWiptK7,
발표 대본(Docs, 합니다체) https://claude.ai/artifact/FBnP2LBbVNQZ1hUTsBpkRB. 보드 구성: 1 표지 → 2 개발 동기 → 3 챗봇 공고 검색 → 4 비교분석 → 5 학습 계획·캘린더 →
6 AI 정확도 평가 → 7 차별점 → 8 결론(느낀 점). 확정한 원칙: ① 보드에 남긴 논문은 **실제 코드에 들어간 것만** — RRF·RAGAS(3쪽), Abu-Rasheed·PlanGlow·PathBuilder(5쪽,
셋 다 추천학습 `roadmap.py`에서 동작). GenMentor("부족한 기술에서 출발" = 단순 차집합)와 설명 가능한 추천(Zhang & Chen, "이유를 보여 준다·사실이어야 한다" = 원칙뿐)은
"논문 적용이라 하기 약하다"는 사용자 판단으로 뺐다(4쪽은 적용 연구 없이 단계만). ② 개선 수치(25.8%→96.7%, 6.02초→0.27초)는 트러블슈팅 이야기라 전시 보드에서 뺌 —
결과물 위주. ③ 합격 확률은 없는 기능이라 대본에서도 먼저 꺼내지 않음(물으면 "부족한 점·이유·공부 계획에 집중했다"). ④ 6쪽 숫자는 센 개수가 아니라 결과로: 공고 검색 88%
(제목 검색만 63%), 챗봇 공고 원문 근거 90%, 학습 계획 품질 2.95→4.32. 개발 동기 근거로 한국은행 보고서(2022.6~2026.6 청년 일자리 28만 5천 개 감소, 그중 26만 8천 개
AI 고노출 업종 — AI 단독 원인으로 단정하지 않음)를 **대본에만** 씀. 5쪽 캡처는 비교분석 "공부계획"(chat.py) 화면이라 공통 과제·AI 다시 쓰기가 안 보임 — 대본에 "추천학습
화면에서 동작" 참고를 달아 둠. 보드 캡처는 A4에서 글씨가 1~1.5mm라 읽기 어려움(노트북 시연으로 보완). 과정 상세는 DEVLOG.md 2026-11-17 항목들.

## 9. 알려진 문서 간 불일치 (정리 필요)

> ℹ️ **우선순위 원칙**: `docs/` 아래의 PPT·PDF·ERD·목업 이미지는 대부분 **초기 설계안**이다. 구현하면서
> 바뀐 내용이 실제로 쓰는 최종 버전이며, 이 CLAUDE.md(특히 위 1~8번, 구현 상태를 반영해 계속 갱신됨)가
> `docs/` 원본 자료보다 우선한다. `docs/` 자료와 이 문서가 어긋나면 `docs/`가 구버전인 경우가 많다 —
> `docs/` 쪽을 최신으로 바꿔야 한다고 넘겨짚지 말 것.

- `docs/Future_Drive_프로젝트_개요.pdf`의 "5. 로그인·회원가입 설계 결정"은 **아이디(username) 유지 +
  Spring Boot/Spring Mail로 자체 6자리 인증번호 구현**하는 중간 단계 기획안이다. 이는 5번 항목에 적힌
  "두 차례 방향 전환" 중 ①번 단계에 해당하며, 최종적으로 ②번(이메일 전용 로그인 + Supabase 내장
  OTP)으로 바뀌었다. 실제 코드(`Login.jsx`/`Signup.jsx`/`FindPassword.jsx`)와 이 문서의 5번 항목이
  최종본이고, PDF의 해당 항목은 참고용으로만 볼 것.
- ~~Match API 이름/라우트 스왑~~ — 1학기 계획(4번 항목) 당시 이슈였고, 실제 구현
  (`frontend/api/match.py`, 6번 항목)에서는 바로잡혀서 더 이상 해당 없음.
- 로그인 5회 실패 시 30분 잠금 로직 — 원래는 자체 인증 기준으로 설계된 항목인데, Supabase Auth로
  전환하면서 로그인 시도 제한을 Supabase가 자체적으로 처리함. 앱 차원의 별도 잠금 로직을 유지할지,
  Supabase 기본 정책에 맡길지 팀 논의 필요 (미결정).
- `docs/erd.png`, `docs/ui-mockups/01_login.png`·`02_find-id.png` 등 발표 당시 이미지 자료는
  구버전(아이디 방식 기준)이라 실제 구현과 다름 — 재작성 전까지는 참고용으로만 사용.

## 10. 개발 중 겪은 오류·트러블슈팅 및 어려웠던 점 (보고서용 기록)

> 나중에 보고서/발표자료 작성할 때 참고하려고 정리해둔 기록. "뭘 했다"가 아니라 "뭐가 문제였고
> 왜 그렇게 해결했는지"를 중심으로 적어둠.

### 실제 버그 (발견 → 원인 → 해결)

- **"행동 A 중간에 행동 B를 하면" 계열 버그 4건 (2026-10, 전체 점검 후 발견)** — 코드 자체의
  문법/타입 오류가 아니라, 비동기 작업이 끝나기 전에 사용자가 다른 행동을 하면 생기는 레이스
  컨디션/상태 누수를 전체적으로 점검해서 찾아 고침.
  - **Signup.jsx/FindPassword.jsx — 인증번호만 확인하고 끝까지 안 하고 이탈**: `verifyOtp`가
    호출되는 순간 그 자체로 진짜 로그인 세션이 생긴다(이메일 인증 완료 ≠ 가입/비밀번호변경 완료인데,
    세션은 이미 생김). 중간에 탭을 닫으면 그 세션이 `localStorage`에 남아서, 가입은 Signup이면
    이름/생년월일을 한 번도 저장 못 한 "반쪽 계정"으로, FindPassword면 **새 비밀번호를 한 번도
    입력 안 했는데도** 로그인된 상태로 다음 방문 때 대시보드에 바로 들어가버렸다. 고침: 인증번호
    확인~최종 제출 사이의 모든 Supabase Auth 호출을 메인 로그인 세션과 완전히 분리된
    `ephemeralAuthClient`(`supabaseClient.js`, `persistSession:false`)로 처리 — 중간에 이탈하면
    세션 자체가 브라우저에 저장된 적이 없어서 그냥 사라진다. 메인 세션은 두 화면 다 성공했을
    때만(또는 전혀) 건드린다.
  - **Signup.jsx — 덤으로 발견한 별개 버그**: 위 작업 중 실제 Supabase 계정으로 끝까지 테스트해보니,
    `handleSubmit`의 `updateUser({password})`가 인증번호 발송 때와 **같은 비밀번호**면 Supabase가
    422("New password should be different from the old password")로 거부한다는 걸 발견 — 비밀번호
    칸을 다시 안 건드리는(제일 흔한) 경우 매번 여기서 막혀서 이름/생년월일 저장 전에 가입이
    실패하고 있었다. 그 특정 에러만 "이미 그 비밀번호가 맞다"는 뜻으로 보고 무시하도록 고침.
    → 서비스 롤로 테스트 계정을 만들어 테스트하면 이 경로 자체를 안 타서 몰랐던 버그 — 실제
    이메일 인증 플로우를 끝까지 타보고서야 발견됨.
  - **Dashboard.jsx — 챗봇 답변 기다리는 중 다른 대화로 전환**: "답변 준비 중..." 표시가 대화방별로
    안 나뉘고 전역 `sending` 하나였어서, 질문 보내고 기다리는 동안 다른 대화를 클릭하면 그 대화
    쪽에 엉뚱하게 표시되다가 조용히 사라졌다. 요청이 어느 `session_id`로 간 건지
    (`sendingSessionId`) 따로 추적해서, 지금 보고 있는 대화가 그 요청을 보낸 대화일 때만 표시하게
    고침.
  - **Roadmap.jsx — 로드맵 생성 중 목표기업 드롭다운 전환**: `generate()`가 끝나면 무조건
    `activeJobId`/`steps`를 자기가 생성한 공고 걸로 덮어썼는데, 생성 중에도 상단 드롭다운이
    잠겨있지 않아서 다른(이미 있던) 목표기업으로 전환할 수 있었다 — 그 사이 생성이 끝나면 화면이
    도로 방금 만들던 공고로 튕겨버렸다. 생성 중엔 드롭다운/"+목표 기업 추가" 버튼을 잠그는 것으로
    고침(레이스 자체를 아예 발생 못 하게).
- **생년월일/자기소개가 저장되는 것처럼 보였지만 실제로는 DB에 반영 안 되던 버그** — 화면상으로는
  값이 바뀌어 보여서 처음엔 "이미 되는데?"라고 생각했지만, 코드를 다시 확인해보니 로컬 React
  state만 바뀌고 Supabase `update` 호출 자체가 없었다. 실제 DB 저장 로직을 추가해서 해결.
  → 화면에 값이 바뀌어 보인다고 실제로 저장된다는 보장은 없다는 걸 재확인한 사례.
- **"경력 수정"에서 항목을 삭제해도 이력서 화면에는 계속 남아있던 버그** — 원인은 이력서 화면이
  `resume.parsed_data`라는 스냅샷(JSON)에서 프로젝트/자격증/기술을 읽고 있었기 때문. 경력 수정은
  마스터 풀 테이블을 직접 지우는데, 이력서 쪽은 예전에 저장해둔 스냅샷을 그대로 보여주고 있어서
  최신 상태가 반영이 안 됐다. 땜질(삭제/수정할 때마다 스냅샷도 같이 고쳐주기)로 넘어갈 수도 있었지만,
  근본적으로 "같은 데이터를 두 군데(스냅샷 + 마스터 풀)에 나눠 저장"하는 구조 자체가 문제였어서,
  이력서 화면이 프로젝트/자격증/기술을 **항상 마스터 풀 + 중간테이블에서 실시간으로 읽어오도록**
  구조를 바꿔서 이 버그 유형 자체를 없앴다 (3번 DB 스키마 항목 참고).
- **"이력서 업로드" 메뉴를 한 번 누른 뒤엔 다른 화면(경력 수정 등)에 갔다가 "뒤로"를 눌러도 계속
  이력서 목록으로 돌아가 버리던 버그** — 메뉴 클릭을 "요청 카운터"로 구현했는데, 한 번 처리된
  카운터 값을 리셋 안 해서 화면이 나중에 다시 마운트될 때마다 예전 요청이 또 실행돼버렸다.
  처리하자마자 부모 컴포넌트에게 콜백으로 알려서 카운터를 0으로 되돌리는 "소비(consume)" 패턴으로
  해결.
- **관리자 채용공고 탭에서 회사명으로 검색하면 "failed to parse logic tree" 에러** — Supabase가 쓰는
  PostgREST는 `or()` 조건 안에 조인된 테이블의 컬럼(`company.name`)을 직접 못 넣는다. 회사 테이블에서
  먼저 이름으로 매칭되는 id들을 조회한 다음, 그 id 목록으로 본 테이블을 필터링하는 2단계 쿼리로
  우회.
- **자동 증가(`GENERATED ALWAYS AS IDENTITY`) id 컬럼에 값을 직접 넣어서 upsert하려다 에러
  ("cannot insert a non-DEFAULT value into column id")** — 이런 컬럼은 DB가 값을 자동으로 채워주기
  때문에 upsert payload에 id를 같이 넣으면 안 된다는 걸 알게 됨. `id`로 특정 행을 지정해서 고치는
  경우는 upsert 대신 `update().eq('id', ...)`를 쓰도록 수정.
- **공유 어휘 테이블(`techstack`/`certificate`)에 upsert 하려다 "new row violates row-level security
  policy" 에러** — 이 두 테이블은 모두가 같이 쓰는 사전이라 authenticated 유저에게 select/insert
  권한만 주고 update 권한은 일부러 안 줬는데, upsert는 충돌 시 내부적으로 update를 시도해서 막힘.
  "이미 있으면 그 id 재사용, 없으면 새로 insert"만 하는 방식(update는 절대 안 함)으로 바꿔서 해결.
  → 이후로 이런 공유 사전형 테이블은 이름 바꾸기 같은 작업도 "새/기존 항목으로 갈아타기 + 링크만
  옮기기" 식으로 구현.
- **크롤링 중간에 `httpx.RemoteProtocolError`로 스크립트가 죽는 문제** — 수천 건씩 요청을 보내다 보니
  중간에 연결이 끊기는 경우가 있었다. 재시도(retry + 지수 백오프) 로직을 추가하고, 스크립트 자체를
  "이미 처리된 건 건너뛰기"(idempotent) 구조로 짜서 중간에 죽어도 이어서 돌릴 수 있게 함.
- **로컬에서 Spring Boot가 "기본 클래스 BackendApplication을(를) 찾거나 로드할 수 없습니다"로
  안 뜨던 문제 (2026-10, 발표 전 로컬 테스트 중 발견)** — 컴파일은 정상이고 `.class` 파일도
  있었는데 `mvnw spring-boot:run`만 실패했다. 원인은 프로젝트 경로의 한글(`캡스톤디자인_프로젝트`):
  이 명령은 Java를 새 프로세스로 띄우면서 클래스 경로를 넘기는데, 그 과정에서 한글 경로가
  깨져 클래스를 못 찾았다. `mvnw package`로 jar를 만든 뒤 `java -jar`로 실행하도록
  `dev-start.ps1`을 바꿔서 해결(경로를 옮기지 않아도 됨).
- **추천학습 생성이 "학습 계획 생성에 실패했어요"로 연달아 실패 (2026-10, 발표 전 로컬 테스트 중)**
  — 서버 로그를 보니 우리 코드 문제가 아니라 Gemini 쪽 `503 UNAVAILABLE`("This model is
  currently experiencing high demand")였다. 잠깐 뒤 같은 요청을 다시 보내면 성공하는 일시적
  과부하인데, 코드가 한 번 실패하면 바로 에러를 띄우고 있었다. Gemini 클라이언트를 만드는
  `_gemini()`(chat/roadmap/parse-pdf/match 4개 파일)에 SDK 내장 재시도 옵션
  (`HttpRetryOptions`)을 넣었다. 그래도 기본 모델(`gemini-3.1-flash-lite`, preview)만 수십 분씩
  503이 이어지거나, 에러 없이 비교분석 1번에 279초 걸리는 경우까지 있어서(같은 시점에 다른
  모델 `gemini-3-flash-preview`는 정상) chat/roadmap/parse-pdf의 `_generate_content()`가
  **기본 모델이 503이거나 25초(2026-10-24부터 12초) 안에 답이 없으면(504 DEADLINE_EXCEEDED) 대체 모델로 전환**하고
  1분 동안 기본 모델을 건너뛰게 함. 대체 모델은 "생각" 단계가 있어 느려서 `thinking_level`을
  low로 낮춤. Gemini는 시간 제한 최소값이 10초라는 것도 테스트 중 확인.
- **챗봇에 "취업 추천 5개만 해주라"고 하면 답변은 "5건"인데 카드는 10개 나오던 버그 (2026-10,
  실사용 중 발견)** — `search_jobs()`에 개수 인자가 없어서 답변 문구만 5건이고 카드는 검색된
  10개(`MAX_JOBS`)가 전부 나갔다. `count` 인자를 추가해 Gemini가 사용자가 말한 개수를 넣게
  하고, 줄일 땐 보유 기술과 겹치는 기술이 많은 공고부터 남기도록 함("5개만"→5장, "3개"→3장 확인).
- **공고 중 25.8%만 요구 기술(jobtech) 데이터가 있던 문제 (2026-10)** — 원티드 API의 `skill_tags`를
  회사가 안 채운 공고가 많아서 12,061건 중 3,111건만 비교분석이 가능했다(본문엔 기술이 적혀
  있는데 구조화 필드만 빔, 크롤러 버그 아님). jobtech가 0건인 공고만 본문을 기술 사전(997개)과
  대조해 보정(`backfill_jobtech.py`, 기존 데이터는 안 건드림) → **98.8%**. 상세는 8번 항목.
- **챗봇이 "내 기술 요약해줘"에 답을 못 하던 버그 (2026-10, 실사용 중 발견)** — 로그인 토큰 검증만
  하고 그 사용자의 프로필(기술/프로젝트/경력)을 조회하는 코드가 아예 없었다. 매 요청마다 프로필을
  조회해 시스템 프롬프트에 넣도록 고침. 상세는 8번 항목 "AI 챗봇".
- **다시 열면 사라지던 결과들 (2026-10, 사용자 피드백)** — 비교분석의 Gemini 설명과 챗봇 공고 카드가
  생성 응답에만 있고 DB에 저장이 안 돼서, 다시 열면 없어지거나 매번 재생성(Gemini 재호출)해야 했다.
  `roadmap_summary` 테이블, `chat_message.jobs` 컬럼을 추가해 저장/복원. 상세는 8번 항목.
- **"내 스펙에 AWS가 있는데 비교분석이 인식 못 함" (2026-10, 사용자 보고)** — 기술명 불일치가 아니라
  캐시 문제: 목표기업을 열면 처음 분석했을 때의 결과만 보여줘서 그 뒤 추가한 기술이 반영 안 됐다.
  열 때마다 다시 분석하도록 바꾸고, 그러면 완료 체크가 매번 초기화되는 회귀가 생겨서 같은 기술은
  체크 상태를 이어받도록 함. 상세는 8번 항목.
- **챗봇 신입/지역 조건 검색이 항상 0건 (2026-10-14, 사용자 보고)** — DB의 `job.career`엔 "신입"이라는
  값이 없고 "0~1년"처럼 연차 범위만 있었는데 `career = '신입'`으로 찾고 있었다. 지역도 Gemini가
  `"서울, 경기"`를 한 문자열로 넘겨서 통째로 검색해 0건. 신입 = 연차가 0으로 시작, 지역은 나눠서 OR
  검색 + 도 이름 없이 시로만 적힌 주소까지 잡도록 수정. Gemini가 사용자가 말하지도 않은 조건을
  프로필로 추측해 넣던 것도 프롬프트로 막음. 상세는 8번 항목 "AI 챗봇".
- **추천 공고(match.py)가 내 스펙과 무관 + Gemini 사용량 한도(429) (2026-10, 화면 연결 중 발견)** —
  필터 없이 부르면 "최신 공고 30개"만 비교해서 엉뚱한 공고만 나왔고, 30건 본문 전체를 임베딩하니
  무료 티어 분당 토큰 한도에 걸렸다. 내 기술이 겹치는 공고를 먼저 후보로 뽑고, 임베딩은 한 번에
  묶어서 앞 1000자만 보내고, 그래도 한도에 걸리면 관련성 점수만 중립값으로 두고 계속 계산(2.3초).
  상세는 8번 항목 "비교분석 내 스펙에 맞는 추천 공고".
- **챗봇이 "두 번째 공고"를 id 2로 착각 + 카드 0장 (2026-10-28, RAG 1단계 실제 대화 테스트 중 발견)** — 첫 턴에서 Gemini가
  `search_jobs`의 필수 인자 career/location을 빼고 불러 호출이 실패(카드 0장, "신입/경력 알려달라"고 되물음), 다음 턴 "두 번째 공고
  자격 요건"에선 카드가 없으니 순서 번호 2를 그대로 `job_id`로 써서 무관한 틱톡샵 공고를 읽었고, 그 뒤엔 도구 없이 있지도 않은 "세 번째
  공고"를 비교했다. 인자 기본값 + "보여준 공고만 조회" 검사(코드) + "매번 다시 조회, 순서를 id로 쓰지 말 것"(프롬프트)으로 고침.
  프롬프트로만 막았다면 확률적으로 재발했을 부분을 코드로 막은 사례. 상세는 8번 항목 "AI 챗봇".
- **배포 사이트에서만 `/api/roadmap/learning` 등이 404 (2026-10-14, 조원 해결)** — Vercel은
  `api/roadmap.py`를 `/api/roadmap` 한 경로에만 연결해서, 같은 파일 안의 하위 경로가 로컬에선 되고
  배포에서만 404였다. `frontend/vercel.json`에 하위 경로 rewrite 추가(`/api/core/*`도 같은 방식).
- **오랜만에 실행하니 DB 접속 자체가 안 됨 (2026-10-24, 중간고사 후)** — 에러가 `getaddrinfo
  failed`(주소를 못 찾음)라 코드 문제처럼 보였지만, 인터넷은 정상이고 Supabase 프로젝트 주소만
  응답이 없었다. 원인은 Supabase 무료 플랜이 장기 미사용 프로젝트를 자동 일시정지한 것 —
  대시보드에서 Restore 후 core.py 13개 점검 전부 통과. 시연 전엔 켜져 있는지 미리 확인할 것.
- **비교분석 부족 기술에 "제작자"·"수출", 추천학습에 "현금 흐름 표" 같은 엉뚱한 값 (2026-10-24, 사용자 보고)** —
  DB 전체 점검(`perf/db_audit.py` → `docs/db-audit.md`)으로 원인 확인: 원티드 원본 기술 태그가 빈 공고를 채운
  `backfill_jobtech.py`가 본문 **전체**(회사 소개·복지 포함)를 글자 대조해서 보정분의 22.1%(12,836개)가 "아티스트와
  **제작자**의 권리", "211개국에 **수출**", 복지의 "**급여**" 같은 문구에서 걸렸고, 한글은 단어 경계를 안 봐서 "키워드"의
  "워드"도 걸렸다. 원티드 원본 응답(`job.raw.job.detail`)에 구간별 본문이 있어서 업무·자격·우대 구간만 다시 대조해
  13,933개 정리(`cleanup_db_2026_10_24.py`, 백업 후 반영). 같은 점검에서 경력 `None년 이상` 196개(크롤러 버그 —
  최소 경력이 비면 "None"이 그대로 저장돼 신입 검색에서 빠짐), 사전의 테스트 쓰레기 값, 표기만 다른 기술 중복 8묶음,
  추천학습 옛 할 일 92개도 함께 정리하고 각각 재발 방지 코드를 넣음. 마감일 지난 공고 1,032개(크롤링 1회뿐이라 마감
  처리 0건)는 다음 크롤링 때 처리하기로 함. 전후 비교는 `docs/db-audit.md` 6절.
- **남의 이력서에 내 기술·프로젝트를 연결해 저장할 수 있던 권한 구멍 (2026-10-25, 통합테스트로 발견)** — 단위테스트는 DB를 가짜로 바꿔
  끼워서 권한(RLS)을 볼 수 없었다. 실제 DB에 임시 계정 2개로 "B가 A의 이력서를 저장해 본다"를 시켜 보니 A 화면은 그대로였는데(그래서
  처음엔 통과), 관리자 권한으로 DB를 직접 보니 B 소유 행이 A의 이력서를 가리키며 저장돼 있었다. 연결 테이블 정책이 `auth.uid() = user_id`만
  확인한 게 원인. API에서 이력서 소유를 먼저 확인하고, DB 정책도 "그 이력서도 내 것"까지 확인하게 강화(24번). "화면에 안 보인다 ≠ 막혔다".
- **새 이력서가 있으면 챗봇이 내 스펙을 모르고, 추천 공고가 실패 (2026-10-31, AI 서버 통합테스트로 발견)** — 이력서 목록/마이페이지에서 새로 만든
  이력서는 저장 버튼을 누르기 전까지 `parsed_data`가 null이다. chat.py·match.py가 `parsed_data.get(...)`을 그대로 불러 터졌는데, 챗봇은 그 예외를
  삼키고 프로필 없이 답해서(보유 기술·프로젝트·자격증까지 통째로 빠짐) 겉으론 멀쩡해 보였고, 추천 공고는 "적합도 계산 실패"로 끝났다. 실제 DB 이력서
  5개 중 2개가 이 상태였다. 단위테스트는 가짜 DB에 늘 채워진 이력서를 넣어서 못 잡았고, 실제 DB로 "막 만든 계정"을 재현한 통합테스트가 잡음.
- **채용공고 DB 신입 필터 0건 + 목표기업 삭제 후 분석 코멘트 잔존 (2026-11-02, 시스템 테스트로 발견)** — 둘 다 단위·통합·E2E를 전부 통과한
  상태에서 "실제 AI까지 켜고 화면을 끝까지 써 보는" 시스템 테스트가 잡았다. 신입 필터는 챗봇에서 같은 원인(DB엔 "신입" 값이 없고 연차만)을 고칠 때
  관리자 화면을 같이 안 본 것, 코멘트 잔존은 삭제 API가 roadmap_summary를 빠뜨렸고 그 테이블엔 본인 삭제 권한도 없었던 것. 상세는 8번 "시스템 테스트".
- **비교분석 상세 화면 스크롤이 안 되고 아래가 잘림 (2026-11-17, 사용자 보고 "조원이 UI 바꾸면서 이상해졌다")** — 목록 화면은 바깥 패널이
  스크롤됐지만, 목표기업을 눌러 들어간 상세 화면은 체크리스트·AI 코멘트 카드(`.roadmap-card`, 모서리용 `overflow:hidden` — 10월부터 있던 설정)가
  flex 항목 기본값(flex-shrink:1 + overflow:hidden이면 최소 높이 0) 때문에 패널 높이에 맞춰 찌그러져(내용 894px → 576px) 잘렸고, 그래서 패널엔
  넘칠 게 없어 스크롤 자체가 안 생겼다. UI 개편 뒤 여백·글자 크기가 바뀌어 내용이 화면보다 길어지면서 드러난 것으로 보임. `Roadmap.css`에
  `.roadmap > * { flex-shrink: 0 }` — 같은 `.roadmap`을 쓰는 추천학습·학습 상세보기·체크리스트도 같이 막힘. E2E `tests/e2e/test_scroll.py`(메뉴 화면 8개
  휠 스크롤 + 비교분석 상세 3가지 창 크기, 분석 API는 가짜로 길게) — 고치기 전 상세 3개 실패, 고친 뒤 E2E 15개 전부 통과. 모바일(탭바) 화면은 미확인.
- **Windows 콘솔에서 크롤러 실행 시 한글/특수문자(`—` 등) 때문에 `UnicodeEncodeError`로 죽는 문제** —
  Windows 기본 콘솔 인코딩이 UTF-8이 아니어서 발생. 스크립트 맨 위에서
  `sys.stdout.reconfigure(encoding="utf-8")`로 고정해서 해결.
- **CSS: 의도보다 넓은 선택자가 관련 없는 버튼까지 건드린 문제** — `.spec-pool-list button`처럼
  "이 영역 안의 모든 button" 식 선택자를 썼다가, 삭제 버튼만 작게 만들려던 게 제목 버튼까지 같이
  눌려버리는 등 반복적으로 문제가 됐다. 각 버튼에 전용 클래스를 따로 줘서 선택자를 좁히는 식으로
  전부 고침 (`.spec-pool-delete-button` 등). 같은 우선순위(specificity)를 가진 CSS 규칙 2개가 소스
  순서에 따라 승패가 갈려서 원하는 스타일이 안 먹힌 적도 있었는데, 부모 클래스를 하나 더 붙여
  우선순위를 확실히 높여서 해결.
- **"자바"로 스펙을 등록해도 비교분석에서 못 읽는 문제 (2026-10, 사용자 실사용 중 발견)** —
  techstack은 이름이 정확히 똑같은 문자열이어야만 같은 행으로 취급하는 "있으면 재사용/없으면
  생성" 구조(`getOrCreateId`)라, 사용자가 "자바"(한글)로 입력하면 공고 쪽에 크롤링돼 있는
  "Java"(영문)와는 완전히 다른 별도 행이 생겨서 비교분석의 기술 매칭(techstack_id가 같은지만
  비교)이 영영 안 맞았다. `frontend/src/techAliases.js`에 흔한 한글↔영문 기술명 별칭표를
  만들고, `SpecPool.jsx`/`Resume.jsx`의 `getOrCreateId(Ids)`가 techstack에 새로 넣기 전에
  먼저 이 표로 정규화하도록 고침 — "자바"를 입력해도 실제로는 "Java" 행에 붙는다. DB를 직접
  조회해본 결과 다행히 이미 연결된 중복 데이터(usertech/resume_usertech/roadmap/
  learning_todo)는 없어서 별도 백필은 필요 없었음 — 정규화 코드만으로 충분.
- **이력서에서 "경력 수정"(마스터 풀)에 없는 새 기술을 직접 입력하면 조용히 저장이 안 되던
  버그 (2026-10, 사용자 보고: "경력에 없는 스펙을 추가하면 저장이 안되는 버그가 있나봐")** —
  위 "자바"→"Java" 정규화를 추가하면서 생긴 후속 버그. `Resume.jsx`의 `getOrCreateIds`는
  techstack 이름을 `normalizeTechName`으로 정규화한 값을 Map의 키로 쓰는데
  (`idByName.set(row.name, ...)`, `row.name`은 DB에 저장된 정규화된 이름), `handleSave`가
  그 Map에서 값을 다시 찾을 때는 `techIds.has(e.period.trim())`처럼 **정규화 전** 원본
  이름으로 찾고 있었다 — "자바"처럼 별칭표에 걸려서 정규화 후 이름이 달라지는 경우
  (`"자바"` → `"Java"`), Map엔 `"Java"` 키만 있는데 `"자바"`로 찾으니 `.has()`가 항상
  `false`를 반환해서 그 항목이 `usertech`/`resume_usertech` 양쪽 다 조용히 (에러도 없이)
  저장 대상에서 빠졌다 — "가져오기"로 추가한 건 멀쩡한데 직접 새로 입력한 것만 증발하는
  것처럼 보였던 이유. `techIds.has(e.period.trim())`/`.get(...)` 전부
  `techIds.has(normalizeTechName(e.period))`/`.get(...)`로 고침 — 룩업도 저장할 때와 같은
  정규화를 거치게. 같은 이유로 저장 전 중복 제거(`dedupeByKey`)도 원본 이름이 아니라
  정규화된 이름 기준으로 바꿔서, "자바"와 "Java"를 각각 입력해도 같은 기술로 합쳐지게 함
  (정규화된 이름이 같은데 원본 기준으로만 중복 제거하면 `resume_usertech`에 같은
  `(resume_id, techstack_id)` 쌍을 두 번 넣으려다 에러가 날 수 있었음). 같은 패턴 버그가
  `SpecPool.jsx`의 `createSkill`/`saveEditSkill`에도 있었는데(DB 저장 자체는 `id`를 직접
  써서 문제없었지만, 화면에 즉시 반영하는 로컬 state가 정규화 전 이름을 보여줘서 새로고침
  전까진 실제 저장된 이름과 달라 보임) 같이 고침. 실제 Supabase 계정으로 "자바"를 새로
  입력 → `usertech`/`resume_usertech`에 `"Java"`로 정상 저장되는 것까지 재현/검증함.

### 설계/방향 결정에서 어려웠던 점 (여러 번 뒤집힌 것들)

- **"합격률 예측"을 실제로 할 수 있는가** — 처음엔 코사인 유사도 기반 가중합으로 "적합도 점수"를
  계산해서 보여주려 했지만, 애초에 "합격/불합격" 라벨 데이터 자체가 없어서 이걸로 실제 합격 확률을
  예측한다고 말하기 어렵다는 결론에 도달. 여러 차례 논의 끝에 **점수 자체를 화면에 아예 안 보여주고**,
  대신 "부족한 역량을 짚어주는 AI 정성 진단 + 로드맵/To-Do" 쪽으로 핵심 가치를 다시 잡음(6번 항목).
  기술적 난이도보다 "이 지표가 실제로 뭘 의미할 수 있는가"를 계속 다시 따져봐야 해서 가장 오래
  고민한 부분.
- **인증 방식 — 직접 구현 vs Supabase Auth** — 처음엔 아이디/비밀번호 자체 인증(자체 인증번호 발송
  포함)으로 설계했다가, 조원과 재상의해서 "인증 로직 직접 구현"보다 "핵심 기능(매칭 시스템)에
  시간 쓰기"가 우선이라는 판단으로 Supabase Auth로 최종 변경(5번 항목). 포트폴리오 관점에서
  "직접 구현했다"는 이야기는 약해지지만, 일정상 트레이드오프를 감수하기로 함.
  - Instagram/KakaoTalk 같은 SNS 계정으로 로그인 연동을 붙여보려는 아이디어도 있었지만, 카카오는
    Supabase가 공식 지원해도 개발자 콘솔에 직접 앱을 등록해야 하고, 인스타그램은 애초에 Meta가
    일반 로그인용 API를 없애서 사실상 불가능하다는 걸 확인 — 사이드바의 더미 SNS Contact 목록은
    이 사실을 확인한 뒤 그냥 제거함.
- **이력서를 몇 개까지 어떻게 관리할 것인가** — ① 유저당 이력서 1개 + "최댓값 매칭"(프로젝트 여러 개
  중 공고와 가장 비슷한 것만 골라 점수화)으로 정했다가, ② "실제로 제출하는 이력서 단위로 결과가
  달라야 한다"는 이유로 다중 이력서로 재변경. 근데 다중 이력서를 그냥 "완전히 별개의 데이터 묶음"으로
  만들면 같은 프로젝트/기술을 이력서마다 중복 입력해야 해서, 결국 "마스터 풀 하나 + 이력서마다
  부분집합만 선택"하는 절충안으로 정착(6번 항목). 정확도와 입력 편의성 사이에서 여러 번 왔다갔다한
  부분.
- **채용공고 데이터 소스** — 사람인/워크넷 같은 공식 API를 먼저 알아봤지만 신청/승인 절차가 막히거나
  현실적으로 시간 안에 못 받을 것 같아서, 원티드를 직접 크롤링하는 쪽으로 전환. 그런데 대부분의
  채용공고가 텍스트가 아니라 이미지로만 돼 있어서 일반적인 HTML 파싱이 불가능했고, 그래서 크롤링
  방식 자체를 "스크린샷 찍고(Playwright) OCR로 읽기(PaddleOCR)"로 바꿈 — 처음 계획(Selenium +
  BeautifulSoup)과 완전히 다른 접근이 필요했던 부분.
- **연봉 정보 필터링** — 채용공고 대부분이 연봉을 비공개로 둬서(`salary` NULL), "연봉 N 이상" 조건을
  그대로 걸면 비공개 공고가 전부 사라져버리는 문제를 뒤늦게 인지. `WHERE salary IS NULL OR salary >=
  N`처럼 비공개 공고는 제외하지 않는 방식으로 필터링해야 한다는 걸 설계 단계에서 미리 문서화해둠
  (아직 구현 전이지만, 구현할 때 놓치기 쉬운 함정이라 기록).
- **백엔드를 Spring Boot로 할 것인가 (2026-10)** — 1학기 계획대로 일반 API 13개를 Spring Boot로
  구현하고 화면에 연결했지만, 배포 사이트(Vercel)는 Java를 돌리지 못해서 Spring Boot만 Render 같은
  곳에 따로 올려야 했다(배포처 2곳, 무료 서버는 15분 미사용 시 잠듦). 이 규모에선 서버 분리의
  이점(언어별 강점, 장애 분리, 독립 확장)보다 운영 부담이 크다고 판단해 같은 13개를 FastAPI
  (`core.py`)로 옮겨 통합. 임시 계정으로 두 서버에 같은 요청을 보내 13개 응답이 전부 동일한 것을
  확인했고, Spring Boot 코드는 되돌릴 수 있게 보관. 그 과정에서 한글 경로 때문에 Spring Boot가
  안 뜨던 문제도 겪음(위 "실제 버그" 참고).
- **브라우저 뒤로가기 문제** — 화면 전환을 전부 React state로만 처리하고 URL 라우팅 라이브러리를
  안 써서, 뒤로가기를 누르면 앱 안의 이전 화면이 아니라 사이트 진입 전 페이지(구글 등)로 바로
  튕겨나가는 문제를 뒤늦게 발견. 원인 파악은 됐지만(라우팅 라이브러리 부재), 발표 일정상 지금은
  `react-router-dom` 도입을 미루고 알려진 이슈로만 남겨둠 — "왜 고치기 쉬운데 안 고쳤는가"에 대한
  답은 "발표 임박 시점에 화면 전환 로직 전체를 건드리는 건 리스크 대비 이득이 적다고 판단"했기
  때문.
  → **2026-11-08 해결**: react-router로 전면 교체하는 대신, 브라우저 방문 기록이 스택이라는 점을 이용해 기존 state 전환은 그대로 두고
  화면이 바뀔 때 push·뒤로가기 때 pop 처리만 덧붙임(`navHistory.js`, 화면마다 한 줄). 앱 "뒤로" 버튼도 같은 스택을 쓰게 해서 두 뒤로가기가
  어긋나지 않게 했고, 로그아웃 뒤 이전 계정 화면이 뒤로가기로 보이지 않게 사용자 id로 칸을 구분함. 상세는 8번 "라우팅 라이브러리 없음".
