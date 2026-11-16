# Future Drive API 명세서 (2026-10 기준, 실제 구현 반영)

> **우선순위 안내**: CLAUDE.md 4번 항목에 있는 "7그룹 27개(Notion 보드 기준)" 명세는 1학기 기획
> 단계의 계획이고, 실제로는 Auth API가 전부 삭제되는 등 많이 달라졌다. **이 문서가 최신 실제
> 구현 기준**이고, CLAUDE.md 4번 항목은 참고용(구버전)으로 남겨둔다. 두 문서가 어긋나면 이 문서를
> 따를 것.

## 아키텍처 요약

서버가 2개로 나뉘어 있다 — 원래는 "백엔드 1개(Spring Boot)"로 계획했지만, Gemini 호출이
필요한 기능(AI 챗봇, 로드맵 생성, 이력서 PDF 분석)과 아닌 기능(단순 CRUD)이 섞여있어서 자연스럽게
역할이 나뉘었다.

| | 담당 | 실행 위치 | 인증 |
|---|---|---|---|
| **Spring Boot** (`backend/`) → **`core.py`로 이전** | User/Job/Resume/Roadmap의 단순 CRUD | 지금은 `frontend/api/core.py`(Vercel, 로컬 `:8004`)가 담당, Spring Boot(`:8080`)는 코드만 보관 | Supabase JWT 검증 후, 호출자 본인의 토큰을 그대로 PostgREST에 포워딩 — RLS가 권한을 담당 |
| **FastAPI** (`frontend/api/*.py`) | Gemini 호출이 필요한 기능(챗봇, 로드맵 생성, PDF 분석, 적합도 계산) | Vercel Python 함수 (로컬은 파일마다 별도 포트: 8000~8003) | `auth.get_user(token)`으로 검증, DB 접근은 `service_role` 키(RLS 우회, user_id는 검증된 값만 사용) |

> **프론트 연결 (2026-10)**: 화면(Dashboard/MyPage/ResumeList/Resume/Compare/
> RecommendedLearning)이 아래 13개 API를 실제로 호출한다(`frontend/src/springApi.js`). 경력
> 수정(SpecPool)·채팅 기록·learning_todo·이력서 생성/이름변경/삭제·생년월일/자기소개처럼
> 대응하는 API가 없는 것은 계속 Supabase 직접 호출(RLS).
>
> **13개를 FastAPI로 이전 (2026-10)**: Vercel이 Java를 못 돌려서 Spring Boot를 배포하려면 Render
> 같은 별도 서버가 필요했고, 배포처가 두 곳으로 갈라지는 걸 피하려고 같은 13개를
> **`frontend/api/core.py`**(FastAPI)로 그대로 옮겼다 — 이제 프론트는 `/api/core/*`를 부르고,
> 배포도 Vercel 한 곳에서 된다(`frontend/vercel.json`이 `/api/core/*`를 `core.py`로 연결). 경로·
> 요청·응답 형식은 아래 Spring Boot 명세와 **완전히 같다**(앞에 `/api/core`만 붙음, 예:
> `GET /api/core/user/me`) — 임시 테스트 계정으로 13개 전부를 두 서버에 똑같이 보내 응답이
> 동일한 것을 확인함. 인증 방식도 같다(사용자 토큰을 그대로 PostgREST에 실어 보내서 RLS 적용,
> 서비스 롤 키 안 씀). Spring Boot 코드(`backend/`)는 혹시 몰라 그대로 남겨뒀고,
> `springApi.js`의 `API_BASE`를 `'/spring'`으로 바꾸면 다시 Spring Boot로 돌아간다.

두 서버 다 **Auth API가 없다** — 로그인/회원가입/비밀번호 찾기·재설정은 프론트가 Supabase Auth
SDK로 직접 처리한다(CLAUDE.md 5번 항목). 아래 모든 엔드포인트는 `Authorization: Bearer <Supabase
access_token>` 헤더가 필요하다(명시된 예외 없음).

---

## Spring Boot (`backend/`, `:8080`) — 같은 명세를 `core.py`가 `/api/core` 접두사로 제공

