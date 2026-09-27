# Future Drive — 프로젝트 컨텍스트

이 문서는 Claude Code(VS Code 확장/CLI)가 이 저장소에서 작업할 때 자동으로 읽는 프로젝트 컨텍스트입니다.
발표자료(PPT), ERD, Notion API 명세서, 그리고 개발 중 논의된 설계 결정사항을 반영합니다.

> **이미지 자료 안내**: 이 파일은 자동으로 읽히지만, 아래 이미지 파일들은 자동으로 보이지 않습니다.
> 화면 UI를 실제로 구현/수정할 때는 채팅에서 `@docs/ui-mockups/06_main-page.png` 처럼 필요한 파일을
> 직접 언급해서 보여줘야 합니다.
> - `docs/erd.png` — ERD 다이어그램
> - `docs/ui-mockups/00_storyboard.png` — 화면 흐름도
> - `docs/ui-mockups/01_login.png` ~ `16_ai-chatbot-matching.png` — 16개 화면 목업 (파일명에 화면 번호·이름 포함)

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

## 2. 기술 스택

| 영역 | 계획 | 실제(현재) | 비고 |
|---|---|---|---|
| 프론트엔드 | React | React + Vite | 구현 진행 중 |
| 백엔드 | Spring Boot (Java) | 미착수 | Auth/User/Resume/Job/Match/Chat/Roadmap API 담당 |
| AI 서버 | Python (FastAPI) | 미착수 | 매칭 알고리즘, AI 챗봇 담당 |
| DB | PostgreSQL(Supabase) + pgvector | 동일 | 14개 테이블 설계 완료 |
| AI/LLM | (미정, OpenAI 검토) | **Google Gemini (gemini-3.1-flash-lite)** | 비용 효율(무료 티어 有) + 이미 PoC 검증됨. preview 모델이므로 최종 제출 전 정식(GA) 버전 확인 필요 |
| 크롤링 | Selenium + BeautifulSoup (HTML 파싱) | **Playwright(스크린샷) + PaddleOCR(한국어 OCR)** | 대부분의 채용공고가 이미지로만 되어 있어 HTML 파싱이 불가능해 방식 변경 |
| 이력서 파싱 | PyMuPDF / Tesseract OCR | PyMuPDF + **PaddleOCR** | Tesseract에서 PaddleOCR로 변경 |
| 인증 | (미정) | **Supabase Auth (이메일 로그인, 8자리 인증번호(OTP) 기반 인증/재설정)** | 최종 변경 (2026-09) — 아래 5번 항목 참고. 실제 구현은 링크 클릭이 아니라 앱 내 인증번호 입력 방식 |

## 3. DB 스키마 (14개 테이블) — Supabase Auth 연동 구조로 전면 개편 (2026-09)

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
- `resume` — 이력서 원본 및 AI 파싱 결과(JSONB). `user_id`는 uuid.
- `project` — 프로젝트 경험 (embedding vector(1024)). `user_id`는 uuid.
- `certificate` / `usercertificate` — 자격증 정보 및 사용자↔자격증 중간 테이블 (M:N). `usercertificate.user_id`는 uuid.
- `techstack` / `usertech` — 기술 스택 및 사용자↔기술스택 중간 테이블 (M:N). `usertech.user_id`는 uuid.
- `company` — 회사 정보
- `job` — 채용공고
- `jobtech` — 공고↔기술스택 중간 테이블 (M:N)
- `acceptedprofile` — 합격자 자소서 (embedding vector(1024), job_id로 Job에 직접 연결)
- `matchresult` — 매칭 결과/점수 (tech_score, project_score, cert_score, edu_score, total_score, reason). `user_id`는 uuid.
- `roadmap` — 단계별 학습 로드맵 (user_id, job_id, tech_id 3개 FK, step_order, is_completed). `user_id`는 uuid.

**관계 요약**:
- 1:N — University→User, Company→Job, User→Resume/Project, Job→AcceptedProfile, User/Job→MatchResult, User/Job/TechStack→RoadMap
- N:M(중간테이블 경유) — User↔Certificate(UserCertificate), User↔TechStack(UserTech), Job↔TechStack(JobTech)
- **auth.users(Supabase) → public.user**: 1:1, `user.id = auth.users.id`. 트리거로 자동 생성/동기화 (5번 항목 참고).

ERD 다이어그램 이미지는 `docs/erd.png` 참고 (첨부, 구버전 — 재작성 필요).

## 4. API 명세 (7그룹 27개 — Notion 보드 기준)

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