### User API

| Method | Path | 설명 |
|---|---|---|
| GET | `/user/me` | 내 프로필 전체(`user` 테이블 행 그대로) |
| GET | `/user/summary` | 대시보드 사이드바용 — 내 스펙/자격증/프로젝트/커리어 요약 |
| PATCH | `/user/name` | 이름 변경 |
| PUT | `/user/profile-image` | 프로필 사진 업로드(Supabase Storage `avatars` 버킷 프록시) |
| DELETE | `/user/me` | 회원 탈퇴 — 바디 `{password}`로 비밀번호 재확인(틀리면 403) 후 프로필 사진·Auth 계정 삭제, 개인 데이터는 FK cascade. **core.py 전용**(2026-11-08, Spring Boot엔 없음), service_role 키 필요 |

**`GET /user/summary` 응답**
```json
{
  "skills": ["Python", "SQL"],
  "projects": [{ "title": "...", "description": "...", "start_date": "...", "end_date": "..." }],
  "certs": [{ "name": "정보처리기사", "grade": "1급" }],
  "career": [ /* 기본 이력서의 parsed_data.career 그대로 */ ]
}
```

**`PATCH /user/name` 요청**: `{ "name": "홍길동" }`

**`PUT /user/profile-image` 요청**: raw 바이너리 바디 + `Content-Type: image/*` (JSON 아님). 응답은
갱신된 `user` 행(`avatar_url`에 캐시무효화용 `?v=timestamp` 쿼리 포함).

> `PATCH /user/email`, `PATCH /user/password`는 **의도적으로 만들지 않음** — 이메일은 표시만 하고
> 변경 불가로 결정됐고(CLAUDE.md 8번), 비밀번호는 Supabase Auth를 프론트가 직접 호출한다(CLAUDE.md
> 5번). 둘 다 Spring Boot가 관여할 일이 없다.

### Job API

| Method | Path | 설명 |
|---|---|---|
| GET | `/jobs?category=&address=&salary=&keyword=&page=&size=` | 채용공고 목록(필터+페이지네이션) |
| GET | `/jobs/{jobId}` | 공고 상세 |

필터는 전부 선택: `category`(정확히 일치), `address`(부분일치), `keyword`(제목·회사명 부분일치),
`salary`(이 값 이상 **또는 비공개(NULL)** — CLAUDE.md 6번 항목대로 비공개 공고를 안 걸러냄). 기본
`page=0&size=20`, `source=wanted`, `is_closed=false`만 보여줌.

**`GET /jobs` 응답**
```json
{ "items": [ { "id": 1, "title": "...", "category": "518", "address": "...", "salary": null,
    "career": "신입", "is_closed": false, "due_date": null, "url": "...",
    "company": { "name": "...", "industry": "..." },
    "jobtech": [ { "techstack": { "name": "Python" } } ] } ],
  "total": 12061, "page": 0, "size": 20 }
```

**`GET /jobs/{jobId}`**: 위 항목 + `description`, `status`, `company_tags`, `posted_at` 포함.

### Resume API

| Method | Path | 설명 |
|---|---|---|
| GET | `/resume` | 내 이력서 목록 (`id`, `title`, `is_default`) |
| GET | `/resume/{resumeId}` | 이력서 상세 |
| PUT | `/resume/{resumeId}` | 이력서 저장 |

`personal`/`education`/`career`/`project`/`license`/`skills` 전부 같은 모양의 항목
`{ period, periodSub, title, note }`를 쓴다(Resume.jsx SECTIONS 관례). **`skills`만 예외** —
`period`에 기술명, `title`에 수준/설명이 들어간다(simple 섹션이라 그런 자리바꿈이 있음).

`project`/`license`/`skills`는 유저 전체 "마스터 풀"(CLAUDE.md 6번 "마스터 풀 + 부분집합" 구조)에서
이 이력서가 포함하기로 선택한 것만 읽어온다 — `personal`/`education`/`career`만 이력서별 스냅샷.

**`GET /resume/{resumeId}` / `PUT` 요청·응답 공통 모양**
```json
{
  "title": "...",
  "personal": { "name": "...", "birth": "...", "phone": "...", "address": "..." },
  "education": [{ "period": "...", "periodSub": "...", "title": "...", "note": "..." }],
  "career": [{ "period": "...", "periodSub": "...", "title": "...", "note": "..." }],
  "project": [{ "period": "...", "periodSub": "...", "title": "...", "note": "..." }],
  "license": [{ "period": "...", "periodSub": "...", "title": "...", "note": "..." }],
  "skills": [{ "period": "기술명", "periodSub": "", "title": "수준", "note": "" }]
}
```
> `GET` 응답의 `personal`은 Resume.jsx 내부 state에서는 4개 고정 행 배열로 쓰이지만, API 레벨에서는
> `{name, birth, phone, address}` 플랫 객체로 주고받는다 — UI 전용 표현은 프론트에서만 변환한다
> (`personalToRows`/`rowsToPersonal`). 프론트가 Supabase에 직접 저장하던 시절의 이력서는
> `parsed_data.personal`이 배열로 남아있을 수 있어서, 읽을 때는 배열도 그대로 받아준다.
>
> 기술명 별칭 정규화("자바"→"Java", `techAliases.js`)는 Spring Boot에 없어서, Resume.jsx가 PUT
> 보내기 전에 `skills[].period`를 미리 정규화해서 보낸다.

`PUT`은 중복 제목/이름을 dedupe(첫 번째만 유지)한 뒤 저장하므로, 같은 이름을 두 번 보내도 에러
없이 하나만 반영된다.

### Roadmap API (생성 제외)

| Method | Path | 설명 |
|---|---|---|
| GET | `/roadmap/jobs` | 로드맵을 만들어둔 공고 목록 + 공고별 완료/전체 스텝 개수(실제 집계값), 최근 만든 공고 먼저 |
| GET | `/roadmap/{jobId}` | 그 공고의 스텝 전체(순서대로) |
| PATCH | `/roadmap/{id}/complete` | 스텝 완료/미완료 토글 — 요청 `{ "completed": true }` |
| DELETE | `/roadmap/{jobId}` | 그 공고의 로드맵 전체 삭제 |

**`GET /roadmap/jobs` 응답**
```json
[{ "jobId": 12227, "title": "...", "companyName": "...", "total": 5, "completed": 2 }]
```

**`GET /roadmap/{jobId}` 응답**
```json
[{ "id": 3, "step_order": 1, "is_completed": false, "techstack": { "name": "GitHub" } }]
```

> **생성(`POST /roadmap`)은 Spring Boot에 없다** — 아래 FastAPI `POST /api/roadmap`이 담당한다
> (Gemini 설명이 필요해서). 둘이 같은 `roadmap` 테이블을 공유한다 — Python이 만들고 Java가 읽는
> 구조.

> **SpecPool(마스터 풀) CRUD는 의도적으로 안 만듦 (2026-10 검토 후 결정)** — 한때 Spring Boot에
> `/spec/projects`·`/spec/techstack`·`/spec/certificates` 12개 엔드포인트를 실제로 구현했었는데,
> 돌이켜보니 이건 틀린 방향이었다. `project`/`usertech`/`usercertificate`는 "본인 데이터 단순
> CRUD"라 RLS가 이미 권한을 막아주는 전형적인 BaaS(Supabase) 직접 호출 케이스고, 외부 API 호출도
> 여러 테이블 걸친 복잡한 로직도 없다 — 백엔드 API를 하나 더 씌울 이유가 없다. `SpecPool.jsx`가
> Supabase를 직접 호출하는 지금 구조가 오히려 정석이다. 게다가 그 API로 전환하면 프론트에만 있는
> 한글↔영문 기술명 별칭 정규화(`techAliases.js`, "자바"→"Java" 버그 수정)가 깨질 위험까지 있어서,
> 구현했던 컨트롤러를 삭제하고 이 결정만 기록해둔다.

---