**Match API (2)**: `POST /match`(적합도 TOP N 조회), `GET /match/top?size={size}`(적합도 계산)
> ⚠️ 알려진 이슈: 이름과 라우트가 서로 뒤바뀐 것으로 확인됨. `POST /match`가 "계산", `GET /match/top`이 "TOP N 조회"가 되도록 이름 정정 필요.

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
    (Supabase 프로젝트의 JWT 시크릿/JWKS로 서명 검증). — 이 부분은 아직 미착수.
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
> 사용자에게 보여주는 결과물이다. (예외: 로드맵/To-Do 완료율 같은 **실제 집계값**(예: "완료율
> 75%")은 예측이 아니라 사실이라 그대로 보여줘도 된다 — Dashboard의 "예상 달성률" 도넛차트가 그
> 사례이고, 이건 그대로 유지.)

**1단계 — 조건 필터링**: OpenAI/Gemini로 자연어 질문에서 조건 추출 → DB 필터링
- AI 챗봇에 자연어로 질문 → `category`(직무), `address`(거주지 인접순), `salary`(연봉)를 최소조건으로 필터링,
  나머지는 `keyword`로 처리. 경력(`experience`)은 필터링 단계에서만 사용하고 점수화하지 않음.

**2단계 — 적합도 계산** (가중합):
```
total_score = tech_score×0.50 + project_score×0.30 + cert_score×0.10 + edu_score×0.10
```
- `tech_score`: JobTech vs UserTech 키워드 정확 매칭
- `project_score`: BM25×0.4 + SentenceTransformer 임베딩 유사도×0.6 (사용자 프로젝트 설명 vs 합격자소서 프로젝트 내용)
- `cert_score`: 카테고리 매칭 + NLP 유사도
- `edu_score`: 학력·전공 키워드 매칭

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
- 이 흐름 전체는 Spring Boot/FastAPI 매칭 파이프라인이 있어야 동작한다 — 아직 미착수.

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
├── frontend/            # React + Vite
│   └── src/
│       ├── supabaseClient.js   # Supabase 클라이언트 초기화 (.env 필요, frontend/.env.example 참고)
│       ├── App.jsx              # 세션 상태(undefined/null/객체) 기반 라우팅
│       ├── components/icons.jsx
│       └── pages/ (Login, Signup, FindPassword, Dashboard, MyPage, Resume)
```

**동작 확인됨**: capture → OCR → Gemini 분석 파이프라인 end-to-end로 실제 채용공고(웹젠 예시)에 대해 검증됨.

**프론트엔드 진행 상황 (2026-09, Supabase Auth 실제 연동 완료 — 알려진 이슈)**:
- 로그인/회원가입/비밀번호 찾기·변경은 Supabase Auth로 **실제 동작**함 (더 이상 TODO 아님):
  `Login.jsx`(이메일+비밀번호), `Signup.jsx`(OTP 인증 후 가입 + `user` 테이블에 이름/생년월일 저장),
  `FindPassword.jsx`(OTP 인증 후 비밀번호 재설정, 로그인 상태에서의 "비밀번호 변경"도 동일 화면 재사용).
- MyPage: 프로필 사진(Supabase Storage 업로드)·이름·생년월일 변경 전부 실제 DB 연동됨(생년월일은
  2026-09에 수정 — 기존엔 로컬 state만 바뀌고 저장 안 되는 버그가 있었음). **이메일은 표시만 하고
  변경 불가**(로그인 식별자라 API도 아직 없음).
- Dashboard: `user` 테이블에서 프로필을 불러와 사이드바에 이름/이메일/아바타 표시, 로그아웃 연동됨.
  자기소개(bio)도 2026-09에 DB 연동 완료 — `user.bio` 컬럼을 추가하고(`docs/supabase_schema.sql` 7번
  항목) 저장/불러오기를 실제 연동함.
- 여전히 TODO인 것: 이력서 업로드(`Resume.jsx`/`MyPage.jsx`의 `handleUpload`는 `console.log`만 함),
  AI 챗봇 응답(`Dashboard.jsx`의 `handleAsk`는 입력을 그대로 되돌려주는 임시 응답).
- 라우팅 라이브러리 없음 — `App.jsx`가 세션 유무로 Login/Signup/FindPassword/Dashboard를 state로 전환,
  `Dashboard.jsx` 내부는 `view` state 하나로 mypage만 전환. 화면이 늘어나면(로드맵 등) react-router-dom
  도입 권장.
- "취업 로드맵" 메뉴는 아직 화면이 없어 클릭해도 반응 없음 (의도된 placeholder).

**미착수**: Spring Boot 백엔드(Supabase JWT 검증 포함), FastAPI AI 서버, 크롤링 자동화(현재는 URL 1개씩
수동 입력하는 PoC 수준). DB(Supabase)는 Auth·프로필(user)·Storage(avatars) 연동까지는 완료.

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
- Match API 이름/라우트 스왑 (4번 항목 참고)
- 로그인 5회 실패 시 30분 잠금 로직 — 원래는 자체 인증 기준으로 설계된 항목인데, Supabase Auth로
  전환하면서 로그인 시도 제한을 Supabase가 자체적으로 처리함. 앱 차원의 별도 잠금 로직을 유지할지,
  Supabase 기본 정책에 맡길지 팀 논의 필요 (미결정).
- `docs/erd.png`, `docs/ui-mockups/01_login.png`·`02_find-id.png` 등 발표 당시 이미지 자료는
  구버전(아이디 방식 기준)이라 실제 구현과 다름 — 재작성 전까지는 참고용으로만 사용.