## FastAPI / Vercel Python 함수 (`frontend/api/*.py`)

배포 시 `frontend/api/<파일명>.py` 하나당 같은 도메인의 `/api/<파일명>` 함수가 된다(Vercel 자동
라우팅). 로컬 개발 시엔 파일마다 별도 프로세스/포트로 띄우고 `vite.config.js`가 경로별로
프록시한다.

| Method | Path | 파일 | 로컬 포트 |
|---|---|---|---|
| POST | `/api/chat` | `chat.py` | 8000 |
| POST | `/api/chat/study/setup` | `chat.py` | 8000 |
| POST | `/api/chat/study/plan` | `chat.py` | 8000 |
| POST | `/api/roadmap` | `roadmap.py` | 8001 |
| POST | `/api/roadmap/learning` | `roadmap.py` | 8001 |
| POST | `/api/roadmap/stream` | `roadmap.py` | 8001 |
| POST | `/api/roadmap/learning/stream` | `roadmap.py` | 8001 |
| POST | `/api/roadmap/lesson` | `roadmap.py` | 8001 |
| POST | `/api/parse-pdf` | `parse-pdf.py` | 8002 |
| POST | `/api/match` | `match.py` | 8003 |
| GET | `/api/match/top` | `match.py` | 8003 |

### `POST /api/chat`

AI 챗봇 — 취업 컨설턴트 역할. 채용공고 질문이면 Gemini가 `search_jobs` 함수를 자동 호출해 `job`
테이블에서 실제 공고를 찾아 최대 10개 보여준다(지어내지 않음). 무상태 — 대화 맥락은 매 요청마다
프론트가 `history`로 넘긴다. 채팅 기록 저장(`chat_session`/`chat_message`)은 이 API가 아니라
**프론트가 Supabase에 직접** 한다.

요청: `{ "message": "...", "history": [{ "role": "user" | "ai", "text": "...", "jobs": [{ id, company, title }] }] }`
응답: `{ "answer": "...", "jobs": [JobCard, ...] }`
- `history[].jobs`(선택, 2026-10-28): 그 AI 답변과 함께 보여준 공고 카드. "두 번째 공고 자격 요건 알려줘"처럼
  공고 내용을 물으면 Gemini가 `get_job_detail(job_id)`로 그 공고 본문(업무·자격·우대·복지, 원티드 원본
  `raw.job.detail`)을 가져와 그것만 근거로 답한다. 조회할 수 있는 공고는 여기 적힌 카드 + 이번 요청에서
  `search_jobs`가 찾은 공고뿐(순서 번호를 id로 착각해 무관한 공고를 가져오는 것 방지). 없으면 빈 목록(예전 형식 호환).
- `answer`는 1~2문장 소개 멘트만(공고 목록을 텍스트로 나열하지 않음 — 그건 `jobs`로 카드 렌더링).
- `JobCard`: `{ id, company, title, career, location, due_date, skills, matchedSkills, companyTags, url }`.
  `matchedSkills`는 그 공고의 요구 기술과 로그인한 사용자의 `usertech`가 겹치는 실제 기술명
  (숫자 적합도 점수 아님 — CLAUDE.md 6번). `companyTags`는 `job.company_tags`(원티드 원본) 그대로.
  `search_jobs`를 호출하지 않은 답변(일반 상담)이면 `jobs`는 빈 배열.
- `widget`(2026-11-04): "OO가 되고 싶은데 뭘 준비해야 해?"면 Gemini가 `analyze_role_requirements`로 그 직무 공고(제목 키워드 최대
  100건 + 벡터 검색 최대 50건)의 `jobtech`와 자격 요건·우대 사항 속 자격증 이름을 공고 수로 세고, 사용자가 이미 가진 것은 뺀다.
  응답 `widget = { type: "role_options", goal, sampleSize, items: [{ kind: "tech"|"cert", name, count }], owned }` — 화면에 고를 수
  있는 버튼으로 그린다. `count`는 그 항목이 적힌 공고 수(실제 집계, 예측 점수 아님). 없으면 `null`.

### `POST /api/chat/study/setup` (직무 준비 — 공부 시간·시험 일정 묻기, 2026-11-04)

요청: `{ "goal": "백엔드 개발자", "items": [{ "kind": "tech"|"cert", "name": "..." }] }` (최대 8개, 중복 제거)
응답: `{ "answer": "...", "widget": { type: "study_setup", goal, items } }`
- Gemini도 DB도 쓰지 않는다(정리한 항목 + 정해진 안내 문구). 자격증이 있으면 "시행 기관 공지에서 원서접수일과 시험일을 확인해
  입력해 달라"고 안내하고, 화면 입력 칸에서 사용자가 원서접수 시작/마감·시험일·합격 발표를 직접 넣는다(전부 선택).
  챗봇이 시험 날짜를 말하거나 지어내지 않는다(2026-11-04 사용자 결정).

### `POST /api/chat/study/plan` (직무 준비 — 공부 계획 생성·저장, 2026-11-04)

요청: `{ goal, items: [{ kind, name, deadline?: "YYYY-MM-DD", availableDays?: n }], weekdays: [0~6], skipHolidays, startTime: "HH:MM", endTime?: "HH:MM", jobId?: n }`
응답: `{ goal, planId, overviews: { 항목 이름: 계획 설명 }, todos: [{ id, itemName, kind, stage, content, detail?, stepOrder }] }`
- `jobId`(선택, 2026-11-04): 비교분석의 "공부 계획 세우기" — 그 공고의 부족한 기술 **하나**(`items` 1개, 아니면 400)로 계획을 세운다.
  서버가 공고의 주요 업무·자격 요건·우대 사항을 프롬프트에 넣어 계획 설명이 공고와 이어지게 하고, 계획 이름(`goal`)은 "회사 · 공고"로 바꾼다.
  `study_plan`에 `job_id`·`item_name`·`overview`를 저장하고, 같은 공고·같은 기술의 예전 계획은 새 계획 저장 후 지운다(교체, 할 일·일정 cascade).
  할 일의 `job_id`는 비워 둔다(추천학습 재생성에 휘말리지 않게). 없는 공고 404, 29번 미적용 503.
- `detail`(2026-11-04): 할 일마다 Gemini가 쓴 자세한 설명(무엇을 어떤 순서로, 끝나면 무엇이 남는지) — `learning_todo.detail`(29번)에 저장,
  칸이 없는 DB면 설명만 빼고 저장한다.
- Gemini가 항목마다 단계별 할 일(앞에 "(3일)" 기간)을 만들고, 시험이 있는 자격증은 `availableDays` 안에 끝나게 분량을 맞춘다.
  모델이 빠뜨린 항목은 기본 할 일로 채운다. `study_plan` 1행 + `learning_todo` 여러 행(`study_plan_id`, `job_id` 없음)을 service_role로 저장.
- **날짜 배치·캘린더 저장은 프론트**(`src/studySchedule.js`, 공휴일 데이터가 프론트에 있음)가 한다 — 시험이 빠른 항목부터, 공부일이
  모자라면 기간을 줄여 시험 전날까지. 사용자가 입력한 시험 접수·시험·합격 발표도 `calendar_event`(`study_plan_id`)로 넣는다.
- 400: 항목/요일 없음, 시간 형식 오류. 503: `study_plan` 테이블 없음(docs/supabase_schema.sql 27번 미적용).

### `POST /api/roadmap` (로드맵 생성)

목표 공고(`job_id`)의 `jobtech`(요구 기술)와 내 `usertech`(마스터 풀, 또는 `resume_id`를 주면 그
이력서의 부분집합)를 비교해 부족한 기술을 뽑고, Gemini가 자연어로 설명한다. 부족한 기술은
`roadmap` 테이블에 단계별로 저장됨 — 다시 생성하면 이전 로드맵은 삭제 후 교체하되, 같은
기술이면 완료 체크(`is_completed`)는 이어간다(프론트가 목표기업을 열 때마다 매번 자동으로
재호출함 — 2026-10 변경, 아래 참고). 설명에는
`company_tags`뿐 아니라 `acceptedprofile`(공고 description+company_tags를 Gemini로 분석해
"이 회사/직무가 중시하는 가치"를 합성한 결과 — 공고당 한 번만 만들어서 캐싱, 2026-10 완성)도
같이 들어간다. 자격증 추천은 `roadmap` 테이블에 `cert_id` 컬럼이 없어 범위 밖.

`resume_id`(선택, 2026-10 추가): 넘기면 갭 분석이 유저 전체 마스터 풀이 아니라 그 이력서가
포함한 기술(`resume_usertech`)만 기준으로 계산된다("이 이력서를 냈을 때" 기준). 다른 유저의
이력서 id를 넣으면 서버가 소유 확인 후 조용히 무시(전체 마스터 풀로 폴백)한다. `roadmap_summary`
에 같이 저장돼서 다시 열 때도 어떤 이력서였는지 복원됨.

요청: `{ "job_id": 12227, "resume_id": 4 }` (`resume_id` 생략 가능)
응답:
```json
{ "explanation": "Django와 Python은 탄탄하게 갖추셨고, GitHub·MySQL 경험을 보완하시면...",
  "steps": [{ "id": 3, "techId": 17, "techName": "GitHub", "stepOrder": 1, "isCompleted": false }],
  "resumeId": 4 }
```
공고를 못 찾으면 `404`. 이미 요구 기술을 다 갖췄으면 `steps: []` + 격려 메시지.

### `POST /api/roadmap/learning` (추천학습 — 기술별 구체적 학습 To-Do 생성, 2026-10 추가)

위 로드맵(`roadmap` 테이블)이 "무엇이 부족한지"를 뽑는다면, 이건 그 각 기술을 "어떻게" 공부하면
좋을지 Gemini가 구체적인 할 일을 만든다(`category: "tech"`). **강의 계획서 형태(2026-10
추가)** — 기술마다 "학습"(핵심 개념) → "실습"(손 연습) → "미니 프로젝트"(결과물) 2~3단계
(`stage` 필드)로 나뉘고, 각 단계 안에 1~3개씩 할 일이 들어간다 — **먼저 `POST /api/roadmap`을
한 번 돌려서 `roadmap`에 부족한 기술이 있어야** 의미가 있다(여기서 갭 분석을 다시 하지 않음).
결과는 `learning_todo` 테이블((user_id, job_id) 여러 행)에 저장되고, 다시 생성하면 이전
것은 삭제 후 교체. 조회/완료 토글은 `roadmap`과 같은 패턴으로 프론트가 Supabase를 직접
호출(RLS로 본인 것만).

**자격증/프로젝트 추천(`category: "certificate"`/`"project"`, 2026-10 추가)**: 부족한 기술
할 일과 별도로, `acceptedprofile`(이 회사/직무가 중시하는 가치, 비교분석이 이미 합성해둔 걸
재사용 — 없으면 이 호출에서 새로 합성)을 근거로 도움이 될 만한 자격증/프로젝트 아이디어를
각 1~3개씩 질적으로 제안한다(`techId`/`techName`은 빈 값). `jobtech` 같은 공고↔자격증 구조화
데이터가 없어서 "개수가 몇 개 필요하다" 같은 수치는 절대 말하지 않음(CLAUDE.md 6번 항목
원칙) — "도움이 될 수 있다" 수준의 제안만.

요청: `{ "job_id": 12227 }`
응답:
```json
{ "todos": [
  { "id": 5, "techId": 17, "techName": "GitHub", "category": "tech", "stage": "학습", "content": "(1일) GitHub 기본 개념과 저장소 구조 이해하기", "stepOrder": 1, "isCompleted": false },
  { "id": 6, "techId": 17, "techName": "GitHub", "category": "tech", "stage": "실습", "content": "(1일) 간단한 저장소를 만들어 커밋/푸시 연습하기", "stepOrder": 2, "isCompleted": false },
  { "id": 7, "techId": 17, "techName": "GitHub", "category": "tech", "stage": "미니 프로젝트", "content": "(2일) GitHub Actions로 간단한 CI 파이프라인 만들어보기", "stepOrder": 3, "isCompleted": false },
  { "id": 8, "techId": null, "techName": "", "category": "certificate", "stage": null, "content": "정보처리기사 — 기초 체계를 보여주는 데 도움될 수 있어요", "stepOrder": 4, "isCompleted": false }
] }
```
부족한 기술도 없고 회사 분석 근거도 없으면 `todos: []`, Gemini 호출 없이 바로 반환.
`stage`는 `category: "tech"`일 때만 채워지고(`certificate`/`project`는 항상 `null`), 예전에
생성된 행은 이 필드 추가 전이라 `null`일 수 있다 — 프론트는 그 경우 평평한 체크리스트로
보여준다(하위 호환).

### 스트리밍 버전 `POST /api/roadmap/stream`, `POST /api/roadmap/learning/stream` (2026-10-24)

요청은 각각 `/api/roadmap`, `/api/roadmap/learning`과 같고, 응답 본문이 **NDJSON**(`application/x-ndjson`, 한 줄에
JSON 이벤트 하나)으로 만들어지는 대로 흘러온다. 화면(`Compare.jsx`, `RecommendedLearning.jsx`)은 이쪽을 쓰고, 기존
한 번에 받는 API는 테스트·측정 스크립트용으로 그대로 둔다. 화면 쪽 읽기는 `frontend/src/ndjsonStream.js`.
- 비교분석: `{"type":"steps", "steps", "hasRequirements", "resumeId", "missingInResume"}`(체크리스트, Gemini 없이 바로)
  → `{"type":"text","delta"}`(설명 조각, 여러 번) → `{"type":"done","explanation"}`. 입력이 지난번과 같으면 steps 다음 바로 done.
- 추천학습: `{"type":"tech","techName","stages"}`(기술 하나 완성될 때마다) / `{"type":"suggestions","certificates","projects"}`
  → `{"type":"done","todos"}`(DB 저장 후 최종 목록, 완료 체크용 id 포함). 스트리밍 중 항목은 저장 전이라 체크 불가.
- 스트림 시작 전 실패(로그인 등)는 HTTP 상태 코드로, 시작 후 실패는 `{"type":"error","detail"}` 줄로 알린다.

### `POST /api/roadmap/lesson` (학습 상세보기 — 차시 수업 노트, 2026-11-16)

요청 `{"todoId": 123, "force": false}`(로그인 토큰 필요). `learning_todo` 한 행(공부 계획·추천학습 할 일 모두)의 수업 노트를 돌려준다 —
저장된 노트(`learning_todo.guide`, docs/supabase_schema.sql 31번)가 있으면 Gemini 없이 그대로, 없거나 `force`면 새로 만들어 저장.
응답 `{"guide": {...}, "cached": bool, "saved": bool}` — `saved: false`면 31번 칸이 없어 저장 못 함(다음에 또 만듦).
`guide`: `summary`, `objectives[]`, `connection`, `timeline[{minutes, activity}]`(합 = 그 할 일의 캘린더 공부 시간),
`steps[{title, how, example, verify}]`, `concepts[{term, explain}]`, `selfCheck[{question, hint}]`, `deliverable`, `doneWhen[]`,
`pitfalls[{problem, fix}]`, `extension`, `next`, `keywords[]`, `project`(프로젝트·과제 단계만 — `title, goal, features[], architecture,
structure, milestones[], readme[], pitch`, 아니면 null), `resource`(검증된 공식 문서 링크, 모델이 쓴 URL은 지움), `minutes`, `createdAt`.
남의 할 일이면 404, Gemini 실패 502, 한도 429(+`quota`).

### `POST /api/parse-pdf` (이력서 PDF 분석)

PDF에서 텍스트를 뽑아(PyMuPDF) Gemini가 구조화된 JSON으로 변환한다. **DB에 저장하지 않고 구조화된
결과만 반환** — 실제 저장은 사용자가 Resume 편집 화면에서 확인/수정 후 기존 저장(`PUT
/resume/{id}`)으로 한다.

요청: raw PDF 바이너리 바디 + `Content-Type: application/pdf`
응답: Resume API와 동일한 `personal`/`education`/`career`/`project`/`license`/`skills` 모양(단,
`personal`은 `{name, birth, phone, address}` 플랫 객체).

텍스트 레이어가 거의 없으면(스캔본 이미지 PDF) `422`로 명확히 거부 — PaddleOCR은 모델이 커서
Vercel 서버리스 용량 제한에 안 맞아 이번 버전엔 안 넣음(CLAUDE.md 2번 항목 "이력서 파싱" 참고).

### `POST /api/match` / `GET /api/match/top` (적합도 계산)

CLAUDE.md 6번 항목의 원래 가중합 공식은 `acceptedprofile`(합격자소서)과의 비교를 전제로 하는데
그 테이블이 0건이라 계산 불가 — 실제 있는 데이터만으로 공식을 재설계했다(CLAUDE.md 6번 "Match
API 재설계" 박스 참고):
```
total_score = tech_score×0.50 + relevance_score×0.35 + career_score×0.15
```
`relevance_score`는 "합격자소서와의 유사도" 대신 "공고 자체 description과의 유사도"(Gemini
`gemini-embedding-001` 임베딩, 1024차원), `career_score`는 공고 요구 경력 vs 이력서 경력 합산
연차. `cert_score`는 뺐음(대체 신호 없음).

`POST /api/match` 요청: `{ "category"?, "address"?, "keyword"?, "limit"? }`(기본 30, 최대 30 —
공고마다 임베딩이 필요해서 너무 크면 느림). 필터를 하나도 안 주면 내 보유 기술(`usertech`)이
겹치는 공고를 겹치는 개수 순으로 먼저 후보로 뽑는다. 임베딩은 한 번에 묶어서 보내고 공고
본문은 앞 1000자만 쓰며, Gemini 한도(429)에 걸리면 `relevanceScore`만 중립값 0.5로 두고 계속
계산한다. 응답: 점수 순 정렬된 배열, `matchresult` 테이블에 저장(재계산 시 이전 결과 교체).
`GET /api/match/top?size=`는 저장된 결과를 재계산 없이 조회만.
```json
[{ "job_id": 16, "title": "...", "companyName": "...", "url": "...", "techNames": ["Java", "Python"],
   "matchedTechNames": ["Java"], "techScore": 0.5, "relevanceScore": 0.6, "careerScore": 0.8,
   "totalScore": 0.58 }]
```
`matchedTechNames`는 공고 요구 기술 중 내 보유 기술과 겹치는 것 — 화면엔 점수 대신 이걸
보여준다. **사용처**: `Compare.jsx`(비교분석) 목록 화면의 "내 스펙에 맞는 추천 공고" — 들어올 때
`GET /api/match/top`, "추천 공고 찾기/다시 찾기" 버튼으로 `POST /api/match`.
점수는 API 응답엔 있지만 **화면에 숫자로 노출하지 않는다**(CLAUDE.md 6번 결정 유지) — 공고
정렬 순서를 정하는 내부 지표로만 쓸 것.

---

## 아직 안 만든 것

| | 막힌 이유 |
|---|---|
| `GET /chat/history` | 애초에 API가 필요 없음 — 채팅 기록은 프론트가 Supabase `chat_session`/`chat_message`를 직접 읽음(RLS로 본인 것만) |
| `PATCH /user/email`, `PATCH /user/password` | 설계상 제외(위 User API 항목 참고) |
| 이력서 PDF 스캔본(이미지) OCR | PaddleOCR이 Vercel 서버리스 용량 제한에 안 맞아 보류 |

---

## 실제 동작 검증 방식

전부 실제 테스트 Supabase 계정(service_role 키로 즉석 생성 → 로그인해서 진짜 JWT 발급 → 호출 →
테스트 끝나고 계정/데이터 삭제)으로 검증했고, 무인증 요청은 전부 `401`을 반환하는 것까지 확인했다.
