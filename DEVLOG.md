# DEVLOG — Claude Code 작업 기록

Claude Code로 작업한 요청(질문)·답변·수정 내용·시간을 시간순으로 남기는 기록.
작성 규칙은 `CLAUDE.md` 0번 항목 참고. 새 항목은 **맨 아래에 추가**한다.

> ℹ️ 2026-10-13 이전 작업은 이 파일이 생기기 전이라 기록이 없다(그 시기 내용은 `CLAUDE.md`
> 8·10번 항목과 git 기록 참고). 2026-10-13 첫 4개 항목의 시각은 대화 중에 따로 기록해둔 게
> 아니라, 수정한 파일의 저장 시각(LastWriteTime)으로 나중에 역산한 값이라 대략적이다.

---

## 2026-10-13 10:20경~10:31 — 모바일 전용 UI 추가

**질문**
> 지금 이 프로젝트는, 모바일로 접속했을때 UI가 매우 이상하게 나와. 그래서 모바일용 UI를 만들어야할 것
> 같아. 내가 보낸 다른 프로젝트의 사진을 보면 저렇게 모바일용 UI가 잘 나오잖아, 저렇게 수정하고싶어.
> PC에서도 웹 사이트의 사이즈를 조정하면 모바일처럼 화면이 나오게 수정하고싶어.
> 왼쪽에 "개인 캘린더" 대신 "메뉴", 중간에 "공유 캘린더" 대신 "챗봇", 맨 오른쪽에는 "요약" 페이지로
> 만들고싶어. 원래 만든 프론트엔드 웹 사이트 홈페이지에 있는 기능들을 그대로 이식하고싶어.
> (다른 프로젝트의 하단 탭바 캘린더 앱 스크린샷 첨부)

**답변 요약**
- 원인: 3단 그리드를 `useFitScale`(zoom)로 통째로 축소만 해서, 폰(약 390px)에선 60% 배율로 줄어 글자가
  작고 깨져 보였음.
- 768px 이하(PC에서 창을 줄여도 동일)에선 `.dashboard` 대신 모바일 셸(`.m-shell`)을 그리도록 변경.
  하단 탭바 "메뉴 / 챗봇 / 요약" = 데스크톱 왼쪽 패널 / 가운데 채팅 / 오른쪽 패널. 기능은 새로 안 만들고
  데스크톱과 같은 JSX 조각을 재사용.
- 세 탭은 언마운트하지 않고 `hidden`으로 숨겨서, 탭을 오가도 이력서 편집 중인 내용 등이 유지됨.
- 모바일 대응: hover로 펼치던 하위 메뉴는 항상 펼침, 채팅 기록은 챗봇 탭 헤더 버튼 → 하단 시트,
  하위 화면에선 헤더에 "‹ 메뉴" 버튼(마이페이지는 원래 뒤로 버튼이 없어서), 메뉴 탭 재탭 시 메뉴 목록으로,
  "간단 요약"(원래 빈 placeholder)은 모바일에서 요약 탭으로 이동, 우하단 챗봇 FAB는 탭바와 겹쳐서 모바일에서 숨김.
- 검증: `vite build` 성공. 로그인이 필요하고 브라우저 도구가 없어 실제 화면은 확인 못 함(사용자 확인 필요).

**수정 내용**
- 신규 `frontend/src/useIsMobile.js` — `(max-width: 768px)` matchMedia 훅
- `frontend/src/useFitScale.js` — 모바일 폭에선 배율 1(축소 안 함)
- `frontend/src/pages/Dashboard.jsx` — 레이아웃을 조각(menuList/chatHistory/sidebarFooter/pageView/homeView/summary)으로
  분리, 모바일 셸·탭바·채팅기록 시트·`goTo`/`handleTabClick` 추가, 탭 아이콘 추가
- `frontend/src/pages/Dashboard.css` — `.m-shell` 이하 모바일 레이아웃 스타일
- `MyPage.css`, `Resume.css`, `ResumeList.css`, `SpecPool.css`, `Calendar.css`, `AdminJobs.css`, `Roadmap.css`,
  `Login.css`, `Signup.css` — `@media (max-width: 768px)` 여백/폭 조정
- `frontend/index.html` — viewport에 `viewport-fit=cover`(노치/홈바 safe-area 대응)
- `CLAUDE.md` 8번 항목에 모바일 레이아웃 설명 추가

---

## 2026-10-13 10:31~11:06 사이(정확한 시각 미상) — 탭 순서 변경(메뉴 ↔ 요약)

**질문**
> 메뉴와 요약의 위치를 바꾸고싶어. 될까?

**답변 요약**
- 탭 정의 배열 순서만 바꿔서 왼쪽부터 "요약 / 챗봇 / 메뉴"로 변경. 기능 변화 없음.

**수정 내용**
- `frontend/src/pages/Dashboard.jsx` — `MOBILE_TABS` 순서 변경
- `CLAUDE.md` — 탭 순서 설명 수정

---

## 2026-10-13 11:06경 — 모바일 하단 맨 왼쪽에 "캘린더" 탭 추가

**질문**
> 모바일 UI에서 하단 제일 왼쪽에 캘린더 메뉴를 넣고싶어. 그러면 편할거같아. 오른쪽 "메뉴"에서
> To-Do LIST에서 캘린더 빼지 말고 그냥 추가해줘.

**답변 요약**
- 탭바가 왼쪽부터 "캘린더 / 요약 / 챗봇 / 메뉴"가 됨. 메뉴 > TO-DO LIST > 캘린더 항목은 그대로 유지.
- 캘린더 탭 안의 "뒤로"는 챗봇 탭으로 이동.
- 참고: 캘린더 탭과 메뉴 안 캘린더는 별도 인스턴스라 보고 있는 달이 따로 움직임. 지금은 일정이 코드에
  고정값이라 문제없지만, 나중에 일정 DB 저장을 붙이면 두 화면이 어긋나지 않는지 확인 필요.
- 검증: `vite build` 성공.

**수정 내용**
- `frontend/src/pages/Dashboard.jsx` — `MOBILE_TABS` 맨 앞에 캘린더 탭, 캘린더 pane, `CalendarIcon` 추가
- `CLAUDE.md` — 모바일 레이아웃 설명에 캘린더 탭 추가

---

## 2026-10-13 11:10경 — "내 정보" 그룹 클릭 비활성화 + 하위 "정보 수정" 추가

**질문**
> 메뉴에서 내 정보를 누르면 정보수정 페이지를 들어가잖아, "내 정보"를 누르는거 말고 하위 메뉴에
> "정보 수정" 페이지를 만들고 그걸 눌러야 수정하는 페이지로 이동하게 해줘. "내 정보"는 눌러도 반응이 없게.

**답변 요약**
- "내 정보" 그룹 제목에서 화면 연결을 빼서 눌러도 반응 없음. 하위 메뉴 맨 위에 "정보 수정"(→ 마이페이지) 추가.
  하위 메뉴: 정보 수정 / 경력 수정 / 이력서 업로드 / 간단 요약. 메뉴 정의를 공유해서 데스크톱·모바일 둘 다 적용.
- 하위 항목이 4개가 돼서 데스크톱 펼침 애니메이션 순차 지연을 4번째 항목까지 확장.
- 참고: "이력서 업로드"도 마이페이지 안에서 열려서, 그때도 "정보 수정"이 활성 표시됨.
- 검증: `vite build` 성공.

**수정 내용**
- `frontend/src/pages/Dashboard.jsx` — `MENU`의 "내 정보" 그룹에서 `view` 제거, `{ label: '정보 수정', view: 'mypage' }` 추가
- `frontend/src/pages/Dashboard.css` — `.menu-sub li:nth-child(4)` transition-delay 추가

---

## 2026-10-13 11:12 — DEVLOG.md 기록 규칙 추가

**질문**
> 아 그리고, 지금까지 대화한걸 포함해서, DEVLOG.md 파일을 만들어서 클로드코드로 작업한 모든 질문과
> 답변, 수정 내용 및 시간을 기록하도록 CLAUDE.md 파일에 규칙을 추가해줘. 그리고 지금까지 대화한것도
> 물론 추가해줘.

**답변 요약**
- 이 `DEVLOG.md`를 새로 만들고, 오늘 대화(위 4개 항목 + 이 항목)를 소급 기록.
- `CLAUDE.md` 맨 위에 "0. 작업 기록(DEVLOG.md) 규칙" 추가 — 이후 모든 Claude Code 작업마다 이 파일에
  항목을 남기도록 함.
- 과거 항목 시각은 파일 저장 시각으로 역산한 대략값(위 안내 참고). 이후 항목부터는 작업 시점에 실제 시각을 기록.

**수정 내용**
- 신규 `DEVLOG.md`
- `CLAUDE.md` — 0번 항목(작업 기록 규칙) 추가

---

## 2026-10-13 11:15 — 탭바 "메뉴"를 누르면 항상 메뉴 목록부터 보이게

**질문**
> 메뉴에서, "정보 수정"이라던가 다른 어떤 메뉴를 들어가고, 하단에 있는 [요약, 캘린더, 챗봇]을 들어갔다가
> 다시 "맨 오른쪽의 메뉴"를 누르면 메뉴가 나오는 것이 아닌 아까 들어갔던 페이지가 나오는데, 그냥 메뉴가
> 나오게 바꿔줘.

**답변 요약**
- 원래는 다른 탭에 다녀와도 메뉴 탭에서 보던 하위 화면을 유지하도록(편집 중 내용 보존 목적) 만들었었는데,
  탭바의 "메뉴"를 누르면 언제나 메뉴 목록(view='home')부터 보여주도록 변경.
- 요약 탭의 "경력 수정에서 추가해보세요" 버튼, 목표기업 선택처럼 특정 화면으로 바로 보내는 동작은
  탭바가 아니라 `goTo`를 거쳐서 기존대로 그 화면이 바로 열림.
- 트레이드오프: 하위 화면(이력서 편집 등)에서 저장 안 한 내용은 다른 탭에 다녀오면 사라짐.
- 검증: `vite build` 성공. 실제 화면은 확인 못 함.

**수정 내용**
- `frontend/src/pages/Dashboard.jsx` — `handleTabClick`에서 메뉴 탭을 누르면 무조건 `onViewChange('home')`, 관련 주석 정리
- `CLAUDE.md` 8번 항목 — 모바일 탭 동작 설명 갱신

---

## 2026-10-13 11:21 — 캘린더: 날짜별 24시간 모달 + 일정 추가/삭제 (DB 저장)

**질문**
> 이제 캘린더를 다듬을거야. 다음과 같은 기능들을 추가해줘.
> 1. 캘린더에서 해당하는 날짜를 누르면 그날의 일정이 24시간 형태로 나열된 모달 창이 나타난다.
> 2. 그 모달 창에서 일정을 추가할 수 있게 버튼이 생긴다. 일정은 시간을 설정할 수 있고, 일정에 해당하는
>    간단한 요약도 작성해서 추가할 수 있다.
> 3. 물론 일정 삭제도 가능하다.

**답변 요약**
- 일정이 코드 고정값(`EVENTS`)이라 추가/삭제를 저장할 곳이 없어서, Supabase에 `calendar_event` 테이블을
  새로 설계(본인 것만 RLS, `learning_todo`와 같은 패턴). 프로젝트에 DB 직접 접속 정보가 없어 테이블 생성은
  **사용자가 Supabase SQL Editor에서 `docs/supabase_schema.sql` 20번 항목을 실행해야 함** — 확인 결과
  아직 테이블 없음(404). 실행 전에는 캘린더 상단에 "일정을 불러오지 못했어요" 오류가 보임.
- 날짜 클릭 → 모달: 00:00~23:00 한 시간 단위 행, 일정은 시작 시각이 속한 행에 표시(제목/시간/요약/삭제 ×).
  열 때 첫 일정(없으면 오늘은 현재 시각, 다른 날은 08시) 근처로 자동 스크롤. Esc/바깥 클릭/× 로 닫힘.
- 추가: 헤더 "+ 일정 추가" 또는 빈 시간칸 "+" 클릭(그 시각으로 미리 채움). 시작(필수)/종료(선택)/
  일정 이름(필수)/간단한 요약(선택). 종료가 시작보다 앞이면 막음(DB check 제약도 있음).
- 삭제: 확인창 후 삭제.
- 모바일에서 캘린더가 "캘린더 탭"과 "메뉴 > 캘린더" 두 군데 떠 있을 수 있어서, 추가/삭제 시
  window 이벤트로 알려 양쪽 모두 다시 불러오게 함(이전 항목에서 남겨둔 주의점 해결).
- 모바일에선 모달이 아래에서 올라오는 시트 형태, 입력창 16px(iOS 확대 방지).
- 날짜 아래 상세 패널은 유지하고 요약 표시 + "24시간 보기 · 일정 추가" 버튼 추가.
- 테이블 존재 여부 확인 중, PowerShell 기본 User-Agent("Mozilla…") 때문에 Supabase가 브라우저로 오인해
  "secret key를 삭제하라"는 경고와 함께 401을 줬음 — 키가 브라우저/외부에 노출된 건 아님(본인 Supabase에만 요청).
  User-Agent를 바꿔 재요청해서 404(테이블 없음) 확인.
- 검증: `vite build` 성공. 테이블이 없어 실제 추가/삭제 동작은 확인 못 함.

**수정 내용**
- `docs/supabase_schema.sql` — 20번 항목 `calendar_event` 테이블/인덱스/RLS 추가
- `frontend/src/pages/Calendar.jsx` — 고정값 EVENTS 제거, Supabase 조회, `DayModal`(24시간 타임라인/추가 폼/삭제) 추가, `profile` prop
- `frontend/src/pages/Calendar.css` — 모달·타임라인·폼 스타일, 모바일 시트 스타일
- `frontend/src/pages/Dashboard.jsx` — 두 Calendar에 `profile` 전달
- `CLAUDE.md` — 3번 항목에 `calendar_event`, 8번 항목 캘린더 연동 메모 갱신

---

## 2026-10-13 11:25 — 캘린더 "Could not find the table 'public.calendar_event'" 오류

**질문**
> 일정을 불러오지 못했어요: Could not find the table 'public.calendar_event' in the schema cache
> 이런 오류가 떠.

**답변 요약**
- Supabase에 직접 다시 조회해보니 여전히 404 — 코드 문제가 아니라 `calendar_event` 테이블이 아직 DB에 없는 상태.
  `docs/supabase_schema.sql` 20번 항목 SQL을 SQL Editor에서 실행해야 함을 안내.
- 이미 실행했는데도 이 오류라면 확인할 것: ① 실행 결과가 "Success"였는지(에러로 중간에 멈추지 않았는지),
  ② 앱이 연결된 것과 같은 Supabase 프로젝트에서 실행했는지, ③ 스키마 캐시 갱신 `notify pgrst, 'reload schema';`.
- 검증: REST 조회로 테이블 부재(404) 확인. 코드 수정 없음.

**수정 내용**
- 없음

---

## 2026-10-13 11:29 — 커밋 (캘린더 일정 기능 + 모바일 탭바/메뉴 개선)

**질문**
> 커밋해주고 Description에 설명도 써줘.

**답변 요약**
- 직전 커밋(`0ab6bf9 배포용`) 이후 변경분을 커밋 `6808be5` "캘린더 일정 추가/삭제(24시간 모달) + 모바일 탭바/메뉴 개선"으로 묶음.
  본문(Description)에 캘린더 / 모바일 탭바·메뉴 / 문서 변경을 항목별로 정리하고, calendar_event SQL을 Supabase에서
  실행해야 동작한다는 주의사항도 적음.
- `DEVLOG.md`는 `.gitignore`(`devlog.md` 항목)에 들어 있어서 커밋에 포함하지 않음.
- push는 하지 않음.

**수정 내용**
- 커밋만 (CLAUDE.md, docs/supabase_schema.sql, Calendar.jsx/.css, Dashboard.jsx/.css)

---

## 2026-10-13 11:30 — DEVLOG.md를 저장소에 포함 + 커밋/푸시

**질문**
> gitignore에서 devlog.md를 뺐어. 다시 커밋하고 푸시도 해주라.

**답변 요약**
- 사용자가 `.gitignore`에서 `devlog.md` 줄(중복 2줄)을 삭제 → `DEVLOG.md`가 추적 대상이 됨.
- `.gitignore` 변경 + `DEVLOG.md`를 커밋.
- push는 실패: Claude Code가 쓰는 git(GitHub Desktop 내장)에 GitHub 로그인 정보가 없어서
  ("could not read Username… terminal prompts disabled"). GitHub 로그인은 GitHub Desktop 앱 안에만 저장돼
  있음 → 사용자가 GitHub Desktop에서 "Push origin"으로 push하도록 안내 (`6808be5`, 이 커밋 2개 대기 중).

**수정 내용**
- `DEVLOG.md` 신규 커밋, `.gitignore`(사용자 수정분) 커밋

---

## 2026-10-14 18:07 — 졸업작품 평가 관점에서 부족한 점 진단

**질문**
> 이걸 졸업작품으로 쓸 건데, 좋은 성적을 받기에는 너가 보기엔 무엇이 부족해보여?

**답변 요약**
- 저장소 직접 확인 결과 근거로 우선순위별 진단:
  1. Spring Boot 백엔드가 실제 앱에서 안 쓰임 — `frontend/src`의 fetch는 전부 `/api/*`(FastAPI)뿐,
     CRUD는 Supabase 직접 호출. 백엔드도 "배포 미정". 심사 때 "백엔드 역할이 뭐냐"에 답하기 어려움.
  2. 작품명의 핵심인 "직무 추천(매칭)"이 화면에 안 붙어 있음 — `/api/match`를 호출하는 프론트 코드 없음.
  3. 정량적 평가/검증 부재 — 테스트 코드 0개(`backend/src/test` 없음), AI 결과물 품질 평가·사용자 평가 없음.
  4. 차별점 서사 재정비 필요 — "합격자소서 기반"은 실제로 공고 기반 합성으로 바뀜, To-Do→캘린더 연동 미완.
  5. 시연 리스크 — 비교분석 진입마다 Gemini 재호출(수십 초), 뒤로가기 문제, preview 모델.
  6. 저장소 정리 — README 없음, 루트에 `test.py`(실제론 크롤러)/`gg.txt`/`results.txt` 등 잔여 파일, ERD 구버전.
- 검증: 파일 구조/grep으로 확인. git이 PATH에 없어 커밋 수·기여자 통계는 못 봄. 앱 실행은 안 함.

**수정 내용**
- 없음 (DEVLOG.md 항목 추가만)

---

## 2026-10-14 18:10 — match.py 내용 설명

**질문**
> match.py 파일은 무슨 내용이야?

**답변 요약**
- `frontend/api/match.py` = 적합도 계산 API(FastAPI). `total = tech×0.50 + relevance×0.35 + career×0.15`.
  `POST /api/match`가 후보 공고를 점수화해 `matchresult`에 저장, `GET /api/match/top`이 저장된 결과 조회.
- 코드 읽으며 발견한 약점(수정은 안 함): ① 후보가 필터 후 "최신 공고 최대 30건"뿐이라 12,061건 전체에서
  추천하는 게 아님, ② 호출마다 공고 30건 description을 매번 임베딩(캐싱 없음, 공고당 DB 쿼리 1번 추가) →
  느림, ③ 이력서 부분집합(`resume_usertech`)이 아니라 마스터 풀 전체 기준 — roadmap.py와 불일치,
  ④ jobtech 없는 공고에 중립값 0.5를 줘서 기술이 일부 맞는 공고보다 위로 갈 수 있음, ⑤ `matchresult`의
  `project_score`/`edu_score` 컬럼을 다른 의미로 재사용, ⑥ docstring의 "acceptedprofile 0건"은 현재 사실과 다름,
  ⑦ 경력 계산이 연 단위 + 현재연도 2026 하드코딩. 프론트에서 호출하는 곳은 여전히 없음.
- 검증: 코드 읽기만. 실행/호출 테스트 안 함.

**수정 내용**
- 없음 (DEVLOG.md 항목 추가만)

---

## 2026-10-14 18:13 — 챗봇 서버 연결 실패 해결

**질문**
> 챗봇 서버에 연결할 수 없대. 해결해줘.

**답변 요약**
- 원인: 코드 문제가 아니라 로컬 챗봇 서버(`python frontend/api/chat.py`, 8000번)가 꺼져 있었음. Vite(5173)는
  떠 있어서 `/api/chat` 프록시가 8000번으로 넘기려다 실패 → 프론트가 "챗봇 서버에 연결하지 못했어요" 표시.
- 조치: `python frontend/api/chat.py`를 백그라운드로 실행 (127.0.0.1:8000 리스닝 확인).
- 같은 이유로 roadmap(8001)/parse-pdf(8002)/match(8003) 서버도 꺼져 있음 — 비교분석·추천학습·PDF 업로드를
  쓰려면 각각 따로 띄워야 함. Claude Code 세션이 끝나면 띄운 서버도 같이 꺼짐.
- 검증: 토큰 없이 `POST http://localhost:5173/api/chat` → 401(로그인 필요) 응답으로 프록시→서버 연결 확인.
  실제 로그인 상태에서 브라우저로 질문을 보내보는 것까진 확인 못 함.

**수정 내용**
- 없음 (서버 실행 + DEVLOG.md 항목 추가만)

---

## 2026-10-14 18:22 — 챗봇 네트워크 엔지니어 공고 검색 0건 버그 수정

**질문**
> 내가 챗봇한테 네트워크 엔지니어 분야로 공고들을 찾아달라니까 안나와. 왜이런거야?

**답변 요약**
- DB엔 네트워크 공고가 충분히 있음(제목 기준 "네트워크" 30건, "인프라" 53건), 조건 없이 `search_jobs`를
  직접 호출하면 10건이 정상 반환됨 → 검색어 문제가 아니라 조건 필터 문제.
- 원인 ①: 신입 필터가 `ilike("career", "신입")`(= 정확히 "신입")였는데, 원티드 `job.career`엔 "신입"이라는
  값이 12,061건 중 0건이고 "0~1년"/"0~4년"/"0년 이상"처럼 연차 범위로만 들어옴 → 신입 조건이 붙으면 항상 0건.
  "경력" 필터(`not ilike 신입`)는 반대로 전체가 걸려서 사실상 필터가 없었음.
- 원인 ②: 사용자가 말하지 않았는데도 Gemini가 career="신입", location="서울"을 추측해서 채움(채팅 기록의
  AI 답변 "서울 지역의 신입 공고를 찾아보았으나..."로 확인).
- 수정: 신입 = `career like '0%'`(최소 연차 0, 1,694건), 경력 = `not like '0%'`(10,367건). 시스템 프롬프트와
  `search_jobs` docstring에 "career/location은 사용자가 직접 말한 경우에만 채울 것" 추가.
- 주의: 신입 검색은 제목 매칭이 적으면 본문(description) 매칭으로 채우기 때문에 "백엔드 엔지니어(Python)"처럼
  본문에 '네트워크'가 들어간 공고도 섞여 나올 수 있음(기존 동작 그대로).
- 검증: 실제 사용자 uid로 `chat()` 호출 — "네트워크엔지니어 분야로 공고들을 찾아줘" → 10건(네트워크 엔지니어 등),
  "신입 네트워크 엔지니어 공고 찾아줘" → 10건(전부 0~N년). 챗봇 서버(8000) 재시작 완료. 브라우저 화면에서
  직접 확인은 못 함.

**수정 내용**
- `frontend/api/chat.py` — `_query_jobs`의 신입/경력 필터를 career 실제 형식("0~N년")에 맞게 수정,
  `BASE_SYSTEM_PROMPT`와 `search_jobs` docstring에 "말하지 않은 조건은 추측해서 넣지 말 것" 추가
- `CLAUDE.md` — 8번 항목 AI 챗봇 부분에 이 버그 수정 기록 추가

---

## 2026-10-14 18:29 — 챗봇 지역 조건("서울, 경기권") 검색 0건 버그 수정

**질문**
> "네트워크엔지니어 관련 공고를 10개만 찾아줘. 서울, 경기권에서 신입으로"
> 이렇게 검색하니까
> "요청하신 서울, 경기권의 신입 네트워크 엔지니어 채용공고를 검색했으나 현재 조건에 맞는 공고가 조회되지 않습니다. 검색어에 네트워크 운영이나 유지보수 같은 키워드를 추가하거나 근무 지역 범위를 조정해서 다시 찾아봐 드릴까요?"
> 이런 답변이 와.

**답변 요약**
- `search_jobs`를 감싸서 Gemini가 넘기는 인자를 찍어보니 `location="서울, 경기"` — 코드가 이걸 통째로
  `address ilike '%서울, 경기%'`로 찾아서 항상 0건이었음(신입 필터는 직전 수정으로 이미 정상).
- 수정: `_split_locations`가 쉼표/공백/"및"/"또는"으로 나누고 "권/지역/쪽/근처" + "특별시/광역시/시/도" 접미사를 떼서
  지역별 `or(address.ilike…)`로 검색. 키워드 `or()`와 지역 `or()`를 같이 걸면 PostgREST가 AND로 묶는 것 실측 확인.
  주소가 "성남시 분당구 …"처럼 도 이름 없이 시로만 시작하는 경우가 있어 "경기"/"수도권"은 주요 시 이름 목록으로
  펼침(`_REGION_ALIASES`). "수도권"이 "권"을 떼면 "수도"가 되는 문제도 같이 처리. docstring에 "여러 곳이면 쉼표로" 명시.
- 남은 문제(수정 안 함): 서울/경기 + 신입 조건에서 제목에 '네트워크/인프라'가 들어간 공고는 몇 건뿐이라, 나머지는
  본문(description) 매칭으로 채워져 "백엔드 엔지니어(Python)", "프론트엔드 엔지니어" 같은 관련 낮은 공고가 섞임.
- 검증: 같은 질문을 실제 사용자 uid로 `chat()` 호출 → Gemini 인자 `['네트워크','Network','인프라'], '신입', '서울, 경기'`
  → 10건 반환, 전부 서울/경기 + 0~N년. 부산 조건 2건 정상. 챗봇 서버(8000) 재시작. 브라우저 화면 확인은 못 함.

**수정 내용**
- `frontend/api/chat.py` — `_split_locations`/`_REGION_ALIASES` 추가, `_query_jobs`가 지역 목록을 OR로 검색, `search_jobs` docstring 보완
- `CLAUDE.md` — 8번 항목 AI 챗봇 부분에 지역 필터 수정 기록 추가

---

## 2026-10-14 18:33 — 챗봇 공고 검색에서 본문 매칭 제거 (제목만 검색)

**질문**
> 본문에서만 찾은 공고는 빼고, 적더라도 진짜 관련 공고만 보여줍니다.
> 이걸로 해줘.

**답변 요약**
- `search_jobs`가 제목 결과 10건 미만일 때 본문(description) 매칭으로 채우던 부분 제거 → 제목에 검색어가 들어간 공고만 반환.
  `_query_jobs`에서 더 이상 안 쓰는 `column`/`exclude_ids` 인자도 정리.
- 테스트 중 추가 발견: Gemini가 "네트워크엔지니어"(붙여쓰기)로 검색하면 "보안/네트워크 엔지니어" 같은 띄어쓴 제목을 놓침
  (제목만 보게 되면서 이런 누락이 더 아까워짐) → `_clean_keyword`가 직무 접미사(엔지니어/개발자/관리자/담당자/매니저/
  디자이너/기획자/운영자) 앞에 와일드카드를 넣도록 보완("네트워크엔지니어" → `네트워크%엔지니어`).
- 트레이드오프: 결과 수가 줄어듦. "서울, 경기 + 신입 + 네트워크" 조건은 실제로 3건뿐이라 3건만 보여주고, 챗봇이 "10건엔
  부족하다"고 안내함. 기술명이 제목에 잘 안 나오는 검색(예: "Python")은 결과가 줄 수 있음.
- 검증: 실제 사용자 uid로 `chat()` 호출 — "네트워크엔지니어 … 서울, 경기권에서 신입으로" → 관련 공고만(무관한 백엔드/
  프론트엔드 공고 사라짐), 보완 후 2건 → 3건. "나한테 맞는 공고 찾아줘" 10건(전부 네트워크/인프라 직무), "React 쓰는
  프론트엔드 공고" 10건(전부 프론트엔드) 정상. 챗봇 서버(8000) 재시작. 브라우저 화면 확인은 못 함.

**수정 내용**
- `frontend/api/chat.py` — 본문(description) fallback 검색 제거, `_query_jobs` 인자 정리, `_clean_keyword`에 직무 접미사 분리 추가
- `CLAUDE.md` — 8번 항목 AI 챗봇 부분에 "제목만 검색" 기록 추가

---

## 2026-10-14 18:39 — 챗봇 공고 카드 "일치하는 요구 기술 없음" 항상 표시 원인 조사 + 안내 문구 개선

**질문**
> (챗봇 공고 카드 스크린샷 첨부 — "내 등록된 기술과 일치하는 요구 기술은 없어요." 문구) 사진처럼, AI 답변에 "내 등록된 기술과 일치하는 요구 기술은 없어요." 라고 항상 나오는데, 이거를 비교하는 코드가 이 프로젝트폴더 내에 있어? 있으면 연결해주고, 없으면 만들어줘.

**답변 요약**
- 비교 코드는 이미 있고 연결도 돼 있음: `frontend/api/chat.py`의 `search_jobs`가 공고 `jobtech` 기술명과 사용자 `usertech`
  기술명의 교집합을 `matchedSkills`로 내려주고, `Dashboard.jsx`의 `ChatJobCards`가 그걸 표시.
- 실제 원인: 해당 계정의 `usertech`(경력 수정 > 기술)가 0개, 이력서 2개의 `resume_usertech`도 0개. 자격증 3개(네트워크관리사
  2급·CCNA·정보처리기사)와 프로젝트 1개만 있음 → 비교할 내 기술이 없어서 항상 빈 결과. 공고 쪽 jobtech는 정상으로 들어 있음.
- 자격증은 공고 쪽에 구조화된 자격증 데이터(jobtech 같은 것)가 없어서 비교 불가 — 이번 범위 밖.
- 개선: 기술이 0개일 땐 "일치 없음"(스펙이 안 맞는 것처럼 오해) 대신 "등록된 기술이 없어서 비교할 수 없어요. 경력 수정에서 추가하기 →"
  (클릭 시 경력 수정 화면)으로 표시. 판단은 사이드바가 이미 불러오는 `careerSkills` 재사용(추가 쿼리 없음).
- 덤으로 본 것(수정 안 함): 일부 공고의 jobtech가 직무와 안 맞아 보임(예: "Infra Network Engineer" → Kotlin/Android) —
  원티드 원본 skill_tags 또는 backfill_jobtech 매칭 품질 문제로 추정, 미확인.
- 검증: `vite build` 성공. 브라우저 화면 확인은 못 함. 과거 채팅 기록의 카드도 현재 기술 등록 상태 기준으로 문구가 바뀜
  (matchedSkills 자체는 저장 당시 값).

**수정 내용**
- `frontend/src/pages/Dashboard.jsx` — `Home`/`ChatJobCards`에 `noMySkills`/`onGoCareer` 전달, 기술 0개일 때 안내 문구 + 경력 수정 버튼
- `frontend/src/pages/Dashboard.css` — `.chat-job-card-fact-link` 스타일 추가
- `CLAUDE.md` — 8번 항목 AI 챗봇 부분에 매칭 표시 동작 설명 추가

---

## 2026-10-14 18:46 — 마이페이지 이력서 PDF 업로드 파싱 동작 확인

**질문**
> 현재 마이페이지에서 이력서 PDF를 업로드하면, 현재 사이트의 이력서업로드 형식에 맞게 다 추출해서 정리가 돼?

**답변 요약**
- 흐름: 마이페이지 "UPLOAD FILE" → 새 이력서("새 이력서") 생성 → `Resume.jsx`로 이동하며 파일 전달 → `POST /api/parse-pdf`
  (`frontend/api/parse-pdf.py`, PyMuPDF 텍스트 추출 + Gemini가 `Resume.jsx`의 SECTIONS 형식(period/periodSub/title/note)으로
  JSON 구조화) → 편집 draft에 채움. 자동 저장은 안 하고 사용자가 "저장"을 눌러야 반영(프로젝트/자격증/기술은 마스터 풀에도 들어감).
- 실측: 한글 샘플 이력서 PDF를 만들어 `extract_text` + `parse_resume_text`를 직접 호출 → 기본정보(이름/생년월일 YYYY-MM-DD/
  연락처/주소), 학력, 경력, 프로젝트 2개, 자격증 3개(발급기관 포함), 보유 기술 5개 전부 올바른 칸에 들어감.
- 한계/주의: ① 로컬 parse-pdf 서버(8002)가 꺼져 있어 지금 로컬에선 업로드가 실패함(따로 실행 필요), ② 스캔본(이미지 PDF) 미지원(422),
  ③ 자기소개·수상·대외활동·어학 등 SECTIONS에 없는 항목은 버려짐, ④ "AWS(EC2 기초)"처럼 괄호 설명이 기술명에 붙어 들어와 공고 기술
  "AWS"와 매칭 안 될 수 있음, ⑤ 프로젝트 설명에만 나온 기술(React 등)은 보유 기술로 안 들어감, ⑥ 기존 이력서에 다시 올리면 기존 항목
  뒤에 이어 붙여서 학력/경력이 중복될 수 있음, ⑦ 이름/생년월일은 그 이력서에만 들어가고 계정 프로필(user)은 안 바뀜(설계상 의도).
- 검증: 파서 함수 직접 호출만 함(서버/브라우저 업로드 경로는 실행 안 함).

**수정 내용**
- 없음 (DEVLOG.md 항목 추가만)

---

## 2026-10-14 19:57 — RAGAS 평가 지표 적용 방안 검토

**질문**
> 이 프로젝트에서 RAGAS 평가 지표를 활용하려고 해. 어떻게 할까?

**답변 요약**
- RAG 형태(검색→컨텍스트→생성)인 곳: ① `chat.py`(search_jobs 검색 결과 + 프로필 → 답변), ② `roadmap.py` `_explain`(갭 분석 +
  acceptedprofile + bio/프로젝트 → 설명), ③ `_get_or_create_accepted_profile`(공고 description → "회사가 중시하는 가치" 합성).
  `match.py`는 생성 단계가 없는 랭킹이라 RAGAS 대상 아님(평가하려면 정답 라벨 + nDCG 같은 IR 지표).
- 추천 지표: Faithfulness(전부, 환각 검출 — 가장 중요), ResponseRelevancy(챗봇), 정답 없는 LLM 기반 ContextPrecision(챗봇 공고 검색 품질),
  ToolCallAccuracy(챗봇이 사용자가 말 안 한 신입/지역을 채우는지 — 10-14 버그 재발 감시). ContextRecall은 정답 라벨이 필요해 소량만.
- 구현 방향: Vercel 함수 의존성(`frontend/requirements.txt`)에 넣지 말고 별도 오프라인 평가 스크립트 + 별도 requirements로. 판정 LLM은
  RAGAS 기본값(OpenAI) 대신 Gemini를 LangChain 래퍼로 연결. 테스트 질문 30~50개(테스트 계정 기준)로 시작, 무료 티어 rate limit 주의.
- 주의: 생성/판정 모델이 같은 Gemini라 자기편향 가능, RAGAS 기본 프롬프트가 영어라 한국어 판정 정확도 확인 필요, ragas 버전별 API 차이가 커서
  버전 고정 필요. RAGAS 점수는 내부 품질 지표라 CLAUDE.md 6번 "점수 비노출" 원칙과 충돌 안 함. 보고서용으로 "변경 전/후 비교"에 가장 유용.
- 검증: 코드 조사만 함(ragas 설치/실행 안 함).

**수정 내용**
- 없음 (DEVLOG.md 항목 추가만)

---

## 2026-10-14 20:17 — 챗봇 RAGAS 평가 스크립트 추가

**질문**
> 챗봇에서 RAGAS 평가 지표를 만들고싶어. 어떻게 할까?

**답변 요약**
- `eval/` 폴더에 개발용 오프라인 평가 스크립트를 만듦(Vercel 번들과 분리). 테스트 질문 20개(공고 검색 11 / 내 프로필 4 / 일반 상담 5)마다
  실제 `chat()`을 호출해서 유형별로 의미 있는 지표만 채점: faithfulness(검색·프로필), answer_relevancy(전체), context_relevance(검색, 결과
  1건 이상), tool_call_accuracy(전체, LLM 안 씀 — 검색을 불러야 할 때만 불렀는지 + 사용자가 말한 career/location만 넣었는지, keywords는 제외).
- 근거 수집: `chat()`에 선택 인자 `trace`를 추가해 Gemini 자동 함수 호출 기록(호출 인자 + search_jobs 반환값)과 프로필 텍스트를 받음.
  `_last_jobs`는 마지막 호출만 갖고 있어서 이 기록을 씀. 서비스 경로는 trace를 안 넘겨서 동작 변화 없음.
- ragas 0.4.3(`metrics.collections` 방식)으로 작성, 판정 LLM은 Gemini OpenAI 호환 엔드포인트(AsyncOpenAI) — ragas의 google 전용 경로는
  동기 클라이언트라 비동기 채점이 안 됨. 임베딩은 `gemini-embedding-001`(GoogleEmbeddings).
- 발견한 함정 2개: ① ragas 0.4.3 + 최신 langchain-community 0.4.x 조합은 import 단계에서 죽음 → `langchain-community<0.4` 고정,
  ② requirements.txt에 한글 주석이 있으면 Windows pip이 cp1252로 읽다가 UnicodeDecodeError → 주석을 ASCII로.
- 지역 비교는 `"서울,경기권"`과 `"서울, 경기"`처럼 표기만 다른 걸 같게 보도록 `_split_locations` 결과로 정규화해서 비교.
- 결과는 `eval/results/`에 JSON(답변·근거·호출 전부, 한국어 판정이 맞는지 사람이 확인용) + CSV로 저장, 유형별 평균 출력. 테스트 계정 프로필이
  들어가서 gitignore 처리.
- 검증: 임시 venv에 requirements 설치/충돌 없음 확인, Gemini·DB만 가짜로 바꾼 모의 테스트로 chat()→trace→search_jobs 실제 로직→
  tool_call_accuracy(정답 1.0 / 말 안 한 "신입" 채움 0.5 / 검색 누락 0.0 / 일반상담 미호출 1.0)→저장/요약까지 확인. LLM 채점기는 생성까지만
  확인 — **로컬에 GEMINI_API_KEY/SUPABASE_SERVICE_KEY/루트 .env가 없어서 실제 Gemini 채점은 못 돌려봄**.

**수정 내용**
- `frontend/api/chat.py` — `chat()`에 선택 인자 `trace` 추가(평가용 근거/호출 인자 반환)
- `eval/ragas_chatbot.py` — 신규, 평가 스크립트
- `eval/chatbot_testset.json` — 신규, 테스트 질문 20개
- `eval/requirements.txt` — 신규, 평가 전용 의존성
- `.gitignore` — `eval/results/` 추가
- `CLAUDE.md` — 8번 저장소 구조에 `eval/` 추가

---

## 2026-10-14 20:27 — 사이트 폰트를 Pretendard로 변경

**질문**
> 지금 일단, 사이트의 폰트를 Pretendard로 바꿀 수 있어?

**답변 요약**
- 전역 폰트가 `index.css`의 `body { font-family: 'Noto Sans KR' }` 한 곳에서 정해지고 각 페이지 CSS는 `inherit`만 쓰고 있어서, 여기만 바꾸면 전체에 적용됨.
- Pretendard는 jsDelivr CDN의 가변 폰트 + 동적 서브셋(v1.3.9, 실제 쓰는 글자 범위만 받음)으로 로드. 로드 실패 시 Apple SD Gothic Neo/맑은 고딕으로 대체.
- 버튼/입력창은 브라우저 기본값이 시스템 폰트라 `inherit`가 빠진 곳은 Pretendard가 안 먹을 수 있어서, `button, input, textarea, select { font-family: inherit }` 전역 규칙 추가.
- 더 이상 안 쓰는 Noto Sans KR은 Google Fonts 링크에서 제거(Gochi Hand는 그대로 둠 — 현재 코드에서 안 쓰이지만 이번 범위 밖).
- 검증: `npm run build` 성공. 실제 브라우저 화면 확인은 못 함.

**수정 내용**
- `frontend/index.html` — Noto Sans KR 링크 제거, Pretendard CDN 스타일시트 추가
- `frontend/src/index.css` — body 폰트를 Pretendard로 변경, 폼 요소 폰트 상속 규칙 추가

---

## 2026-10-14 20:36 — 로그인 전 시작 화면(Start) 추가

**질문**
> 이 프로젝트 사이트를 들어가면, 처음부터 다짜고짜 로그인 창부터 뜨잖아, 로그인 창으로 가기 전에 페이지를 하나 더 만들고싶어. 페이지 이름은 start.css, start.jsx로 만들어주고, 그 화면은 Image Files  폴더 안의 main.png 파일을 뒷배경으로 깔아두고, 중앙에 pretendard 글씨체로 Future Drive를 써 놓고, 그 바로 아래에 빨간색 버튼을 만들고 버튼 안에는 "지금 시작하기" 문구를 넣어줘.

**답변 요약**
- 파일명은 기존 pages 규칙(Login.jsx/Login.css 등 PascalCase)에 맞춰 `Start.jsx`/`Start.css`로 만듦.
- `Image Files/`는 Vite 루트(`frontend/`) 밖이라 개발 서버 접근 제한·Vercel 배포(Root Directory = frontend)에서 빠질 위험이 있어 `frontend/src/assets/main.png`로 복사해 import(빌드 시 해시 파일명으로 번들됨).
- 배경 이미지 전체 화면 cover, 중앙에 흰색 Pretendard "Future Drive"(굵게, 화면 폭에 따라 44~96px), 바로 아래 빨간 알약형 "지금 시작하기" 버튼 → 누르면 로그인 화면.
- `App.jsx`의 초기 `view`를 `'start'`로 변경. 이미 로그인 세션이 있으면 시작 화면 없이 바로 Dashboard. 로그아웃 후엔 시작 화면이 아니라 로그인 화면이 뜸(view가 이미 'login'이라). 새로고침하면 다시 시작 화면부터.
- 주의: main.png가 4.6MB라 첫 로딩이 느릴 수 있음 — 필요하면 WebP 변환/리사이즈 권장.
- 검증: `npm run build` 성공. 실제 브라우저 화면 확인은 못 함.

**수정 내용**
- `frontend/src/pages/Start.jsx` — 신규, 시작 화면
- `frontend/src/pages/Start.css` — 신규, 시작 화면 스타일(모바일 768px 대응 포함)
- `frontend/src/assets/main.png` — 신규, `Image Files/main.png` 복사본
- `frontend/src/App.jsx` — 초기 view를 'start'로, 비로그인 시 Start 화면 라우팅 추가
- `CLAUDE.md` — 8번 저장소 구조에 Start 페이지 추가

---

## 2026-10-14 20:39 — 시작 화면 제목 등장 애니메이션 + 소제목 추가

**질문**
> Future Drive 글씨가 왼쪽에서부터 서서히 오른쪽으로 진하게 나오게 만들수 있어? 그리고 그 Future Drive 아래에 작게 소제목 느낌으로, "당신의 가치를 한 단계 더 올려드립니다."로 바꿀거야.

**답변 요약**
- 제목에 CSS 마스크 애니메이션 적용: 불투명→투명 그라데이션 마스크(글자 폭의 2.5배)를 오른쪽에서 왼쪽으로 밀어서, 경계가 흐릿한 채로 글자가 왼쪽부터 차례로 진해짐(2초, 0.2초 지연, 한 번만 재생). JS 없이 CSS만 사용.
- 마스크가 요소 박스 밖을 잘라 text-shadow가 각지게 끊기는 문제를 막으려고 padding 28px + margin -28px로 박스만 넓힘(레이아웃 변화 없음).
- 제목 바로 아래에 소제목 "당신의 가치를 한 단계 더 올려드립니다." 추가(15~20px, 반투명 흰색). 제목·소제목은 12px 간격으로 묶고, 버튼과는 기존 32px 간격 유지.
- 운영체제에서 "동작 줄이기"를 켠 사용자에겐 애니메이션 없이 바로 표시(`prefers-reduced-motion`).
- 검증: `npm run build` 성공. 실제 브라우저에서 애니메이션 확인은 못 함.

**수정 내용**
- `frontend/src/pages/Start.jsx` — 제목+소제목을 `.start-heading`으로 묶고 소제목 추가
- `frontend/src/pages/Start.css` — 마스크 reveal 애니메이션, 소제목 스타일, reduced-motion 대응 추가

---

## 2026-10-14 20:43 — 시작 화면 배경 이미지 교체

**질문**
> 지금 main.png를 Image Files에 새로운걸로 다시 만들었어. 이걸로 이미지 바꿔줘.

**답변 요약**
- 새 `Image Files/main.png`(2754×1536, 약 6.6MB)를 `frontend/src/assets/main.png`에 덮어씀 — 파일명이 같아서 코드 수정은 필요 없음. 해시 비교로 동일 파일 복사 확인.
- 주의: 이전(4.6MB)보다 더 커져서 첫 로딩 시 배경이 늦게 뜰 수 있음 — 필요하면 WebP 변환/리사이즈 권장.
- 검증: `npm run build` 성공. 실제 브라우저 화면 확인은 못 함.

**수정 내용**
- `frontend/src/assets/main.png` — 새 이미지로 교체

---

## 2026-10-14 20:45 — 로그인 화면 배경도 main.png로 변경

**질문**
> 로그인 페이지도 그걸로 일단 바꿔봐줄 수 있어? 배경을 그 사진파일로

**답변 요약**
- `.login-page`에 시작 화면과 같은 `src/assets/main.png`를 cover 배경으로 지정(이미지 로딩 전엔 어두운 남색 단색). `.login-page`는 Login.jsx에서만 쓰여서 회원가입/비밀번호 찾기 화면엔 영향 없음.
- 빌드 결과 Start와 Login이 같은 해시 파일(`main-DelkeGY5.png`) 하나를 공유 — 시작 화면에서 이미 받은 이미지를 로그인 화면이 브라우저 캐시로 재사용.
- 로그인 카드(크림색 패널)는 그대로 둬서 어두운 배경 위에 카드가 떠 있는 형태. 사진이 어두워 카드 아래 링크(회원가입/비밀번호 찾기)는 카드 안에 있으므로 가독성 문제 없음.
- 검증: `npm run build` 성공. 실제 브라우저 화면 확인은 못 함.

**수정 내용**
- `frontend/src/pages/Login.css` — `.login-page`에 배경 이미지 추가

---

## 2026-10-14 20:47 — 시작 화면 → 로그인 화면 전환 부드럽게

**질문**
> 그 지금 시작하기 버튼을 누르면, 살짝 부자연스럽게 로그인창으로 깜빡거리면서 넘어가는데, 부드럽게 로그인창이 나오게 만들 수 있어?

**답변 요약**
- 추정 원인: 시작 화면(`.start-page`)과 로그인 화면(`.login-page`)이 각자 자기 요소에 배경 사진을 그려서, 화면이 바뀌는 순간 배경 요소가 통째로 교체·재페인트됨(큰 PNG라 디코딩 사이 대체 색이 비칠 수 있음) + 로그인 카드가 애니메이션 없이 갑자기 나타남. 브라우저에서 직접 재현은 못 함.
- 배경을 `IntroBackdrop`(Start.jsx, 화면 전체 고정 레이어)으로 분리하고, App.jsx가 시작/로그인 두 화면 바깥 같은 자리에 한 번만 렌더링 → React가 같은 요소를 재사용해서 전환 중 배경이 그대로 유지됨. 두 페이지는 `z-index: 1`로 그 위에 올라감.
- "지금 시작하기" 클릭 시 제목/소제목/버튼이 0.35초 동안 위로 살짝 올라가며 페이드아웃 → `animationend`(퇴장 애니메이션 이름으로 필터, 제목 등장 애니메이션 이벤트는 무시)에서 로그인으로 전환. 중복 클릭 방지로 버튼 비활성화.
- 로그인 카드는 0.45초 동안 아래에서 살짝 올라오며 페이드인. 회원가입/비밀번호 찾기에서 돌아올 때나 로그아웃 후에도 같은 등장 효과가 나옴.
- "동작 줄이기" 설정 시: 카드 애니메이션 없음, 시작 화면 퇴장은 1ms로 줄여 animationend가 여전히 발생하도록 함(none으로 끄면 로그인으로 못 넘어감).
- 검증: `npm run build` 성공. 실제 브라우저에서 깜빡임이 사라졌는지는 확인 못 함.

**수정 내용**
- `frontend/src/pages/Start.jsx` — `IntroBackdrop` 분리(export), 퇴장 애니메이션 후 `onStart` 호출
- `frontend/src/pages/Start.css` — `.intro-backdrop` 추가, `.start-page` 배경 제거·z-index, 퇴장 애니메이션, reduced-motion 처리
- `frontend/src/pages/Login.css` — `.login-page` 배경 제거·z-index 1, `.login-card` 등장 애니메이션
- `frontend/src/App.jsx` — 시작/로그인 분기를 `IntroBackdrop` 공유 구조로 변경

---

## 2026-10-14 20:57 — 추천학습 "학습 계획 생성하기" 구현 여부 확인

**질문**
> 이거 (취업 로드맵 > 추천학습)에서 학습 계획 생성하기는 아직 구현이 안된거지?

**답변 요약**
- 구현되어 있음. `RecommendedLearning.jsx`의 "학습 계획 생성하기" 버튼 → `POST /api/roadmap/learning`(`frontend/api/roadmap.py`의 `generate_learning_plan`) → Gemini로 부족한 기술별 할 일 + 추천 자격증/프로젝트 생성 → `learning_todo`에 저장.
- 전제조건: 해당 공고로 비교분석을 먼저 돌려서 `roadmap`에 부족한 기술이 있어야 함(여기서 갭 분석을 다시 안 함). 부족한 기술도, 회사 분석(acceptedprofile)도 없으면 빈 목록이 나옴.
- 로컬에선 `/api` 프록시 대상 Python 서버가 떠 있어야 동작. `learning_todo.stage`/`category` 컬럼이 DB에 적용 안 됐으면 insert 실패 가능.
- 검증: 코드만 확인, 실제 실행은 안 함.

**수정 내용**
- 없음

---

## 2026-10-14 20:58 — 추천학습 "학습 계획 생성하기" 배포 환경 404 수정

**질문**
> 학습 계획 생성에 실패했어요. (HTTP 404)
> 이런 오류가 나

**답변 요약**
- 원인: Vercel은 `api/roadmap.py`를 `/api/roadmap` 경로 하나에만 연결해서, 하위 경로 `/api/roadmap/learning`은 함수에 도달하지 못하고 404. 로컬은 vite 프록시가 `/api/roadmap/*`을 통째로 8001로 넘겨서 문제가 안 보였음.
- 로컬에서 Python 서버가 꺼진 상태로 같은 요청을 보내면 vite가 404가 아니라 500을 돌려주는 걸 확인 → 사용자가 본 404는 배포 사이트 쪽으로 판단.
- `frontend/vercel.json`에 rewrite 추가(`/api/roadmap/:path*` → `/api/roadmap`, `/api/match/:path*` → `/api/match`). rewrite는 원래 URL을 유지해서 FastAPI 라우터가 `/api/roadmap/learning`으로 분기함. 같은 이유로 배포에서 404였을 `/api/match/top`도 함께 처리.
- 검증: 배포 전이라 실제 Vercel 동작은 확인 못 함. 커밋/푸시 후 재배포해야 반영됨.

**수정 내용**
- `frontend/vercel.json` — 신규, 하위 경로 rewrite
- `CLAUDE.md` — 8번 저장소 구조에 vercel.json 설명 추가

---

## 2026-10-14 21:04 — 학습 계획 생성 결과 저장 위치 확인

**질문**
> 이거 학습계획생성이 되면 저장이 어디에 되는거야?

**답변 요약**
- Supabase `learning_todo` 테이블에 저장됨. 쓰기는 `frontend/api/roadmap.py`(`generate_learning_plan`)가 service_role로, 조회/완료토글은 `RecommendedLearning.jsx`가 RLS(본인 것만)로 직접.
- 할 일 1개 = 1행. `(user_id, job_id)` 단위로 묶이고, `category`로 기술/자격증/프로젝트 구분, `stage`로 학습/실습/미니 프로젝트 단계 구분. 재생성 시 같은 공고의 기존 행을 지우고 새로 넣으므로 완료 체크도 초기화됨.
- 공고(job) 삭제 시 cascade로 같이 삭제. 비교분석에서 목표기업을 지울 때 learning_todo도 지우는지는 확인 안 함.
- 검증: 코드만 확인.

**수정 내용**
- 없음

---

## 2026-10-14 21:38 — 백엔드 발표 구성 조언

**질문**
> 이 프로젝트의 백엔드를 발표해야해. 어떤걸 어떻게 발표하는게 좋을까?

**답변 요약**
- `docs/api-spec.md`, `History.md`(⑦단계·TS-10~28·6장 수치), `SecurityConfig.java`를 바탕으로 발표 구성안 제안: 아키텍처 1장(서버 2개로 나눈 이유) → 인증/권한 설계(JWKS ES256 검증, 사용자 JWT 포워딩으로 RLS 재사용 vs service_role + 소유권 확인) → 데이터(12,061건, jobtech 커버리지 25.8%→98.8%) → 핵심 로직 1~2개 깊게(갭 분석 + acceptedprofile 회사 단위 캐싱, 챗봇 함수호출 + contextvars) → 트러블슈팅 2~3개 → 검증 방식 → 한계.
- 주의점 발견: `frontend/src`에서 Spring Boot(`:8080`)를 호출하는 코드가 없음(fetch는 `/api/chat`·`/api/roadmap`·`/api/roadmap/learning`·`/api/parse-pdf` 4곳뿐, CRUD는 프론트가 Supabase 직접 호출). Spring Boot는 배포도 미정. `/api/match`를 호출하는 코드도 현재 src에 없음(History엔 메인 화면 연결로 적혀 있음). 질의응답에서 나올 수 있으니 미리 답변을 준비하거나 발표에서 먼저 밝히라고 안내.
- 검증: 코드/문서 조회만 함. 실행 확인 없음.

**수정 내용**
- 없음

---

## 2026-10-14 21:39 — Spring Boot 실제 사용 여부 확인

**질문**
> 여기 Spring Boot가 쓰여?

**답변 요약**
- 실제 실행 경로에서는 안 쓰임. 근거: `frontend/src`의 `fetch`는 `/api/chat`·`/api/roadmap`·`/api/roadmap/learning`·`/api/parse-pdf`(전부 FastAPI)뿐이고, 환경변수도 Supabase URL/키만 있음. `vite.config.js` 프록시는 8000~8003(Python)만, 8080 없음. `dev-start.ps1`도 Spring Boot를 띄우지 않음. 배포(Vercel)에도 없음.
- CRUD(프로필/이력서/공고/로드맵 조회·완료토글·삭제)는 프론트가 Supabase JS SDK로 직접 하고 RLS가 권한 담당. `backend/`(13개 엔드포인트)는 구현·테스트 계정 검증까지만 된 상태로 연결 안 됨.
- 발표 시 "구현은 했지만 아직 미연결"이라고 먼저 밝히거나, 1~2개 API라도 실제 화면에 연결하는 방안 제시.
- 검증: 코드 검색만 함. 실행 확인 없음.

**수정 내용**
- 없음

---

## 2026-10-14 21:42 — 백엔드 발표 구성 재작성 (Spring Boot 제외)

**질문**
> 추천 발표 구성 (10분 안팎 기준)을 다시 써줘. 우리는 SpringBoot를 쓰지 않아.

**답변 요약**
- 백엔드를 "Supabase(Auth + PostgreSQL + RLS) + Vercel Python 함수(FastAPI + Gemini)"로 보고 발표 구성 재작성: 아키텍처(서버가 필요한 곳에만 서버) → 인증·권한(RLS, auth.get_user, service_role 소유권 확인, 키 관리) → 데이터(12,061건, 커버리지 25.8%→98.8%) → AI 기능 2개 깊게(챗봇 함수호출, 비교분석→추천학습 + 회사 단위 캐싱) → 트러블슈팅 → 검증 → 한계.
- 주의점: `eval/ragas_chatbot.py`는 실제 Gemini 채점을 아직 안 돌려봄(키 없음) — 발표에 수치를 쓰려면 미리 실행 필요. `match.py`는 프론트에서 호출 안 함. 1학기 계획/CLAUDE.md/api-spec.md엔 Spring Boot가 백엔드로 적혀 있어 질의응답 대비 필요.
- 검증: 문서/코드 조회만 함.

**수정 내용**
- 없음

---

## 2026-10-14 22:54 — 비교분석 "학습 추천"에서 이미 가진 기술 제외

**질문**
> 비교분석에서, 이러한 학습을 추천해요가 있잖아. 그런데, 내 스펙에 담겨있는 기술들도 학습을 추천한다고 나와. 이건 뺄 수 없어?

**답변 요약**
- 원인 1: `_gap_analysis`가 이력서를 고르면(기본 이력서 자동 선택) 그 이력서의 `resume_usertech`만 보고 부족한 기술을 뽑아서, 내 스펙(마스터 풀 `usertech`)엔 있는데 그 이력서에 안 넣은 기술이 "학습 추천"으로 떴다.
- 원인 2: techstack은 이름이 정확히 같아야 같은 행이라 `aws`/`AWS`, `NodeJS`/`Node.js`처럼 표기만 달라도 다른 기술로 취급됐다.
- 수정: "학습 추천"(roadmap 행)은 마스터 풀에도 없는 기술만으로 바꿈. 이름 비교는 id 외에 대소문자/공백/점/하이픈 무시한 키(`_tech_key`)로도 함(C/C++/C#은 구분). 마스터 풀엔 있지만 이 이력서에 빠진 기술은 `missingInResume`로 따로 돌려주고, 화면엔 "이력서에 추가해보세요" 안내로만 표시, Gemini 설명 프롬프트에도 "배울 필요 없음, 이력서에 넣으라고 안내"로 전달.
- 주의: 비교분석은 열 때마다 재분석하므로 roadmap은 자동으로 정리되지만, 이미 만들어진 추천학습(`learning_todo`)은 추천학습에서 다시 생성해야 반영됨.
- 검증: Python 문법 검사, 이름 키 로직 확인, `vite build` 성공. 로컬에 Supabase/Gemini 키가 없어 실제 계정으로 API 호출/화면 확인은 못 함.

**수정 내용**
- `frontend/api/roadmap.py` — `_gap_analysis`가 마스터 풀을 항상 조회해 gap 계산, `_tech_key` 추가, `missing_in_resume` 계산·프롬프트 전달·응답(`missingInResume`) 추가
- `frontend/src/pages/Compare.jsx` — `missingInResume` 상태 + "이력서에 추가해보세요" 안내, 학습할 기술 0개일 때 문구 분기
- `frontend/src/pages/Roadmap.css` — `.roadmap-resume-hint` 추가
- `CLAUDE.md` — 8번 항목에 변경 내용 한 줄 추가

---

## 2026-10-14 23:32 — Spring Boot 실제 사용 여부 확인

**질문**
> 이 프로젝트 SpringBoot 지금 사용해?

**답변 요약**
- `backend/`에 Spring Boot 코드(User/Job/Resume/Roadmap/Ping 컨트롤러, Supabase JWT 검증 `SecurityConfig`, `SupabaseRestClient`)는 존재함.
- 하지만 프론트엔드(`frontend/src`)는 Spring Boot를 한 번도 호출하지 않음 — `fetch`는 `/api/chat`·`/api/roadmap`·`/api/roadmap/learning`·`/api/parse-pdf`(전부 Vercel Python 함수)뿐이고, 나머지 CRUD는 Supabase JS SDK로 DB에 직접 접근. `vite.config.js` 프록시/`vercel.json`에도 Spring Boot(8080 등) 경로 없음.
- 결론: 코드는 있지만 실제 서비스 흐름에선 미사용(연결 안 된 상태). 연동하려면 프론트의 Supabase 직접 조회 일부를 Spring Boot API 호출로 바꾸고 배포 위치도 정해야 함.
- 검증: 코드 검색으로만 확인, 서버 실행은 안 함.

**수정 내용**
- 없음

---

## 2026-10-14 23:33 — Spring Boot 필요성/장점 문의

**질문**
> SpringBoot 꼭 써야해? 장점이 뭐야

**답변 요약**
- 기술적으로는 필수 아님: 인증은 Supabase Auth, 권한은 RLS, AI 로직은 Vercel Python 함수가 이미 처리 중이라 Spring Boot 없이도 서비스가 전부 동작함.
- 이 프로젝트에서 서버를 두면 얻는 실제 장점: ① 여러 테이블에 나눠 쓰는 저장(이력서 저장 등)을 트랜잭션으로 묶어 부분 실패 방지 ② 공유 사전(techstack/certificate)에 아무나 insert하는 걸 서버에서 검증 ③ 여러 번 쿼리하는 조회(사이드바 요약, 회사명 검색 2단계 쿼리)를 한 번에 처리 ④ 국내 백엔드 취업 포트폴리오(Java/Spring 수요). 단, ①~③은 Python 함수로도 가능함.
- 단점: Vercel에선 Java를 못 돌려서 별도 배포(Render/Railway/EC2 등)와 비용·콜드스타트가 생기고, 프론트를 Supabase 직접 호출에서 API 호출로 바꾸는 작업이 필요함.
- 권장: 1학기 발표/계획서에 Spring Boot를 넣었고 평가에서 그걸 볼 가능성이 있으면 일부만 실제로 연결하고, 아니면 빼고 "Supabase+서버리스로 바꾼 이유"를 문서화하는 게 나음 — 팀/지도교수 확인 필요.
- 검증: 해당 없음(설명만).

**수정 내용**
- 없음

---

## 2026-10-14 23:37 — "Spring Boot는 JWT 검증만 맡는다" 문장 확인

**질문**
> Spring Boot는 이후 보호된 API 호출마다 발급된 JWT를 검증하는 역할만 맡는다. 
> 라는데 맞아?

**답변 요약**
- "인증 흐름에서" Spring Boot의 역할로는 맞음: 로그인/회원가입/토큰 발급은 Supabase Auth가 하고, `SecurityConfig`는 `/ping` 외 모든 요청에 대해 Supabase JWT(ES256, JWKS)를 검증만 함.
- 하지만 "Spring Boot 전체의 역할"로 읽히면 틀림: 각 컨트롤러가 JWT의 `sub`로 사용자를 식별한 뒤 User/Job/Resume/Roadmap 조회·수정(13개 엔드포인트)까지 함. 이때 사용자 토큰을 그대로 Supabase REST로 넘겨서 데이터 권한은 결국 RLS가 판단함.
- 현재는 프론트가 Spring Boot를 호출하지 않아서 실제로는 검증조차 동작하지 않는 상태.
- 보고서용 문장 수정안을 제시함.
- 검증: 코드 확인만(`SecurityConfig.java`, `UserController.java`), 실행 안 함.

**수정 내용**
- 없음

---

## 2026-10-14 23:37 — 현재 JWT 검증을 실제로 Spring Boot가 하는지 확인

**질문**
> 지금 이 프로젝트에서 "Spring Boot는 이후 보호된 API 호출마다 발급된 JWT를 검증하는 역할만 맡는다." 이렇게 하고 있어?

**답변 요약**
- 아니다. 프론트가 Spring Boot를 호출하지 않아서 Spring Boot의 JWT 검증은 실제로 실행되지 않음(코드만 존재).
- 실제 JWT 검증 위치: ① 프론트의 Supabase SDK 직접 조회 — Supabase(PostgREST)가 토큰을 검증하고 RLS로 본인 데이터만 허용 ② Vercel Python 함수(`chat.py`/`roadmap.py`/`parse-pdf.py`/`match.py`) — 각자 `_verify_user`에서 `auth.get_user`로 토큰 검증.
- 문서(CLAUDE.md 5번 등)의 해당 문장은 계획/코드 기준이고 실제 동작과 다름 — 보고서엔 실제 구조로 적어야 함.
- 검증: 코드 검색으로 확인, 실행 안 함.

**수정 내용**
- 없음

---

## 2026-10-14 23:41 — 현재 API 개수 확인

**질문**
> 그럼 API 개수는 몇개야

**답변 요약**
- 코드상 총 19개(헬스체크 `/ping` 제외): Spring Boot 13개(User 4, Resume 3, Job 2, Roadmap 4) + Vercel Python(FastAPI) 6개(chat 1, roadmap 2, parse-pdf 1, match 2). `/ping` 포함 시 20개.
- 실제로 프론트가 호출하는 건 4개뿐: `POST /api/chat`, `POST /api/roadmap`, `POST /api/roadmap/learning`, `POST /api/parse-pdf`. Spring Boot 13개 전부와 `/api/match`·`/api/match/top`은 미사용.
- 검증: 매핑 어노테이션/`@app.*` 데코레이터와 프론트 `fetch` 호출 검색으로 확인, 실행 안 함.

**수정 내용**
- 없음

---

## 2026-10-14 23:43 — Spring Boot를 실제로 쓰게 만들 수 있는지 문의

**질문**
> 그럼 SpringBoot를 쓰게 만들 수 있어?

**답변 요약**
- 가능하다고 답하고, 필요한 작업과 범위 선택지를 제시함(아직 착수 안 함 — 배포처/범위 결정 대기).
- 필요한 작업: ① 배포처 확보(Vercel은 Java 불가 → Render/Railway/EC2 등 + Dockerfile) ② 브라우저 호출 경로(`vercel.json` rewrite 프록시 또는 Spring Boot CORS 설정 — 현재 CORS 설정 없음) ③ 로컬 `vite.config.js`에 8080 프록시 추가 ④ 각 화면의 Supabase 직접 호출을 Spring Boot API 호출로 교체.
- 발견한 문제: Spring Boot 코드가 프론트보다 뒤처져 있음 — `ResumeController`의 저장 로직에 기술명 정규화(`techAliases`, "자바"→"Java")가 없어서 그대로 연결하면 이미 고친 버그가 다시 생김. 또 PostgREST를 여러 번 호출하는 구조라 트랜잭션 이점도 아직 없음.
- 권장: 전부 옮기지 말고 서버가 의미 있는 2~3개(`/user/summary`, `/jobs` 검색, 로드맵 완료 토글 등)부터 연결.
- 검증: 코드 확인만, 실행 안 함.

**수정 내용**
- 없음

---

## 2026-10-24 01:05 — API 통합(core.py) 동작 여부 점검

**질문**
> 발표 끝나고 중간고사 기간이라 한동안 못했는데 우리 API 통합 잘됨?

**답변 요약**
- 마지막 커밋(`8403acc`, 2026-10-15) 이후 원격/로컬 모두 코드 변경 없음 — 통합 코드는 그대로.
- 로컬에서 core.py 13개 점검을 시도했으나, Supabase 프로젝트 주소 자체가 DNS에서 조회되지 않음(`getaddrinfo failed`). 인터넷(google/supabase.com)은 정상 → 무료 플랜 Supabase 프로젝트가 장기 미사용으로 **일시정지(pause)** 된 것으로 추정. 이 상태면 로컬·배포 모두 로그인부터 전부 안 됨(코드 문제 아님).
- 대응: Supabase 대시보드에서 프로젝트 Restore 후 점검 스크립트 재실행 필요. 배포 사이트 주소는 저장소가 비공개라 확인 못 함.
- 검증: 점검 스크립트 실행 → DB 연결 단계에서 중단, API 동작 자체는 확인 못 함.

**수정 내용**
- `DEVLOG.md` — 이 항목 추가

---

## 2026-10-24 01:30 — 전체 API 개수 문의

**질문**
> 아니 그래서 API는 총 13개만있어?

**답변 요약**
- 아님 — 전부 FastAPI로 총 19개: `core.py` 13(User 4, Resume 3, Job 2, Roadmap 4) + `chat.py` 1 + `roadmap.py` 2 + `parse-pdf.py` 1 + `match.py` 2. 헬스체크 `/ping`은 제외.
- 직전 답변의 "13개"는 점검 대상인 core.py(통합분)만 가리킨 것. `backend/`의 Spring Boot 13개는 core.py와 같은 기능의 보관용이라 개수에서 제외.
- 검증: 코드 확인만, 실행 안 함.

**수정 내용**
- `DEVLOG.md` — 이 항목 추가

---

## 2026-10-24 01:34 — Supabase 재활성화 후 API 재점검

**질문**
> 지금 DB 다시 활성화하긴함

**답변 요약**
- 사용자가 일시정지됐던 Supabase 프로젝트를 Restore → 점검 재실행.
- core.py 13개: 임시 테스트 계정으로 14개 항목(토큰 없음 401 포함) 전부 통과, 계정 삭제.
- AI 기능 일부: chat(공고 3개 → 카드 3장, 2.9초), match 계산(30건, 2.6초), roadmap 생성(2.2초) 정상. 김현중 계정 데이터로 실행(비교분석 재생성은 완료 체크 보존 로직이 있어 기존 체크 유지).
- 미확인: 추천학습 생성, PDF 분석, 배포(Vercel) 사이트 — 주소를 모름.

**수정 내용**
- `DEVLOG.md` — 이 항목 추가

---

## 2026-10-24 02:15 — 배포 확인은 보류

**질문**
> 배포는 나중에하고

**답변 요약**
- 배포(Vercel) 사이트에서 core.py 동작 확인은 나중으로 미룸(사용자 결정). 확인할 때 할 일: Vercel 환경 변수에 `VITE_SUPABASE_PUBLISHABLE_KEY` 있는지, 배포 사이트 로그인 후 대시보드 이름/스펙 표시 여부.

**수정 내용**
- `DEVLOG.md` — 이 항목 추가

---

## 2026-10-24 02:17 — 다음 발표용 트러블슈팅 항목별 정리

**질문**
> 다음 발표 때 단위테스트랑 트래블 슈팅 하기로했거든? 트래블 슈팅도 근데 항목별로해서 좀 나열해야할거 같아 다 하는건 아니여도

**답변 요약**
- CLAUDE.md 10번 + 이후 작업(Gemini 503/지연, Vercel Java 미지원→FastAPI 통합, Spring Boot 한글 경로, 챗봇 카드 개수, Supabase 일시정지 등)을 6개 분야(데이터 수집 / DB·데이터 구조 / 인증·보안 / AI(Gemini) / 프론트 상태 / 서버·배포)로 나눠 나열, 발표용 추천 항목 표시(수치 비교 가능한 것 위주).
- 단위테스트: 저장소에 현재 단위테스트 없음(eval/의 RAGAS 평가만 있음) 확인 — 대상 후보(순수 함수: tech_score/career 파싱/지역 분리/기술명 정규화 등) 제안, 착수는 사용자 결정 대기.
- 검증: 문서/코드 확인만, 실행 안 함.

**수정 내용**
- `DEVLOG.md` — 이 항목 추가

---

## 2026-10-24 02:19 — 트러블슈팅 기록 누락분 정리

**질문**
> 일단 트래블 슈팅은 발표자료 만들때 할거라 지금은 굳이 안보여줘도되고 예전에 내가 오류 나오고 고친거 저장해두라한거 잘하고 있지?

**답변 요약**
- 트러블슈팅 기록 위치(CLAUDE.md 10번)를 점검해보니, 일부는 8번(진행 상황) 설명 안에만 있고 10번 목록엔 빠져 있었음 → 발표자료 만들 때 10번만 보면 되게 옮김.
- 추가한 항목: jobtech 25.8%→98.8% 보정, 챗봇 프로필 미조회, 설명/카드 영속화, AWS 캐시(+체크 보존), 신입/지역 필터 0건, match 후보·429 한도, Vercel 하위 경로 404(조원 해결), Supabase 무료 플랜 일시정지, (설계 결정) Spring Boot→FastAPI 통합.
- 앞으로도 오류를 고치면 10번 목록 + DEVLOG.md 둘 다 기록.

**수정 내용**
- `CLAUDE.md` — 10번 "실제 버그"에 8개, "설계/방향 결정"에 1개 항목 추가
- `DEVLOG.md` — 이 항목 추가

---

## 2026-10-24 02:21 — 테스트·성능지표 진행 방식 상의

**질문**
> 그럼 이제 테스트랑 성능지표 이런거 하려고 하는데 어떤식으로 할까? 단위테스트 이런거 하라는데

**답변 요약**
- 현재 상태: 단위테스트 0개(pytest 8.4.2는 설치돼 있음), 조원이 만든 챗봇 RAGAS 평가(`eval/`, 20문항, 4개 지표)만 있음.
- 제안(2학기 산출물 "테스트: 단위/통합/시스템" 기준): ① 단위 — DB/Gemini 없이 도는 순수 함수(pytest + Vitest) ② 통합 — core.py 13개 + RLS(타인 데이터 차단)를 임시 계정으로(기존 점검 스크립트를 pytest로 전환) ③ 시스템(E2E) — 시간 되면 Playwright로 핵심 시나리오 1~2개 ④ 성능지표 — API 응답시간(p50/p95), 테스트 통과율·커버리지, RAGAS 점수, 데이터 지표 ⑤ GitHub Actions로 push마다 단위테스트 자동 실행(CI 산출물 겸용).
- 착수 순서와 범위는 사용자 결정 대기.

**수정 내용**
- `DEVLOG.md` — 이 항목 추가

---

## 2026-10-24 02:28 — 단위테스트 작성 (pytest 95개 + Vitest 6개)

**질문**
> 그럼 단위테스트 하자 근데 단순 ai한테 질문하는게 단위테스트야? 너무 별로 같은데

**답변 요약**
- AI에 질문해서 답을 보는 건 평가(RAGAS)이지 단위테스트가 아님 — 단위테스트는 우리 코드의 규칙/분기를 DB·Gemini 없이(가짜 객체로) 검사하는 것이라고 설명하고 작성.
- Python `tests/` 95개(점수 공식, 검색 조건 정리, 카드 개수, Gemini 503/504 대체 모델 전환, core.py 집계/필터/토큰 검증, JSON 파싱), 커버리지 49%. 프론트 Vitest 6개(기술명 정규화). 대부분 실제 겪은 버그의 회귀 테스트.
- 작성 중 1개 실패 → 코드 버그가 아니라 내 예상값 오류(`Java(Spring)` 괄호 제거 시 `JavaSpring`)라 테스트 입력을 수정.
- 검증: `python -m pytest tests` 95 passed(1.2초), `npm test` 6 passed. 실제 DB/Gemini 호출 없음.

**수정 내용**
- `tests/` — conftest.py + 테스트 파일 5개 + requirements.txt(pytest, pytest-cov) 신규
- `frontend/src/techAliases.test.js` — 신규
- `frontend/package.json`, `package-lock.json` — vitest 2.1.9 devDependency + `npm test` 스크립트
- `CLAUDE.md` — 8번 끝에 단위테스트 현황 추가

---

## 2026-10-24 03:21 — 단위테스트 발표 자료(슬라이드) 제작

**질문**
> 음 관련 자료 만들어줄수있어?

**답변 요약**
- 단위테스트 발표용 슬라이드 10장을 claude.ai 슬라이드 아티팩트로 제작(https://claude.ai/artifact/Hm8wNqBGGGmSHH2UHcX5rk, 비공개 — 조원에게 보여주려면 Share 필요). 각 장에 발표 대본(발표자 노트) 포함.
- 구성: 표지 → 단위테스트/통합테스트/AI 평가 구분 → 가짜 객체 방식 → 결과 숫자(101개, 100% 통과, 1.7초, 커버리지 49%) → 파일별 대상 표 → 예시①(경력 문구 해석) → 회귀 테스트 → 버그별 회귀 테스트 표 → 예시②(Gemini 503 대체) → 커버리지 의미와 다음 단계.
- 숫자는 `pytest --collect-only`/커버리지로 다시 확인한 값(파일별 29/21/17/15/13 + Vitest 6). 슬라이드의 코드는 발표용으로 줄인 것(그렇게 표시함).
- 검증: 슬라이드 렌더링은 직접 확인 안 함.

**수정 내용**
- `DEVLOG.md` — 이 항목 추가 (저장소 코드 변경 없음)

---

## 2026-10-24 03:31 — 테스트를 실제로 했다는 증거 남기기 (CI + 실행 기록 + 버그 재주입)

**질문**
> 아니 근데 이렇게 그냥 했다고만하면 한지 안한지 어케알아

**답변 요약**
- 숫자만 적으면 주장일 뿐이라, 증거를 세 가지로 남김: ① GitHub Actions(제3자 기록) ② 원본 실행 출력 ③ 버그 재주입 실험.
- CI는 API 키가 없어서, .env 없는 임시 복사본에서 먼저 95개 통과 확인 후 추가.
- 버그 재주입: 복사본 코드에 예전 버그 3개(카드 개수 제한 제거 / 503 대체 전환 끔 / 연봉 NULL 제외)를 하나씩 넣으면 각각 3·3·2개 테스트가 실패, 복구하면 95개 전부 통과 — 테스트가 실제로 버그를 잡는다는 근거. 실제 코드는 안 건드림.
- 남은 확인: Actions 첫 실행 결과(저장소가 비공개라 여기선 못 봄 — 사용자가 Actions 탭에서 확인 필요).

**수정 내용**
- `.github/workflows/tests.yml` — 신규(pytest + Vitest, push/PR/수동 실행)
- `docs/test-results/` — README, pytest.txt, vitest.txt, bug-injection.md 신규
- `.gitignore` — `.coverage`, `htmlcov/` 추가
- `CLAUDE.md` — 단위테스트 항목에 증거 관련 내용 추가
- (저장소 밖) 단위테스트 슬라이드에 "실제 실행 기록", "버그를 일부러 다시 넣어봤습니다" 2장 추가(12장), CI 적용 완료 반영

---

## 2026-10-24 03:47 — 단위테스트 상세 보고서(참고용 문서) 작성

**질문**
> 그리고 발표자료처럼 만들어달라는게 아니라 어떤 방식으로 단위테스트를 했고 어떤 결과가 나왔다 이런식으로 참고용으로 보려고 하는거니까 좀더 자세히 써줘 발표자료가 아닌 단위테스트 동작과 결과를 보려고하는거니까

**답변 요약**
- 슬라이드가 아니라 참고용 상세 문서를 원함 → `docs/test-results/단위테스트_보고서.md` 작성(실행 기록과 같은 폴더, 산출물 제출용으로도 사용 가능).
- 구성: 요약 → 단위/통합/평가 구분과 대상 선정 기준 → 방식(폴더 구조, 매개변수화, 가짜 Gemini/DB/검색결과, fixture로 3개 파일 동시 검사, Vitest) → 파일별 테스트 상세 표(입력·기대 동작·관련 버그) → 결과(실행 출력, 파일별 커버리지와 안 닿은 부분 해석, 작성 중 실패 1건 원인) → 검증(버그 재주입, .env 없이 실행, CI) → 한계와 다음 단계 → 실행 방법.
- 커버리지 숫자는 `--cov-report=term-missing`으로 다시 뽑아 파일별 미실행 부분까지 확인.
- 작성 중 실패 1건에서 알게 된 한계도 기록: 괄호 붙은 검색어("Java(Spring)")는 괄호가 지워지며 붙어서 "JavaSpring"으로 검색됨(실제 문제 된 적은 없음).

**수정 내용**
- `docs/test-results/단위테스트_보고서.md` — 신규
- `docs/test-results/README.md` — 보고서 안내 추가

---

## 2026-10-24 04:01 — 단위테스트 결과를 채팅으로 정리

**질문**
> 그냥 여기다 써주셈 결과가 어케 된거야 그래서

**답변 요약**
- 보고서 대신 채팅에 결과만 정리: 101개 전부 통과(1.6초), 파일별 개수와 확인 내용, 커버리지 49%(파일별 31~62%), 작성 중 실패 1건(예상값 오류), 버그 재주입 3건 모두 해당 테스트가 실패로 잡아냄, .env 없이 통과, CI 첫 결과는 미확인.

**수정 내용**
- `DEVLOG.md` — 이 항목 추가

---

## 2026-10-24 04:22 — 코드 커버리지 개념 설명

**질문**
> 코드 커버리지는 뭐하는거임?

**답변 요약**
- 테스트를 돌리는 동안 실제로 실행된 코드 줄(문장)의 비율이라고 설명. 우리 49% = 서버 코드 1,142문장 중 565문장 실행.
- 용도: 테스트가 안 닿은 곳(빨간 부분) 찾기. 한계: 실행됐다고 검증된 건 아님(assert 없으면 의미 없음), 100%가 목표가 아님.
- 우리 경우 안 닿은 51%는 대부분 DB/Gemini가 엮인 흐름 → 통합테스트 영역.

**수정 내용**
- `DEVLOG.md` — 이 항목 추가

---

## 2026-10-24 04:48 — API 응답 시간 측정 (성능 지표)

**질문**
> 그러면 그 테스트는? 속도 테스트

**답변 요약**
- 아직 안 했던 속도 테스트를 진행. `perf/api_latency.py` 작성: 임시 계정으로 실제 Supabase·Gemini 호출, 일반 API 10회씩·AI API 2~3회씩(호출 사이 대기), 끝나면 계정 삭제.
- 결과: 일반 13개 평균 44~433ms(대부분 ~50ms, 이력서 저장 388ms·공고 검색 433ms가 가장 느림). AI: PDF 분석 2.0초, 챗봇 3.0초, 적합도 계산 3.1초, 추천 공고 조회 90ms, 추천학습 14.6초, 비교분석 16.4초(최대 30.8초).
- 비교분석 2회차에서 기본 모델이 25초 안에 답을 못 해 대체 모델로 자동 전환 → 30.8초로 끝남(전환 장치가 없던 때는 279초). 장애 대응이 실제로 동작한 것을 측정 중에 확인.
- 한계: 브라우저↔서버 네트워크 구간 제외, 배포(Vercel)에선 콜드 스타트로 더 걸릴 수 있음. AI 측정 횟수가 적음(무료 티어 한도).

**수정 내용**
- `perf/api_latency.py` — 신규
- `docs/test-results/api-latency.md` — 측정 결과
- `docs/test-results/README.md`, `CLAUDE.md` — 결과 반영

---

## 2026-10-24 05:05 — AI API 속도 개선 방법 분석

**질문**
> ai api 속도 개선을 위해서는 어떻게해야할까?

**답변 요약**
- 단계별 시간 측정(임시 계정, 캐시 없는 공고): 비교분석 1회차 5.6초(회사 가치 분석 Gemini 1.97초 + 임베딩 0.75초 + 설명 Gemini 1.6초, DB는 합쳐 0.3초 미만), 2회차 2.1초(캐시 재사용), 추천학습 4.5초(학습 계획 Gemini 3.05초 → 자격증·프로젝트 Gemini 1.21초를 차례로 호출).
- 결론: 시간의 대부분은 Gemini 응답 대기이고 우리 코드/DB는 0.3초 미만. 같은 요청이 측정 때는 16초, 이번엔 2~5초 → 가장 큰 변수는 Gemini(preview 모델) 서버 상태.
- 개선안 제시: ① 비교분석을 열 때마다 재분석하지 말고 저장된 결과를 먼저 보여주고 스펙이 바뀐 경우에만 재분석 ② 추천학습의 Gemini 2회 호출 병렬화(약 1.2초 절약), 임베딩 저장은 응답 뒤로 ③ 대체 모델 전환 기준 25초 → 더 짧게 ④ 스트리밍으로 체감 속도 개선 ⑤ 정식(GA) 모델/유료 등급 검토. 착수는 사용자 결정 대기.

**수정 내용**
- `DEVLOG.md` — 이 항목 추가 (코드 변경 없음)

---

## 2026-10-24 05:11 — AI API 속도 개선 적용 (재분석 줄이기·병렬 호출·임베딩 생략·전환 기준 단축)

**질문**
> 그래 해보자

**답변 요약**
- 직전 분석의 개선안 1~4번 적용. ① 비교분석: 입력 지문(sha256)이 지난번과 같고 체크리스트도 그대로면 Gemini 없이 저장된 결과 반환, "다시 분석하기"는 force로 항상 재분석, 스펙이 바뀌면 지문이 달라져 자동 재분석. ② 추천학습 Gemini 2회 동시 호출. ③ acceptedprofile 임베딩 생략(읽는 곳 없음 확인). ④ 대체 모델 전환 기준 25→12초.
- ①은 DB에 `roadmap_summary.input_hash` 컬럼이 필요 — 사용자가 Supabase SQL Editor에서 실행해야 함(docs/supabase_schema.sql 21번). 컬럼이 없어도 예전처럼 매번 분석하도록 처리(실제 DB에서 확인).
- 검증: 단위테스트 107개 통과(신규 12개: 재사용/스펙 변경/force/체크리스트 불일치/컬럼 없음/동시 호출). 임시 계정으로 컬럼 없는 상태 실제 실행 확인. 개선 전후 수치는 컬럼 추가 후 측정 예정.

**수정 내용**
- `frontend/api/roadmap.py` — 입력 지문 재사용, force, 병렬 호출, 임베딩 생략
- `frontend/api/chat.py`, `parse-pdf.py`, `roadmap.py` — MAIN_TIMEOUT_MS 12초
- `frontend/src/pages/Compare.jsx` — "다시 분석하기"에 force
- `docs/supabase_schema.sql` — 21번 input_hash 컬럼
- `tests/test_roadmap_speed.py` — 신규, `CLAUDE.md` — 내용 반영

---

## 2026-10-24 05:59 — AI API 속도 개선 전후 측정

**질문**
> 한번 고치고 난 후 얼마나 짧아졌는지 보자

**답변 요약**
- input_hash 컬럼 추가 확인 후 측정. Gemini 속도가 시간대마다 달라서 다른 시각의 숫자끼리 비교하지 않고, `perf/speed_ab.py`로 같은 실행 안에서 개선 전 방식(force 재분석 / 순차 실행기로 바꿔 차례 호출)과 개선 후 방식을 번갈아 3회씩 측정.
- 결과: 비교분석 다시 열기 6.02초 → 0.27초(95% 단축, 22배), 추천학습 22.25초 → 12.58초(43% 단축, 회차별 편차 큼: 30.7/17.1/19.0 → 11.4/17.0/9.3), 회사 첫 분석의 임베딩 0.55초 제거. 1·2회차에 기본 모델이 12초를 넘겨 대체 모델 전환 발생.
- 테스트 기록 갱신: 단위테스트 107개(+12), 커버리지 49% → 56%(roadmap.py 31% → 54%).

**수정 내용**
- `perf/speed_ab.py`, `docs/test-results/speed-improvement.md` — 신규
- `docs/test-results/pytest.txt`, `단위테스트_보고서.md`, `README.md`, `CLAUDE.md` — 숫자/내용 갱신

---

## 2026-10-24 06:01 — Gemini 무료 티어 한도가 측정에 미치는 영향

**질문**
> 테스트가 아마 무료버전이라 토큰 문제때문에 막힐때가 있을거야 ㅇㅇ

**답변 요약**
- 동의. 무료 티어 분당 한도(429)와 시간대별 지연 때문에 AI 측정값 편차가 큼 → 측정 결과 문서 두 곳에 "측정 환경 주의" 절 추가(호출 간 대기·적은 표본, 다른 시각 숫자끼리 비교 금지, 이번 대체 전환은 429가 아니라 12초 초과 지연, 단위테스트는 무관).

**수정 내용**
- `docs/test-results/speed-improvement.md`, `api-latency.md` — 측정 환경 주의 추가

---

## 2026-10-24 06:04 — 추가 속도 개선 실험 (생각 단계 줄이기 / 나눠서 동시 호출)

**질문**
> 좀더 빠르게 하려면 어떻게 해야할까?
> (작업 중 추가) 근데 생각단계를 줄여버리면 성능이 떨어지는거라 조금 아쉽긴한데 어떻게 생각해?

**답변 요약**
- 추천학습 프롬프트(기술 8개)로 2회씩 번갈아 실험: 현재 4.1초, A(생각 최소) 5.3초, B(3묶음 동시) 8.3초(한 회차 14.3초 튐), A+B 3.9초. 같은 방식도 회차마다 2~14초로 흔들려 차이가 잡음 수준.
- 기본 모델(gemini-3.1-flash-lite)은 원래 생각 토큰이 0(None) — 생각 단계를 줄여도 줄일 게 없어 품질·속도 모두 영향 없음. 생각 단계 low는 대체 모델(gemini-3-flash-preview)에만 적용 중이고, 기본 모델이 막힌 비상시에만 쓰여 품질 영향은 제한적.
- 결론: A/B 둘 다 채택 안 함(B는 요청 수가 3배라 무료 티어 한도에 더 빨리 걸림). 남은 실질적 방법은 스트리밍(체감), 미리 생성, 유료 등급.

**수정 내용**
- `DEVLOG.md` — 이 항목 추가 (코드 변경 없음)

---

## 2026-10-24 06:18 — 비교분석·추천학습 스트리밍 적용 (+ 대체 모델 한도 대응)

**질문**
> 스트리밍으로 일단 하자 작업만하면 단점이 없는거잖아

**답변 요약**
- 작업량 외 주의점을 먼저 설명: 챗봇은 효과 없음(제외), 추천학습은 JSON 한 덩어리라 "기술당 한 줄" 형식으로 바꿔야 함, 대체 모델 전환은 첫 조각 전까지만 가능, Vercel 배포 스트리밍은 배포 후 확인 필요.
- 서버: `/api/roadmap/stream`(체크리스트 먼저 → 설명 조각 → 완료), `/api/roadmap/learning/stream`(기술마다 → 추천 → 저장 후 완료) NDJSON 추가. 기존 API는 같은 이벤트 생성기를 모아 쓰도록 정리해 유지. 화면은 `ndjsonStream.js`로 읽고, 생성 중 뒤로 가면 늦은 이벤트 무시, 저장 전 항목은 체크 불가.
- 테스트 중 발견: ① Gemini가 가끔 첫 조각을 20~30초 늦게 보냄(4회 중 1회 27초) → 스트리밍에도 첫 조각 12초 전환 장치. ② 대체 모델 gemini-3-flash가 무료 티어 하루 20회라 실제로 소진(429) → 대체 모델이 막히면 에러 대신 기본 모델을 끝까지 기다리고 10분간 대체 모델 안 씀(3개 서버 공통). TestClient는 스트림을 모아서 받아 실제 uvicorn(8091, 측정 후 종료)으로 확인.
- 결과(같은 실행에서 번갈아 3회): 첫 내용 표시 비교분석 2.14초→0.34초, 추천학습 3.56초→1.42초, 전체 시간은 비슷.
- 검증: pytest 129개, Vitest 11개 통과, 커버리지 61%, vite build 통과. 실제 화면(브라우저)과 Vercel 배포에서의 스트리밍은 미확인.

**수정 내용**
- `frontend/api/roadmap.py` — 스트리밍 엔드포인트·이벤트 생성기·_stream_content·_JsonLineReader, 추천학습 프롬프트 분리
- `frontend/api/chat.py`, `parse-pdf.py`, `roadmap.py` — 대체 모델 실패 시 기본 모델로 복귀
- `frontend/src/ndjsonStream.js`(+테스트), `pages/Compare.jsx`, `pages/RecommendedLearning.jsx`
- `tests/test_streaming.py` 신규, `tests/test_gemini_fallback.py` 보강
- `perf/streaming_ttft.py`, `docs/test-results/streaming.md` 신규, `docs/api-spec.md`, `CLAUDE.md`, 테스트 기록/보고서 갱신

---

## 2026-10-24 10:24 — 챗봇 공고 기본 5개 + 카드 클릭 시 비교분석으로 이동

**질문**
> 지금 취업 추천해달라 하면 10개를 해주는데 개수를 지정안하면 5개만 보이게하고
> 추천해준 카드를 선택하면 해당 공고 사이트로 보내는데 공고사이트 하이퍼링크는 밑의 url 텍스트에 넣고 카드, 제목을 선택하면 해당 공고를 대상으로 목표기업 설정 후 비교분석하도록 해줘

**답변 요약**
- 기본 개수: `DEFAULT_JOBS=5` 추가, 시스템 프롬프트와 search_jobs docstring(Gemini가 보는 설명)을 "말하지 않으면 5"로, 개수 값이 없거나 숫자가 아니면 5(범위 밖은 1~10으로 자름).
- 카드: 카드 전체/제목 클릭 → 사이드바 목표기업 선택과 같은 흐름(handlePickTarget)으로 비교분석 화면 이동 후 그 공고 분석 시작. 처음 보는 공고면 기본 이력서 기준으로 새 분석(=목표기업 추가), 스트리밍 체크리스트가 오면 목표기업 목록도 바로 갱신. 원티드 링크는 url 텍스트에만, 카드 안 링크/버튼 클릭은 카드로 전파 안 되게. 카드 위에 안내 문구, hover/키보드(Enter) 지원.
- 검증: pytest 130개(기본 5개 테스트 추가, 이상한 개수 기대값 수정), Vitest 11개, vite build 통과. 브라우저에서 직접 클릭은 확인 못 함.

**수정 내용**
- `frontend/api/chat.py` — DEFAULT_JOBS, 프롬프트/docstring
- `frontend/src/pages/Dashboard.jsx`, `Dashboard.css` — ChatJobCards 클릭 동작/스타일, onPickJob 전달
- `frontend/src/pages/Compare.jsx` — 처음 보는 공고는 기본 이력서로 분석, steps 도착 시 목록 갱신
- `tests/test_chat_search.py`, `CLAUDE.md`

---

## 2026-10-24 11:39 — 비교분석 COMMENT 개편 (항목별 진단 + 추천 자격증·프로젝트)

**질문**
> (뮤즈라이브 백엔드 엔지니어 공고의 COMMENT 원문 붙여넣음) 이렇게 생성되었는데 설명이 너무 빈약한거 같은데 학습계획 생성할때 관련 자격증, 프로젝트도 추천해주는데 이 comment에도 그걸 추가해줄수있나

**답변 요약**
- 원인: 코멘트 프롬프트가 "3~5문장 일반 텍스트"라 응원 위주로 두루뭉술. 항목별 형식(한 줄 요약/갖춘 강점/우선 보완할 기술/이력서·자기소개 보완/추천 자격증/추천 프로젝트 경험)으로 바꾸고 자격증·프로젝트 규칙은 추천학습과 같게(실제 이름만, 수치·단정 금지).
- 같은 공고(job 12226)로 실제 생성해 확인: 2.8초, 항목별로 구체적 내용 생성. 그 과정에서 자기소개·프로젝트가 없는 계정인데 모델이 자기소개를 지어내 조언하는 문제 발견 → 재료가 없으면 그 항목을 쓰지 말라고 코드에서 프롬프트에 명시(`_resume_section_note`), 재확인 시 없음→항목 생략/있음→실제 내용을 짚어 조언.
- 화면: [제목] 줄을 소제목으로 표시(`commentSections.js`), 예전 형식도 그대로 표시. 기존 코멘트는 입력 지문(프롬프트 포함)이 바뀌어 다음 열 때 자동 재생성.
- 참고로 발견: 이 공고의 요구 기술에 '수출', '제작자', '서버' 같은 기술이 아닌 단어가 섞여 있음(본문을 기술 사전과 대조해 보정한 jobtech 데이터 품질 문제) — 이번엔 손대지 않음.
- 검증: pytest 136개, Vitest 16개, vite build 통과. 브라우저 화면은 미확인.

**수정 내용**
- `frontend/api/roadmap.py` — SYSTEM_PROMPT 항목별 형식, `_resume_section_note`
- `frontend/src/commentSections.js`(+테스트), `pages/Compare.jsx`, `pages/Roadmap.css` — 소제목 표시
- `tests/test_roadmap_helpers.py` — 프롬프트 항목 순서/생략 안내 테스트, `CLAUDE.md`

---

## 2026-10-24 11:44 — 요구 기술(jobtech)에 섞인 이상한 값 규모 조사

**질문**
> (뮤즈라이브 공고 비교분석 화면 캡처 — 부족 기술에 품질 관리/서버/수출/제작자) 실제로 제작자 같은 이상한 기술이 섞여있는데 데이터베이스를 보고 이러한 값들이 얼마나 있는지 확인해보자

**답변 요약**
- 원인 확인: 이 공고는 원티드 원본 skill_tags가 비어 있어서 jobtech 10개 전부가 `backfill_jobtech.py`(본문을 기술 사전과 글자 대조) 결과. '제작자'·'수출'은 회사 소개 문장에서 걸림.
- 전수 조사(읽기만): jobtech 74,847행/공고 11,916개 중 원본 태그 3,128개 공고 16,817행, 보정 8,788개 공고 58,030행(78%). `job.raw.job.detail`에 본문이 구간별(intro/main_tasks/requirements/preferred_points/benefits)로 있어서 정확히 판별 가능.
- 보정 58,030행 중 업무·자격·우대 구간에 안 나오는(회사 소개 9,923 / 복지 2,913에서만 걸린) 행 12,836개(22.1%; 한글 이름 26.7%, 영문 15.7%). 잘못 붙은 기술이 1개 이상인 보정 공고 5,801개(66%), 개발 직군 979/1,459(67%). 이걸 지우면 요구 기술 0개가 되는 공고 221개.
- 추가로 구간 안에서도 한글이 다른 단어 속에만 걸린 행 1,052개(4.2%) — '키워드'의 '워드', '기회로'의 '회로', '운영상'의 '영상', '제약사항'의 '약사', '성공시킨'의 '공시' 등(일부 '신제품 출시'처럼 맞는 것도 섞임).
- 원본 태그 공고(3,128개)는 원티드 데이터라 손대지 않는 게 맞음. 정리 방안(보정분만 업무·자격·우대 구간 + 한글 앞 경계 규칙으로 다시 매칭)을 제안, 실행은 사용자 결정 대기.
- 검증: 조사 스크립트 결과만, DB 변경 없음.

**수정 내용**
- 없음 (조사만, `DEVLOG.md` 항목 추가)

---

## 2026-10-24 11:49 — DB 전체 데이터 품질 점검

**질문**
> 이거 근데 제작자 뿐만이 아니라 무슨 현금? 이런 이상한것들도 있었어서 한번 전체적인 DB 점검이 필요할수도있어

**답변 요약**
- "현금"은 기술 이름이 아니라 추천학습 할 일 문구("IR 피칭을 위한 예상 현금 흐름 표…") — 잘못 붙은 요구 기술이 비교분석→추천학습으로 번진 것.
- `perf/db_audit.py`(읽기 전용) 작성·실행 → `docs/db-audit.md`. 발견: ① 보정 요구 기술 22.1%(12,836개) 회사 소개·복지에서만 걸림, 사용자 비교분석 부족 기술 5개·추천학습 할 일 21개가 여기서 옴 ② 마감일 지난 진행 중 공고 1,032개(크롤링 9/22~23 1회, is_closed 0건) ③ 경력 "None년 이상" 196개(크롤러 버그, 신입 필터에서 빠짐) ④ 사전 쓰레기 값(기술 6개, 자격증 4개, 사용 중인 곳 없음) ⑤ 표기만 다른 기술 중복 8묶음(Node.js/NodeJS 등) ⑥ 추천학습 옛 계획 92개. 공고/회사 중복, 빈 필드, 사용자 연결은 문제없음.
- 정리는 사용자 결정 대기(백업 후 진행 제안).

**수정 내용**
- `perf/db_audit.py`, `docs/db-audit.md` — 신규 (DB 변경 없음)

---

## 2026-10-24 12:02 — DB 정리 실행 (요구 기술 오매칭·경력 None·옛 할 일·쓰레기 값·중복)

**질문**
> 2번빼고 다하자 마감 같은 경우는 없앤만큼 또 크롤링해야하니까 마지막에 하는게 낫고 지금은 데이터 베이스 있는거로 기능 구현부터 다할래

**답변 요약**
- `cleanup_db_2026_10_24.py`(미리보기 기본, --apply 시 바꿀 테이블 전체를 backups/에 JSON 백업 후 반영) 작성·실행. 미리보기 숫자 확인 후 반영.
- 결과: 요구 기술 오매칭 연결 13,933개 삭제(3개 추가, 요구 기술 0개 공고 145→415), 경력 None 196개 → 0년 기준, 사용자 비교분석 체크리스트 7개·추천학습 옛 할 일 92개 삭제, 쓰레기 값 기술 6·자격증 4 삭제, 중복 기술 8개 합침(연결 이전).
- 재점검(`docs/db-audit-after.md`): 구간 밖 연결 22.1% → 0.0%(남은 19개는 중복 합치기로 표기가 바뀐 것뿐), 사용자 데이터 오매칭 0.
- 재발 방지: backfill_jobtech.py 대조 규칙(업무·자격·우대 구간 + 한글 앞 경계), collect_wanted.py 경력 None→0, roadmap.py가 부족 기술이 바뀌면 사라진 기술의 학습 할 일 삭제, techAliases.js 합친 이름 별칭.
- 검증: pytest 144개, Vitest 17개, vite build 통과. 2번(마감 공고 1,032개)은 다음 크롤링 때.

**수정 내용**
- `Claude Code Files/cleanup_db_2026_10_24.py` 신규, `backfill_jobtech.py`, `collect_wanted.py`
- `frontend/api/roadmap.py` — `_drop_stale_learning_todos`
- `frontend/src/techAliases.js`(+테스트)
- `tests/test_backfill_rules.py` 신규, `tests/test_roadmap_speed.py` 보강
- `perf/db_audit.py`(출력 경로 인자), `docs/db-audit.md`(정리 결과), `docs/db-audit-after.md` 신규, `.gitignore`(backups/), `CLAUDE.md`
- DB: jobtech, job.career, roadmap, learning_todo, techstack, certificate, usertech/resume_usertech(중복 합치기) 변경

---

## 2026-10-24 18:31 — 다음 작업 상의

**질문**
> 이제 뭐하징

**답변 요약**
- 남은 일을 CLAUDE.md 미착수 항목·2학기 산출물 기준으로 정리해 추천: ① 아직 브라우저로 확인 안 한 최근 변경(스트리밍, 챗봇 카드 클릭, 코멘트 개편) 직접 확인 ② 추천학습 → 캘린더 연동(핵심 가치 "To-Do로 재방문", calendar_event 테이블은 이미 있음) ③ 통합테스트(산출물) ④ 브라우저 뒤로가기(react-router) ⑤ 이력서 개선 추천 등. 마감 공고 정리·배포 확인은 크롤링/배포 때로 보류.

**수정 내용**
- 없음

---

## 2026-10-24 20:14 — 추천학습 → 캘린더 연동

**질문**
> 일단 그럼 캘린더 연동도 하자

**답변 요약**
- 실제 할 일 기간을 확인(전부 "(N일)" 형식, 계획 하나가 18~121일) → 기술 선택·시작일·공부 시간·주말 포함 설정 + 미리보기 후 넣는 방식으로 설계.
- 추천학습 화면에 "📅 캘린더에 학습 일정 넣기"(설정 창), 할 일 옆 날짜 표시, "일정 빼기", 다시 생성 시 확인창. 할 일마다 기간만큼 공부하는 날마다 일정 생성("(1/2일차)"), 완료한 할 일 제외, 다시 넣으면 교체.
- 캘린더: 학습 일정은 색 구분 + 체크박스, 체크하면 learning_todo 완료로(양방향 동기화). 연결 칸이 없는 DB에서도 일반 일정은 그대로 보이게.
- DB: `calendar_event.learning_todo_id`(on delete cascade) 추가 필요 — docs/supabase_schema.sql 22번, 사용자가 SQL Editor에서 실행해야 함.
- 검증: Vitest 26개(날짜 배치 9개 추가), vite build 통과. DB 칸 추가 전이라 실제 DB 연동·브라우저 화면은 미확인.

**수정 내용**
- `frontend/src/learningSchedule.js`(+테스트), `pages/LearningScheduleModal.jsx` 신규
- `pages/RecommendedLearning.jsx`(+css), `pages/Calendar.jsx`(+css)
- `docs/supabase_schema.sql` 22번, `CLAUDE.md`

---

## 2026-10-24 20:19 — 캘린더 학습 일정을 못 지켰을 때의 처리 방식 상의

**질문**
> 근데 여기서 그날 할 일을 못하면 어떻게 하럭야

**답변 요약**
- 현재: 자동 처리 없음. "캘린더 일정 다시 넣기"로 시작일을 다시 잡으면 완료 안 한 할 일만 다시 배치되지만, 사용자가 직접 알아차려야 하고 시간/주말 설정도 다시 골라야 함. 완료는 할 일 단위라 "3일짜리 중 하루만 함"은 표현 못 함.
- 제안: ① 밀린 학습 감지(지난 날짜인데 미완료) → 캘린더·추천학습·대시보드에 "밀린 학습 N개" 안내 + "오늘부터 다시 배치" 한 번 클릭(예전 시간/주말 설정 그대로, 완료한 건 그대로) ② 캘린더에서 지난 미완료 학습 일정 강조 표시 ③ (선택) 하루 단위 "내일로 미루기". 착수는 사용자 결정 대기.

**수정 내용**
- 없음

---

## 2026-10-24 20:24 — 밀린 학습 자동 미루기

**질문**
> 그냥 자동으로 오늘 할일을 못하면 다음 날로 미뤄서 전체적인 일정이 뒤로 밀리게 하자

**답변 요약**
- 할 일은 여러 날짜에 걸치고 완료는 할 일 단위라 "마지막 날이 지났는데 미완료"인 할 일만 밀린 것으로 정의(중간 날이 지난 건 정상). 그 마지막 날부터 뒤의 미완료 학습 일정을 오늘부터 다시 이어 배치 → 전체가 뒤로 밀림. 완료한 할 일 그대로, 주말 포함 여부는 기존 일정에서 추론, 공부 시간 유지.
- `planCatchUp`(순수 함수, Vitest 6개) + `learningCatchUp.js`(대시보드·캘린더 열 때 하루 한 번 실행, 동시 호출 1회로 합침) + 캘린더 안내 문구 + 추천학습 화면은 캘린더 변경 시 날짜/완료 다시 읽기.
- 사용자가 DB 칸(22번)을 추가해둔 것을 확인하고, 실제 Supabase에서 사용자 권한(RLS)으로 검증: 일정 넣기, 할 일 완료 상태 함께 조회, 사흘 전 시작 계획에서 밀린 할 일 2개 → 일정 3개가 오늘부터 재배치(할 일1 1일차는 그대로, 2일차 오늘, 나머지 하루씩 뒤로), 재실행 시 변화 없음, 완료 후엔 안 움직임, 다른 사용자 조회 차단, 할 일 삭제 시 일정 cascade 삭제 — 모두 통과(첫 검증 1건 실패는 테스트 기대값 오류였음). 임시 계정 삭제.
- 검증: Vitest 32개, vite build 통과. 브라우저 화면은 미확인.

**수정 내용**
- `frontend/src/learningSchedule.js`(planCatchUp, +테스트), `frontend/src/learningCatchUp.js` 신규
- `frontend/src/pages/Dashboard.jsx`, `Calendar.jsx`(+css), `RecommendedLearning.jsx`, `CLAUDE.md`

---

## 2026-10-24 20:26 — "오늘 할 일" 체크리스트가 있는지 문의

**질문**
> 그럼 오늘 할일을 TodoList로 만들어서 체크항목 표시도 만들어진건가?

**답변 요약**
- 아직 전용 화면은 없음. 체크는 캘린더(선택한 날짜 = 기본 오늘의 상세 목록·24시간 모달)와 추천학습(기술 블록 안)에서만 가능. 메뉴 "TO-DO LIST > 체크리스트"는 연결된 화면이 없는 자리표시 항목.
- 제안: 체크리스트 화면을 "오늘 할 학습" 중심으로 구현(오늘 일정 체크 + 진행률, 다가오는 일정, 목표기업별 묶음) + 메인 화면에도 오늘 할 일 요약. 착수는 사용자 결정 대기.

**수정 내용**
- 없음

---

## 2026-10-24 20:33 — "오늘 할 학습" 체크리스트 화면 + 메인 사이드바 요약

**질문**
> 오케이 하자

**답변 요약**
- 비어 있던 메뉴 "TO-DO LIST > 체크리스트"를 `TodayChecklist.jsx`로 구현: 오늘 학습 일정을 목표기업별 체크리스트 + 진행률, 내일부터 일주일 미리보기, 일정이 없으면 추천학습 바로가기, 상단에 캘린더 이동. 열 때 밀린 학습 자동 미루기 먼저 실행.
- 메인 사이드바 맨 위에 "📋 오늘 할 학습" 요약(진행률 + 최대 3개 바로 체크 + 더 보기).
- 조회/묶기/체크는 `learningAgenda.js`로 공용화 — 체크하면 learning_todo 한 칸이 바뀌어 캘린더·추천학습·체크리스트·사이드바가 같은 상태(변경 이벤트로 서로 새로고침).
- 검증: Vitest 38개(묶기 6개 추가), vite build 통과, 실제 Supabase에서 사용자 권한으로 "일정+할 일 완료+공고·회사 이름" 한 번에 조회와 체크 반영 확인(임시 계정 삭제). 브라우저 화면은 미확인.

**수정 내용**
- `frontend/src/learningAgenda.js`(+테스트), `pages/TodayChecklist.jsx`(+css) 신규
- `frontend/src/pages/Dashboard.jsx` — 체크리스트 메뉴 연결, 사이드바 요약
- `CLAUDE.md`

---

## 2026-10-24 23:04 — 학습 일정/To-Do를 "현재 목표기업" 단위로 관리

**질문**
> 야 그리고 이거 공고마다 일정 todolist가 다르잖아? 이걸 목표기업설정 이거로 관리하자 해당 목표기업의 일정으로
> (선택: 사이드바 🎯 목표 기업 = 현재 목표기업, DB에 저장)

**답변 요약**
- 사이드바 "🎯 목표 기업" 선택 바를 "현재 목표기업" 선택으로 변경 — 고르면 이동 없이 오늘 할 학습·체크리스트·캘린더의
  학습 일정이 그 기업 것만 보임. 비교분석은 "비교분석 →" 버튼으로 분리(예전엔 고르면 바로 이동).
- 선택은 `user.active_job_id`에 저장(23번), 비었거나 목표기업이 지워졌으면 가장 최근 목표기업. 컬럼이 없어도 깨지지 않음.
- 캘린더의 일반 일정은 항상 보이고, 학습 일정만 거름. 밀린 학습 자동 미루기는 전체 계획에 그대로 적용.
- 목표기업이 0개면 필터 없이 전체 표시.
- 검증: Vitest 39개 통과(+1 목표기업 필터), esbuild 문법 검사, vite build 통과. 실제 DB엔 `active_job_id` 컬럼이 아직
  없어서(조회 시 42703 확인) 저장 동작과 브라우저 화면은 확인 못 함 — SQL 실행 후 확인 필요.

**수정 내용**
- `docs/supabase_schema.sql` — 23번 `user.active_job_id` 추가
- `frontend/src/learningAgenda.js`, `learningAgenda.test.js` — `buildAgenda`에 jobId 필터 + 테스트
- `frontend/src/pages/Dashboard.jsx`, `Dashboard.css` — 현재 목표기업 상태/저장, 선택 바를 오늘 할 학습 위로, "비교분석 →" 버튼
- `frontend/src/pages/TodayChecklist.jsx` — 행을 그대로 두고 jobId로 걸러 표시, 목표기업 이름 표시
- `frontend/src/pages/Calendar.jsx`, `Calendar.css` — 학습 일정을 현재 목표기업 것만, 안내 문구
- `CLAUDE.md` — 현재 목표기업 항목

## 2026-10-24 23:26 — 캘린더 칸에는 학습 대제목만 표시

**질문**
> 너무 빽빽한데 캘린더 안에는 대제목만 써놓고
> 클릭하거나 밑의 체크리스트에서 자세히 보도록해줘
> (캘린더 월간 화면 스크린샷 — 칸마다 "AWS: RDS 데이터베이스를 생성하고 ..."처럼 긴 학습 제목)

**답변 요약**
- 칸에는 학습 일정 제목의 ":" 앞(기술명, 예: "AWS")만 쓰고, 같은 날 같은 과목이 여러 개면 칩 하나로 합침. 그날 그 과목이
  전부 완료돼야 칩이 완료 표시. 마우스를 올리면 전체 제목이 툴팁으로 보임. 직접 넣은 일반 일정은 제목 그대로.
- 자세한 할 일과 체크는 기존대로 칸을 누르면 뜨는 하루 보기, 칸 아래 그날 목록에서.
- 검증: Vitest 41개 통과(+2), esbuild, vite build 통과. 브라우저 화면은 확인 못 함.

**수정 내용**
- `frontend/src/learningSchedule.js`, `learningSchedule.test.js` — `calendarChips` + 테스트
- `frontend/src/pages/Calendar.jsx` — 월간 칸이 칩(대제목)을 그리도록
- `CLAUDE.md` — 캘린더 표시 방식 한 줄

## 2026-10-25 00:42 — AI 생성물(비교분석 코멘트·추천학습) 품질 수동 점검

**질문**
> ai들로 생성하는 것들 성능 괜찮은지 확인좀 할수있나?
> 실제로 생성한 것들이 거짓으로 꾸미거나 아니면 생성한 학습이 실제로는 별로 쓸모없거나 체계적이지 않은지 확인가능해?

**답변 요약**
- 실제 DB에 저장된 생성물 전체(비교분석 코멘트 15개, 회사 가치 분석 16개, 추천학습 할 일 136개)를 입력(공고 요구 기술·본문·경력,
  사용자 보유 기술·프로젝트)과 나란히 놓고 하나씩 대조함. 읽기 전용, 수정 없음.
- 괜찮은 점: 추천 자격증(ADsP·SQLD·리눅스마스터·정보처리기사·CCNP 등)과 학습 자료(공식 문서·프로그래머스 SQL 고득점 Kit·OWASP Top 10)는
  전부 실제로 있는 것, 지어낸 강의명 없음. 기술별 할 일은 개념→실습→결과물 순서와 기간 표기가 대부분 지켜짐.
- 문제: ① 요구 기술 목록에 없는 항목을 부족하다고 지어냄(뮤즈라이브 "품질 관리 역량", 디비엠웍스 "글로벌 비즈니스 전략", 인플루디오 "B2B 영업")
  ② 이미 가진 기술을 부족하다고 함(에스넷아이씨티: 보유한 C를 필요하다고) ③ 공고와 안 맞는 원티드 원본 기술 태그를 그럴듯하게 합리화
  (빗썸 FinOps에 TypeScript·Next.js, 네트워크 필드 엔지니어에 "백본 장비엔 C#이 필요") ④ 문맥 무시 해석: 한화시스템 공고의 HCI(하이퍼컨버지드
  인프라, Nutanix)를 UX(Human-Computer Interaction)로 보고 여정 지도·Figma 할 일 4개 생성 ⑤ 공고 요구 경력(3년 이상, 5~20년)을 신입 사용자에게
  한 번도 언급 안 함 ⑥ 학습 계획이 너무 길고 우선순위 없음(한화 44개·약 120일), 기술 간 연결 없이 비슷한 CRUD 결과물 반복, 단종된 Adobe XD 추천,
  신입에게 CCIE·CISSP 같은 고경력 자격증 ⑦ 옛 형식 코멘트는 응원 문장 위주로 구체성 낮음(새 항목별 형식은 1개뿐이라 표본 부족).
- 다음 단계 제안: 프롬프트/후처리 보완(요구 기술·보유 기술 밖 항목 금지를 코드로 검사, 경력 요건 입력, 공고 본문 문맥 전달, 계획 길이 제한·우선순위),
  그리고 자동 평가 스크립트(규칙 검사 + 채점 기준표 기반 LLM 평가)로 수정 전후를 숫자로 비교.
- 검증: 사람이 직접 대조한 점검이라 자동화된 수치는 아직 없음. 사용자 2명·공고 15개 표본이라 대표성 한계.

**수정 내용**
- 없음 (점검용 임시 스크립트는 저장소 밖 scratchpad에만 둠)

## 2026-10-25 00:49 — AI 생성물 점검 재확인: 이미 고친 것 vs 아직 남은 것

**질문**
> 저거 몇개 고친거 있지 않았냐? 다시 확인해봐

**답변 요약**
- 맞음: 바로 앞 점검 대상 대부분이 예전 프롬프트 산출물이었다(코멘트 15개 중 14개가 10/24 항목별 개편 전, 한화 학습 계획은 10/12 단계형 개편 전).
  그래서 문제였던 6건(사용자-공고)을 **현재 코드로 다시 생성**해서 비교함(DB 저장 없음, 읽기 + Gemini 호출만).
- 이미 고쳐진 것: 두루뭉술한 응원 문장(항목별 형식으로 구체적), 보유 기술을 부족하다고 하던 것(에스넷: 이제 C를 강점으로),
  요구 목록 밖 항목 지어내기 대부분(뮤즈라이브 "품질 관리", 디비엠웍스 "글로벌 비즈니스 전략" 사라짐), 학습 계획 분량(한화 44개 → 21개).
- 아직 남은 것: ① 공고와 안 맞는 원티드 원본 기술 태그를 여전히 합리화(에스넷 "C#은 윈도우 모니터링 툴 때문에 필요", WinForms 계산기 학습)
  ② 한화 HCI를 여전히 UX로 해석(학습 계획 프롬프트가 기술 이름만 받고 공고 문맥을 못 봄) ③ 공고 요구 경력(3년 이상, 5~20년)을 여전히 언급 안 함
  ④ 신입에게 CCIE·PMP 추천 ⑤ 인플루디오는 요구 기술이 "사업 전략" 하나뿐이라 "수익 모델 설계" 등을 풀어서 씀(경미)
  ⑥ 자기소개에 없던 경험(다국어 역량 등)을 추가하라는 코칭.
- 새로 발견한 버그: 학습 계획에서 Gemini가 기술을 "Linux/UNIX", "AWS/GCP/Azure"처럼 합쳐 쓰면 `_plan_rows`/스트리밍 `accept`가 이름이 안 맞아
  조용히 버림 → 한화 재생성 결과 저장 시 Docker·Kubernetes·HCI만 남고 나머지 9개 기술 할 일이 사라짐(하필 엉뚱한 HCI는 남음).
- 검증: 케이스당 1회 생성이라 매번 결과가 조금씩 다를 수 있음. 실행 중 대체 모델 한도 초과로 1건 37초 걸림.

**수정 내용**
- 없음 (재생성 스크립트는 저장소 밖 scratchpad)

## 2026-10-25 01:55 — AI 생성물 점검에서 나온 문제 수정

**질문**
> ㅇㅇ 고치자

**답변 요약**
- 앞 재점검에서 남은 문제 4가지(+버그 1) 수정. 프롬프트만으로는 확률적으로 다시 나올 수 있어서, 코드로 검사 가능한 건 코드로 막음.
  ① 합친 기술명("Linux/UNIX")에 할 일이 조용히 버려지던 버그 → `_match_plan_tech`(정확/표기 무시/나눠서 매칭), 스트리밍도 같은 이름으로 정리
  ② 학습 계획에 공고 업무·자격 발췌 전달(`_learning_prompt`, `_job_context`) → HCI를 하이퍼컨버지드 인프라로 해석 확인
  ③ 공고 요구 경력 + 이력서 합산 연차(`_career_years`)를 코멘트·자격증 제안 입력에 추가, 입력 지문에도 포함 → 5개 경력 공고 모두 차이 언급, CCIE·PMP 사라짐
  ④ 무관한 기술 태그 합리화 금지·요구 기술 밖 역량 금지·없는 경험 가정 금지 규칙 + [우선 보완할 기술] 줄 필터(`_drop_invented_gap_lines`)
- 실제 Gemini로 6건 재생성해 전후 비교(DB 저장 없음): 빗썸은 "연관 없어 보이니 우선순위 낮추라"로 바뀜, 인플루디오의 "프로젝트 리딩"은 필터가 제거.
- 남은 문제: 에스넷 C++·C#의 "필요 이유"를 여전히 지어냄, 디비엠웍스 "인도네시아어를 쓰라"는 3회 중 1회 여전히 단정(1회 생략, 1회 "있다면").
- 프롬프트가 바뀌어 기존 비교분석 코멘트는 다음에 열 때 새로 생성됨(입력 지문 변경).
- 검증: pytest 169개 통과(+25: 기술명 매칭·경력·공고 발췌·줄 필터·스트리밍), Vitest 41개, 커버리지 63%. 화면에서 직접 확인은 못 함.

**수정 내용**
- `frontend/api/roadmap.py` — 프롬프트 규칙 추가, `_career_years`/`_career_text`/`_job_context`/`_match_plan_tech`/`_learning_prompt`/`_drop_invented_gap_lines`, 갭 분석에 경력·발췌, 입력 지문에 경력
- `tests/test_roadmap_helpers.py`, `tests/test_streaming.py` — 회귀 테스트
- `docs/test-results/ai-quality-review.md`(신규), `pytest.txt`, `vitest.txt`, `README.md` — 점검 기록·테스트 출력 갱신
- `CLAUDE.md` — 점검·보완 항목

## 2026-10-25 15:55 — 다음 할 일 정리

**질문**
> 이제 뭐하지

**답변 요약**
- 추천 순서: ① 최근 기능 브라우저 직접 확인(스트리밍, 챗봇 카드 클릭, 코멘트 소제목, 캘린더 연동·칩, 체크리스트, 현재 목표기업,
  AI 품질 보완 결과 — 전부 테스트·빌드만 통과했고 실제 화면은 미확인) + 스키마 23번 SQL 실행 여부 확인
  ② Vercel 배포 후 실제 동작 확인(core.py 이전 이후 배포 미확인) ③ 다음 발표(트러블슈팅 + 단위테스트) 자료 정리
  ④ 여유 있으면 AI 생성물 자동 평가, 통합테스트(core.py + RLS), 재크롤링(마감 공고 정리), 뒤로가기(react-router).
- 검증: 해당 없음(계획 정리).

**수정 내용**
- 없음

## 2026-10-25 16:52 — 스키마 23번 SQL 설명

**질문**
> 23번 sql이 뭔ㄷ

**답변 요약**
- `docs/supabase_schema.sql` 23번 = `user.active_job_id` 칸 추가(사이드바에서 고른 "현재 목표기업"을 저장하는 칸).
- 실제 DB를 조회해보니 이미 칸이 있음 → 따로 실행할 필요 없음.
- 검증: DB에서 `user.active_job_id` 조회 성공 확인.

**수정 내용**
- 없음

## 2026-10-25 17:24 — 목표기업 삭제 시 학습 일정이 남고 사이드바가 안 바뀌던 버그

**질문**
> 비교분석에서 삭제하면 목표기업, 학습계획까지 다 삭제되는데 일정은 그대로 남아있어
> 그리고 목표기업 사이드바에서는 남아있고 실시간 반영이 안돼 f5눌러 새로고침하면 사라지긴함

**답변 요약**
- 원인 ①: 삭제 API가 `roadmap`(부족한 기술 체크리스트)만 지우고 `learning_todo`(추천학습 할 일)는 안 지웠다. 추천학습 목록은 roadmap 기준이라
  사라진 것처럼 보였지만 할 일이 DB에 남아 있었고, 캘린더 일정은 할 일에 cascade로 묶여 있어 같이 남았다. → 삭제 시 learning_todo도 지우게
  수정(일정은 cascade로 자동 삭제). 확인창 문구도 "추천학습 계획·캘린더 학습 일정도 같이 삭제"로.
- 원인 ②: 사이드바 목표기업 목록은 화면(view)이 바뀔 때만 다시 읽었다. → 비교분석이 목록을 다시 읽을 때 `targets-changed` 이벤트를 보내고
  사이드바가 받아서 바로 다시 불러오게(추가할 때도 같이 반영). 삭제 후 `calendar-events-changed`도 보내 오늘 할 학습·캘린더도 갱신.
- 이 버그로 이미 남은 데이터: 삭제된 목표기업 6곳의 할 일 124개 + 캘린더 일정 57개(뮤즈라이브). 백업 후 지우려 했으나 DB 삭제는 사용자 확인
  필요 → 확인 요청 중.
- 검증: pytest 170개(+1 삭제 순서), Vitest 41개, esbuild, vite build 통과. 브라우저에서 직접 확인은 못 함.

**수정 내용**
- `frontend/api/core.py`, `backend/.../roadmap/RoadmapController.java` — 목표기업 삭제 시 learning_todo도 삭제
- `frontend/src/learningAgenda.js` — `TARGETS_CHANGED` 이벤트 이름
- `frontend/src/pages/Compare.jsx` — 목록 갱신 시 이벤트 발송, 삭제 후 캘린더 갱신 이벤트, 확인창 문구
- `frontend/src/pages/Dashboard.jsx` — 이벤트 받으면 사이드바 목표기업 다시 불러오기
- `tests/test_core.py` — 삭제 회귀 테스트
- `CLAUDE.md` — 삭제 동작 설명

## 2026-10-25 17:39 — 삭제된 목표기업에 남아 있던 할 일·일정 정리

**질문**
> 지워줘

**답변 요약**
- 바로 앞 버그로 남은 데이터(목표기업 체크리스트가 없는 공고의 추천학습 할 일)를 정리: 공고 6곳(854, 1410, 8236, 10621, 11650, 12226)의
  할 일 124개 삭제 → 연결된 캘린더 학습 일정 57개는 cascade로 함께 삭제.
- 지우기 전에 전체 행을 JSON으로 백업(저장소 밖 임시 폴더, 개인정보 포함이라 저장소에는 안 넣음).
- 검증: 삭제 후 같은 id로 다시 조회해서 할 일 0개·일정 0개 남은 것 확인.

**수정 내용**
- 없음 (DB 데이터만 정리)

## 2026-10-25 19:36 — 다음 할 일 (재질문)

**질문**
> 이제 뭐하지

**답변 요약**
- 앞서 정한 순서 유지: ① 브라우저로 최근 기능 확인 계속(방금 고친 목표기업 삭제·사이드바 반영 포함) ② Vercel 배포 확인 ③ 다음 발표(트러블슈팅+단위테스트) 자료.
- 브라우저 확인용 체크리스트를 화면별로 정리해서 안내.
- 검증: 해당 없음(계획 정리).

**수정 내용**
- 없음

## 2026-10-25 20:35 — 비교분석 체크리스트에 이미 가진 요구 기술도 체크된 채 표시

**질문**
> 이렇게 있는 스펙은 표시 안하는게 아니라 체크가 되게 할수있나?
> (비교분석 체크리스트 스크린샷 — AWS·SQL·Spring Boot·CSS·RabbitMQ만 있고, 아래에 "내 스펙에 있지만 이 이력서엔 빠진 기술: Python, Java, JavaScript")

**답변 요약**
- 체크리스트가 배울 기술(gap)만 보여줘서 공고가 요구하는 것 중 뭘 갖췄는지 안 보였다. 비교분석 응답에 `ownedTechs`(요구 기술 중 마스터 풀에
  있는 것)를 추가하고, 배울 기술 아래에 체크된 채(수정 불가) "보유" 배지로 표시. 이력서에 빠진 건 "보유 · 이력서에 없음" 배지(기존 💡 안내도 유지).
- 보유 항목은 경력 수정(내 스펙)에서 오는 값이라 여기서 체크 해제 못 하게 함. "로드맵 완료율"은 배울 기술 기준 그대로.
- 주의: roadmap 서버(8001)를 다시 띄워야 새 응답이 나옴.
- 검증: pytest 170개(스트리밍 테스트에 ownedTechs 확인 추가), esbuild, vite build 통과. 브라우저 확인은 못 함.

**수정 내용**
- `frontend/api/roadmap.py` — 비교분석 응답(스트리밍·일반)에 `ownedTechs`
- `frontend/src/pages/Compare.jsx`, `Roadmap.css` — 보유 기술 체크된 채 표시 + 배지
- `tests/test_streaming.py` — ownedTechs 확인
- `CLAUDE.md` — 체크리스트 표시 방식

## 2026-10-25 21:08 — 지금까지 한 테스트 종류 정리

**질문**
> 야 테스트 지금 우리 단위테스트만했나?

**답변 요약**
- 자동화돼서 반복 실행되는 건 단위테스트뿐(pytest 170 + Vitest 41, GitHub Actions). 그 외에 한 것: 성능 측정(API 응답 시간·속도 개선 전후·
  스트리밍 첫 표시), 챗봇 RAGAS 평가, 버그 재주입 실험, DB 데이터 품질 점검, AI 생성물 품질 점검, 임시 계정으로 실제 DB·권한(RLS) 확인
  (Spring Boot↔core.py 13개 응답 비교 등) — 단 마지막은 일회성 스크립트라 테스트로 남아 있지 않음.
- 안 한 것: 자동화된 통합테스트(실제 DB + RLS), E2E(브라우저로 화면 흐름), 부하 테스트, 사용성 테스트. 다음으로 통합테스트 → E2E 순서 제안.
- 검증: 해당 없음(설명).

**수정 내용**
- 없음

## 2026-10-25 21:14 — 통합테스트 추가 + 이력서 권한 구멍 발견·수정

**질문**
> 통합테스트 해보자

**답변 요약**
- `tests/integration/`(15개): 실제 Supabase에 임시 계정 A·B를 만들어 core.py API와 권한(RLS)을 검사하고 끝나면 계정 삭제(남은 프로필 없는지도 확인).
  Gemini는 부르지 않고 비교분석·추천학습·캘린더가 만드는 행을 직접 넣음. `RUN_INTEGRATION=1`일 때만 실행, 평소/CI(GitHub Actions)는 skip.
- 검사 내용: 가짜 토큰 401, 회원가입 트리거로 프로필 생성·이름 변경, 프로필 사진 Storage 업로드, 이력서 저장/조회/사이드바 요약 반영/중복 없음,
  공고 검색·상세·연봉 NULL 포함, 목표기업 체크 집계, 목표기업 삭제 시 할 일·캘린더 학습 일정 cascade(일반 일정은 유지), B가 A의 목표기업·
  할 일·일정·이력서·프로필을 읽기/수정/삭제 못 함.
- 테스트가 진짜 잡는지 확인: 오늘 고친 삭제 버그를 core.py에 다시 넣으면 해당 테스트 실패 → 복구 후 통과.
- **발견한 구멍**: B가 A의 이력서를 저장하면 A 화면은 그대로지만, 관리자 권한으로 보니 B 소유 행이 A의 이력서를 가리키며 저장돼 있었음
  (연결 테이블 RLS가 행 주인만 확인). 기본키(resume_id, techstack_id) 때문에 A가 그 기술을 자기 이력서에 못 넣게 될 수도 있었음.
  → core.py·Spring Boot 이력서 저장이 소유 확인 후 아니면 404, DB 정책 강화 SQL(24번) 작성.
- 현재 상태: 15개 중 14개 통과, "DB 직접 연결도 막힌다" 1개는 24번 SQL을 실행해야 통과(사용자 실행 필요).
- 검증: 단위 pytest 171 통과 + 통합 15개 skip(평소 실행), 통합 실제 실행 14/15, Spring Boot 컴파일 확인.

**수정 내용**
- `tests/integration/conftest.py`, `tests/integration/test_core_integration.py` — 통합테스트(신규)
- `frontend/api/core.py`, `backend/.../resume/ResumeController.java` — 이력서 저장 전 소유 확인(404)
- `tests/test_core.py` — 남의 이력서 저장 404 단위테스트
- `docs/supabase_schema.sql` — 24번(이력서 연결 테이블 RLS 강화)
- `docs/test-results/integration-before-sql24.txt`, `README.md` — 첫 실행 원본 출력
- `CLAUDE.md` — 통합테스트 항목, 트러블슈팅에 권한 구멍

## 2026-10-25 21:18 — 답변 언어 정정

**질문**
> 그 갑자기 왜 영어로말해? 한국말로해줘

**답변 요약**
- 직전 통합테스트 결과 답변을 실수로 영어로 씀 → 같은 내용을 한국어로 다시 정리.
- 검증: 해당 없음.

**수정 내용**
- 없음

## 2026-10-25 21:28 — 24번 SQL 적용 후 통합테스트 15개 전부 통과

**질문**
> 여기에 써줘봐 바로 해줄게 / 했어

**답변 요약**
- 24번 SQL(이력서 연결 테이블 RLS 강화)을 채팅에 그대로 적어 줬고, 사용자가 Supabase SQL Editor에서 실행.
- 통합테스트 재실행: 15개 전부 통과("DB 직접 연결도 막힌다" 포함). 본인 이력서 저장은 그대로 동작(이력서 저장 테스트 통과)함을 확인.
- 원본 출력을 `docs/test-results/integration.txt`로 저장(토큰·이메일 없음 확인).

**수정 내용**
- `docs/test-results/integration.txt`(신규), `README.md` — 통과 기록
- `CLAUDE.md` — 24번 적용 완료 표시

## 2026-10-27 09:53 — 다음 할 일 정리 (통합테스트 이후)

**질문**
> 이제 뭐해야하지?

**답변 요약**
- 현재: 단위테스트(pytest 171 + Vitest 41, CI 자동) + 통합테스트 15개 완료. 남은 것: E2E, 배포 확인, 발표 자료, 재크롤링, 뒤로가기(react-router).
- 추천 순서: ① E2E(Playwright로 로그인→비교분석→목표기업 삭제→캘린더 반영 등 핵심 흐름 2~3개 — 최근 버그가 전부 화면 흐름에서 나와서 수동 확인을
  자동화하는 효과, 테스트 피라미드 완성) ② Vercel 배포 확인 ③ 발표 자료(트러블슈팅+테스트).
- 검증: 해당 없음(계획 정리).

**수정 내용**
- 없음

## 2026-10-28 16:17 — npm run dev만 켰을 때 챗봇 무응답 원인

**질문**
> 이거 지금 npm run dev로 locathost 들어갔는데, 챗봇이 응답이 없어. 왜이런거야?

**답변 요약**
- 원인: `npm run dev`는 화면(vite, 5173)만 띄운다. 챗봇은 vite가 `/api/chat`을 `127.0.0.1:8000`(`frontend/api/chat.py`)으로 프록시하는 구조라
  그 Python 서버가 따로 떠 있어야 한다. 포트 확인 결과 5173만 열려 있고 8000~8004는 전부 꺼져 있었음(비교분석·추천학습·PDF·추천공고·core API도 같은 이유로 안 됨).
- 해결: 프로젝트 루트에서 `.\dev-start.ps1`(서버 6개를 각 창으로 띄움). 이미 켠 vite 창과 겹치면 포트가 5174로 밀리니 기존 vite는 끄고 실행하거나, 챗봇만 필요하면 `python frontend/api/chat.py`만 추가로 실행.
- 검증: 포트 리스닝 상태만 확인함. 서버를 켠 뒤 챗봇 응답은 직접 확인 못 함.

**수정 내용**
- 없음

## 2026-10-28 16:24 — chat.py를 켰는데도 챗봇 무응답 (core.py 미실행)

**질문**
> 이거 왜 안될까 (.env 파일을 연 상태)

**답변 요약**
- .env 문제 아님: Supabase 연결, Gemini 기본·대체 모델 모두 정상. 임시 계정(확인 후 삭제)으로 /api/chat을 직접·vite 프록시 경유 둘 다 보내 200 + 공고 카드 3개 정상 응답 확인.
- 진짜 원인: 켜져 있는 서버가 vite(5173)와 chat.py(8000)뿐이고 core.py(8004)가 꺼져 있음. Dashboard가 프로필을 `springFetch('/user/me')`(= core.py)로 불러오는데,
  이게 실패하면 profile이 null이고 `handleSend`가 `!profile?.id`일 때 에러 없이 그냥 return → 전송을 눌러도 아무 반응이 없어 보임.
- 해결: `python frontend/api/core.py`(또는 `.\dev-start.ps1`로 전부) 실행 후 브라우저 새로고침(프로필은 화면 진입 시 한 번만 불러옴).
- 남은 주의점: 프로필 로딩 실패 시 조용히 무시하는 동작은 그대로(안내 메시지를 띄우도록 고칠지 사용자에게 제안).
- 검증: 서버 API 응답만 확인, 브라우저 화면에서 직접 확인은 못 함.

**수정 내용**
- 없음

## 2026-10-28 16:26 — dev-start.ps1 실행 시 "The string is missing the terminator" 파싱 에러

**질문**
> .\dev-start.ps1을 실행하면, (40번째 줄 "The string is missing the terminator: "." ParserError, 한글이 깨진 채로 표시된 에러 붙여넣음) 이런 오류가나

**답변 요약**
- 원인: `dev-start.ps1`이 BOM 없는 UTF-8로 저장돼 있었음(첫 바이트 `23 20 EB`). Windows PowerShell 5.1은 BOM 없는 스크립트를 시스템 기본 인코딩으로 읽어서
  40번 줄 `Write-Host "...한글..."`의 한글 바이트가 깨지고 닫는 따옴표가 문자열 끝으로 인식되지 않음. 코드 자체는 문제없음.
- 해결: 내용은 그대로 두고 UTF-8 with BOM으로 다시 저장(`EF BB BF`). 다시 BOM이 빠지지 않게 파일 맨 위에 주의 주석 추가.
- 검증: PowerShell 5.1 파서로 파싱 에러 0개 확인. 실제로 서버 6개 창이 뜨는지는 사용자가 실행해서 확인해야 함.

**수정 내용**
- `dev-start.ps1` — UTF-8 with BOM으로 재저장, 인코딩 주의 주석 2줄 추가

## 2026-10-28 16:31 — 챗봇 RAG 도입 방법 상의

**질문**
> 이 프로젝트 챗봇에서 RAG를 도입하고 싶어. 어떻게 하는 것이 좋을까?

**답변 요약**
- 현재 챗봇은 이미 "도구 호출형 RAG"에 가까움(검색 = `search_jobs`의 공고 제목 키워드 검색 + 프로필을 시스템 프롬프트에 넣음). 빠진 건 의미 기반 검색과
  공고 본문 근거, 일반 상담(직무·자격증)의 근거 문서.
- 추천: LangChain 같은 프레임워크 없이 이미 있는 것(Supabase pgvector, `gemini-embedding-001` 1024차원, 자동 함수 호출)으로 도구를 추가하는 방식.
  ① `get_job_detail(job_id)` — 공고 업무·자격·우대 구간을 근거로 답하기(벡터 없이 가능, 가장 쉬움) ② `job.embedding` + HNSW 인덱스 + `match_jobs` RPC로
  의미 검색(임베딩은 업무·자격·우대 구간만, 10/24 DB 정리 교훈) — 키워드 결과와 합치되 유사도 하한선 필수(10/14 "적더라도 관련 공고만" 결정과 충돌 주의)
  ③ (선택) acceptedprofile 회사 가치 분석 재사용 ④ (선택) 직무·자격증 지식 문서 — 출처·저작권 정리가 먼저.
- 평가: 이미 있는 RAGAS(`eval/`)로 도입 전후 비교, 제목에 안 걸리는 의미 질문 케이스 추가.
- 주의: 12,000건 임베딩은 무료 한도(429) 때문에 이어서 돌릴 수 있는 백필 스크립트 필요, 크롤러에도 임베딩 추가, 질문 임베딩 실패 시 키워드 검색만으로 대체.
- 검증: 해당 없음(설계 상의, 코드 수정 없음).

**수정 내용**
- 없음

## 2026-10-28 17:07 — 챗봇 RAG 1단계: 공고 상세 질문(get_job_detail)

**질문**
> 1단계부터 진행해줘.

**답변 요약**
- `get_job_detail(job_id)` 도구 추가: 공고 본문을 원티드 원본 `raw.job.detail`(1,000건 표본 전부 있음)의 소개·업무·자격·우대·복지 구간으로
  돌려주고(구간별 글자 수 상한), 원본이 없으면 description을 머리글로 나눔. Gemini는 그것만 근거로 답하도록 프롬프트에 [공고 상세 질문] 규칙 추가.
- 다음 턴에서 "두 번째 공고"를 알 수 있게 프론트가 AI 턴마다 카드 id·회사·제목을 history에 같이 보내고, 서버가 최근 3개 목록을
  시스템 프롬프트 "[화면에 보여준 공고 카드]"로 넣음(줄바꿈 제거·길이 제한). 예전 형식 요청도 그대로 받음.
- 실제 대화 테스트 1차에서 문제 3개 발견 → 수정: ① search_jobs career/location이 필수라 Gemini가 빼면 호출 실패 → 카드 0장(기존 약점) → 기본값
  ② 카드가 없는데 "두 번째 공고"를 job_id=2로 불러 무관한 공고 조회 → 보여준 카드 + 이번 턴 검색 결과만 조회 가능하게 코드로 제한
  ③ 도구 없이 이전 답변으로 지어냄 → "매번 다시 조회" 명시. 2차에선 연봉 질문을 조회 없이 "없다"고 답함 → 본문에 연봉이 적힌 공고가
  1,000건 중 10건 있어서 "넘겨짚지 말고 조회" 명시.
- RAGAS 평가: 테스트셋에 job_detail 6문항(reference_detail = 봐야 할 job_id), faithfulness 근거에 공고 본문 추가, tool_call_accuracy에 get_job_detail 비교.
- 검증: pytest 190개 통과(신규 19개 포함), Vitest 41개, vite build 통과. 실제 Gemini로 상세 6문항×2회 12/12 맞는 공고 조회(카드 없을 땐 되물음),
  기존 검색·일반 16문항 중 15개 조건 동일(1개는 프로필 없이 돌려서 생긴 차이, 회귀 아님). RAGAS LLM 채점은 못 돌림(이 PC 보안 정책이 임시 폴더
  가상환경의 pandas DLL 차단, 전역 Python엔 ragas 미설치, .env에 EVAL_USER_ID 없음). 브라우저 화면에서는 확인 못 함.
- 남은 점: 같은 공고 후속 질문은 가끔 다시 조회 안 하고 이전 답변으로 답함. 테스트셋 공고 id는 재크롤링 후 다시 골라야 함. 상세 질문은 Gemini 왕복이 늘어 3~9초.

**수정 내용**
- `frontend/api/chat.py` — `get_job_detail`, `job_sections`, `shown_cards_note`, 프롬프트 규칙, search_jobs 인자 기본값 + 찾은 공고 등록, `ChatTurn.jobs`
- `frontend/src/pages/Dashboard.jsx` — history에 카드 id·회사·제목 포함
- `tests/test_chat_detail.py` — 신규(19개)
- `eval/ragas_chatbot.py`, `eval/chatbot_testset.json` — job_detail 유형·지표
- `docs/api-spec.md`(요청 형식), `docs/test-results/pytest.txt`·`README.md`(재실행 출력), `CLAUDE.md`(챗봇 항목·트러블슈팅·테스트 수)

## 2026-10-28 17:56 — 전역 Python 대신 Anaconda py310 환경 사용 + RAGAS 채점 실행

**질문**
> 전역 python 말고, anaconda 가상환경에서 py310을 쓰고싶은데.

**답변 요약**
- `C:\Users\minve\anaconda3\envs\py310`(Python 3.10.21) 확인. 프로젝트 패키지는 pandas 말고 없어서 eval/requirements.txt(서버 의존성 포함) +
  tests/requirements.txt 설치. 코드에 3.11 이상 전용 문법 없음 확인.
- RAGAS 첫 실행에서 pip로 받은 `jiter`(openai가 씀) DLL을 Windows Application Control이 차단 → 그 패키지만 `conda install jiter`로 교체하니 해결
  (pandas는 원래 conda로 깔려 있어서 됨).
- `dev-start.ps1`: 새 창마다 `python`을 다시 찾으면 PowerShell 프로필의 conda 자동 실행이 base를 켤 수 있어서, 실행한 창에서 찾은 Python 절대 경로
  (또는 `$env:FD_PYTHON`)를 새 창에 넘기도록 변경. 조원 PC는 지금처럼 PATH의 python 사용. UTF-8 BOM 유지.
- 지난번에 못 한 RAGAS 채점(job_detail 6문항): tool_call_accuracy 1.000, faithfulness 0.900, answer_relevancy 0.511. relevancy 0점 2개는
  "어느 공고인지 되물음"(정상)과 "프로필 없음"(EVAL_USER_ID 미설정) — 지표가 되묻는 답에 0점을 주는 특성.
- 검증: py310에서 pytest 190개 통과, 서버 5개 import 확인, dev-start.ps1 PowerShell 5.1 파싱 에러 0개 + FD_PYTHON 경로 선택 확인.
  실제로 서버 창 6개를 띄워 보지는 않음.

**수정 내용**
- `dev-start.ps1` — Python 경로를 한 번 정해 새 창에 전달, conda 사용법 주석
- `CLAUDE.md` — py310 사용·DLL 차단 대처, RAGAS 결과
- py310 환경에 패키지 설치(저장소 밖), eval/results/ 결과 파일(gitignore)

## 2026-10-31 15:20 — E2E 테스트(Playwright) 4개 추가

**질문**
> 일단 테스트 해보지 뭐

**답변 요약**
- `tests/e2e/`: 진짜 브라우저(Chromium)로 화면을 눌러 보고 화면과 실제 DB를 같이 확인. 흐름 4개 — 로그인 후 메인(이름·빈 상태 안내),
  사이드바 오늘 할 학습 체크 → DB 저장, 캘린더 칸 과목명 칩 하나 + 아래 목록 전체 제목, 목표기업 삭제 → 새로고침 없이 사이드바·오늘 할 학습에서
  사라지고 DB 할 일·일정 삭제(최근 사용자 보고 버그 회귀 테스트).
- 사용자가 띄운 개발 서버와 충돌하지 않게 전용 포트 사용: `vite build` 결과를 4199에서 정적 서빙, core.py를 18004에 별도 실행, 브라우저의
  /api/core/*만 Playwright route로 그쪽에 연결. Gemini를 부르는 API는 빈 응답 처리하고 생성 결과 행을 직접 넣음. 테스트마다 임시 계정 생성·삭제.
- 처음 실행에서 고친 것(앱 버그 아님, 테스트 쪽): 브라우저를 닫을 때 진행 중 요청 때문에 다음 테스트가 깨짐 → unroute_all, "불러오는 중"일 때
  읽어서 실패 → 문구가 뜰 때까지 대기, 같은 문구가 비교분석 본문에도 있어서 엉뚱한 곳을 잡음 → 사이드바 안에서만 찾게.
- 버그 재주입: Compare.jsx의 사이드바 갱신 이벤트 한 줄을 지우면 삭제 테스트가 사이드바 대기에서 실패 → 복구 후 통과.
- 임시 계정 도우미를 `tests/live_helpers.py`로 분리(통합테스트와 공용, 통합 15개 재확인 통과).
- 검증: E2E 4개 연속 3회 통과, 단위 171 통과·19 skip, 남은 임시 계정 0, 전용 포트 정리 확인. 출력 파일에 토큰·이메일 없음 확인.

**수정 내용**
- `tests/e2e/conftest.py`, `tests/e2e/test_flows.py`, `tests/requirements-e2e.txt` — E2E(신규)
- `tests/live_helpers.py`(신규), `tests/integration/conftest.py`, `tests/conftest.py` — 임시 계정 도우미 공용화
- `docs/test-results/e2e.txt`(신규), `README.md` — 실행 기록
- `CLAUDE.md` — E2E 항목
- (같은 요청 안에서 추가) 푸시하려니 조원 커밋(10/28 "RAG 도입 및 RAGAS 평가지표 수정중")이 먼저 올라가 있어 병합: DEVLOG만 충돌 → 날짜순으로
  양쪽 항목 모두 보존. 병합 후 단위 190개(조원 테스트 19개 포함) 통과·19 skip, 통합 15 + E2E 4 통과, Vitest 41, 빌드 통과 확인. pytest.txt 재저장.

## 2026-10-31 20:25 — 테스트 마무리 여부

**질문**
> 이제 테스트 끝?

**답변 요약**
- 발표·제출 기준으로는 마무리: 단위(pytest 190 + Vitest 41, CI) → 통합 15 → E2E 4 피라미드 + 성능 측정·RAGAS·AI 생성물 점검·버그 재주입 기록까지 있음.
- 남은 빈칸(선택): E2E가 Gemini 쓰는 흐름(비교분석 생성·추천학습·챗봇)은 안 다룸(비용·결과 변동 때문에 의도적으로 제외), 부하 테스트·
  사용성 테스트 없음, AI 생성물 점검은 아직 수동. 지금은 추가 테스트보다 발표 자료·배포 확인이 우선이라고 안내.
- 검증: 해당 없음(설명).

**수정 내용**
- 없음

## 2026-10-31 20:26 — 발표용 테스트 정리(텍스트)

**질문**
> 발표 자료 만들건데 일단 테스트 우리 단위테스트 통합테스트 E2E등 어떤거 한지 ppt 말고 그냥 써줘봐

**답변 요약**
- 발표 원고 재료로 테스트 전체를 채팅에 텍스트로 정리: 테스트 전략(피라미드), 단위(pytest 190 파일별 개수 + Vitest 41), 통합 15(보안 구멍 발견 사례),
  E2E 4(전용 포트 구조), 버그 재주입 실험, CI·출력 파일 증거, 성능·AI 품질 평가, 일부러 안 한 것과 이유.
- 개수는 실제로 테스트 목록을 수집해서 확인(pytest 파일별 개수, Vitest 파일별 개수, 커버리지 66%).
- 검증: 해당 없음(정리).

**수정 내용**
- 없음

## 2026-10-31 20:31 — 단위테스트를 실제 DB로 해야 하는지 설명

**질문**
> 단위 테스트 실제 DB로 안해봤는데 실제 DB로 해야하는거 아냐?

**답변 요약**
- 아님: 단위테스트는 정의상 외부(DB·AI)를 떼어내고 우리 코드 규칙만 보는 것이 맞고, 실제 DB 확인은 통합테스트(15개)·E2E(4개)의 역할 — 이미 함.
- 가짜 DB를 쓰는 이유: 빠름(3초), 결과가 매번 같음, API 키 없는 GitHub Actions에서도 돎, 실제 데이터 오염 없음, 503·429·시간 초과처럼
  실제로는 마음대로 못 일으키는 상황도 시험 가능, 실패 원인이 우리 코드인지 바로 알 수 있음.
- 한계(가짜가 실제와 다를 수 있음)는 통합테스트가 메꿈 — 실제로 RLS 권한 구멍을 단위테스트는 못 잡고 통합테스트가 잡은 게 그 예.
- 검증: 해당 없음(설명).

**수정 내용**
- 없음

## 2026-10-31 20:46 — 테스트 발표 슬라이드 제작

**질문**
> 그럼 이걸로 일단 테스트만 ppt로 만들자

**답변 요약**
- 앞서 정리한 테스트 내용으로 12장 슬라이드 덱 생성(claude.ai 슬라이드 아티팩트, PPTX/PDF로 내보내기 가능, 비공개 — 공유는 Share 메뉴에서):
  표지 → 3단계 피라미드 → 단위테스트를 가짜 DB로 한 이유 → pytest 190 파일별 표 → Vitest 41 + 커버리지 66% → 통합테스트 15 →
  보안 구멍 사례 → E2E 4 → 버그 재주입 5건 → 테스트 외 측정(속도·RAGAS·DB 점검) → 증거·하지 않은 것 → 정리. 슬라이드마다 발표 대본(노트) 포함.
- 숫자는 전부 실제 측정·테스트 수집 값. 디자인 시스템 없음 → 네이비/아이보리 + 주황 포인트, Noto Sans KR.
- 검증: 렌더링 화면은 직접 확인 못 함(사용자 확인 필요).

**수정 내용**
- 없음 (저장소 밖 아티팩트)

## 2026-10-31 20:51 — 테스트 슬라이드 4·5쪽 자세히

**질문**
> 4,5페이지에서 설명좀 더 자세히 해주라 테스트는 많이했는데 저리 되있으니 좀 그러네

**답변 요약**
- pytest 1장(표)을 개요 1장 + 영역별 3장으로 확장: AI 장애 대응·속도·스트리밍(59), AI 결과 처리(비교분석 보조 43 + 챗봇 RAG 19),
  검색·추천 점수·일반 API·기술 추출(69). 각 파일 카드에 실제 테스트 케이스(입력 → 기대 결과)와 그 테스트가 막는 실제 버그를 표시.
- Vitest 장도 파일별 실제 케이스로 다시 씀(학습 일정 배치 17개는 7개 사례). 커버리지 66%는 pytest 개요 장으로 이동.
- 슬라이드 12장 → 15장, 뒤쪽 쪽번호 갱신, 새 장마다 발표 노트 추가. 내용은 실제 테스트 이름에서 뽑음.
- 검증: 렌더링 화면은 직접 확인 못 함.

**수정 내용**
- 없음 (저장소 밖 아티팩트)

## 2026-10-31 21:31 — 테스트 슬라이드 카드에 파일 이름 표시

**질문**
> AI 장애 대응 · 30개
> 밑에 해당 코드의 이름 test_gemini_fallback.py 이거 써주라

**답변 요약**
- 요청한 카드뿐 아니라 5~8쪽 모든 테스트 카드(14개)에 해당 테스트 파일 이름을 고정폭 글꼴로 추가. 폭이 넉넉한 카드는 제목 오른쪽,
  좁은 카드는 제목 아래. 7쪽 "공고 기술 추출 규칙"은 파일 이름이 들어가게 "기술 추출 규칙"으로 줄임.
- 검증: 렌더링 화면은 직접 확인 못 함.

**수정 내용**
- 없음 (저장소 밖 아티팩트)

## 2026-10-31 21:50 — 코드 커버리지 66% 확인

**질문**
> 코드 커버리지 이거 66%임?

**답변 요약**
- 맞음: 단위테스트(pytest 190)만 돌렸을 때 백엔드 Python(frontend/api 5개 파일, 1,587줄 중 1,043줄 실행) 기준 66%.
  파일별: roadmap 71%, chat 70%, parse-pdf 67%, core 59%, match 54%.
- 통합테스트까지 같이 돌리면 72%(core.py 59% → 94%). 프론트(JS)는 커버리지 측정 안 함. 안 덮인 부분은 주로 서버 실행부·실제 DB/Gemini
  호출 경로라 단위테스트에선 일부러 가짜로 대체한 곳.
- 검증: 단위+통합 205개 통과 상태에서 측정.

**수정 내용**
- 없음

## 2026-10-31 22:18 — 통합테스트 후에도 남은 커버리지 30%의 정체

**질문**
> 통합에서 근데 DB하는거 아닌가? 나머지 ai 부분이라 그래?

**답변 요약**
- 통합테스트는 일반 API 서버(core.py)만 실제 DB로 돌림 → core.py만 59%→94%. AI 서버 4개(roadmap/chat/match/parse-pdf)는 Gemini가 필요해서
  통합테스트에서 아예 호출하지 않았고(결과 행을 직접 넣음), 그래서 그 파일들은 단위테스트 수치 그대로.
- 남은 줄을 함수별로 집계해 보니 "AI 호출"만이 아님: ① AI 서버 안의 DB 조회 함수(_gap_analysis, _user_narrative, _load_saved_roadmap,
  user_profile_summary, _query_jobs, candidate_job_ids 등) ② API 입구·로그인 확인(*_endpoint, _verify_user) ③ 실제 Gemini 호출이 섞인 것
  (_get_or_create_accepted_profile, 자격증 제안, 임베딩) ④ 개발용 CLI·설정 에러.
- 개선 방안: AI 서버도 "실제 DB + 가짜 Gemini"로 통합테스트를 추가하면 ①②를 덮을 수 있음(제안만, 미착수).
- 검증: 커버리지 JSON의 실행 안 된 줄을 함수 단위로 집계(단위+통합 205개 기준).

**수정 내용**
- 없음

## 2026-10-31 22:25 — AI 서버 통합테스트 13개 추가 + 새 이력서 parsed_data null 버그 발견·수정

**질문**
> 응 AI 쪽이 메인인데 AI도 테스트해야지

**답변 요약**
- `tests/integration/test_ai_integration.py`(13개): 실제 DB + 가짜 Gemini로 AI 서버 4개(roadmap/chat/match/parse-pdf)를 엔드포인트부터 끝까지 검사.
  가짜 Gemini는 프롬프트 종류(비교분석/학습 계획/자격증 제안)별로 정해진 답을 주고 호출 횟수를 기록 — "같은 입력이면 AI 재호출 없음"도 검증 가능.
  회사 가치 분석이 캐시된 공고를 골라서 공유 테이블(acceptedprofile)에 가짜 내용을 쓰지 않음. 임시 계정 2개, 끝나면 삭제 + 7개 테이블 잔여 0 확인.
- 처음 실행 3개 실패: ① 가짜 토큰에 한글을 넣어 HTTP 헤더 오류(테스트 실수) ②③ **실제 버그** — 새로 만든 이력서는 저장 전까지 parsed_data가 null인데
  chat.py는 프로필 조회에서 터져 챗봇이 내 스펙 없이 답하고(예외를 삼켜서 티가 안 남), match.py는 추천 계산 전체가 실패. 실제 DB 이력서 5개 중 2개가
  이 상태. 두 파일 수정 + 단위 회귀 테스트 2개(수정 전엔 실패, 수정 후 통과 확인).
- 결과: 통합 28개(일반 15 + AI 13) 전부 통과, 단위 192개 통과. 커버리지 단위만 66→69%, 단위+통합 72→87%(roadmap 83, chat 85, match 86, parse-pdf 89%).

**수정 내용**
- `tests/integration/test_ai_integration.py`(신규) — AI 서버 통합테스트
- `frontend/api/chat.py`, `frontend/api/match.py` — parsed_data가 null이어도 처리
- `tests/test_chat_search.py`, `tests/test_match.py` — 회귀 단위테스트
- `docs/test-results/integration.txt`, `pytest.txt`, `README.md` — 실행 기록·커버리지 갱신
- `CLAUDE.md` — AI 통합테스트 항목, 트러블슈팅에 버그 추가
- (같은 요청 안에서 추가) 테스트 발표 슬라이드도 새 숫자로 갱신(단위 233, 통합 28, 커버리지 69%/87%, pytest 192, 버그 재주입 6건)하고
  "통합테스트 ② AI 서버" 장(서버별 확인 내용 + 발견한 버그 + 커버리지 72→87%)을 추가 — 16장.

## 2026-11-01 01:06 — 이제 100% 검수한 건지

**질문**
> 이제 그럼 100% 다 검수한거임?

**답변 요약**
- 아님. 백엔드 Python 코드 기준 87%의 줄이 테스트 중 한 번 이상 실행됐다는 뜻이지, 87%가 맞다고 증명된 것도 아니고 100%는 원래 목표로 삼지 않음.
- 아직 확인 안 된 것: ① 실제 Gemini 답의 품질(테스트는 가짜 Gemini, 품질은 RAGAS(챗봇)·수동 점검만, 프롬프트로만 막은 문제는 가끔 재발)
  ② 프론트 화면 대부분(Vitest는 순수 함수만, E2E는 4개 흐름 — 회원가입/OTP·비밀번호 찾기·마이페이지·경력 수정·이력서 편집·PDF 업로드·챗봇·
  비교분석 생성·추천학습·일정 넣기·모바일은 자동 테스트 없음) ③ Vercel 배포 동작 ④ 보관용 Spring Boot 코드 ⑤ 크롤러·OCR 스크립트
  ⑥ 부하·사용성 테스트 ⑦ 최근 UI 변경의 브라우저 직접 확인.
- 발표에선 "100%"가 아니라 "핵심 흐름은 3단계로 검증 + 한계는 명시"로 말하길 권장(슬라이드 15쪽 "일부러 하지 않은 것"과 맞춤).
- 검증: 해당 없음(설명).

**수정 내용**
- 없음

## 2026-11-01 01:12 — 트러블슈팅 전체 집계(영역별 개수 + 대표 사례)

**질문**
> 그럼 이제 트래블슈팅할건데 교수님이 사례 몇개만 그냥 띡 보여주는게 아니라 문제가 총 몇개 발생했고 각각의 영역에 대표적인 문제들을 보여주고 그중 몇개를 뽑아서 보여주라하거든?
> 그니까 영역은 예를들어 프론트, 백엔드, DB 등 이런거 말하는거임

**답변 요약**
- DEVLOG 전체, 커밋 기록(178개 중 수정 관련 메시지), CLAUDE.md 10번, DB 점검·AI 생성물 점검 기록에서 문제를 전부 모아 원인 1개 = 1건으로 셈.
  총 88건: 프론트 24, 백엔드 API 17, DB·데이터 15, 인증·보안 6, AI 16, 인프라·배포 10. 미해결·일부 해결 4건.
  발견 경로: 사용자 27, 점검 22, 테스트 8, 개발 중 31. 설계 방향 전환(합격률 예측 폐기 등)은 버그가 아니라 개수에서 제외.
- 심층 사례 후보: 보안(이력서 RLS 구멍, 통합테스트로 발견), DB(요구 기술 오매칭 22.1%→0%), AI(Gemini 279초 지연·503 → 대체 모델),
  프론트(인증번호 확인 후 이탈 시 세션 남음).
- 주의: 9월 초 이전·조원 단독 작업은 기록이 적어 실제보다 적게 잡혔을 수 있음. 분류는 기록을 보고 내가 판단한 것.
- 검증: 영역별·경로별 합계가 88로 맞는지 확인.

**수정 내용**
- `docs/troubleshooting.md`(신규) — 88건 전체 표(원인·해결·발견 경로), 영역·경로별 집계

## 2026-11-01 02:08 — 테스트 슬라이드 다시 열기

**질문**
> 그 ppt 좀 주라 꺼버림;

**답변 요약**
- 창을 닫은 테스트 발표 슬라이드(16장) 아티팩트를 다시 열고 링크 안내. PPTX로 받는 방법도 안내.
- 검증: 해당 없음.

**수정 내용**
- 없음

## 2026-11-01 02:14 — 트러블슈팅 발표 슬라이드 제작

**질문**
> 아 아직 트래블슈팅은 안 만들었네 만들어줘

**답변 요약**
- `docs/troubleshooting.md`(88건 집계) 기준으로 16장 슬라이드 덱 생성(테스트 슬라이드와 같은 디자인, 발표 노트 포함):
  표지 → 영역별 88건 막대 → 발견 경로(개발 31·사용자 27·점검 22·테스트 8, 영역×경로 표) → 영역 6장(대표 문제 4개씩 문제/원인/해결 표 + 그 밖에)
  → 심층 사례 선정 기준 → 사례 4장(AI 279초 지연, DB 오매칭 22.1%→0%, 보안 RLS 구멍, 인증 이탈 세션 — 상황/원인/해결 + 전후 숫자)
  → 배운 점 4가지 → 남은 4건(이유·계획).
- 숫자는 전부 기록(DEVLOG·커밋·측정 문서)에 있는 값. 렌더링 화면은 직접 확인 못 함.

**수정 내용**
- 없음 (저장소 밖 아티팩트)

## 2026-11-01 17:18 — 슬라이드 3쪽 "개발 중/사용자/점검/테스트" 뜻

**질문**
> 3페이지에 개발중, 사용자, 점검 , 테스트 이거는 뭐임?

**답변 요약**
- 문제를 "어떻게 처음 알게 됐는지"(발견 경로) 4가지로 나눈 것: 개발 중(만들다 에러를 보고 바로 고침, 31), 사용자(팀원이 써 보다 보고, 27),
  점검(문제가 보이기 전에 코드·DB·AI 생성물을 일부러 전수 대조, 22), 테스트(통합테스트·실제 계정·실제 대화·속도 측정, 8). 각각 실제 사례로 설명.
- 발표 포인트: 점검+테스트 30건은 사용자가 겪기 전에 찾은 것, 보안 6건 중 5건이 여기서 나옴.
- 검증: 해당 없음(설명).

**수정 내용**
- 없음

## 2026-11-01 20:33 — 다음 주 발표 구성(테스트 → 트러블슈팅) 검토

**질문**
> 자 그럼 이제 다음주 발표에 쓸거 만들건데 처음에 테스트 관련 어떻게 진행했는지랑 정량적 지표를 좀 보여주면 좋겠고 그다음 트러블슈팅 관련 항목별 어떤 문제들이 있었고 어떻게 고쳐서 성능을 어느정도로 올렸는지 발표하려고 하는데 어때?

**답변 요약**
- 흐름(테스트 방법·지표 → 영역별 문제 → 해결·개선 수치) 자체는 좋다고 답함. 이미 만든 테스트 덱 + 트러블슈팅 덱을 하나로 합치는 구성안 제시.
- 주의점: 88건 대부분은 "속도"가 아니라 "틀린 동작"이라 성능 수치가 없음 → 문제 종류마다 맞는 지표를 쓰자고 제안
  (속도: 비교분석 다시 열기 6.02→0.27초, 추천학습 22.25→12.58초, 첫 표시 2.1→0.3초 / 데이터: jobtech 25.8→98.8%, 오매칭 22.1%→0%
  / 검증: 커버리지 69→87%, 버그 재주입 시 테스트 실패 / 숫자 없는 버그는 "회귀 테스트로 재발 방지"). 없는 수치를 만들지 않기.
- 두 파트 연결고리: 테스트가 직접 찾은 문제 8건(권한 구멍, parsed_data null 등)으로 넘어가기.
- 검증: 해당 없음(구성 검토).

**수정 내용**
- 없음

## 2026-11-01 21:27 — 테스트 덱 + 트러블슈팅 덱 합치기(32장 → 25장)

**질문**
> 우선 합치고 뺼거 빼자

**답변 요약**
- 두 덱(각 16장)을 새 덱 하나(25장)로 합침: 1부 테스트 11장 → 연결 장 → 2부 트러블슈팅 14장. 기존 두 덱은 그대로 둠.
- 뺀 것(10장): 단위테스트 세부 4장(AI 장애·생성물·API·프론트 — 2부 영역별 문제와 겹침), "테스트 외 측정"(새 정량 지표 장과 개선 수치 장으로 나눔),
  "증거·하지 않은 것"(CI·원본 출력은 지표 장에 한 줄로), 테스트 정리 장, 트러블슈팅 표지, "자세히 볼 4건" 소개, 보안 사례(1부 "통합테스트로 찾은 보안 구멍"과 같은 내용).
- 새로 만든 것(4장): 합친 표지, "테스트 결과를 숫자로"(265개·커버리지 69→87%·재주입 6/6·RAGAS 1.000/0.900·API 44~433ms·테스트로 찾은 버그 8건),
  연결 장("테스트가 찾은 8건은 일부, 전체 88건"), "고친 뒤 얼마나 나아졌나"(속도·안정성·데이터·보안 전후 표). 숫자는 전부 기존 측정 기록에 있는 값.
- 쪽 번호 다시 매김, 사례 ④ → ③.
- 검증: 화면 렌더링은 직접 확인 못 함.

**수정 내용**
- 없음 (저장소 밖 아티팩트)

## 2026-11-01 22:18 — 합친 발표 덱 3쪽("단위테스트는 왜 가짜 DB로 했나") 삭제

**질문**
> 일단 3페이지는 없애자 별로 필요 없어보임

**답변 요약**
- 3쪽(unit-why)을 지우고 쪽 번호를 다시 매김(25장 → 24장). 2절 시작 장은 "단위테스트 ① Python"으로 옮김.
- 가짜 DB를 쓴 이유는 피라미드 장에 "DB·AI는 가짜로 대체"라고 이미 한 줄 있어서, 질문이 나오면 그걸로 답하면 됨.
- 검증: 화면 렌더링은 직접 확인 못 함.

**수정 내용**
- 없음 (저장소 밖 아티팩트)

## 2026-11-01 22:28 — 합친 발표 덱 8쪽(버그 재주입) 삭제

**질문**
> 테스트가 오류를 잡는지 버그 재주입한것도 빼자
> 필요없어보임 8페이지

**답변 요약**
- 버그 재주입 장(inject)을 지우고 쪽 번호를 다시 매김(24장 → 23장). 3절 시작 장은 "테스트 결과를 숫자로"로 옮김.
- 숫자 정리 장의 "6 / 6"(재주입 검출) 칸도 빼고, 피라미드 장에 이미 있는 실행 시간 "약 40초(단위 3·통합 17·E2E 20초)"로 바꿈. 발표 노트도 같이 수정.
  다른 장에는 재주입 언급이 남아 있지 않은 것 확인.
- 검증: 화면 렌더링은 직접 확인 못 함.

**수정 내용**
- 없음 (저장소 밖 아티팩트)

## 2026-11-01 23:52 — 발표 덱 3개 파일로 받기 안내

**질문**
> ppt 3개다 줄수있어 파일로?

**답변 요약**
- 3개 = 테스트 덱, 트러블슈팅 덱, 둘을 합친 덱. 덱 페이지 자체에 PowerPoint(.pptx)/PDF 내려받기 기능이 있어서, 각 링크를 열고 Share › Export에서 받도록 안내.
  제가 직접 .pptx 파일을 만들면 따로 다시 그리는 것이라 모양이 달라질 수 있어서, 페이지에서 받는 쪽을 권함.
- 검증: 해당 없음(안내).

**수정 내용**
- 없음

## 2026-11-02 00:10 — 앞으로 발표 수정은 합친 덱 기준

**질문**
> 두개는 냅두고 이제 합친거만 수정할게
> 만약 나머지 두개 수정할거면 따로 말을 할테니 별말 없음 합친덱으로 작업하자

**답변 요약**
- 기본 작업 대상을 합친 덱("Future Drive 테스트·트러블슈팅")으로 정함. 테스트 덱·트러블슈팅 덱은 사용자가 따로 말할 때만 수정.
  다음 대화에서도 유지되도록 메모리에 저장.
- 검증: 해당 없음.

**수정 내용**
- 없음

## 2026-11-02 00:27 — 합친 덱: 발견 경로 장 삭제, 영역별 6장 → 표 1장

**질문**
> 트러블 슈팅(합친거)에서 누가 발견한지 빼고 11페이지
> 영역별로 한페이지씩 어떤게 있는지 보여줬는데 너무 저렇게 상세하게 하는게 아니라
> 영역별로 그냥 표로 만들어서 한 슬라이드 안에 어떤게 있는지 제목만 보이라는 거였음

**답변 요약**
- 11쪽 발견 경로 장(discovery) 삭제. 2부 절 설명과 마지막 장 문구의 "발견 경로" 표현도 지움.
- 영역별 상세 6장(문제/원인/해결 표)을 지우고, "영역별 대표 문제" 표 1장(영역·건수 | 대표 문제 제목 4개씩)으로 바꿈. 제목은 기존 장의 대표 문제 그대로.
- 23장 → 17장, 쪽 번호 다시 매김.
- 검증: 화면 렌더링은 직접 확인 못 함(표가 2줄씩 줄바꿈되는 걸로 계산해 한 장 안에 들어가게 맞춤).

**수정 내용**
- 없음 (저장소 밖 아티팩트)

## 2026-11-02 18:00 — 시스템 테스트를 했는지 (학교 산출물 기준)

**질문**
> 야 우리 시스템 테스트도 해봄?
> (첨부: 학교 산출물 표 "테스트" 행 — 단위 테스트(모듈/함수), 통합 테스트(API-DB, Front-Back 연동), 시스템 테스트(전체 서비스 End-to-End 동작 검증) / 산출물: 단위 테스트 리포트, 통합·시스템 테스트 결과서(개수/진행률))

**답변 요약**
- 반쯤만 했다고 답함. tests/e2e 4개(Playwright, 실제 화면 클릭 + 실제 DB 확인)가 시스템 테스트 성격이지만 범위가 좁음:
  로그인·오늘 할 학습 체크·캘린더 표시·목표기업 삭제 4개 흐름뿐이고, Gemini는 막고 결과 행을 직접 넣어서 AI 기능(챗봇·비교분석 생성·추천학습 생성·PDF 분석)은 안 거침.
  배포 사이트(Vercel)가 아니라 로컬 전용 포트(빌드한 화면 + core.py)에서 돎. 시스템 테스트 결과서(개수/진행률) 형식의 문서도 없음.
- 제안: 화면·기능 기준 시나리오 표를 만들어 배포 사이트에서 실제 Gemini까지 포함해 돌리고(자동 가능한 건 E2E로, AI처럼 답이 매번 다른 건 수동 체크) 통과/실패를 결과서로 정리.
- 검증: tests/e2e 파일 목록과 CLAUDE.md 기록으로 확인.

**수정 내용**
- 없음

## 2026-11-02 18:22 — 시스템 테스트 구축·실행 (22개 자동 + 3개 수동), 버그 2건 발견·수정

**질문**
> 시스템 테스트 까지 다 하자

**답변 요약**
- `tests/system/` 신설. E2E와 달리 AI를 막지 않고 서비스 전체를 실제로 씀.
  - 서빙: 화면(vite build)과 API 5개(chat/roadmap/parse-pdf/match/core)를 Vercel처럼 한 주소(전용 포트 4299)에서 서빙
    → 브라우저 요청을 안 가로채고 스트리밍도 그대로.
  - 흐름: 임시 계정 한 명이 로그인부터 로그아웃까지 S01~S22를 순서대로 진행.
    프로필·사진·자기소개 → 경력 수정 → 이력서 PDF 분석(AI) → 챗봇 공고 3개·상세 질문·기록 복원(AI) → 비교분석 생성·재열기·검색 추가·추천 공고(AI)
    → 추천학습 생성(AI) → 캘린더 일정 넣기 → 오늘 할 학습 체크 → 일반 일정 → 채용공고 DB 필터 → 목표기업 삭제 → 모바일 탭 → 로그아웃.
  - AI 판정: 문장 대신 화면 표시 + DB 저장 + 규칙(카드 개수, 코멘트 형식 등)으로 판정.
  - 실행 옵션: `RUN_SYSTEM=1`일 때만 돎. `SYSTEM_BASE_URL`로 배포 사이트도 가능, `SYSTEM_SHOT_DIR`이면 실패 화면 저장.
- 이메일 인증번호가 필요한 회원가입·비밀번호 찾기·변경 3개는 수동 항목으로 결과서에만 넣음(미실시).
- 결과: 1차 전체 실행 21/22 통과(약 1분 10초).
- 찾은 버그 2건(단위·통합·E2E는 전부 통과하던 상태):
  ① 채용공고 DB "신입" 필터가 항상 0건 — `ilike '신입'`인데 DB엔 연차만 있음(챗봇은 10-14에 고쳤는데 이 화면은 그대로) → 연차 0 시작 규칙으로 수정, 재실행에서 S19 통과.
  ② 목표기업을 삭제해도 분석 코멘트(roadmap_summary)가 남음 — 삭제 API 누락 + 본인 삭제 권한 없음 → core.py·Spring Boot 수정 + 스키마 25번(본인 삭제 정책) 추가.
     **실제 DB 적용은 사용자가 SQL Editor에서 실행해야 함**, 그 전까진 S20 실패.
- 테스트 쪽 오류 3건도 고침(서비스 버그 아님): 이름 공백 규칙, "답변 준비 중" 말풍선을 답으로 셈, 스트리밍 중간에 개수 셈.
  로그아웃 후엔 시작 화면이 아니라 로그인 화면이 정상이라 S22 기대값도 수정.
- 검증: 시스템 테스트 실제 실행(원본 `docs/test-results/system-before-sql25.txt`), 단위테스트 192개 통과, AdminJobs.jsx 문법 확인(esbuild).
  배포 사이트에서는 아직 안 돌림.
- 트러블슈팅 집계 88 → 90건(F25, B18, 발견 경로 "테스트" 8 → 10). 발표 덱 숫자는 아직 88 기준.

**수정 내용**
- `tests/system/conftest.py`, `tests/system/test_system.py` — 신규(시스템 테스트 22개)
- `frontend/src/pages/AdminJobs.jsx` — 신입/경력 필터를 연차 0 시작 규칙으로
- `frontend/api/core.py`, `backend/.../roadmap/RoadmapController.java` — 목표기업 삭제 시 roadmap_summary도 삭제
- `docs/supabase_schema.sql` — 25번 roadmap_summary 본인 삭제 정책
- `tests/test_core.py` — 삭제 단위테스트에 roadmap_summary 추가
- `docs/test-results/시스템테스트_결과서.md`, `system-before-sql25.txt`, `README.md` — 결과서·원본 출력
- `docs/troubleshooting.md` — F25·B18 추가(90건), `CLAUDE.md` — 8번 테스트·10번 트러블슈팅 갱신

## 2026-11-02 18:23 — 시스템 테스트에서 통과 못 한 1개가 무엇인지

**질문**
> 1개 통과 못한건 뭐임?

**답변 요약**
- S20 "목표기업을 삭제하면 학습 할 일과 일정까지 지워진다". 체크리스트·할 일·캘린더 일정은 지워졌는데 분석 코멘트(roadmap_summary) 1행이 DB에 남아서 실패.
- 원인 두 가지: 삭제 API가 그 테이블을 안 지웠고(코드 수정 완료), 그 테이블엔 본인 삭제 권한이 없음(스키마 25번, 실제 DB 적용 대기).
  화면에선 목표기업이 사라져 보여서 사용자는 모르지만, 같은 공고를 챗봇 카드로 다시 추가하면 예전 분석의 이력서 선택을 이어받는 식으로 남은 데이터가 쓰일 수 있음.
- 검증: 해당 없음(설명).

**수정 내용**
- 없음

## 2026-11-02 18:31 — 합친 발표 덱에 시스템 테스트 반영

**질문**
> 그럼 이제 ppt 업데이트 해줘

**답변 요약**
- 합친 덱("Future Drive 테스트·트러블슈팅") 17장 → 18장.
- 새 장 "시스템 테스트 — 서비스 전체를 실제 AI까지"(8쪽, E2E 다음):
  - 시나리오 묶음 3개(S01–07 계정·스펙·이력서, S08–14 챗봇·비교분석, S15–22 학습·일정·마무리)
  - 숫자 3개: 21/22 통과(S20은 DB 권한 적용 후 재실행), 실제 Gemini 시나리오 7개, 새로 찾은 버그 2건
- 피라미드를 4단계로(맨 위 시스템 22개·약 1분, 칸 높이를 줄여 한 장에 맞춤).
- 숫자 갱신:
  - 테스트 265 → 287개, 테스트가 찾은 버그 8 → 10건
  - 문제 88 → 90건, 해결 84 → 86건, 프론트 24 → 25, 백엔드 18
  - 영역별 막대 길이도 다시 맞춤
  - 발표 노트·절 설명까지 함께 고침
- 주의: "해결 86건"은 B18(분석 코멘트 잔존)을 해결로 센 것 — 코드는 고쳤지만 DB 권한(스키마 25번)은 아직 미적용. 발표 전에 적용하고 시스템 테스트를 다시 돌려야 숫자가 맞음.
- 검증: 화면 렌더링은 직접 확인 못 함.

**수정 내용**
- 없음 (저장소 밖 아티팩트)

## 2026-11-02 18:36 — 합친 발표 덱을 받은 템플릿 양식("파랑 베이지 모던")으로 다시 디자인

**질문**
> 혹시 양식을 이렇게 해줄수 있나?
> (첨부: "파랑 베이지 모던 팀 프로젝트 프레젠테이션.pdf" 16쪽 템플릿 — 위 회청 띠·옆 하늘색·아래 베이지 띠, 흰 액자 + 모서리 점 4개, "01 제목" + 점선, 색 머리 탭이 달린 카드, 목차·감사합니다 장)

**답변 요약**
- 합친 덱 18장 → 20장으로 다시 그림.
  - 내용·발표 노트는 그대로, 목차 장과 감사합니다 장을 추가.
  - 템플릿 요소: 배경 띠 3개, 흰 액자, 모서리 점, 장식 번호 + 회청 제목 + 점선, 베이지/하늘색 머리 탭 카드, 베이지 머리 행 표.
  - 글꼴: 제목 Do Hyeon, 본문 Noto Sans KR.
- 섹션 번호: 01 테스트 전략 ~ 05 테스트 결과(1부), PART 2 표지, 06 개요 ~ 10 배운 점·남은 문제(2부). 쪽 번호 꼬리말은 템플릿처럼 뺌.
- 액자 안 공간이 예전보다 작아서 카드·표 문구를 조금 줄임(숫자·사실은 그대로).
- 템플릿 색이 연해서 제목·작은 글씨만 조금 진하게 해 대비를 맞춤.
- 템플릿의 사람 사진은 쓰지 않음.
- 이전 디자인은 scratchpad merged-before-restyle 폴더와 아티팩트 이전 버전에 남아 있음.
- 검증: 화면 렌더링은 직접 확인 못 함.

**수정 내용**
- 없음 (저장소 밖 아티팩트)

## 2026-11-02 18:44 — 발표 덱: 본문을 액자 세로 가운데로

**질문**
> 화면 보면 내용부분(빨간 네모로 내가 해놓은곳)이 너무 위로 쏠린 느낌인데 전체적으로 내용을 가운데 쪽으로 오게해줘
> (첨부: 01 테스트 전략 장 스크린샷 — 피라미드가 위에 붙고 아래가 비어 있음)

**답변 요약**
- 제목+점선 장 16장: 제목은 위에 두고, 그 아래 본문 전체를 남은 공간의 세로 가운데에 오도록 감싸는 칸을 넣음.
- 아래 여백도 조금 줄여서 본문이 액자 가운데쯤에 오게 함.
- 표지·목차·PART 2·감사합니다는 이미 가운데 정렬이라 그대로 둠.
- 검증: 화면 렌더링은 직접 확인 못 함.

**수정 내용**
- 없음 (저장소 밖 아티팩트)

## 2026-11-02 20:16 — 발표 덱: 1부에 속도(성능) 테스트 장 추가 여부 검토

**질문**
> 속도 테스트한거 앞에 테스트쪽에 하나 추가할까?

**답변 요약**
- 추가 권장. 지금 1부엔 응답 시간이 "테스트 결과" 장의 타일 하나(44~433ms)뿐이고, 개선 전후(95%·43% 단축)는 2부 "개선 수치" 장에 있음
- 제안 구성: 시스템 테스트 다음에 "성능 테스트 · API 응답 시간" 1장 — 측정 방법(임시 계정, 실제 Supabase·Gemini, 일반 13개 10회·AI 6개 2~3회)과 일반/AI 응답 시간 표(`docs/test-results/api-latency.md`). 개선 전후는 2부에 그대로 둬서 중복 피함, "테스트 결과" 장의 응답 시간 타일은 다른 지표로 교체 검토
- 사용자 확인 후 작업 예정

**수정 내용**
- 없음

## 2026-11-02 20:18 — 발표 덱: "05 성능 테스트 · API 응답 시간" 장 추가

**질문**
> 응 (바로 위 제안대로 성능 테스트 장 추가 진행)

**답변 요약**
- 시스템 테스트 다음에 성능 테스트 장 추가: 측정 방법(임시 계정, 실제 Supabase·Gemini, 일반 10회·AI 2~3회) + 일반 API 13개(묶어서 5줄)·AI API 6개 평균 응답 시간 표 + "시간 대부분은 Gemini 대기, 우리 코드+DB는 0.3초 미만 → 2부에서 개선" 한 줄. 수치 출처는 `docs/test-results/api-latency.md`
- 뒤 장 번호 한 칸씩 밀림(테스트 결과 06, 트러블슈팅 07~11), 목차도 갱신. 개선 전후 수치는 2부 개선 결과 장에 그대로 둠
- "테스트 결과" 장의 응답 시간 칸(44~433ms)은 새 장과 겹쳐 "시스템 테스트 21/22"로 교체, 발표 노트도 맞춤
- 게시 시 "1시간 전 페이지에서 저장된 버전"을 덮었다는 경고가 나옴 — 페이지에서 직접 고친 게 있으면 사라졌을 수 있음(사용자에게 안내)
- 검증: 생성 파일 번호·노트 확인, 실제 화면 렌더링은 확인 못 함

**수정 내용**
- 발표 덱(합친 덱) — perf 장 추가, metrics·toc·2부 장 번호 수정 (저장소 파일 수정 없음)

## 2026-11-02 20:40 — 발표 덱: 왔다갔다하는 흐름 정리 (버그 이야기는 2부로)

**질문**
> 야 근데 조금 피피티가 왔다갔다하는 느낌이야 좀 정돈되면 좋겠는데

**답변 요약**
- 원인: 1부(테스트) 중간에 버그 사례 장("통합테스트로 찾은 보안 구멍")과 AI 통합테스트 장의 "발견한 버그" 상자가 끼어 있어 테스트 설명 → 버그 이야기 → 다시 테스트 → 2부에서 또 버그로 오감. 커버리지도 장마다 69→87 / 72→87로 다르게 적혀 있었음
- 원칙: 1부는 "어떻게 테스트했나 + 결과 숫자", 2부는 "어떤 문제가 있었고 어떻게 고쳤나"만
  - 보안 구멍 장을 2부 심층 사례 ③ 보안으로 옮김(사례 4건: AI → DB → 보안 → 프론트·인증), 사례 형식(4단계 카드 + 숫자 3개)으로 통일
  - 1부 통합테스트 두 장은 하단에 "찾은 버그 1건 · …" 한 줄로만 표시, AI 장의 버그 상자는 빼고 표를 넓게
  - 커버리지는 "단위 69% → 통합 포함 87%" 한 가지로 통일 (단위 장 제목도 "커버리지 69%"로)
- 장 수 21장 그대로, 목차 번호 변경 없음. 지운 내용 없음(옮기거나 한 줄로 줄임)
- 검증: 생성 결과·노트 확인, 생성 스크립트 재실행해도 결과 동일 확인. 실제 화면 렌더링은 확인 못 함

**수정 내용**
- 발표 덱(합친 덱) — unit-py·integ·integ-ai·hole·case-ai·case-fe 장, 장 순서 (저장소 파일 수정 없음)

## 2026-11-02 21:28 — 발표 덱: "남은 문제 4건" 장 삭제

**질문**
> 마지막 20페이지 남은 문제도 없애자

**답변 요약**
- "11 남은 문제 4건" 장 삭제 → 20장. 배운 점 다음에 바로 감사합니다
- 그 장을 가리키던 문구도 정리: 목차 "배운 점과 남은 문제" → "배운 점", 2부 표지 "남은 4건은 이유와 계획까지" → "나머지 4건은 미해결·일부 해결", 발표 노트 3곳("마지막에 말씀드리겠습니다"/"뒤에서 설명하겠습니다"/"세 건을 자세히" → 네 건)
- 개요 장의 "미해결·일부 해결 4건 — …" 한 줄은 남김(남은 문제를 물으면 여기서 답할 수 있게)
- 검증: 장 순서·남은 참조 문구 없음 확인, 화면 렌더링은 확인 못 함

**수정 내용**
- 발표 덱(합친 덱) — remaining 장 삭제, toc·bridge·overview·lessons 장 (저장소 파일 수정 없음)

## 2026-11-03 13:38 — 로컬 실행 방법 안내

**질문**
> 이 프로젝트 사이트를 로컬로 실행하려는데, 무엇을 하면 될까?

**답변 요약**
- `dev-start.ps1`이 Python 서버 5개(chat 8000, roadmap 8001, parse-pdf 8002, match 8003, core 8004) + vite를 새 창 6개로 띄우고, vite가 `/api/*`를 각 포트로 프록시하는 구조라고 안내.
- 현재 PC 상태 확인: 루트 `.env`(GEMINI_API_KEY/SUPABASE_URL/SUPABASE_SERVICE_KEY), `frontend/.env`(VITE_ 2개), `frontend/node_modules` 모두 있음(값은 보지 않음).
  PATH의 `python`은 전역 Python 3.13이라, 그대로 실행하면 의존성이 설치된 py310이 아니라 3.13이 잡힘 → `$env:FD_PYTHON`로 py310 경로 지정 또는 Anaconda Prompt에서 `conda activate py310` 후 실행하라고 안내.
- Supabase 무료 플랜 자동 일시정지 가능성(접속 안 되면 대시보드에서 Restore)도 안내.
- 검증: 실제로 서버를 띄워 보지는 않음.

**수정 내용**
- 없음

## 2026-11-03 13:42 — 챗봇 RAG 전환: 진행 과정과 현재 구현 범위 정리

**질문**
> 이 프로젝트에서 챗봇을 RAG로 만들고싶어. 어떤 과정을 거치면 되고, 어디까지 제작되어 있을까?

**답변 요약**
- 현재(1단계, 도구 호출형 RAG) 완료: Gemini 자동 함수 호출로 search_jobs(제목 키워드 + 신입/지역 필터)·get_job_detail(원티드 원본 구간별 본문) 조회 후 그 결과만 근거로 답변, 사용자 프로필을 시스템 프롬프트에 주입, 보여준 카드만 상세 조회하도록 코드로 제한, RAGAS 평가(job_detail 6문항 tool_call_accuracy 1.000·faithfulness 0.900)와 단위/통합 테스트 있음.
- 미구현(2단계, 벡터 검색): job 테이블에 embedding 컬럼 없음(docs/supabase_schema.sql 기준), project/acceptedprofile의 vector(1024) 컬럼은 비어 있음, 벡터 인덱스·검색 RPC 없음 → 지금은 제목에 단어가 없으면 못 찾음. pgvector 확장과 임베딩 함수(match.py embed_many, gemini-embedding-001 1024차원)는 이미 있어서 재사용 가능.
- 제안 순서: 임베딩 대상 결정(제목+업무+자격+우대, 회사소개·복지 제외) → 컬럼+HNSW 인덱스 → 백필 스크립트(429 대비 재시도·이어하기) → match_jobs RPC(마감·신입·지역 필터 포함) → chat.py에 키워드+벡터 하이브리드 검색 → RAGAS에 의미 검색 문항 추가해 전후 비교.
- 검증: 코드·스키마 파일만 읽음, 실제 DB 컬럼 상태는 조회하지 않음.

**수정 내용**
- 없음

## 2026-11-03 13:49 — 챗봇 RAG 2단계(벡터 검색) 착수: 스키마·백필 스크립트·하이브리드 검색

**질문**
> 바로 시작해줘

**답변 요약**
- 실제 DB 확인(읽기만): 공고 12,061건 전부 is_closed=false, job.embedding 컬럼·match_jobs 함수 없음, 샘플 300건 모두 원티드 원본 구간 보유(제목+업무+자격+우대 길이 중앙값 660자, 상위 10% 1,429자) → 공고 1건 = 벡터 1개로 결정.
- 스키마 25번: job.embedding vector(1024) + match_jobs RPC(신입/경력·지역 조건은 키워드 검색과 같은 규칙, service_role만 실행). HNSW 인덱스는 where 조건이 좁으면(예: 부산) 후보를 먼저 뽑고 거르는 방식이라 0건이 될 수 있어 일부러 안 만듦 — 1.2만 건이면 정확 검색으로 충분.
- 백필 스크립트: 업무·자격·우대만 임베딩(회사 소개·복지 제외 — jobtech 보정 22% 오매칭과 같은 이유), RETRIEVAL_DOCUMENT, embedding이 빈 것만 채워 이어하기 가능, 429면 60초 쉬고 재시도, id가 identity라 upsert 대신 행별 PATCH.
- chat.py: search_jobs에 query 인자(맨 뒤 — 기존 위치 인자 호출 호환) 추가, 제목 키워드 결과와 벡터 결과를 RRF로 합침. 컬럼/함수 없음·임베딩 실패 시 키워드 결과만(예전과 동일). VECTOR_MIN_SIMILARITY는 0.0(거르지 않음)으로 두고 백필 후 실제 질문으로 보정 예정.
- 검증: py310 pytest 203개 통과(새 11개: RRF·하이브리드·실패 시 대체·유사도 기준·임베딩 글 규칙), 32개 skip(통합/E2E). 백필 --dry-run은 컬럼 없음 안내로 정상 종료. **25번 SQL은 아직 DB에 적용 안 됨(사용자가 SQL Editor에서 실행 필요), 실제 벡터 검색은 미확인.**

**수정 내용**
- `docs/supabase_schema.sql` — 25번(job.embedding, match_jobs, 실행 권한)
- `Claude Code Files/backfill_job_embedding.py` — 신규(공고 임베딩 백필)
- `frontend/api/chat.py` — 임베딩 상수, _embed_query/_vector_job_ids/_rrf_merge/_fetch_jobs, search_jobs query 인자·하이브리드, 시스템 프롬프트에 query 안내
- `tests/test_chat_search.py` — 기존 fixture가 벡터 검색을 막도록 + 하이브리드 테스트 7개
- `tests/test_job_embedding.py` — 신규(임베딩 글 규칙 4개)
- `tests/integration/test_ai_integration.py` — 챗봇 검색 테스트에서 질문 임베딩도 가짜로(실제 Gemini 호출 방지)
- `CLAUDE.md` — 8번 AI 챗봇에 RAG 2단계 진행 상황

## 2026-11-03 14:11 — 25번 SQL 적용 후 공고 임베딩 백필 시작 (무료 한도 무한 대기 버그 수정)

**질문**
> sql 실행했어

**답변 요약**
- 적용 확인: job.embedding 컬럼 조회 정상, match_jobs RPC 200 응답.
- 백필 첫 시도(--limit 200)가 10분 넘게 0건 — Gemini 무료 티어 임베딩 한도가 분당 30,000토큰인데 100건 묶음 하나가 그 자체로 한도를 넘어서, 60초 쉬고 같은 묶음을 다시 보내도 영원히 429였다(출력도 버퍼에 막혀 안 보였음). 실제 공고 20건 측정: 중앙값 379토큰·최대 1,068·2.29자/토큰.
  → 묶음을 토큰 추정치(9,000)로 자르고, 최근 60초 전송량이 27,000을 넘지 않게 기다리고(Pacer), 429면 응답의 "retry in Ns"만큼 쉬고, 출력 줄 버퍼링. 목록 조회가 가끔 500이라 페이지 1000→500 + 5xx 재시도.
- 200건 시험 188초(분당 약 64건) → 전체 약 3시간, 백그라운드로 전체 백필 시작(끊겨도 재실행하면 이어서).
- 200건 기준 유사도: 관련 질문 상위 0.70~0.77, 맞는 공고가 없는 질문("간호") 1위 0.614 → 기준값 0.65 근처 예상, 전체 백필 후 확정.
- 검증: tests/test_job_embedding.py 8개 통과(묶음 크기·대기·429 대기시간 회귀 테스트 4개 추가). 전체 백필 완료는 아직.

**수정 내용**
- `Claude Code Files/backfill_job_embedding.py` — 토큰 기준 묶음(make_batches)·Pacer·retry_delay·조회 재시도·줄 버퍼링
- `tests/test_job_embedding.py` — 회귀 테스트 4개

## 2026-11-03 14:11 — API 토큰을 거의 안 쓰고 공고 찾는 방법

**질문**
> api 토큰을 거의 사용하지 않고 공고를 찾는 방법은 없어?

**답변 요약**
- 지금 방식의 토큰: 공고 임베딩은 1회성 약 500만(무료 티어, 시간만 듦, 이후 새 공고만), 검색당 질문 임베딩 수십 토큰 — 챗봇 답변 자체(원래 있던 비용, 대략 수천 토큰)에 비하면 아주 작음(정밀 측정은 안 함). 임베딩 한도는 모델별이라 챗봇 답변 모델 한도와 별개(429 응답의 quota metric으로 확인), 일일 한도 여부는 미확인.
- 토큰 0 대안: 로컬 임베딩 모델(bge-m3 등, 질문 임베딩도 같은 모델이어야 해서 Vercel 배포가 어려움), Supabase 내장 gte-small(영어 위주라 한국어 품질 우려), DB 텍스트 검색(동의어 못 찾음, 본문 검색은 2026-10-14에 무관 공고 섞여서 뺀 이력).
- 추천: 지금 방식 유지. 결정은 사용자에게 맡김.

**수정 내용**
- 없음

## 2026-11-03 14:12 — 현재 RAG 적용 상태 확인

**질문**
> 지금은 일단 RAG로 한거지?

**답변 요약**
- 검색→근거로 답변하는 RAG 구조 자체는 1단계(도구 호출로 DB 공고 조회 후 그 결과만 근거로 답변)부터 이미 동작.
- 벡터 검색(2단계)은 코드·스키마 적용까지 완료, 아직 미완: 백필 진행 중(조회 시점 39/11,861건 + 시험 200건), 유사도 기준값 0.0(거르지 않음)이라 지금 로컬 챗봇은 채워진 일부 공고 중 무관한 것도 섞일 수 있음, RAGAS 전후 비교 안 함, 커밋 안 함(배포 사이트는 영향 없음).

**수정 내용**
- 없음

## 2026-11-03 14:13 — 백필 진행 여부 확인

**질문**
> 지금 공고 임베딩 백필 하는중이야?

**답변 요약**
- 실행 중 확인(python 프로세스 14:10 시작). 진행 58/11,861건(+ 시험 200건). 시작 직후 429로 53초 쉬어서 남은 시간 추정이 일시적으로 길게 나옴 — 정상 속도(분당 약 64건)면 약 3시간.

**수정 내용**
- 없음

## 2026-11-03 14:15 — 백필 일시정지 (커밋 전)

**질문**
> 지금 잠시 일시정지하고 커밋할건데, 이따가 다시 해달라고 하면 해주나?

**답변 요약**
- 백필 프로세스 중지 확인(실행 중인 프로세스 0개). 임베딩 채워진 공고 370/12,061건 — 빈 것만 채우는 구조라 재실행하면 이어서 함.
- 주의 안내: 지금 chat.py를 푸시하면 배포 사이트에서도 벡터 검색이 켜지는데, 유사도 기준값이 0.0이고 370건만 채워져 있어 무관한 공고가 섞일 수 있음 → 커밋만 하고 푸시는 백필·기준값 보정 후 권장.

**수정 내용**
- 없음

## 2026-11-03 14:16 — 백필 결과 저장 위치 설명

**질문**
> 근데 백필을 어디다 저장하는거야?

**답변 요약**
- Supabase(Postgres) `job` 테이블의 `embedding` 컬럼(vector(1024), 25번 SQL로 추가)에 공고 행마다 1개씩 저장 — 로컬 파일 없음. 스크립트가 공고별로 PATCH(`id=eq.N`)로 그 칸만 채움.
- 용량: 1개당 약 4KB(1024 × 4바이트) → 전체 약 50MB(무료 플랜 500MB 안). 챗봇은 `match_jobs` 함수로 이 컬럼과 질문 벡터를 비교. 확인은 Table Editor의 job 테이블 embedding 칸.

**수정 내용**
- 없음

## 2026-11-03 14:20 — 백필 재개 + RAGAS 전후 비교 준비

**질문**
> 다시 계속 진행해줘

**답변 요약**
- 백필 재개: 이미 채운 370건 건너뛰고 남은 11,691건 진행 중(백그라운드, 약 3시간).
- RAGAS 준비: context_relevance 판정 근거가 제목·회사·기술 태그뿐이라, 제목엔 없지만 업무가 맞는 공고(벡터 검색의 목적)를 관련 없다고 채점할 수 있어서 주요 업무 앞 300자를 근거에 추가 — 2026-11-03 이전 결과의 context_relevance와는 직접 비교 불가(전후 비교는 같은 스크립트로 --no-vector 유무만 바꿔 실행).
  --no-vector(벡터 검색 끄기), --id-prefix(문항 고르기) 옵션, 결과 meta에 vector_search·기준값 기록. 테스트셋에 "제목에 없는 표현" semantic 7문항(1개는 신입·서울 조건) 추가.
- 검증: 스크립트 문법·JSON 파싱만 확인. RAGAS는 임베딩 한도를 백필과 같이 써서(answer_relevancy) 백필 후 실행 예정.

**수정 내용**
- `eval/ragas_chatbot.py` — 주요 업무 근거(_job_tasks), --no-vector, --id-prefix, meta 기록
- `eval/chatbot_testset.json` — semantic-01~07 추가
- `Claude Code Files/backfill_job_embedding.py` — (추가, 14:30) 저장(PATCH) 중 `RemoteDisconnected`로 스크립트 전체가 중단됨(724건 채운 시점) → 연결 오류/5xx면 1·2·4·8초 쉬고 최대 5번 재시도, 60초 timeout. 재실행해 남은 11,337건 진행 중. 단위테스트 8개 통과(재시도 자체 테스트는 없음).

## 2026-11-03 14:44 — 백필이 무료 티어 하루 1,000건 한도에 막힘

**질문**
> 지금 계속 백필중이야?

**답변 요약**
- 실행은 되고 있었지만 429로 60초씩 쉬며 헛돌던 중. 실제 429 응답 확인: `EmbedContentRequestsPerDayPerUserPerProjectPerModel-FreeTier`, 값 1,000 — 묶음 안 공고 1건이 요청 1건으로 계산됨. 초기화까지 약 2시간 16분(한국 17시 무렵).
  → 남은 11,195건은 무료로는 약 11~12일. 앞서 안내한 "약 3시간"은 분당 한도만 보고 낸 추정이라 틀렸음(일일 한도는 미확인이라고 했던 부분).
- 챗봇 질문 임베딩도 같은 1,000건을 써서, 백필이 한도를 다 쓰면 그날 챗봇 벡터 검색도 막힘(키워드 검색으로 대체 동작).
- 백필 중지. 하루 한도면 헛돌지 않고 안내 후 종료하도록 수정(is_daily_limit). 현재 866/12,061건 채움.
- 참고: 공고 카테고리 상위 518(2,888건, 원티드 개발 직군으로 추정 — 확인 안 함), 523(2,205), 507(2,070).
- 검증: tests/test_job_embedding.py 9개 통과(하루 한도 회귀 테스트 추가).

**수정 내용**
- `Claude Code Files/backfill_job_embedding.py` — is_daily_limit, 하루 한도면 SystemExit
- `tests/test_job_embedding.py` — 하루 한도 테스트 1개

## 2026-11-03 14:47 — 임베딩 백필에 출력 토큰이 필요한지

**질문**
> 이거 백필할때는 출력 토큰은 필요없는거야?

**답변 요약**
- 필요 없음. 임베딩은 글을 생성하지 않고 숫자 1,024개(벡터)를 돌려줘서 입력 토큰만 계산됨(과금도 입력 기준). 백필에서 걸리는 한도는 입력 토큰 분당 30,000과 요청 하루 1,000건(429 응답으로 확인) 두 가지. 챗봇 답변(generate_content)은 입력+출력 둘 다 들고 한도도 별도.

**수정 내용**
- 없음

## 2026-11-03 14:48 — 백필 중지 확인 + 다른 컴퓨터로 옮기기 위한 푸시

**질문**
> 그러면 일단 멈춰주고, 이따가 다시 시작할게. 다른 컴퓨터에서 진행할거라 일단 푸시해도 될까?

**답변 요약**
- 백필 프로세스 0개(이미 중지) 확인. 진행 상태는 DB(job.embedding, 866/12,061건)에 있어서 다른 컴퓨터에서 재실행하면 이어서 함.
- 푸시 주의: main에 올리면 Vercel 연동 설정에 따라 배포 사이트에서도 벡터 검색이 켜질 수 있음(기준값 0.0, 866건만, 질문 임베딩이 하루 한도 공유) → 별도 브랜치 푸시 권장, 사용자에게 선택 요청.
- 다른 컴퓨터 준비물: .env(git에 없음), Python 의존성(frontend/requirements.txt, eval/requirements.txt), 백필 재실행 명령.
- 참고: 이 PowerShell PATH엔 git이 없어 GitHub Desktop 내장 git 사용.

**수정 내용**
- 없음 (커밋/푸시 방식은 아래 선택 결과에 따름)
- (결정) 사용자: 푸시하지 않고 나중에 이 컴퓨터에서 이어서 하기로 함 — 커밋/푸시 안 함, 변경은 작업 폴더에 그대로.

## 2026-11-03 19:46 — 다다음주 졸업작품 전시회 준비 상담

**질문**
> 헐 나 다다음주 졸업작품 전시회래 어떡해 떨려;

**답변 요약**
- 전시회는 발표와 달리 관람객이 직접 써 보는 형식이라, 시연이 안 깨지는 게 가장 중요하다고 정리
- 지금 알려진 위험 요소: Supabase 무료 플랜 자동 일시정지, Gemini 무료 한도·preview 모델 지연, 배포 사이트 미검증(시스템 테스트를 SYSTEM_BASE_URL로 아직 안 돌림), SQL 25번 미적용, 브라우저 뒤로가기 이슈
- 제안: 데모 계정 미리 채워두기, 배포 사이트 시스템 테스트, 시연 영상 백업, 1분 소개 멘트·자주 받을 질문 정리 — 원하면 같이 진행

**수정 내용**
- 없음

## 2026-11-03 19:48 — 전시회보다 진행사항 발표 준비 먼저

**질문**
> 아냐 일단 그전 진행사항 발표 먼저 준비해야지

**답변 요약**
- 우선순위를 다음 주 진행사항 발표(테스트·트러블슈팅 합친 덱, 20장)로 되돌림
- 덱에 남은 일 정리: SQL 25번 적용 후 시스템 테스트 22/22로 숫자 갱신(시스템·테스트 결과 장, 표지 문구), 화면 넘김 확인(내용 넘침), 발표 시간에 맞춘 노트 다듬기, 예상 질문 정리, PPT/PDF 내보내기(Share › Export)

**수정 내용**
- 없음

## 2026-11-03 19:49 — 발표 덱: "배운 점" 장을 뺄지 검토

**질문**
> 일단 덱 마지막에 배운점도 빼느거 어때? 쓸모있나?

**답변 요약**
- 남기는 쪽 권장: 빼면 덱이 개선 결과 표에서 끝나 결론 장이 없음. 90건을 "그래서 무엇을 바꿨나"로 묶는 유일한 장이고, 4개 교훈 각각이 1부 테스트 단계(실제 DB·실제 AI까지 올라간 이유)와 이어져 1·2부를 연결함
- 다만 사례 장과 예시가 겹침(이력서 권한·13,933개·실제 이메일) → 빼도 내용 손실은 크지 않음. 발표 시간이 빠듯하면 빼고, 한 줄로 줄여 개선 결과 장 아래에 붙이는 절충안도 제시
- 사용자 결정 대기

**수정 내용**
- 없음

## 2026-11-03 19:59 — 발표 덱 3쪽(피라미드) 시간 표기 설명

**질문**
> 3페이지에 약 3초 2초 1초 이거 뭐임?

**답변 요약**
- 피라미드 각 칸의 "약 N초"는 그 단계 테스트 전체를 한 번 돌리는 데 걸린 시간. 원본 출력 기준: 단위(pytest) 3.51초, 통합 16.20초, E2E 19.18초, 시스템 72.74초(약 1분 10초) — 덱에는 약 3초·17초·20초·1분
- "약 2초/1초"로 보인다면 표기가 다르게 보이는 것이라 화면 확인 요청. 의미가 바로 안 읽히니 "실행 약 3초"처럼 라벨을 바꾸는 안 제시

**수정 내용**
- 없음

## 2026-11-03 20:02 — 발표 덱: 테스트 실행 시간을 "약 N초" 대신 실제 기록값으로

**질문**
> 너무 근데 대충한느낌 아냐? 3초 이러면?

**답변 요약**
- 반올림한 "약 3초/17초/20초/1분"을 저장된 원본 실행 기록 값으로 교체
  - 단위 3.86초 = pytest 192개 3.51초(`pytest.txt`) + Vitest 41개 0.35초(`vitest.txt` Duration 347ms) — 예전 "약 3초"는 pytest만 본 값이었음
  - 통합 16.20초(`integration.txt`), E2E 19.18초(`e2e.txt`), 시스템 1분 13초 = 72.74초(`system-before-sql25.txt`)
  - 테스트 결과 장 "약 40초" → 39.24초(단위+통합+E2E 합)
- 피라미드 칸 글자도 "233개 · 실행 3.86초"처럼 무슨 시간인지 보이게 바꿈, 발표 노트 2곳도 같은 숫자로
- 게시 중 페이지에서 저장된 새 버전이 있다는 충돌이 나서 읽어 비교 — 내용은 내 이전 사본과 동일해 잃은 것 없음
- 주의: 시스템 테스트는 SQL 25번 적용 후 다시 돌리면 시간도 바뀌니 그때 같이 갱신
- 검증: 생성 파일 숫자 확인, 화면 렌더링은 확인 못 함

**수정 내용**
- 발표 덱(합친 덱) — pyramid·metrics 장 (저장소 파일 수정 없음)

## 2026-11-03 20:04 — 발표 덱: 피라미드에서 실행 시간 표기 삭제

**질문**
> 그냥 초를 뺴는건 어떰?

**답변 요약**
- 3쪽 피라미드 칸을 개수만 남김(233개 / 28개 / 4개 / 22개), 발표 노트의 시간 문장도 "그래서 단위가 가장 많고 시스템은 핵심 흐름 22개만"으로 교체
- "06 테스트 결과" 장의 실행 시간 칸(39.24초)은 지표라서 남겨 둠 — 실행 시간을 물으면 거기서 답할 수 있음
- 검증: 생성 파일 확인, 화면 렌더링은 확인 못 함

**수정 내용**
- 발표 덱(합친 덱) — pyramid 장 (저장소 파일 수정 없음)

## 2026-11-03 20:07 — 발표 덱: E2E 장이 도움이 되는지 검토

**질문**
> 야 그리고 E2E테스트는 원래 안해도 되는건데 우리가 추가로한거 잖아? 저게 도움이 될까?

**답변 요약**
- E2E만의 가치: AI를 막아서 결과가 매번 같고 Gemini 비용 없이 19초 → 코드 고칠 때마다 돌릴 수 있음. 시스템 테스트는 실제 AI라 1분 넘고 호출 비용·응답 차이가 있어 자주 못 돌림. 즉 "매번 돌리는 화면 검사"와 "가끔 돌리는 전체 검사"의 역할 분담
- 약점: E2E로 새로 찾은 버그는 없음(갱신 이벤트를 지우면 실패하는 것만 확인). 시스템 테스트가 범위도 넓고 버그 2건을 찾아 발표에선 더 강함
- 권장: 피라미드에는 남기고, E2E 단독 장은 시스템 테스트 장과 합치거나 빼기. "필수는 아니지만 추가로 했다"는 한 줄은 플러스 요소로 말할 수 있음
- 사용자 결정 대기

**수정 내용**
- 없음

## 2026-11-03 20:14 — E2E 테스트가 무엇을 검사하는지 설명

**질문**
> E2E는 뭘 테스트 하는거임?

**답변 요약**
- E2E = 실제 브라우저(Playwright, 크롬)를 띄워 사람처럼 클릭하고, 화면 결과와 실제 DB를 둘 다 확인하는 테스트. AI(Gemini)는 막고 결과 데이터를 직접 넣음
- 4개(`tests/e2e/test_flows.py`): 로그인 후 내 이름·빈 상태 안내 / 사이드바 "오늘 할 학습" 체크 → DB 저장 / 캘린더 칸엔 과목명 하나, 아래 목록엔 전체 제목 / 목표기업 삭제 → 새로고침 없이 사이드바에서 사라지고 DB 할 일·일정도 삭제
- 통합테스트(API만 호출, 화면 없음)와 달리 "버튼을 눌렀을 때 화면이 바로 바뀌는지"를 봄 — 예: 삭제 후 사이드바 갱신은 API 테스트로는 못 잡음

**수정 내용**
- 없음

## 2026-11-03 20:28 — 성능 테스트 장에 "고친 뒤" 값 추가 (API 응답 시간 재측정)

**질문**
> 야 그리고 9페이지에 성능테스트 값만 나오는데 우리 고친 이후 값도 보여줘야하는거 아냐?

**답변 요약**
- 확인해 보니 9쪽 표(`api-latency.md`, 2026-10-24 04:48 측정)는 속도 개선(같은 날 05:11 적용) **전** 값이었음 → 지금 코드로 `perf/api_latency.py` 재실행(임시 계정, 실제 Supabase·Gemini, 끝나고 계정 삭제, 전부 200)
- 결과(평균): 비교분석 16.4 → 2.1초(1회차 4.7초, 다시 열기 0.98·0.48초 — 입력 같으면 AI 재호출 없음), 추천학습 14.6 → 5.9초(AI 호출 2개 동시). 손대지 않은 챗봇 3.0→2.4초·PDF 2.0→2.3초·적합도 3.1→3.6초·일반 API 44~433→47~468ms는 비슷
- 9쪽을 "고치기 전 → 고친 뒤" 표로 바꿈. 두 측정은 날짜가 달라 Gemini 상태 차이가 섞인다는 점을 장 아래와 노트에 명시하고, 순수 효과는 같은 시간대 A/B(2부 개선 결과, 95%·43%)로 연결
- 검증: 측정 스크립트 정상 종료(exit 0), 화면 렌더링은 확인 못 함

**수정 내용**
- `docs/test-results/api-latency.md` — 2026-11-03 재측정 결과로 갱신
- `docs/test-results/api-latency-before.md` — 예전(개선 전) 결과 보관 + 머리말
- `docs/test-results/README.md` — 두 파일 설명
- `CLAUDE.md` — 성능 지표 항목에 재측정 결과
- 발표 덱(합친 덱) — perf 장

## 2026-11-03 20:30 — Gemini 사용량 소진 시 "다시 쓸 수 있는 시각" 팝업 가능 여부

**질문**
> 야 이건 ppt 이야기 아니고 제미나이 호출 다 사용하면 재사용 시간 팝업창 뜨게 가능하냐?

**답변 요약**
- 가능. 지금은 429가 나면 SDK 재시도 → 대체 모델 → 그래도 안 되면 화면엔 "생성에 실패했어요" 같은 일반 오류만 뜸(chat/roadmap/parse-pdf/match 공통)
- Gemini 429 응답에 어떤 한도인지(분당/하루)와 분당 한도면 대기 시간(retryDelay)이 들어 있음 → 서버가 "다시 쓸 수 있는 시각"을 계산해 돌려주고 프론트가 공통 팝업으로 표시
  - 분당 한도: "약 N초 뒤"
  - 하루 한도: 태평양 시간 자정에 초기화 → 한국 시간 오후 5시(서머타임 중엔 오후 4시)
- 주의: 무료 키는 프로젝트(키) 단위라 한 사람이 다 쓰면 모든 사용자에게 팝업이 뜸, 스트리밍 API는 오류 이벤트로 따로 전달해야 함, 실제 429를 일부러 내기 어려워 테스트는 가짜 오류로
- 사용자 결정 대기 (구현 여부)

**수정 내용**
- 없음

## 2026-11-03 20:37 — DEVLOG가 GitHub에 올라가는 이유 문의 → 그대로 유지

**질문**
> 야 자꾸 나 물어본거까지 깃허브에 다 올리는데 이거 왜이러냐
> (이어서) 아냐 이거 조원 보라고하게 냅둬

**답변 요약**
- 원인: CLAUDE.md 0번 규칙(요청마다 DEVLOG 기록) + DEVLOG.md가 git 추적 파일이라 커밋 시 같이 올라감("DEVLOG: …" 커밋 여러 개)
- 사용자 결정: 조원이 볼 수 있게 지금처럼 유지 — 규칙·git 설정 변경 없음

**수정 내용**
- 없음

## 2026-11-03 20:52 — Gemini 사용량 한도 팝업 (다시 쓸 수 있는 시각 표시)

**질문**
> 일단 사용량 한도 팝업 만들고 나중에 대체해도 되지?

**답변 요약**
- 지금 팝업을 만들고 나중에 유료 키로 바꿔도 됨(키만 바뀌고 코드는 그대로, 한도에 덜 걸릴 뿐)
- 서버(chat·roadmap·parse-pdf.py): 429 오류에서 quotaId로 하루/분당 한도 구분 → 다시 쓸 수 있는 시각 계산
  - 하루 한도: 미국 태평양 시간 자정 = 한국 오후 5시(서머타임 중 4시). Windows Python엔 시간대 DB가 없어 서머타임 규칙 직접 계산
  - 분당 한도: Gemini가 준 retryDelay(없으면 60초)
  - 응답: 429 + {detail, quota: {kind, retryAt}}, 스트리밍은 error 이벤트에 quota. 한도가 아닌 오류는 예전처럼 502
- 화면: `aiQuota.js`(이벤트·문구) + Dashboard에 `AiQuotaModal` 하나 — "내일 오후 5시 이후에 다시 시도해 주세요", 분당이면 남은 초가 1초씩 줄어듦. 챗봇·비교분석·추천학습·PDF 분석 연결
- match.py(추천 공고)는 원래 한도에 걸려도 관련성 점수만 중립값으로 계산을 계속해서 제외
- 검증: pytest 215 통과(+23, 단위 커버리지 69→73%), Vitest 50 통과(+9), 변경 화면 파일 esbuild 문법 확인. 실제 429는 일부러 낼 수 없어 가짜 오류로만 테스트 — 실제 팝업 화면은 확인 못 함
- 주의: 테스트 수·커버리지가 바뀌어 발표 덱의 "단위 233개 · 커버리지 69%"와 저장된 실행 기록(pytest.txt 215·73%)이 이제 다름

**수정 내용**
- `frontend/api/chat.py`, `frontend/api/roadmap.py`, `frontend/api/parse-pdf.py` — `_quota_info`/`_quota_response`, 엔드포인트·스트리밍 오류에 한도 정보
- `frontend/src/aiQuota.js`(신규), `frontend/src/components/AiQuotaModal.jsx`·`.css`(신규)
- `frontend/src/ndjsonStream.js`, `frontend/src/pages/Dashboard.jsx`, `frontend/src/pages/Resume.jsx` — 한도면 팝업 이벤트, 팝업 장착
- `tests/test_quota.py`(신규), `frontend/src/aiQuota.test.js`(신규), `frontend/src/ndjsonStream.test.js` — 테스트
- `docs/test-results/pytest.txt`, `vitest.txt` — 실행 기록 다시 저장
- `CLAUDE.md` — 기능 설명

## 2026-11-03 20:58 — 덱 숫자 갱신·실제 팝업 확인은 보류

**질문**
> 이거는 걍 일단 미뤄야지 뭐

**답변 요약**
- 발표 덱 숫자(단위 233개·커버리지 69% vs 지금 실행 기록 265개·73%) 갱신과 한도 팝업 실제 화면 확인은 보류
- 남은 일 목록: SQL 25번 적용 후 시스템 테스트 22/22 재실행, 덱 숫자 갱신, 실제 한도 상황에서 팝업 문구 확인, 커밋

**수정 내용**
- 없음

## 2026-11-03 21:05 — 발표 덱: 영역별 대표 문제에서 인프라 항목 교체

**질문**
> 13페이지에 인프라 배포 쪽에 배포사이트 SpringBoot 불가랑 파일위치 한글명 DB무료버전이라 멈춘거는 트러블 슈팅에 넣기 좀 그러니까 다른거 넣자

**답변 요약**
- 13쪽 "인프라·배포 10" 줄에서 Spring Boot 배포 불가(I1)·한글 경로(I3)·DB 자동 일시정지(I4)를 빼고, `docs/troubleshooting.md` 6절의 다른 항목으로 교체
  - 공고 대부분이 이미지라 HTML 파싱 불가(I10, 스크린샷 + OCR) · 크롤링 중 연결 끊겨 수집 중단(I5, 재시도 + 이어하기) · 배포에서만 API 404(I2, 유지) · 보안 정책이 평가 도구 실행 차단(I8, conda로 교체)
- 발표 노트도 "인프라는 크롤링·배포·개발 환경처럼 코드 밖의 문제"로, 사례 수 "세 건" → "네 건"으로 고침
- 전체 개수(인프라 10건, 총 90건)와 `docs/troubleshooting.md`는 그대로 — 덱 대표 항목만 바꿈

**수정 내용**
- 발표 덱(합친 덱) — areas 장 (저장소 파일 수정 없음)

## 2026-11-03 21:34 — 발표 덱: 심층 사례 순서를 영역별 대표 문제 표 순서로

**질문**
> 야 그리고 트래블 슈팅 사례 순서대로 해주라 영역별 대표문제 위에서부터 아래로 순서대로 정렬좀

**답변 요약**
- 영역 표 순서(프론트엔드 → 백엔드 → AI → DB → 인프라 → 인증·보안)에 맞춰 사례 장 순서 변경: ① 프론트·인증 → ② AI → ③ DB·데이터 → ④ 보안 (예전: AI → DB → 보안 → 프론트·인증)
- 백엔드·인프라는 사례 장이 없어 건너뜀. 발표 노트의 "첫 번째/두 번째/세 번째/마지막 사례" 문구, 통합테스트 장의 "→ 2부 사례 ③" → "④", 구간(섹션) 시작점도 같이 맞춤
- 검증: 생성 결과 번호 확인, 화면 렌더링은 확인 못 함

**수정 내용**
- 발표 덱(합친 덱) — case-fe·case-ai·case-db·hole·integ 장, 장 순서 (저장소 파일 수정 없음)

## 2026-11-03 21:49 — 발표 덱: 백엔드·인프라 심층 사례 추가 (사례 6건)

**질문**
> 벡엔드랑 인프라도 넣자

**답변 요약**
- 영역 표 순서대로 사례 6장: ① 프론트·인증 → ② **백엔드** → ③ AI → ④ DB → ⑤ **인프라** → ⑥ 보안 (덱 22장)
- ② 백엔드 = 챗봇 "신입"·"서울, 경기" 조건 검색 0건(troubleshooting B3·B4): DB 경력 칸에 "신입" 값 없음 + Gemini가 말 안 한 조건 추측·지역 통째 검색 → 연차 0 시작 규칙·지역 나눠 검색·"직접 말한 조건만". 같은 원인이 시스템 테스트에서 채용공고 DB 화면(F25)으로 재발견된 것까지
- ⑤ 인프라 = 채용공고 12,061건 수집(I10·I5): 공식 API 승인 막힘 → 공고 본문이 이미지라 HTML 파싱 불가 → 스크린샷 + OCR, 원티드 직접 수집 / 연결 끊김 → 재시도 + 이어서 수집
- 숫자는 실제 DB를 읽기 전용으로 세서 넣음(2026-11-03): 공고 12,061 · 회사 2,785 · career='신입' 0건 vs 연차 0 시작 1,890건 · 주소 '서울, 경기' 통째 0건 vs 서울 또는 경기 10,598건(시 이름 확장 전 기준)
- 노트의 사례 순서 문구, 목차·영역 장 노트("영역마다 한 건씩"), 통합테스트 장 "→ 사례 ⑥" 맞춤
- 검증: 생성 결과 확인, 화면 렌더링은 확인 못 함

**수정 내용**
- 발표 덱(합친 덱) — case-be·case-infra 장 추가, case-ai·case-db·hole·integ·areas·toc 장 (저장소 파일 수정 없음)

## 2026-11-03 22:10 — 발표 덱: 인프라 사례를 "배포에서만 404"로 교체

**질문**
> 인프라 쪽 트러블 슈팅 별로인데

**답변 요약**
- 기존 인프라 사례(채용공고 12,061건 수집)는 버그를 찾아 고친 이야기라기보다 수집 방식 전환(설계 결정)에 가깝고 개선 숫자도 없어서 약했음
- 남은 인프라 항목 중 실제 버그인 I2로 교체: 배포 사이트에서만 추천학습 HTTP 404 → 로컬에서 서버를 끄면 500이 나와 배포 쪽으로 좁힘 → Vercel이 파일 하나를 한 경로에만 연결해 하위 경로 미도달(로컬 프록시는 통째로 넘겨서 안 보임) → `vercel.json` rewrite, 추천 공고 조회도 함께, 이후 일반 API도 같은 방식(지금 3개)
- 근거: DEVLOG 2026-10-14 20:58 항목, `frontend/vercel.json`. 발견은 조원
- 검증: 생성 결과 확인, 화면 렌더링은 확인 못 함

**수정 내용**
- 발표 덱(합친 덱) — case-infra 장 (저장소 파일 수정 없음)

## 2026-11-03 22:13 — 발표 덱: "90건에서 배운 것"을 앞으로의 원칙으로

**질문**
> 90건에서 배운것을 앞으로 방침으로 해서 좀더 고급화하자

**답변 요약**
- 카드 4개(교훈만 나열) → "겪은 일 → 앞으로의 원칙 · 적용" 4줄 구조로 재구성, 제목 "90건에서 배운 것 → 앞으로의 원칙", 목차도 "배운 점과 앞으로의 원칙"
  - 화면은 증거가 아니다 → 완료 = 화면과 DB 둘 다 확인 (적용: 통합·E2E·시스템 테스트가 DB까지 확인)
  - 한 건이 보이면 전체를 본다 → 같은 원인 쓰는 곳을 전부 찾아 함께 고침 (13,933개 / 신입 필터 재발 사례)
  - AI는 프롬프트보다 코드로 → 코드로 검사 가능한 규칙은 코드로, 남은 2건은 자동 평가로 재발률 추적
  - 가짜 환경 밖으로 → 실제 계정·DB·배포 주소에서 끝까지 (다음: 전시회 전 배포 사이트 시스템 테스트, 이메일 인증 수동 3개)
- "다음"으로 적은 두 가지는 아직 안 한 일이라 발표에서 약속이 됨 — 사용자에게 안내
- 검증: 생성 결과 확인, 화면 렌더링은 확인 못 함

**수정 내용**
- 발표 덱(합친 덱) — lessons·toc 장 (저장소 파일 수정 없음)

## 2026-11-03 23:23 — 발표 대본 작성 (덱 발표 노트 + docs/발표대본.md)

**질문**
> 대본좀 써주라

**답변 요약**
- 기존 발표 노트는 장마다 따로 쓰여 합치면 약 7,000자(약 23분) → 22장 전체를 이어지는 말투로 다시 써서 4,594자, 예상 14분 50초(1분 300자 기준)로 줄임. 장 사이 연결 멘트("하지만 가짜 DB로는… 그래서 다음 단계", "표의 순서대로 한 건씩") 넣음
- 같은 원본(스크래치 script.py)에서 덱 발표 노트와 `docs/발표대본.md`(장별 시간·누적 시간 + 예상 질문 6개와 답)를 함께 만듦
- 예상 질문: 커버리지 나머지 13%, AI 답 검증 방법, 16.4→2.1초가 전부 개선 효과인지, 시스템 테스트 1개 실패 이유, 남은 4건, Spring Boot→FastAPI 이유
- 게시 중 충돌: 페이지에서 직접 고친 장 2개 발견(표지의 "테스트 287개 · 커버리지 87% …" 줄 삭제, 배운 것 장 배치 변경) → 둘 다 그대로 살리고 노트만 교체, 생성 스크립트도 같은 상태로 맞춤
- 검증: 장 순서와 대본 22개 일치 확인, 실제 소리 내어 읽은 시간은 확인 못 함

**수정 내용**
- `docs/발표대본.md` — 신규
- 발표 덱(합친 덱) — 22장 발표 노트 전부

## 2026-11-04 12:11 — 백필 재개 시도 → Gemini 402(선불 크레딧 소진)로 중단

**질문**
> 백필 다시 해줘

**답변 요약**
- 하루 한도 초기화 후라 `--limit 900`으로 시작(하루 1,000건 중 100건은 챗봇 질문 임베딩 몫으로 남김).
- 시작 직후부터 "429 — 60초 쉬고 재시도"만 반복 → 직접 호출해 보니 실제는 **402 "Your prepayment credits are depleted"**(선불 크레딧 소진). 응답에 RESOURCE_EXHAUSTED가 들어 있어서 스크립트가 429로 착각하고 헛돌았음. 어제(429 무료 티어 한도)와 달리 이 키의 프로젝트가 선불 결제 방식으로 바뀐 것으로 보임 — 원인(누가/언제 바꿨는지)은 확인 못 함.
- **챗봇 모델(gemini-3.1-flash-lite, gemini-3-flash-preview)도 같은 402** → 지금 이 키로는 챗봇·비교분석·추천학습·PDF 분석 등 Gemini 기능 전부 실패. 결제 설정(AI Studio)은 사용자 쪽에서 확인 필요.
- 백필 스크립트: 402면 안내 후 바로 종료(is_billing_error). 채워진 공고는 그대로 866건(이번엔 0건 추가).
- 검증: pytest 209개 통과(402 회귀 테스트 추가), 32개 skip.

**수정 내용**
- `Claude Code Files/backfill_job_embedding.py` — is_billing_error, 402면 SystemExit
- `tests/test_job_embedding.py` — 402 테스트 1개
- `CLAUDE.md` — 8번 RAG 2단계 진행 상황(하루 한도, 402, 남은 일)

## 2026-11-04 12:14 — 선불 충전 후 백필 재개(유료 속도)

**질문**
> 지금 8000원 충전해놨어. 다시해줘

**답변 요약**
- 충전 직후 첫 호출은 여전히 402, 바로 다음 호출부터 정상(반영에 몇 초). 어제 무료 티어에선 분당 한도에 막히던 100건 묶음이 2초에 통과 → 유료 등급 한도.
- 무료 기준 속도 조절(분당 27,000토큰)을 `--tpm` 옵션으로 올릴 수 있게 하고 `--tpm 300000`으로 남은 11,195건 실행 — 41초에 543건, 예상 약 13분.
- 비용: 남은 글이 약 470만 토큰(공고당 중앙값 379토큰 측정 기준 추정). 정확한 금액은 AI Studio 사용량에서 확인 필요(가격표 직접 확인 안 함). 이제 챗봇 등 다른 Gemini 호출도 충전금에서 차감됨.

**수정 내용**
- `Claude Code Files/backfill_job_embedding.py` — `--tpm` 옵션(Pacer 분당 토큰 제한)
- (추가, 12:30~) 백필 완료: 12,061건 전부 채움(빈 공고 0건, 도중 429·500 5번은 자동 재시도).
- 기준값 보정용으로 match_jobs를 불러 보니 **statement timeout 실패** → 재측정: 캐시 빈 첫 호출 4.8초, 이후 0.2~0.7초. 25번에서 "1.2만 건이면 인덱스 없이 정확 검색으로 충분"이라고 본 판단이 틀림(매번 벡터 약 50MB를 읽음).
  → 26번 SQL 작성: HNSW 인덱스(halfvec 식 인덱스로 용량 절반) + 함수에 `hnsw.iterative_scan = relaxed_order`(pgvector 0.8+, 좁은 조건에서 0건 되는 문제 해결) + 바깥 재정렬. **아직 DB 적용 안 함 — 사용자가 SQL Editor에서 실행 필요**, 버전 확인 쿼리 포함.
- `docs/supabase_schema.sql` — 26번 추가 / `CLAUDE.md` — 8번 진행 상황·인덱스 보완 반영

## 2026-11-04 13:43 — 26번 인덱스 확인 → 유사도 기준값 0.65 → RAGAS 전후 비교 (RAG 2단계 완료)

**질문**
> 다 했어

**답변 요약**
- 26번 적용 확인: 서로 다른 질문으로 재서 84ms~1.9초(대부분 90~200ms), 좁은 조건 "부산+신입"만 4.2초. 좁은 조건도 10건 다 나오고 전부 조건 일치, 유사도 순 정렬 확인(iterative scan 동작). timeout 실패 없음.
- 기준값: 관련 질문 6개 상위 30위 0.653~0.735, 부산 신입 백엔드의 무관 공고 0.568~0.588 → `VECTOR_MIN_SIMILARITY = 0.65`. 한계: "소 키우는 일"에 "자산관리 팀장" 0.684로 1위처럼 점수만으로 완벽히 안 갈림.
- RAGAS(--no-vector / 켬, 1회씩): semantic 7문항 공고 찾은 문항 6/7 → 7/7(semantic-03 0 → 5건, 단 맞는 건 2건·3건은 연구소 실험 자동화 — 판정 모델이 1.0으로 후하게 줌), faithfulness 0.714 → 0.929, answer_relevancy 0.736 → 0.881. 기존 search 11문항: 새로 들어온 공고 전부 관련 공고(회귀 없음), 부산 신입은 기준값이 무관 후보를 걸러 둘 다 1건. search-05는 EVAL_USER_ID 없어 둘 다 0건(벡터 무관).
- 문항 수가 적고 1회씩이라 점수 평균 차이는 참고만, 실제 공고 비교를 근거로 문서화.
- 검증: pytest 209개 통과, AI 통합테스트 챗봇 3개 통과(RUN_INTEGRATION=1, 실제 DB). 커밋은 안 함.

**수정 내용**
- `frontend/api/chat.py` — VECTOR_MIN_SIMILARITY 0.0 → 0.65(측정 근거 주석)
- `docs/test-results/rag-vector-search.md` — 신규(전후 비교·속도·기준값 근거)
- `CLAUDE.md` — 8번 RAG 2단계 완료 상태·한계·배포 주의

## 2026-11-04 13:46 — RAGAS 평가지표 계산 방식 설명

**질문**
> RAGAS 평가지표를 어떻게 만들어?

**답변 요약**
- 설치된 ragas 0.4.3 소스(metrics/collections/*/metric.py)를 직접 확인해 설명: faithfulness = 답변을 원자 문장으로 쪼갠 뒤 근거로 뒷받침되는 문장 비율(LLM 2회), answer_relevancy = 답변으로부터 질문 3개(strictness=3)를 역생성해 원래 질문과 임베딩 코사인 유사도 평균, 회피성 답변(noncommittal)이면 0, context_relevance = 판정 LLM 2개 프롬프트가 0/1/2로 매긴 점수를 /2 해서 평균, tool_call_accuracy = LLM 없이 호출 순서 일치(strict_order) × 인자 완전 일치 비율, 둘 다 호출 없음이면 1·한쪽만 없으면 0.
- 우리 스크립트가 넣는 입력(근거=프로필+공고 카드+주요 업무 300자+상세 본문, 정답 호출=career/location·job_id만, keywords/query는 표현이 매번 달라 제외)과 지표별 해석 주의점(되물음·프로필 없음이면 0점 등) 설명.
- 직접 지표 만들기: ragas 0.4.3에 DiscreteMetric/NumericMetric(프롬프트+허용 값) 있음 확인. context_relevance가 후하다는 이번 관찰(semantic-03 연구소 자동화 3건도 1.0)을 보완할 "공고별 관련/무관 판정 → 비율" 지표를 제안.

**수정 내용**
- 없음

## 2026-11-04 13:59 — RAGAS 전체 33문항 실행

**질문**
> RAGAS 계산해줘 (중단 후) RAGAS 해줘

**답변 요약**
- 전체 33문항, 벡터 검색 켬, EVAL_USER_ID 없음(프로필 문항·search-05는 프로필 없이). 결과 `eval/results/chatbot_20261104_135738`.
- 전체: faithfulness 0.617(n=26), answer_relevancy 0.734, context_relevance 1.000(n=17), tool_call_accuracy 0.970. 유형별: job_search 18문항 0.595/0.898/1.000/0.944, job_detail 0.917/0.612/—/1.000, profile 0.416/0.147/—/1.000, general —/0.758/—/1.000.
- 낮은 점수 직접 확인: job_search faithfulness는 "카드에서 확인해보세요" 같은 안내 문장이 근거로 안 세어져 낮음(건수는 카드 수와 일치, 지어낸 내용 아님) — 같은 semantic 7문항이 1시간 전 0.929 → 이번 0.548로 흔들림. answer_relevancy 0점 4문항은 전부 의도한 동작(프로필 없음 안내, 합격 확률 거절, 되물음). detail-03은 판정 출력 잘림으로 채점 실패.
- 개선 제안: 프로필 있는 테스트 계정으로 EVAL_USER_ID 설정, 공고별 관련/무관 직접 지표 추가.

**수정 내용**
- `docs/test-results/rag-vector-search.md` — 4절(전체 33문항 결과·해석) 추가

## 2026-11-04 15:02 — "테스트 계정"(EVAL_USER_ID) 설명

**질문**
> 테스트 계정이 뭔소리야?

**답변 요약**
- RAGAS 평가 스크립트(`eval/ragas_chatbot.py`)는 `.env`의 `EVAL_USER_ID`(사이트 회원 1명의 user id, uuid)가 있으면 그 사람으로 로그인한 것처럼 챗봇을 돌린다 — 챗봇이 그 계정의 기술·프로젝트·자격증·경력을 프롬프트에 넣음.
- 지금은 이 값이 없어 "프로필이 빈 사람"으로 채점돼 profile 4문항("내 기술 요약해줘" 등)과 search-05("나한테 맞는 공고")가 "등록된 정보 없음" 안내만 하고 낮은 점수를 받음.
- 방법: 사이트에 평가용 계정을 하나 만들어 경력 수정에서 기술·프로젝트 등을 채우고, Supabase Authentication > Users에서 그 계정의 User UID를 `.env`의 `EVAL_USER_ID=`에 넣으면 됨(본인 계정 써도 되지만 평가 결과 파일에 프로필 내용이 남음).

**수정 내용**
- 없음

## 2026-11-04 15:10 — EVAL_USER_ID 설정 확인

**질문**
> 넣었어

**답변 요약**
- `.env`에 EVAL_USER_ID가 uuid 형식으로 들어간 것과 해당 회원 행이 있는 것까지 확인(값은 출력·기록 안 함).
- 그런데 그 계정의 프로필이 비어 있음: 이름만 있고 기술(usertech)·프로젝트·자격증·이력서·자기소개·전공·경력 0건 — 이대로 돌리면 이전 실행과 똑같이 "등록된 정보 없음"으로 채점돼서 평가를 돌리지 않음. 사용자에게 경력 수정에서 기술·프로젝트 등을 채워 달라고 안내.
- 검증: DB 건수만 조회(내용은 안 봄).

**수정 내용**
- 없음

## 2026-11-04 16:12 — 프로필 있는 계정으로 RAGAS 재실행 + 검색어 "엔지니어" 문제 수정

**질문**
> 일단 정보들을 조금 채워넣었어.

**답변 요약**
- 평가용 계정 프로필 확인(기술 11·프로젝트 2·자격증 4·이력서 1, 건수만 조회) 후 33문항 전체 실행(`eval/results/chatbot_20261104_160550`).
- 전체: faithfulness 0.847(n=26), answer_relevancy 0.772, context_relevance 1.000(n=18), tool_call_accuracy 1.000. profile 4문항 0.416/0.147 → 0.858/0.768, search-05 "나한테 맞는 공고" 0건 → 5건(보유 스펙대로 네트워크·인프라). 프로필 답변은 등록 내용과 대조해 지어낸 항목 없음. answer_relevancy 0점은 합격 확률 거절·되물음 2개만(의도한 동작).
- 발견: semantic-06 "고객 기술 문제 해결하는 일"에 머신러닝·백엔드 엔지니어 공고가 섞임 — Gemini가 검색어에 "엔지니어"만 따로 넣어 그 단어가 든 모든 제목이 걸렸고, 프로필이 생기며 내 기술과 겹치는 공고를 앞에 두는 정렬로 상위 5개에 들어옴. 다른 검색어가 있으면 직무 접미사만 있는 검색어를 빼도록 수정(그것뿐이면 그대로).
- 검증: pytest 211 passed / 32 skipped. job_search 18문항 재실행(`chatbot_20261104_161209`) faithfulness 0.833, answer_relevancy 0.852, tool_call 1.000, semantic-06은 기술지원·CS 공고만, search-05의 "엔지니어"가 실제로 빠짐. 커밋은 안 함.

**수정 내용**
- `frontend/api/chat.py` — `_GENERIC_TITLE_WORDS`, `_drop_generic_keywords` 추가, `search_jobs`에서 적용
- `tests/test_chat_search.py` — 테스트 2개 추가
- `docs/test-results/rag-vector-search.md` — 5절(프로필 계정 결과·발견 문제·수정 후 재실행) 추가, 기준값 근거는 6절로
- `CLAUDE.md` — 8번 RAG 2단계 문단에 EVAL_USER_ID 실행 결과·수정 내용 추가

## 2026-11-04 16:28 — VS Code 종료 후 남은 개발 서버 정리(파일 복사 불가)

**질문**
> 실수로 ai랑 npm run dev 안끄고 vscode를 꺼서 파일 복사가 안돼. 어떻게 해?

**답변 요약**
- VS Code를 닫아도 터미널에서 띄운 프로세스가 백그라운드에 남아 파일을 잡고 있었음: Python 서버 5개(chat 8000, roadmap 8001, parse-pdf 8002, match 8003, core 8004)와 `npm run dev`(npm + vite 5173).
- 해당 프로세스 7개를 `Stop-Process`로 종료하고, 이 프로젝트 관련 python/node 프로세스가 더 없는 것 확인.
- 검증: 파일 복사 자체는 사용자가 다시 시도해야 함(여기선 확인 못 함). 다음에 서버를 다시 켜려면 `.\dev-start.ps1`.

**수정 내용**
- 없음

## 2026-11-04 16:31 — 남은 개발 서버를 직접 끄는 방법 안내

**질문**
> 다음에 또 그렇게 되면 내가 끌 수 있는 방법이 있어?

**답변 요약**
- 방법 3가지 안내: ① 작업 관리자(Ctrl+Shift+Esc → 세부 정보 → python.exe/node.exe 작업 끝내기) ② PowerShell 한 줄(명령줄에 `frontend/api/`·`vite`·`run dev`가 들어간 프로세스만 종료 — 다른 Python/Node 프로그램은 안 건드림) ③ 포트(5173, 8000~8004, 8080) 기준 종료.
- 주의: 명령줄 문자열만으로 거르면 그 명령을 실행 중인 powershell.exe 자신(명령줄에 같은 글자가 들어감)까지 걸려서, 프로세스 이름을 python.exe/node.exe로 한정함.
- 검증: 거르는 조건이 돌고, 지금은 걸리는 프로세스가 0개인 것만 확인(서버가 꺼져 있어 실제 종료는 테스트 못 함).

**수정 내용**
- 없음

## 2026-11-04 19:48 — 프로젝트 전체 파악

**질문**
> 일단 이 프로젝트를 전부 이해해줘.

**답변 요약**
- CLAUDE.md·DEVLOG 최근 기록·`docs/api-spec.md`와 실제 코드(`frontend/api/*.py` 5개 서버의 함수/엔드포인트 목록, `chat.py` 전체, `App.jsx`, `Dashboard.jsx` 화면 전환, `dev-start.ps1`)를 대조해 구조·기능·현재 상태를 요약해 줌.
- 이 작업 폴더의 환경 상태 확인: 새 경로(`Desktop\GitHub Project\Capstone-Project`)에 GitHub에서 clone 후 오늘 pull한 복사본. `.env` 없음, `frontend/node_modules` 없음, PowerShell에서 `git` 명령을 못 찾음 → 이대로는 서버·테스트 실행 불가(설정 필요).
- 검증: 코드 읽기만 함, 실행·테스트는 안 함.

**수정 내용**
- 없음

## 2026-11-04 19:51 — .env에 넣어야 할 값 안내

**질문**
> .env 파일에 넣어야 할 것들 알려줘

**답변 요약**
- 코드 전체의 환경 변수 사용처(`os.getenv`/`_require_env`/`import.meta.env`)와 `.env.example` 4개를 대조해 정리.
- 필요한 파일은 2개: 루트 `.env`(GEMINI_API_KEY, SUPABASE_URL, SUPABASE_SERVICE_KEY + 선택: EVAL_USER_ID, GEMINI_MODEL, GEMINI_FALLBACK_MODEL, EVAL_JUDGE_MODEL)와 `frontend/.env`(VITE_SUPABASE_URL, VITE_SUPABASE_PUBLISHABLE_KEY — vite가 frontend 폴더에서만 읽고, core.py도 이 publishable 키를 frontend/.env에서 읽음).
- `Claude Code Files/` 스크립트는 `load_dotenv()`가 상위 폴더까지 찾아서 루트 `.env`로 충분. `backend/.env.example`은 안 쓰는 Spring Boot용이라 불필요. 키 값은 기록하지 않음.
- 검증: 파일 읽기만 함.

**수정 내용**
- 없음

## 2026-11-04 19:54 — 사용자가 발표 대본 직접 수정 예정

**질문**
> 이제 대본 좀 손봐볼게

**답변 요약**
- 수정 위치 안내: `docs/발표대본.md` 또는 덱 발표 노트 중 한 곳만 고치면, 알려줄 때 다른 쪽을 맞춰 동기화
- 덱 노트를 고칠 경우 다음 게시 전에 게시본을 먼저 읽어 덮어쓰지 않도록 주의

**수정 내용**
- 없음

## 2026-11-04 19:54 — EVAL_USER_ID에 넣을 값 안내

**질문**
> RAGAS 평가용 계정의 uuid는 뭘 넣어야되는거야?

**답변 요약**
- 사이트 회원 1명의 Supabase user id(uuid). `eval/ragas_chatbot.py`가 그 계정으로 로그인한 것처럼 챗봇을 돌려 기술·프로젝트·자격증·경력을 프롬프트에 넣는다.
- 오늘 15:10에 예전 PC `.env`에 이미 넣고 프로필(기술 11·프로젝트 2·자격증 4·이력서 1)까지 채운 계정이 있으니 그 값을 그대로 복사하는 게 가장 쉬움. 못 가져오면 Supabase 대시보드 Authentication → Users에서 그 계정의 User UID를 복사.
- 프로필이 빈 계정이면 넣어도 효과 없음. 본인 계정도 되지만 결과 파일(eval/results/, gitignore)에 프로필 내용이 남음. 값은 기록하지 않음.
- 검증: 없음(설명만, .env 내용은 열어보지 않음).

**수정 내용**
- 없음

## 2026-11-04 19:56 — 대본 3장(피라미드): 설명 대신 개수만 말하는 안 검토

**질문**
> (대본 3장 "테스트 전략 — 4단계 피라미드" 원문 붙여넣음) 여기 초반에 설명이 별 의미 없어 보여서 각각 테스트 개수만 말하는거 어떻게 생각해?

**답변 요약**
- 동의. 게다가 "위로 갈수록 적게"는 실제 숫자와 안 맞음(E2E 4개 < 시스템 22개) — 그래서 일반론처럼 들림
- 제안: 네 단계 개수를 먼저 말하고, 이유는 "아래는 몇 초면 돌아서 자주, 위는 실제 AI를 써서 핵심 흐름만" 한 문장으로 줄임
- 사용자 확인 후 대본·덱 노트에 반영 예정

**수정 내용**
- 없음

## 2026-11-04 19:57 — 대본 3장(피라미드) 개수 위주로 수정

**질문**
> ㅇㅇ 바궈봐

**답변 요약**
- 3장 대본을 "단위 233 · 통합 28 · E2E 4 · 시스템 22" 개수 먼저 + 이유 한 문장(단위는 몇 초라 자주, 시스템은 실제 AI라 핵심 흐름만)으로 교체, 40초 → 30초
- 전체 예상 시간 14분 50초 → 14분 40초, 뒤 장들 누적 시간 자동 갱신
- `docs/발표대본.md`는 사용자가 따로 고친 내용이 없는 것을 확인한 뒤 같은 원본에서 다시 생성, 덱 발표 노트도 같은 문장으로
- 작업 폴더(스크래치)가 세션 재시작으로 바뀌어 덱 원본 파일을 새 폴더로 복사한 뒤 게시

**수정 내용**
- `docs/발표대본.md` — 3장 대본·시간
- 발표 덱(합친 덱) — pyramid 장 발표 노트

## 2026-11-04 19:58 — npm install 실패 원인 (이 PC에 Node.js 미설치)

**질문**
> npm install이 안돼

**답변 요약**
- 원인: 이 PC에 Node.js가 아예 설치돼 있지 않음 — PATH에 node/npm 없음, Program Files·AppData·nvm·scoop 등 흔한 설치 위치에도 없음. 코드/package.json 문제 아님.
- 같이 확인한 것: Git도 미설치(`C:\Program Files\Git` 없음). PATH의 `python`은 Microsoft Store 바로가기(WindowsApps)라 실제 Python이 아님. Anaconda는 있지만 환경 이름이 `py310`이 아니라 `z310`/`z314` — CLAUDE.md의 `conda activate py310`은 이 PC에선 그대로 안 됨.
- 해결 안내: `winget install OpenJS.NodeJS.LTS`(+ `Git.Git`) 또는 nodejs.org LTS 설치 → VS Code 완전히 재시작(PATH 반영) → `cd frontend; npm install`. 설치는 사용자 확인 전이라 실행 안 함.
- 검증: 설치 위치·PATH 조회만 함.

**수정 내용**
- 없음

## 2026-11-04 19:59 — 대본 3장(피라미드) 이유 문장도 삭제

**질문**
> (대본 3장의 "단위테스트는 몇 초면 끝나서 … 핵심 흐름만 골랐습니다. 아래 단계부터 하나씩 보겠습니다." 부분 선택) 이부분도 빼는거 어떰? 각각 테스트 설명때 추가 설명하면 되니

**답변 요약**
- 동의 — 각 단계 장에서 다시 설명하므로 3장은 네 단계 개수 + "아래 단계부터 하나씩 보겠습니다"만 남김(장 넘김 멘트는 유지), 30초 → 15초, 전체 14분 25초
- 빠지는 내용 확인: 단위테스트가 빠르다는 점은 "테스트 결과" 장의 "39초라서 고칠 때마다 확인", 시스템이 실제 AI라는 점은 시스템 테스트 장에서 이미 말함
- `docs/발표대본.md`에 사용자가 따로 고친 내용이 없는 것 확인 후 재생성, 덱 노트도 같게

**수정 내용**
- `docs/발표대본.md` — 3장 대본·시간
- 발표 덱(합친 덱) — pyramid 장 발표 노트

## 2026-11-04 20:00 — "이상하면 먼저 말해줘" 요청 + 대본 점검

**질문**
> 야 근데 좀 이상하다 싶으면 말해줘야함 ㅇㅋ?

**답변 요약**
- 앞으로 요청한 수정과 별개로 숫자 불일치·약한 설명은 먼저 짚기로 함(메모리에 저장)
- 지금 대본에서 걸리는 점 정리:
  1. 4장 "Python 192개"만 말하면 3장 "단위 233개"와 안 맞아 보임(프론트 41개 빠짐)
  2. 비교분석 "다시 열기"가 9장은 0.5~1.0초(11/03 측정), 16·20장은 0.27초(10/24 A/B 측정) — 같은 지표가 두 숫자로 나옴
  3. 시스템 테스트 21/22는 SQL 25번 적용 전 상태
  4. 테스트 수·커버리지(233개·69%)는 한도 팝업 추가 전 숫자(지금 265개·73%) — 보류 중인 항목
- 사용자 결정 대기

**수정 내용**
- 없음

## 2026-11-04 20:02 — 발표 덱 4장(단위테스트)에 프론트 41개 추가

**질문**
> 뭐야 그럼 프론트 41개 4장에 넣어야하는거 아냐?

**답변 요약**
- 맞음 — 3장 "단위 233개"와 4장 "Python 192개"가 안 맞아 보였음. 233 = Python 192 + 프론트(Vitest) 41
- 4장 제목 "단위테스트 · 233개", 오른쪽 "Python 192 + 프론트 41", 표 아래에 프론트 41개 내역 한 줄 추가: 캘린더 학습 일정 배치 17 · 기술명 정규화 7 · 오늘 할 학습 묶기 7 · 비교분석 코멘트 나누기 5 · 스트리밍 응답 읽기 5 (마지막 커밋의 `docs/test-results/vitest.txt` 기준 — 덱의 다른 숫자와 같은 시점)
- 대본 4장도 "Python 192개에 화면 쪽 프론트 41개를 더해 233개"로. 커버리지 69%는 제목에서 빼고 6장·10장에서 말함
- 검증: 생성 결과 확인, 화면에서 표+한 줄이 넘치지 않는지는 확인 못 함

**수정 내용**
- `docs/발표대본.md` — 4장 대본·제목
- 발표 덱(합친 덱) — unit-py 장

## 2026-11-04 20:04 — 발표 덱 4장: 프론트 테스트도 파일별 표로

**질문**
> 파일이 따로 없어 저건? 표에 안넣었네

**답변 요약**
- 프론트도 파일 5개(learningSchedule 17 · techAliases 7 · learningAgenda 7 · commentSections 5 · ndjsonStream 5)라 한 줄 요약 대신 표로
- 한 표에 14줄은 넘쳐서 Python 표(9개 + 합계 192)와 프론트 표(5개 + 합계 41)를 좌우로 나란히, 설명은 짧게 줄이고 글자 20px
- 검증: 생성 결과 확인, 화면에서 표가 넘치거나 줄바꿈이 심한지는 확인 못 함

**수정 내용**
- 발표 덱(합친 덱) — unit-py 장 (생성기의 표 함수에 글자 크기 인자 추가)

## 2026-11-04 20:05 — 3장 피라미드에서 시스템·E2E 위치 바꾸기 검토

**질문**
> 3장에 시스템이랑 E2E도 위치 바꾸는건 어떰?

**답변 요약**
- 바꾸면 개수(E2E 4 < 시스템 22)와 칸 폭은 맞지만, 발표 순서(단위 → 통합 → E2E → 시스템, 4~8장)와 피라미드를 아래→위로 읽는 순서가 어긋남. 범위도 시스템(서비스 전체, 실제 AI)이 E2E(AI 막고 화면 흐름 4개)보다 넓어 맨 위가 자연스러움
- 진짜 문제는 피라미드 모양이 "위로 갈수록 개수가 적다"로 읽히는 것 → 위치는 그대로 두고 모양을 바꾸는 안 제시: ① 계단형(같은 폭, 위로 갈수록 범위 넓어짐 표시) ② 피라미드 유지 + 폭 = "실행 비용" 이라고 한 줄 표기
- 사용자 결정 대기

**수정 내용**
- 없음

## 2026-11-04 20:05 — npm 인식 안 됨 → Node.js 설치 확인 + frontend npm install

**질문**
> (터미널 출력 붙여넣기) `npm install` → "The term 'npm' is not recognized as the name of a cmdlet..."

**답변 요약**
- `winget install OpenJS.NodeJS.LTS` 실행 → "이미 설치됨" 응답. 실제로 `C:\Program Files\nodejs`에 Node v26.13.0/npm 11.20.0이 있고 시스템 PATH에도 등록돼 있었음(폴더 시각상 방금 설치된 것으로 보임). 열려 있던 터미널/VS Code가 설치 전 PATH를 쓰고 있어서 npm을 못 찾은 것.
- 이 세션에만 PATH를 추가해 `frontend`에서 `npm install` 실행 → 102개 설치 성공. `npm audit` 경고 7개(3 moderate, 2 high, 2 critical)는 그대로 둠(`audit fix --force`는 주요 버전이 바뀔 수 있어 확인 없이 안 함).
- 사용자가 루트에서 `npm install`을 쳤는데, 화면 의존성은 `frontend` 폴더에서 설치해야 함을 안내.
- 남은 주의: VS Code를 완전히 재시작해야 터미널에서 `npm`이 잡힘. 실행 정책이 Restricted면 `npm.ps1`이 막힐 수 있어 그때 `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` 또는 `npm.cmd` 사용. Git은 여전히 미설치.
- 검증: `npx vitest run` 5개 파일 41개 테스트 전부 통과. 화면(`npm run dev`)은 안 띄워 봄.

**수정 내용**
- 없음 (`frontend/node_modules` 설치만, gitignore 대상)

## 2026-11-04 20:06 — 3장 제목에서 "피라미드" 삭제

**질문**
> 그냥 피라미드 관련 문구를 없애자 그림으로 대충 흐름만 보여주고

**답변 요약**
- "피라미드"는 3장 제목에만 있었음 → "테스트 전략 — 4단계 피라미드" → "테스트 전략 — 4단계". 대본에는 이미 피라미드 언급 없음(개수만 말함), 그림(위로 갈수록 좁아지는 4칸)은 그대로
- 게시 중 알림: 그 사이 덱이 페이지에서 여러 번 저장됨(버전 31~35). 이번에 바꾼 3장은 그 저장들에서 안 건드린 장이라 덮어쓴 것 없음. 다른 장을 페이지에서 고쳤다면, 다음에 그 장을 고칠 때 게시본을 먼저 읽고 반영
- 검증: 생성 결과 확인, 화면 렌더링은 확인 못 함

**수정 내용**
- `docs/발표대본.md` — 3장 제목
- 발표 덱(합친 덱) — pyramid 장 제목

## 2026-11-04 20:07 — npm run dev도 npm 인식 안 됨 (터미널 PATH가 옛날 값)

**질문**
> (터미널 출력 붙여넣기) frontend에서 `npm run dev` → "The term 'npm' is not recognized..."

**답변 요약**
- Node는 설치·시스템 PATH 등록까지 확인된 상태라, 원인은 그 터미널이 설치 전 PATH를 그대로 쓰는 것. VS Code는 창을 하나만 닫으면 프로세스가 남고, 터미널 세션 복원 기능이 옛 환경 변수를 되살리기도 함.
- 바로 해결: 그 터미널에서 시스템/사용자 PATH를 다시 읽는 한 줄(`$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')`) 실행 후 `npm run dev`. 영구 해결: VS Code 창 전부 닫고(작업 관리자에 Code.exe 없는지) 다시 열기, 터미널은 휴지통 아이콘으로 지우고 새로 열기.
- 검증: 없음(사용자 터미널은 직접 확인 불가). 개발 서버도 띄우지 않음.

**수정 내용**
- 없음

## 2026-11-04 20:08 — 테스트 파일 하나에 테스트가 43개인 이유 설명

**질문**
> 야 그리고 4장에 각 test 파일들에 검사하는것이 있는데 저게 어케 43개를 한다는거야? 잘 몰라서 그럼

**답변 요약**
- 파일 하나 = 관련 기능 묶음, 테스트 1개 = "이 입력이면 이 결과" 한 가지 경우. `tests/test_roadmap_helpers.py`는 테스트 함수 23개지만, 같은 검사를 입력만 바꿔 여러 번 돌리는 방식(parametrize)이 있어 pytest가 43개로 셈
- 실제 예: 기술명 비교 — "Node.js"="NodeJS", "Spring Boot"="springboot" 등 같아야 하는 4쌍 + "C"≠"C++", "Java"≠"JavaScript" 등 달라야 하는 4쌍 = 8개 / 학습 계획 기술명 매칭 10가지 입력("Linux/UNIX"→Linux 등) = 10개
- 발표에서 물으면: "한 기능을 여러 입력 경우로 나눠 하나씩 확인해서 개수가 많다"

**수정 내용**
- 없음

## 2026-11-04 20:11 — "그 파일로 비교분석을 43번 하는 거냐" 질문 답변

**질문**
> 그니까 저 파일로 43개를 비교 분석 한다는거임?

**답변 요약**
- 아님. 비교분석 전체를 43번 돌리는 게 아니라, 비교분석·추천학습이 안에서 쓰는 작은 함수들(기술명 맞추기, 경력 연차 계산, AI 답에서 지어낸 줄 지우기 등)을 입력 경우별로 43번 검사. AI·DB 없이 함수만 불러서 3초 안에 끝남
- 4장 설명 "기술명 비교, 경력 계산…"이 "비교분석"으로 오해될 수 있어 문구를 "비교분석 안의 작은 기능: 기술명 맞추기·경력 계산·지어낸 줄 지우기"처럼 바꾸는 안 제시 — 사용자 결정 대기

**수정 내용**
- 없음

## 2026-11-04 20:12 — npm 계속 실행 안 됨: 실행 정책(Restricted)이 npm.ps1을 막음

**질문**
> 이거 실행 왜 계속 안되는거야

**답변 요약**
- 확인: Node는 시스템 PATH에 있고 `.env`/`frontend/.env` 키도 전부 값 있음(값은 안 봄). 실행 정책이 CurrentUser·LocalMachine 모두 Undefined → 일반 터미널은 기본값 `Restricted`. 일반 터미널과 같은 조건으로 재현하니 `npm`이 `npm.ps1`로 잡혀 "running scripts is disabled on this system"으로 막힘 — PATH 문제 다음의 두 번째 원인. 이 정책은 `.\dev-start.ps1`(그리고 그 안의 `npm run dev`)도 막음.
- `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`를 대신 실행하려 했으나 보안 설정 변경이라 Claude Code 권한에서 거부됨 → 사용자가 직접 실행하도록 안내(되돌리기: `Set-ExecutionPolicy -Scope CurrentUser Undefined`). 당장은 `npm.cmd run dev`로 우회 가능.
- 검증: `npm.cmd run dev`로 5199 포트에 잠깐 띄워 HTTP 200·제목 "FUTURE DRIVE" 확인 후 종료(남은 프로세스 0개). Python 서버(dev-start.ps1)는 아직 확인 안 함.

**수정 내용**
- 없음

## 2026-11-04 20:13 — 단위테스트 1개 = 입력 한 쌍 검사 맞는지 확인

**질문**
> 아니 그니까 비교분석 페이지 말하는게 아니라 저 test 파일 안에 C랑 C언어 이렇게 2개를 같은거로 보고 한번 돌리는게 1 단위테스트 인거고 java랑 Java랑 같은거로 보는게 또 1개라 이렇게 총 43개인거냐고

**답변 요약**
- 맞음. 입력 한 경우를 넣고 결과가 맞는지 보는 게 1개. 실제 파일의 예: "Node.js"·"NodeJS" 같음 1개, "C"·"C++" 다름 1개 … 이런 식으로 43개
- 단, 43개 전부가 기술명 비교는 아님 — 경력 표기·합산, AI 답(JSON) 읽기, 코멘트에서 지어낸 줄 지우기 같은 다른 기능의 경우들도 섞여 있음

**수정 내용**
- 없음

## 2026-11-04 20:14 — 4장 "검사하는 것"이 전부인지 대표만인지

**질문**
> 지금 4페이지에 있는 검사하는것이 다 적은거임? 아니면 대표적인 기능만 적은거임?

**답변 요약**
- 대표 기능만. 예: test_roadmap_helpers.py는 표에 "기술명 비교, 경력 계산, 지어낸 항목 제거"만 있지만 실제로는 AI 답(JSON) 읽기, 코멘트 프롬프트 항목 순서, 공고 발췌(주요 업무부터), 경력이 바뀌면 재분석 등도 들어 있음
- 전부는 `docs/test-results/pytest.txt`(테스트 이름 전체)와 `docs/test-results/단위테스트_보고서.md`에 있음 → 질문 나오면 "표는 대표 기능, 전체 목록은 실행 기록에"로 답하면 됨

**수정 내용**
- 없음

## 2026-11-04 20:17 — 대본 4장: 단위테스트 방식 설명은 괄호 메모로

**질문**
> (대본 4장 "단위테스트는 DB와 AI를 가짜로 바꿔 끼우고" 선택) 이것도 대본에 없애고 괄호로 써놓기만 하자 원래 저렇게 하는건데 굳이 말할 필요는 없는거 같아

**답변 요약**
- 첫 문장을 말하는 대본에서 빼고 "(참고, 말하지 않음: DB와 AI는 가짜로 바꿔 끼우고 우리 코드의 규칙과 분기만 검사)"로 앞에 남김, 40초 → 35초, 전체 14분 20초
- 걸린 점: 마지막 문장 "가짜 DB로는 …"이 앞 설명 없이 나오면 갑작스러워서 "단위테스트는 실제 DB를 쓰지 않아서 권한처럼 DB 안에만 있는 규칙은 볼 수 없었고"로 바꿈
- 게시 충돌: 4장이 페이지에서 직접 고쳐져 있었음(표 위치를 아래로 옮김) → 고친 배치 그대로 두고 노트만 교체, 앞으로 다시 그려도 이 장은 덮어쓰지 않게 생성기에 표시
- `docs/발표대본.md` 사용자 수정 없음 확인 후 재생성

**수정 내용**
- `docs/발표대본.md` — 4장 대본·시간
- 발표 덱(합친 덱) — unit-py 장 발표 노트

## 2026-11-04 20:19 — 대본 4장: 표를 가리키며 개수 말하기

**질문**
> 그리고 대본을 표에 보시는 것처럼 테스트 코드를 만들어서 191+41개 했다고 바꾸자

**답변 요약**
- 4장 대본을 "표에 보시는 것처럼 파일별로 테스트 코드를 만들어 Python 192개, 프론트 41개, 모두 233개를 만들었습니다."로 바꿈
- 요청의 "191"은 192로 넣음 — 표 합계·3장(233 = 192 + 41)과 맞추려고. 191이 맞다면 표와 3장도 같이 바꿔야 함
- `docs/발표대본.md` 사용자 수정 없음 확인 후 재생성, 덱 노트도 같게(4장은 페이지에서 고친 배치 유지)

**수정 내용**
- `docs/발표대본.md` — 4장 대본
- 발표 덱(합친 덱) — unit-py 장 발표 노트

## 2026-11-04 20:20 — 대본 4장 마지막 문장: "다음 단계로 통합테스트를 진행"

**질문**
> 다음 단계를 통합테스트를 진행했다고 하자

**답변 요약**
- 4장 끝 "그래서 다음 단계가 필요했습니다" → "그래서 다음 단계로 통합테스트를 진행했습니다"
- 걸린 점: 바로 다음 5장이 "통합테스트는 …"으로 시작해 같은 단어가 연달아 나옴 — 5장 첫머리를 "실제 Supabase에 임시 계정 A와 B를 만들어서 진행했습니다"로 줄이는 안 제시(사용자 결정 대기)
- `docs/발표대본.md` 사용자 수정 없음 확인 후 재생성, 덱 노트도 같게

**수정 내용**
- `docs/발표대본.md` — 4장 대본
- 발표 덱(합친 덱) — unit-py 장 발표 노트

## 2026-11-04 20:21 — 대본 4장에 테스트 파일 개수 추가

**질문**
> 아 그리고 4장에서 몇개의 테스트 파일을 만들어서 진행한지도 써주라

**답변 요약**
- 4장 대본: "표에 보시는 것처럼 테스트 파일 14개를 만들어 진행했습니다. Python 9개 파일에 192개, 프론트 5개 파일에 41개, 모두 233개입니다."
- 주의: 지금 저장소의 Python 단위테스트 파일은 10개(한도 팝업용 test_quota.py가 덱 이후 추가). 덱은 그 전 시점 숫자(9개·192개)로 통일돼 있어서 9로 씀 — 덱 숫자를 최신으로 갱신할 때 같이 바꿀 항목
- `docs/발표대본.md` 사용자 수정 없음 확인 후 재생성, 덱 노트도 같게

**수정 내용**
- `docs/발표대본.md` — 4장 대본
- 발표 덱(합친 덱) — unit-py 장 발표 노트

## 2026-11-04 20:21 — Python 서버가 안 뜸: 패키지가 설치된 Python 환경이 없음 → z310에 설치

**질문**
> 이거 서버가 안되는데

**답변 요약**
- 원인: 이 PC의 Python 4개(WindowsApps 바로가기, Python 설치 관리자 3.15, Anaconda base 3.14, conda z310 3.10 / z314 3.14) 어디에도 fastapi·supabase·pymupdf 등 서버 패키지가 없었음. 게다가 `dev-start.ps1`은 PATH에서 먼저 잡히는 `python`(Microsoft Store 바로가기)을 쓰게 돼 있음.
- 예전 PC의 py310과 같은 버전인 conda `z310`에 `frontend/requirements.txt` + `tests/requirements.txt` 설치. 예전 PC에서 있었던 Application Control DLL 차단은 이번엔 없었음(pydantic_core·pymupdf import 정상).
- 실행 방법 안내: 실행 정책 변경 후 `conda activate z310; .\dev-start.ps1` (또는 `$env:FD_PYTHON`에 z310 python 경로 지정). dev-start가 새 창에서 `npm run dev`도 띄우므로 실행 정책 변경은 여전히 필요.
- 검증: 서버 5개 import OK, pytest 211 passed / 32 skipped. 5개 서버를 실제로 띄워 chat·roadmap·parse-pdf·match는 토큰 없이 401(정상), core ping 200 확인 후 전부 종료(남은 프로세스 0). 로그인 후 실제 화면에서 AI 기능을 써 보진 않음. RAGAS(`eval/`) 의존성은 설치 안 함.

**수정 내용**
- `CLAUDE.md` — 8번 단위테스트 항목에 두 번째 PC 환경(z310, Store 바로가기 python, 실행 정책, Git 미설치) 메모 추가

## 2026-11-04 20:22 — 덱 숫자 최신화는 이번 발표 이후로

**질문**
> 그거는 이번 발표 이후 추가하는거로 하고

**답변 요약**
- 이번 발표는 덱 기준 시점 숫자(Python 9개 파일·192개, 단위 233개, 커버리지 69%)로 진행. 한도 팝업 테스트 반영(10개 파일·215개, 단위 265개, 73%)은 발표 후에
- 발표 후 할 일로 남김: 덱 숫자 갱신, 대본 4장 파일 수 갱신

**수정 내용**
- 없음

## 2026-11-04 20:23 — 통합테스트 임시 계정 A·B 개수 확인

**질문**
> 임시계정 a b만들었다는데 2개 만든거임?

**답변 요약**
- 맞음, 2개(A = 데이터 주인, B = 남의 데이터를 건드려 보는 쪽). `tests/integration/conftest.py`에서 실행할 때마다 새로 만들고 끝나면 삭제
- 덧붙임: AI 서버 통합테스트(`test_ai_integration.py`)도 같은 방식으로 따로 2개(ai-a, ai-b)를 만들어서, 통합테스트 전체 한 번 돌리면 임시 계정은 4개 생겼다 지워짐 — 대본 5장은 일반 API 장이라 "A와 B 두 개"가 맞음
- 이메일은 매번 무작위(it-a-xxxx@example.com)라 실제 사용자와 겹치지 않음

**수정 내용**
- 없음

## 2026-11-04 20:23 — 대본 5장: "A와 B" 대신 "임시 계정 2개"

**질문**
> 그럼 2개로 바꾸자 A와 B보다

**답변 요약**
- 5장 대본: "임시 계정 A와 B를" → "임시 계정 2개를", "B가 A의 데이터를" → "한 계정이 다른 계정의 데이터를"
- 걸린 점: 5장 슬라이드 화면엔 여전히 "임시 계정 A·B", 표 마지막 줄 "B는 A의 …"가 있고, 19장(보안 사례) 대본·카드도 A·B로 설명 → 대본에서 A·B를 처음 소개하지 않게 됐으니 19장 첫머리에 "두 계정을 A, B라고 하면"을 넣거나 5장 슬라이드도 맞추는 안 제시
- `docs/발표대본.md` 사용자 수정 없음 확인 후 재생성, 덱 노트도 같게

**수정 내용**
- `docs/발표대본.md` — 5장 대본
- 발표 덱(합친 덱) — integ 장 발표 노트

## 2026-11-04 20:24 — z314 설치 요청 → 중단 후 z310 사용, "fastapi·pymupdf가 없다"

**질문**
> 나 z314 가상환경 쓸거라 다시 설치해줘 → (설치 도중 중단) z310 쓸건데 fastapi랑 pymupdf가 없대

**답변 요약**
- z314 설치는 사용자가 도중에 중단 — 확인해 보니 z314엔 아무것도 설치되지 않았고 남은 pip 프로세스도 없음.
- z310을 직접 실행하면 fastapi 0.162.0 / pymupdf 1.28.2가 정상 import됨 → "없다"는 메시지는 z310이 아닌 다른 Python에서 나온 것. 원인 후보: ① PowerShell 프로필이 없어 `conda activate z310`이 이 터미널에서 동작하지 않음(conda init 안 됨) → `python`이 Store 바로가기/3.15로 잡힘 ② VS Code 편집기(Pylance)의 선택된 인터프리터가 z310이 아님.
- 안내: VS Code는 "Python: Select Interpreter"로 z310 선택, 터미널은 z310 python 전체 경로/`$env:FD_PYTHON` 사용 또는 `conda init powershell` 후 터미널 재시작(실행 정책 RemoteSigned 필요).
- 검증: z310·z314 패키지 존재 여부만 확인. 사용자 화면의 메시지 출처는 직접 확인 못 함.

**수정 내용**
- 없음

## 2026-11-04 20:25 — 대본 5장: A·B 표현으로 되돌림

**질문**
> 그냥 ab로 돌리자

**답변 요약**
- 5장 대본을 바로 전 수정 이전으로 되돌림: "임시 계정 A와 B를 만들어서 진행합니다", "B가 A의 데이터를 …"
- 슬라이드(임시 계정 A·B, "B는 A의 …")와 19장 보안 사례의 A·B 설명과 다시 일치
- `docs/발표대본.md` 사용자 수정 없음 확인 후 재생성, 덱 노트도 같게

**수정 내용**
- `docs/발표대본.md` — 5장 대본
- 발표 덱(합친 덱) — integ 장 발표 노트

## 2026-11-04 20:26 — 5장: "2부 사례" → "트러블슈팅"

**질문**
> 2부 사례보다는 트러블 슈팅으로 하자

**답변 요약**
- 5장 대본 "2부 사례에서 자세히 말씀드리겠습니다" → "트러블슈팅에서 자세히 말씀드리겠습니다", 슬라이드 아래 표시 "→ 2부 사례 ⑥" → "→ 트러블슈팅 사례 ⑥"(말과 화면 일치)
- 같은 식의 표현이 남은 곳: 9장 대본 "순수한 개선 효과는 2부에서 …", 9장 슬라이드 "2부 개선 결과(95%·43% 단축)" — 맞출지 사용자 결정 대기. 목차·2부 표지의 "1부/2부" 구분은 그대로
- `docs/발표대본.md` 사용자 수정 없음 확인 후 재생성

**수정 내용**
- `docs/발표대본.md` — 5장 대본
- 발표 덱(합친 덱) — integ 장(표시·발표 노트)

## 2026-11-04 20:28 — 사용자가 직접 고친 대본(4·5장) 덱에 반영

**질문**
> 대본 5에 실제 보안 관련 오류로 바꿨음 확인해

**답변 요약**
- `docs/발표대본.md`를 원본과 비교해 사용자 수정 2곳 확인: 4장 괄호 메모 뒤 줄바꿈, 5장 "실제 보안 구멍을 하나" → "실제 보안 관련 오류 하나"
- 대본 원본(스크래치 script.py)과 덱 발표 노트(4·5장)에 그대로 반영, 대본 파일은 머리말 글자 수만 갱신(본문은 사용자 수정 그대로)
- 걸린 점: "오류 하나 찾았는데"는 소리 내어 읽으면 "오류를 하나"가 자연스러움 — 사용자 결정 대기(그대로 둠)

**수정 내용**
- `docs/발표대본.md` — 머리말 글자 수(본문은 사용자 수정 유지)
- 발표 덱(합친 덱) — unit-py·integ 장 발표 노트

## 2026-11-04 20:31 — 챗봇 공고 추천이 RAG인지 + RAGAS 지표 확인(트러블슈팅용)

**질문**
> 1. 이 프로젝트에서, 챗봇에게 공고를 맞춤추천 해달라 하면 공고들이 나오잖아. 이거 RAG로 지금 구현된거지?
> 2. 이것은 트러블슈팅으로 쓸 거니까 잘 기억해둬. 원래는 없이 그냥 했다가 공고가 잘 안나왔고, 이번엔 RAG를 쓰니까 잘 되고, RAGAS 지표까지 활용해서 트러블슈팅으로 쓸거야. 아마 이 프로젝트에 RAGAS 지표가 있을텐데, 확인했어?

**답변 요약**
- 맞음: `chat.py`의 `search_jobs`가 제목 키워드 검색 + 벡터 검색(`match_jobs`, 유사도 0.65 이상)을 RRF로 합쳐 공고를 가져오고, Gemini가 그 결과만 근거로 답함(RAG 2단계, 코드 확인).
- 트러블슈팅 서술 주의: "예전엔 RAG 없음"이 아니라 "예전엔 제목 키워드 검색만이라 제목에 없는 표현은 못 찾음"이 정확함(1단계 도구 호출형 검색·공고 상세 조회는 10-28부터 있었음).
- RAGAS 결과 `docs/test-results/rag-vector-search.md` 확인: semantic 7문항 공고 찾은 문항 6/7→7/7(semantic-03 0건→5건, 단 맞는 건 2건), faithfulness 0.714→0.929, answer_relevancy 0.736→0.881, 기존 search 11문항 회귀 없음, 프로필 계정 전체 33문항 tool_call 1.000. 주의점: 문항 적고 1회씩, faithfulness가 같은 답에도 흔들림, 판정이 후함 → 실제 나온 공고 비교를 같이 제시 권장.
- `docs/troubleshooting.md`(88건)엔 이 사례가 아직 없음. 원본 결과(`eval/results/`)는 gitignore라 예전 PC에만 있음.
- Claude 메모리에 트러블슈팅 스토리·주의점 저장.
- 검증: 코드·결과 문서 읽기만 함. RAGAS 재실행 안 함.

**수정 내용**
- 없음

## 2026-11-04 20:34 — 대본 6장: "저희 서비스의 핵심은 AI라서" 삭제

**질문**
> 6 ai 통합테스트에서 '저희 서비스의 핵심은 AI라서' 이부분 뭔가 어색한데 빼는거 어떰?

**답변 요약**
- 6장 대본 첫머리 삭제 → "Gemini 자리에만 정해진 답을 끼우고 부족한 기술 계산, 저장, 재사용, 권한을 끝까지 확인했습니다."로 시작
- 실수와 복구: 사용자가 대본 파일에서 6장 첫 문장("AI 서버도 실제 DB로 테스트했습니다")을 이미 지워 둔 상태였는데, 내 비교 단계가 차이를 잡고도 명령이 멈추지 않아 한 번 덮어씀 → 사용자 수정본 기준으로 되돌리고 요청 부분만 뺌. 다른 줄은 영향 없음(차이는 6장 한 줄뿐이었음). 앞으로는 차이가 있으면 바로 멈추게 함
- 걸린 점: 첫 문장이 "Gemini 자리에만…"으로 바로 시작해 무엇을 테스트했는지 주어가 없음 — "AI 서버는 Gemini 자리에만…" 제안(사용자 결정 대기)

**수정 내용**
- `docs/발표대본.md` — 6장 대본
- 발표 덱(합친 덱) — integ-ai 장 발표 노트

## 2026-11-04 20:35 — 대본 6장 첫머리에 "AI 서버는" 붙임

**질문**
> 붙이자

**답변 요약**
- 6장 대본: "AI 서버는 Gemini 자리에만 정해진 답을 끼우고 …"로 시작
- 이번엔 대본 파일에 사용자 수정이 없는 것을 확인했고, 차이가 있으면 멈추도록 해서 진행

**수정 내용**
- `docs/발표대본.md` — 6장 대본
- 발표 덱(합친 덱) — integ-ai 장 발표 노트

## 2026-11-04 20:36 — E2E 뜻 확인

**질문**
> E2E가 End to End임?

**답변 요약**
- 맞음, End-to-End(처음부터 끝까지). 사용자가 화면에서 하는 일을 시작부터 결과까지 실제 브라우저로 따라가 보는 테스트
- 제안: 7장 대본 첫머리에 "E2E, 즉 End-to-End 테스트는" 한 마디 넣기(사용자 결정 대기)

**수정 내용**
- 없음

## 2026-11-04 20:37 — 대본 7장: "E2E, 즉 End-to-End 테스트는"

**질문**
> 응

**답변 요약**
- 7장 대본 첫머리 "E2E는" → "E2E, 즉 End-to-End 테스트는"
- 대본 파일에 사용자 수정 없음 확인 후 반영

**수정 내용**
- `docs/발표대본.md` — 7장 대본
- 발표 덱(합친 덱) — e2e 장 발표 노트

## 2026-11-04 20:39 — 대본 7장: 실제 사이드바 오류를 계기로 설명

**질문**
> (7장 "이런 건 API만 봐서는 못 잡습니다. AI는 막아 둬서 매번 같은 결과로, 코드를 고칠 때마다 돌릴 수 있습니다." 선택) 이거 너무 대사가 좀 싼티? 나는거 같으니까 사이드바에 계속 남는 오류가 있어 E2E 테스트를 통해 프론트엔드의 동작까지 테스트 하였습니다 이렇게 하는거 어떰?

**답변 요약**
- 좋음 — 가정("예를 들어 …빠지면 남아 있습니다")보다 실제로 겪은 오류가 설득력 있음. 실제 있었던 일(2026-10-25 사용자 보고: 목표기업 삭제 후 새로고침 전까지 사이드바에 남음 → targets-changed 이벤트로 수정)이라 사실과도 맞음
- 7장: "…화면과 DB가 같이 맞게 바뀌는지 봅니다. 실제로 목표기업을 지워도 새로고침 전까지 사이드바에 계속 남아 있던 오류가 있어서, E2E 테스트로 프론트엔드의 동작까지 테스트했습니다." 35초 → 25초
- "AI를 막았다"는 내용은 8장 시스템 테스트가 "E2E는 AI를 막았기 때문에"로 시작해서 필요 → 말하지 않는 괄호 메모로 남김(질문 대비)

**수정 내용**
- `docs/발표대본.md` — 7장 대본·시간
- 발표 덱(합친 덱) — e2e 장 발표 노트

## 2026-11-04 20:39 — E2E와 시스템 테스트가 같은 것 아니냐는 질문

**질문**
> 야 근데 인터넷 쳐보는데 E2E가 시스템 테스트 같은데?

**답변 요약**
- 맞는 지적. 일반적인 분류(단위 → 통합 → 시스템 → 인수)에서 E2E는 별도 단계라기보다 시스템 수준에서 하는 테스트의 한 종류로 많이 봄. 덱의 "E2E / 시스템" 구분은 우리가 붙인 이름: E2E = AI를 막고 화면 흐름 4개(빠르고 매번 같은 결과), 시스템 = 실제 AI까지 켠 전체 22개 시나리오(학교 산출물 "시스템 테스트 결과서")
- 그대로 두면 "E2E가 시스템 테스트 아니냐"는 질문이 나올 수 있음 → 안 제시: ① 7장 대본에 "넓게 보면 시스템 테스트의 한 종류인데, AI를 막은 화면 흐름을 따로 E2E로 불렀다" 한 문장 추가(가장 간단) ② 이름을 "화면 흐름 테스트(E2E, AI 제외)"로 바꾸기 ③ 단계를 단위·통합·시스템 3단계로 묶고 시스템 안에 두 종류로 — 덱 구조 변경이 큼
- 사용자 결정 대기

**수정 내용**
- 없음

## 2026-11-04 20:42 — 발표 덱: 테스트를 단위·통합·시스템 3단계로 재구성

**질문**
> 3번으로 고고

**답변 요약**
- 일반 분류(E2E는 시스템 수준 테스트의 한 종류)에 맞춰 4단계 → 3단계: 단위 233 · 통합 28 · **시스템 26**(① 화면 흐름 4개, AI 제외·E2E 방식 + ② 전체 시나리오 22개, 실제 AI). 개수도 위로 갈수록 줄어 그림 모양과 맞게 됨
- 바꾼 장: 목차("04 시스템 테스트"), 3장(제목 "테스트 전략 — 3단계", 칸 3개, 1부 구간 이름), 7장 제목 "시스템 테스트 ① 화면 흐름 · 4개"(오른쪽 "AI 제외 · E2E 방식"), 8장 "시스템 테스트 ② 전체 시나리오 · 22개", 10장 결과 칸(단위 233 · 통합 28 · 시스템 26 / 실행 시간 "화면 흐름 19.18초"), 21장 배운 것 "통합·시스템 테스트 모두 실제 DB까지"(페이지에서 고친 장이라 그 문구만 직접 교체)
- 대본: 3장(세 단계 + 시스템 26개 = 4 + 22), 7장 "시스템 테스트는 두 가지로 했습니다. 첫째는 화면 흐름 테스트…", 8장 "둘째는 전체 시나리오 테스트…", 10장 "단위테스트부터 화면 흐름 테스트까지 39초". 전체 14분 20초
- 걸린 점: 저장소의 `docs/test-results/시스템테스트_결과서.md`(학교 산출물)는 시스템 테스트 = 자동 22개 + 수동 3개로 적혀 있고 E2E를 별도 단계로 비교함 — 덱의 "시스템 26개"와 숫자가 다름. 결과서를 덱에 맞출지(화면 흐름 4개 포함), 결과서는 시나리오 22개 그대로 둘지 결정 필요
- 대본 파일 사용자 수정 없음 확인 후 진행, 바꾸기 전 원본 백업(스크래치)

**수정 내용**
- `docs/발표대본.md` — 3·7·8·10장 대본
- 발표 덱(합친 덱) — toc·pyramid·e2e·system·metrics·lessons 장, 구간 이름

## 2026-11-04 20:43 — 3단계 재구성이 큰 변화인지 확인

**질문**
> 일단 큰구조변화는 없지? E2E를 그냥 시스템에 넣은거 뿐이니

**답변 요약**
- 맞음. 장 수(22장)·순서·각 장 본문(카드·숫자)은 그대로, 바뀐 건 부르는 이름과 묶는 방식뿐: 목차 항목, 3장 칸 4→3, 7·8장 제목, 10장 칸 문구, 21장 한 단어, 대본 4곳
- 테스트 코드·실행 결과·저장소 파일도 그대로(덱과 대본만 바뀜)

**수정 내용**
- 없음

## 2026-11-04 20:44 — 시스템 테스트 ① 이름을 "화면 흐름" → "E2E" + "전체 시나리오도 E2E냐" 질문

**질문**
> 화면 흐름을 E2E로 해두자
> (작업 중 추가) 아 잠만 그러면 전체 시나리오도 E2E인가?

**답변 요약**
- 반영함: 3장 칸 "E2E 4개(AI 제외) + 전체 시나리오 22개", 7장 제목 "시스템 테스트 ① E2E · 4개"(오른쪽 "AI 제외, 화면 흐름"), 10장 "시스템 26 (E2E 4 + 시나리오 22)", 실행 시간 칸 "E2E 19.18초", 대본 3·7·8·10장
- 질문 답: 맞음 — 전체 시나리오 22개도 실제 브라우저로 로그인부터 로그아웃까지 따라가므로 방식은 E2E(오히려 AI까지 켜서 더 완전한 E2E). 둘의 차이는 AI를 막았는지와 범위(흐름 4개 vs 전체 22단계)뿐 → ①만 "E2E"라고 부르면 ②는 E2E가 아닌 것처럼 들림
- 제안: 둘 다 "E2E 방식의 시스템 테스트"로 두고 ① "AI 제외 · 4개", ② "실제 AI · 22개"로 구분(사용자 결정 대기)

**수정 내용**
- `docs/발표대본.md` — 3·7·8·10장 대본
- 발표 덱(합친 덱) — pyramid·e2e·system·metrics 장

## 2026-11-04 20:45 — 시스템 테스트 ① 이름을 다시 "화면 흐름"으로

**질문**
> 야 미안 그럼 그냥 화면 흐름으로 바꿔야겠다

**답변 요약**
- 바로 전 "E2E" 이름 변경을 되돌림: 7장 "시스템 테스트 ① 화면 흐름 · 4개"(오른쪽 "AI 제외 · E2E 방식"), 3장 "화면 흐름 4개(AI 제외) + 전체 시나리오 22개", 10장 "화면 흐름 4 + 시나리오 22", 실행 시간 "화면 흐름 19.18초", 대본 3·7·8·10장
- 걸린 점: 7장에만 "E2E 방식"이 남아 있어 ②도 같은 방식이라는 게 안 드러남 — 물으면 "둘 다 E2E 방식이고 AI를 켰는지로 나눴다"로 답하면 됨
- 대본 파일 사용자 수정 없음 확인 후 진행

**수정 내용**
- `docs/발표대본.md` — 3·7·8·10장 대본
- 발표 덱(합친 덱) — pyramid·e2e·system·metrics 장

## 2026-11-04 20:46 — 대본 검토를 8장(시스템 테스트 ②)부터 이어가기

**질문**
> 대본 그럼 그냥 시스템테스트 부터 하면 되지?

**답변 요약**
- 1~7장은 손본 상태 → 8장(시스템 테스트 ② 전체 시나리오)부터 이어서 검토
- 8장에서 걸리는 점 미리 정리: 60초로 가장 긴 장, "화면과 API 다섯 개를 배포 환경처럼 한 주소에 띄우고"가 듣기에 어려움, "22개 중 21개 통과"는 SQL 25번 적용 전 숫자

**수정 내용**
- 없음

## 2026-11-04 20:48 — 화면 흐름 4개를 따로 둔 이유 질문

**질문**
> 야 근데 화면 흐름 4개는 왜하는거임? 전체 시나리오로 하면 되는걸?

**답변 요약**
- 솔직히 상당 부분 겹침: 로그인(S02), 오늘 할 학습 체크(S17), 캘린더(S16·S18), 목표기업 삭제(S20)가 전체 시나리오에도 있음. 만든 순서도 화면 흐름(10-31)이 먼저, 전체 시나리오(11-02)가 나중
- 그래도 따로 두는 이유 3가지: ① 속도·비용 — 19초, Gemini 호출 0회라 코드 고칠 때마다 돌림(전체는 73초 + Gemini 10여 회, 무료 한도 소모) ② 실패 원인이 분명 — AI를 막아서 실패하면 우리 코드 문제, 전체 시나리오 실패는 Gemini 지연·과부하일 수도 ③ 상황을 정확히 만들 수 있음 — 할 일·일정 데이터를 직접 넣어 "같은 날 같은 과목 2개"처럼 AI로는 매번 만들기 어려운 경우를 확인
- 발표에서 물으면: "자주 돌리는 빠른 검사와 가끔 돌리는 전체 검사로 역할을 나눴다"

**수정 내용**
- 없음

## 2026-11-04 20:49 — 대본 7장에 화면 흐름 테스트를 따로 둔 이유 추가

**질문**
> 이유 설명 하자

**답변 요약**
- 7장 끝에 추가(괄호 메모를 말하는 문장으로 바꿈): "이 테스트는 AI를 막아 두어서 19초면 끝나고 결과가 매번 같습니다. 그래서 코드를 고칠 때마다 돌리는 빠른 검사로 쓰고, 실제 AI까지 켠 전체 검사는 다음 장의 시나리오 테스트로 따로 했습니다." 30초 → 40초, 전체 14분 30초
- 8장 첫 문장 "화면 흐름 테스트는 AI를 막았기 때문에 …"와 내용이 겹쳐서, 8장을 손볼 때 그 앞부분을 줄이는 게 좋음(다음 검토 대상)
- 대본 파일 사용자 수정 없음 확인 후 진행

**수정 내용**
- `docs/발표대본.md` — 7장 대본·시간
- 발표 덱(합친 덱) — e2e 장 발표 노트

## 2026-11-04 20:51 — 대본 8장 아래에 22단계 목록(괄호 메모)

**질문**
> 22단계 뭐있는지 ( )로 안에 써주라 대본 8 9 사이에

**답변 요약**
- 8장 대본 끝(9장 바로 앞)에 말하지 않는 괄호 메모로 S01~S22 한 줄씩 짧게 정리 — 출처는 `tests/system/test_system.py`의 테스트 이름
- 덱 8장 발표 노트에도 같이 들어감(질문 대비용). 시간 계산은 그대로(메모라 읽지 않음)
- 대본 파일 사용자 수정 없음 확인 후 진행

**수정 내용**
- `docs/발표대본.md` — 8장 아래 메모
- 발표 덱(합친 덱) — system 장 발표 노트

## 2026-11-04 20:52 — 8장 22단계 메모를 한 줄씩

**질문**
> 야 지금 내가 수정한것처럼 저렇게 \n 해주셈

**답변 요약**
- 사용자가 대본 파일에서 S01~S05를 한 줄씩 나누고 메모 앞에 빈 줄을 넣은 형식을 확인 → 같은 형식으로 S06~S22까지 전부 한 줄씩, 각 줄 끝 " · "도 사용자 형식 그대로
- 대본 원본에 반영해 대본 파일·덱 노트가 같은 모양이 됨(사용자가 고친 S01~S05 부분도 그대로)

**수정 내용**
- `docs/발표대본.md` — 8장 22단계 메모 줄바꿈
- 발표 덱(합친 덱) — system 장 발표 노트

## 2026-11-04 20:56 — SQL 25번 적용 확인 + 시스템 테스트 재실행 22/22

**질문**
> (대본 8장 "…22개 중 21개가 통과했고, 나머지 하나는 DB 권한을 적용한 뒤 다시 돌릴 예정입니다." 선택) 야 우리 적용하고 돌렸잖아

**답변 요약**
- 기록상으론 적용·재실행 흔적이 없었음(DEVLOG "적용 대기", `system.txt` 없음) → 실제 DB로 확인: 임시 계정이 자기 roadmap_summary를 삭제하니 실제로 지워짐 = 25번 적용돼 있음(확인 후 임시 계정·행 삭제)
- 적용 후 재실행은 안 돼 있어서 지금 실행: `RUN_SYSTEM=1 pytest tests/system` → **22 passed (111.07초)**, 원본 출력 `docs/test-results/system.txt`
- 반영: 덱 8장 "22 / 22 전부 통과", 10장 결과 칸 "22 / 22", 대본 8장 "처음엔 21개 → 권한까지 고친 뒤 22개 모두 통과", 예상 질문 "처음부터 다 통과했나요?"로 교체, 대본 파일 머리말, 결과서(원본 출력·S20 결과·통과율 100%·남은 일 체크)
- 작업 중 사용자가 대본 파일 8장 메모 괄호를 고친 것 발견 → 먼저 원본에 반영 후 진행(덮어쓰지 않음)
- 참고: 실행 시간은 1차 73초 → 이번 111초(Gemini 응답 속도 차이). 덱엔 시스템 테스트 실행 시간이 안 나와서 고칠 곳 없음

**수정 내용**
- `docs/test-results/system.txt` — 신규(재실행 원본 출력)
- `docs/test-results/시스템테스트_결과서.md` — 22/22로 갱신
- `docs/test-results/README.md` — system.txt 설명
- `CLAUDE.md` — 시스템 테스트 항목(25번 적용 완료, 22/22)
- `docs/발표대본.md` — 8장 대본·메모 괄호·머리말·예상 질문
- 발표 덱(합친 덱) — system·metrics 장

## 2026-11-04 20:58 — 시스템 테스트 1차에서 실패한 1개 설명

**질문**
> 1개 실패한게 뭐임?

**답변 요약**
- S20 "목표기업을 삭제하면 학습 할 일과 일정까지 지워진다": 삭제 후 화면·체크리스트·할 일·캘린더 일정은 지워졌지만 DB의 비교분석 코멘트(roadmap_summary)가 남아 있어서 실패
- 원인 2개: ① 삭제 API(core.py·Spring Boot)가 roadmap_summary를 안 지움 ② 그 테이블엔 본인 읽기 권한만 있고 삭제 권한이 없어 사용자 토큰으론 지울 수도 없었음
- 해결: 삭제 API에 추가(코드) + 본인 삭제 권한(`docs/supabase_schema.sql` 25번, DB) → 재실행 22/22. 같은 테스트에서 함께 찾은 다른 버그(S19 채용공고 DB 신입 필터 0건)는 1차 실행 중 바로 고쳐서 21/22에 포함됨

**수정 내용**
- 없음

## 2026-11-04 21:01 — 9장 성능 테스트를 같은 시간대 A/B 측정 중심으로

**질문**
> 그리고 9페이지에 그냥 같은 시간대로 잰거 해야하지 않을까? 뒤에서는 그냥 전체적인 종합 평가 느낌으로 두고 9페이지 의미가 별로 없어보임 이러니까

**답변 요약**
- 동의 — 다른 날 잰 값(16.4→2.1초)은 서버 상태 차이가 섞여 "정확하지 않으니 뒤에서" 하는 장이 돼 버렸음
- 9장 표를 같은 시간대에 번갈아 3회씩 잰 값으로 교체(`speed-improvement.md`, `streaming.md`): 비교분석 다시 열기 6.02→0.27초(95%↓), 추천학습 22.25→12.58초(43%↓), 첫 내용 표시 비교분석 2.14→0.34초(84%↓)·추천학습 3.56→1.42초(60%↓), 아래에 "일반 API 13개 평균 44~433ms", "시간 대부분은 Gemini 대기, 우리 코드+DB 0.3초 미만"
- 대본 9장 새로 씀(왜 같은 시간대에 쟀는지 + 숫자), 20장(개선 결과)은 종합 장으로: "앞에서 본 속도까지 포함해 고친 결과를 모으면 … 최악의 경우 279초 → 30.8초"로 겹치는 문장 정리
- 다른 날 잰 값(`api-latency.md` 11/03 재측정)은 덱에서 빠지고 저장소 기록으로만 남음
- 작업 중 사용자가 대본 파일 S20 메모에 "(실패)"를 추가한 것 발견 → 그대로 원본에 반영 후 진행. 걸린 점: 지금은 22/22 통과라 "(실패)"만 있으면 지금도 실패로 읽힘 → "(1차 실패 → 수정 후 통과)" 제안

**수정 내용**
- `docs/발표대본.md` — 9·20장 대본, S20 메모(사용자 수정 반영)
- 발표 덱(합친 덱) — perf·improve·system 장

## 2026-11-04 21:04 — 대본 9장 첫머리 간결하게

**질문**
> (9장 "응답 시간은 고치기 전 방식과 고친 방식을 같은 시간대에 번갈아 … 섞이기 때문입니다." 선택) 이부분 너무 헷갈리게 말하는데 그냥 뺴고 간결하게 말하는거 어떰?

**답변 요약**
- 두 문장을 "응답 시간은 고치기 전과 후를 같은 조건에서 세 번씩 재서 비교했습니다." 한 문장으로, 45초 → 35초, 전체 14분 15초
- 걸린 점: 슬라이드 9장 표 위 설명 줄("Gemini 응답 속도가 시간대마다 달라서 … 번갈아 3회씩")은 그대로라 화면엔 이유가 남음 — 질문 대비로는 오히려 도움이 돼서 두는 것 제안

**수정 내용**
- `docs/발표대본.md` — 9장 대본
- 발표 덱(합친 덱) — perf 장 발표 노트

## 2026-11-04 21:06 — 9장: "세 번 쟀다"인데 숫자가 하나뿐인 문제

**질문**
> (9장 "비교분석을 다시 열 때는 … 43% 줄었습니다" 선택) 아니 3번쟀는데 덱에는 1개만 있으니까 뭔가 이상하잔아

**답변 요약**
- 표의 숫자는 3회 평균이었음 → 열 이름을 "고치기 전 (3회 평균)", "고친 뒤 (3회 평균)"으로, 칸마다 평균 아래 회차별 실제 값을 작게 추가(예: 6.02초 / 5.1 · 6.6 · 6.3) — 출처 `speed-improvement.md`, `streaming.md`
- 대본 9장: "…세 번씩 재서 평균을 비교했습니다. 표의 작은 숫자가 세 번의 실제 값입니다."
- 덤으로 보이는 점: 추천학습은 고치기 전 30.7초~17.1초로 회차별 편차가 커서, 평균만 보다 실제 값을 같이 보여주는 게 더 정직함

**수정 내용**
- `docs/발표대본.md` — 9장 대본
- 발표 덱(합친 덱) — perf 장 표

## 2026-11-04 21:07 — 응답 시간 비교에 평균을 쓰는 게 보통인지

**질문**
> 보통 근데 평균 내냐?

**답변 요약**
- 평균도 흔히 쓰지만, 응답 시간은 가끔 튀는 값(추천학습 고치기 전 30.7초) 때문에 평균이 끌려가서 중앙값(가운데 값)이나 p95(느린 쪽 5%) 같은 백분위를 더 많이 씀. 측정 문서(`speed-improvement.md`, `api-latency.md`)엔 중앙값도 있음
- 우리 3회 기준 중앙값으로 다시 보면: 다시 열기 6.3→0.3초(95%↓), 추천학습 19.0→11.4초(40%↓), 첫 내용 비교분석 2.28→0.32초(86%↓)·추천학습 3.48→1.34초(62%↓) — 결론은 같고 추천학습만 43%→40%
- 진짜 약점은 평균/중앙값보다 표본 3회가 적다는 것(무료 사용량 한도 때문) — 질문 나오면 인정하고 "회차별 값을 다 보여드렸다"로 답하면 됨
- 사용자 결정 대기(평균 유지 / 중앙값으로 바꾸기)

**수정 내용**
- 없음

## 2026-11-04 21:10 — 9장: 평균 0.27초인데 회차별이 전부 0.3초로 보이던 문제

**질문**
> 야 근데 ppt에는 비교분석 다시열기 0.27인데 3개다 0.3임

**답변 요약**
- 반올림 차이: 측정 문서는 회차별 값을 소수 첫째 자리로만 적어서(0.3·0.3·0.3) 평균(0.27, 둘째 자리)과 안 맞아 보였음
- 반올림 전 값을 찾음: 2026-10-24 `perf/speed_ab.py` 실행 때 콘솔에 둘째 자리까지 찍힌 기록(이전 세션 대화 기록) — 다시 열기 고치기 전 5.08·6.62·6.34 → 고친 뒤 0.28·0.28·0.25(평균 0.27 ✓), 추천학습 30.67·17.09·18.99 → 11.39·16.99·9.34
- 덱 9장 작은 숫자를 둘째 자리로 바꾸고, 근거 파일 `speed-improvement.md`의 회차별 값도 같은 값으로 고치고 바꾼 이유 한 줄 남김(스트리밍 값은 원래 둘째 자리)

**수정 내용**
- `docs/test-results/speed-improvement.md` — 회차별 값 소수 둘째 자리 + 메모
- 발표 덱(합친 덱) — perf 장 표

## 2026-11-04 21:13 — 대본 10장: "1부를" → "테스트 결과를"

**질문**
> (대본 10장의 "1부" 선택) 10 테스트결과에 1부를 테스트 결과라고 바꿔줘

**답변 요약**
- 10장 첫 문장 "1부를 숫자로 정리하겠습니다" → "테스트 결과를 숫자로 정리하겠습니다"
- 대본 파일 사용자 수정 없음 확인 후 진행

**수정 내용**
- `docs/발표대본.md` — 10장 대본
- 발표 덱(합친 덱) — metrics 장 발표 노트

## 2026-11-04 21:27 — 대본 12장: 문제를 모은 출처를 한마디로

**질문**
> (12장 "작업 기록, 커밋 178개, 점검 기록에서" 선택) 이부분 너무 나열하는 느낌인데 한마디로 못하나?

**답변 요약**
- 12장 첫 문장 → "개발하면서 남긴 기록 전체에서 문제를 모아 여섯 영역으로 나눴습니다."
- 자세한 출처(작업 기록·커밋 178개·점검 기록)는 12장 화면 설명 줄에 그대로 있어서 물으면 가리키면 됨
- 대본 파일 사용자 수정 없음 확인 후 진행

**수정 내용**
- `docs/발표대본.md` — 12장 대본
- 발표 덱(합친 덱) — overview 장 발표 노트

## 2026-11-04 21:29 — 해결 못 한 4건 / AI 2건 설명

**질문**
> 야 근데 2건 해결 못했어?

**답변 요약**
- 90건 중 86건 해결, 남은 4건(`docs/troubleshooting.md` 요약표): 미해결 2건 = 브라우저 뒤로가기(F24, 발표 일정상 보류), 마감 지난 공고 1,032개(D13, 다음 크롤링 때 정리) / 일부 해결 2건 = AI가 공고와 무관한 기술의 "필요 이유"를 지어냄(A8), 챗봇이 다시 조회하지 않고 이전 답으로 답함(A15) — 규칙을 넣어 줄였지만 프롬프트로만 막을 수 있어 가끔 재발
- 걸린 점: 12장 대본 "해결하지 못한 4건 중 2건은 AI…"는 나머지 2건이 뭔지 말하지 않아 이 질문이 그대로 나올 수 있음 → 4건을 한 문장에 다 말하는 안 제시(사용자 결정 대기)

**수정 내용**
- 없음

## 2026-11-04 21:30 — "가끔 다시 나오는 AI 문제 2건"이 구체적으로 뭔지

**질문**
> 가끔 다시 나오는 AI 문제 2건 이게 뭐냐고

**답변 요약**
- A8 공고와 무관한 기술의 "필요 이유" 지어내기: 원티드 기술 태그가 이상하게 붙은 공고에서 AI가 억지로 이유를 만듦. 실제 예(`docs/test-results/ai-quality-review.md`): 에스넷 네트워크 엔지니어 공고에 C++·C# 태그 → "C#은 윈도우 모니터링 툴 때문에 필수"라고 지어냄. 빗썸 FinOps 공고의 TypeScript·Next.js는 "연관이 안 보이면 그렇다고 말하라" 규칙으로 고쳐졌지만, 에스넷 쪽 코멘트는 여전히 지어냄
- A15 챗봇이 다시 조회하지 않고 이전 답으로 답하기: 공고 상세를 한 번 물은 뒤 "그 공고 신입도 돼?"처럼 이어 물으면, 공고 본문을 다시 조회하지 않고 앞 답변 문장만 보고 대답할 때가 있음(맞을 수도 틀릴 수도)
- 둘 다 "하지 마"라는 지시(프롬프트)로만 막을 수 있어 확률적으로 재발

**수정 내용**
- 없음

## 2026-11-04 21:31 — "코드로 막는다"면서 AI 2건은 왜 코드로 안 막았나

**질문**
> 그럼 너가 마지막 쯤에 코드로 막는다고 되어있는데 코드로 안막았는데 이유가 있음?

**답변 요약**
- 솔직한 답: 두 건은 "답이 맞는지 판단"이 필요한 종류라 처음엔 코드 규칙으로 만들기 어렵다고 보고 프롬프트로만 막았음. 코드로 막은 것들(보여준 공고만 조회, 부족한 기술 이름 없는 줄 삭제)은 "이름이 목록에 있나"처럼 기계적으로 확인 가능한 것
- 그런데 다시 보니 둘 다 부분적으로는 코드로 막을 수 있음: A8 — 공고 업무·자격·우대 구간에 이름이 안 나오는 기술은 코드가 미리 "본문에 없음" 표시를 붙이거나 그 기술을 정당화하는 줄을 지움 / A15 — 질문이 화면에 보여준 공고를 가리키면("그 공고", "두 번째") 코드가 그 공고 본문을 미리 가져와 붙여서 조회 생략 자체를 없앰
- 21장 3번 "적용"에 "남은 2건은 자동 평가로 재발률 추적"이라고 이미 남은 점을 인정해 둠. 발표 전 구현할지, 발표에선 "코드로 바꿀 방법을 찾아 뒀다"고 답할지 사용자 결정 대기

**수정 내용**
- 없음

## 2026-11-04 21:33 — 대본 먼저: 12장 남은 4건을 모두 말하도록

**질문**
> 일단 대본 먼저 수정하자

**답변 요약**
- AI 2건 코드 수정은 뒤로 미루고 대본부터: 12장 마지막 문장 → "해결하지 못한 4건은 브라우저 뒤로가기, 마감 지난 공고 정리, 그리고 프롬프트로만 막을 수 있어서 가끔 다시 나오는 AI 문제 2건입니다."
- 사용자가 대본 파일 12장 첫 문장을 "개발하면서 생긴 문제를 모아 …"로 직접 고친 것 발견 → 원본에 먼저 반영 후 진행
- 남은 일: AI 2건(A8 무관 기술 정당화, A15 재조회 생략) 코드로 막기 — 대본 정리 후 결정

**수정 내용**
- `docs/발표대본.md` — 12장 대본(사용자 수정 반영 + 마지막 문장)
- 발표 덱(합친 덱) — overview 장 발표 노트

## 2026-11-04 21:34 — 대본 13장: 보안 "가장 신경 써서 찾았다" 문장 삭제

**질문**
> (13장 "보안은 6건으로 가장 적지만, 정상적으로 쓸 때는 보이지 않아서 가장 신경 써서 찾았습니다." 선택) 이거 굳이 신경써서 찾았단걸 왜 어필하고 있는거야? 내용빼자

**답변 요약**
- 문장 삭제 — 13장은 "영역별로 어떤 종류의 문제였나"만 말하는 장이라 노력 강조는 안 맞았음
- 걸린 점: 삭제 후 영역 설명에 보안만 빠짐(프론트·백엔드·AI·DB·인프라는 있음) → "보안은 남의 데이터에 접근할 수 있던 권한 문제" 정도로 다른 영역과 같은 형식 한 구절 넣는 안 제시
- 대본 파일 사용자 수정 없음 확인 후 진행

**수정 내용**
- `docs/발표대본.md` — 13장 대본
- 발표 덱(합친 덱) — areas 장 발표 노트

## 2026-11-04 21:36 — 대본 13장: "인증·보안은 …" 추가

**질문**
> 아니 그대로 인증, 보안은 ~~ 이렇게 하라고

**답변 요약**
- 표의 영역 이름 그대로 써서 "…인프라는 배포처럼 코드 밖의 문제, 인증·보안은 로그인 흐름과 남의 데이터에 접근할 수 있던 권한 문제였습니다."
- 내용 근거: 13장 표 인증·보안 줄(인증만 하고 떠나면 로그인 유지, 남의 이력서에 저장 가능 등)

**수정 내용**
- `docs/발표대본.md` — 13장 대본
- 발표 덱(합친 덱) — areas 장 발표 노트

## 2026-11-04 21:38 — 챗봇 "직무 준비 → 공부 계획 → 캘린더" 기능 추가

**질문**
> 챗봇한테 공고를 추천해달라하면 해주잖아, 그런데 더 원하는게 있어. 아래 내가 원하는것들을 전부 만들어줘.
> 1. 메인 챗봇에서 사용자가 어떠한 직무를 갖고싶고, 무엇을 해야 할지 물어보면, 그 직무에서 보통 필요로 하는 것들, 공통적인 것들을 뽑아낸 후, 추천해준다. 사용자가 이미 갖고 있는 자격증 및 스펙일 경우, 제외하고 선택지를 클릭할 수 있는 버튼으로 제공하여 준다. 사용자가 그 버튼에서 여러 자격증 및 스펙을 선택한 후 제출하면 그에 맞는 공부 계획서를 짤 수 있게 도와준다. 사용자가 선택한 자격증에 해당하는 공부를 할 수 있도록 챗봇이 사용자에게 공부가 가능한 시간대를 물어본다. 그리고, 자격증이 필요할 경우 자격증시험 접수일자, 시험일자등을 전부 캘린더에 자동으로 기록해주고, 그 전에 공부를 완료할 수 있게 공부 계획서를 짜 준다.

**답변 요약**
- 흐름: 목표 직무 질문 → Gemini가 `analyze_role_requirements` 호출(그 직무 공고 제목 키워드 100건 + 벡터 50건의 jobtech, 자격 요건·우대 사항 속 자격증 이름을 공고 수로 집계, 보유 기술·자격증 제외) → 답변 아래 선택 버튼 → "선택 완료" → `POST /api/chat/study/setup`(Gemini 없음)이 시험 일정을 찾고 공부 시간을 묻는 답 + 입력 칸(요일·시간·시작일·공휴일, 자격증별 회차/직접 입력/시험 없이) → `POST /api/chat/study/plan`이 Gemini로 단계별 할 일 생성·저장 → 프론트가 시험 빠른 항목부터 시험 전날까지 배치하고 접수·시험·발표 일정과 함께 캘린더에 저장 → 요약 카드.
- 결정: ① 시험 날짜를 AI가 지어내지 않게 `cert_exam_schedule`(공식 출처만) 신설 — Q-Net 국가기술자격은 공공데이터포털 "국가자격 시험일정 조회 서비스"로 채우는 스크립트(등급 단위 저장), 그 외 자격증·DB에 없는 시험은 사용자가 날짜 입력. ② 자격증 추출은 정규식(이름 목록 + "OO기사/관리사" 끝말) — 공고에 적힌 것만 세서 모델 환각이 끼어들 수 없음. ③ 목표기업 없는 계획이라 `study_plan` + `learning_todo.job_id` nullable로 기존 체크·캘린더·오늘 할 학습·자동 미루기를 그대로 재사용. ④ 날짜 배치는 공휴일 데이터가 있는 프론트(기존 추천학습 "캘린더에 넣기"와 같은 구조). ⑤ "N건 중 M건"은 실제 집계라 점수 비노출 원칙과 무관.
- 같이 손본 것: 캘린더·오늘 할 학습이 "현재 목표기업"으로 거를 때 이 계획 일정은 항상 보이게, 자동 미루기가 계획별 요일 규칙으로 다시 배치, `learning_todo`/`calendar_event` 쓰기 정책을 연결 대상 소유까지 확인하게 강화(24번과 같은 구멍 예방).
- 실제 확인: 실제 공고 DB로 집계(읽기만) — 네트워크 엔지니어 41건 → CCNA·CCNP 6, 네트워크관리사 4 / 백엔드 100건 → AWS 48, Python 37, 정보처리기사 3 / 데이터 분석가 74건은 자격증 0(2건 이상 적힌 게 없음). Gemini 계획 생성 1회: CCNA "공부 가능 18일" → 할 일 기간 합 18일, 이름 3개 모두 일치.
- 검증: pytest 242 passed / 32 skipped(새 31개), Vitest 61 passed(새 20개), `vite build` 성공. **27번 SQL을 아직 DB에 적용 안 해서 저장·캘린더 흐름과 화면은 실제로 확인 못 함.** Q-Net API는 문서만 보고 작성(키로 호출 안 해 봄, 오퍼레이션 경로 `getQualExamSchdList`는 추정 — `QNET_SCHEDULE_URL`로 바꿀 수 있음). 2027년 Q-Net 일정은 아직 발표 전일 수 있음.

**수정 내용**
- `docs/supabase_schema.sql` — 27번(study_plan, learning_todo.study_plan_id·job_id nullable·check, calendar_event.study_plan_id, 정책 강화, cert_exam_schedule, chat_message.widget)
- `frontend/api/chat.py` — 자격증 추출·직무 집계·`analyze_role_requirements` 도구, 시험 회차 고르기, `/api/chat/study/setup`·`/api/chat/study/plan`, 프롬프트 [직무 준비 상담], 응답 `widget`
- `frontend/vercel.json` — `/api/chat/*` rewrite
- `Claude Code Files/sync_cert_exam_schedule.py`(신규) — Q-Net 시험 일정 동기화
- `frontend/src/studySchedule.js`(신규), `studyPlanApi.js`(신규), `pages/ChatStudyWidgets.jsx`·`.css`(신규) — 배치·저장·위젯
- `frontend/src/pages/Dashboard.jsx` — 질문/버튼/입력 칸 공통 흐름(`runExchange`), 위젯 저장·복원·제출 처리
- `frontend/src/learningSchedule.js`, `learningCatchUp.js`, `learningAgenda.js`, `pages/Calendar.jsx`, `pages/TodayChecklist.jsx` — 목표기업 없는 계획 지원
- 테스트: `tests/test_chat_study.py`·`tests/test_cert_schedule_sync.py`(신규), `frontend/src/studySchedule.test.js`(신규), `learningSchedule.test.js`·`learningAgenda.test.js`(+1씩)
- `docs/api-spec.md`, `CLAUDE.md`, `.env.example`(DATA_GO_KR_SERVICE_KEY) — 문서

## 2026-11-04 21:42 — 14장: 관리자 권한 테스트 계정 문제는 어떻게 해결했나

**질문**
> 14에서 관리자 권한 테스트는 해결 어케한건데 그래서

**답변 요약**
- "관리자 권한 테스트 계정"은 고칠 대상이 아니라 버그를 못 본 이유: 테스트 계정을 관리자 권한(service_role)으로 만들면 이메일 인증 단계를 건너뛰어서, 실제 가입 경로를 한 번도 안 지났음
- 그 경로에 숨어 있던 버그: 인증번호 확인 뒤 비밀번호를 다시 저장할 때 같은 비밀번호면 Supabase가 422("New password should be different")로 거부 → 비밀번호 칸을 안 건드린(가장 흔한) 경우 매번 가입 실패. 해결: 그 특정 오류만 "이미 같은 비밀번호"로 보고 무시(`frontend/src/pages/Signup.jsx`), 실제 이메일로 끝까지 가입해 확인. 테스트 방식 쪽 해결은 "실제 이메일로 한 번 끝까지 해 본다" — 지금은 시스템 테스트 수동 항목 M01(회원가입)
- 사용자가 대본 14장에서 이 부분 문장을 지운 것 발견 → 원본·덱 노트에 반영(끝 공백만 차이). 걸린 점: 14장 화면엔 "④ 덤으로 발견" 카드·아래 설명 줄이 그대로라 말과 화면이 다름

**수정 내용**
- `docs/발표대본.md` — 14장(사용자 수정 반영)
- 발표 덱(합친 덱) — case-fe 장 발표 노트

## 2026-11-04 21:48 — 14장 화면에서 "덤으로 발견"(422 버그) 삭제

**질문**
> 걍 빼자

**답변 요약**
- 14장 화면을 대본과 맞춤: ④ 카드 "덤으로 발견(422로 가입 실패)" → "④ 같은 유형 점검(작업 중간에 다른 행동을 하면? 전체 점검 — 답변 대기 중 대화 전환, 생성 중 목표기업 전환 등 함께 수정)", 숫자 "+1건 테스트 계정으론 안 타던 경로" → "끝까지 · 성공해야만 로그인이 남음", 아래 설명 줄 "관리자 권한 테스트 계정 …" → "회원가입·비밀번호 찾기 두 화면 모두 같은 구조로 수정 — 중간에 창을 닫으면 로그인 정보가 남지 않음"
- 걸린 점: 21장 배운 것 04 "가짜 환경 밖으로 한 번 더"의 근거 "관리자 계정·가짜 DB·로컬에서는 안 보이던 버그" 중 관리자 계정 사례는 이제 덱 어디에도 설명이 없음 — 남겨도 뜻은 통하지만 물으면 이 사례로 답하면 됨

**수정 내용**
- 발표 덱(합친 덱) — case-fe 장 카드·숫자·설명 줄

## 2026-11-04 21:49 — 챗봇 검색에서 신입·서울이 한 키워드로 들어간 건지 확인

**질문**
> 백엔드에서 신입이랑 서울을 같이 넣어서 키워드에 신입서울로 입력된거임? 서울 따로 신입 따로가 아니라?

**답변 요약**
- 아님 — `search_jobs(keywords, career, location, count)`라 따로 들어감(`frontend/api/chat.py`). 문제는 칸마다 따로 있었음: ① career="신입" → DB 경력 칸엔 "신입" 값이 없어(0~1년 등) 항상 0건 ② location에 "서울, 경기"가 한 문자열로 와서 주소를 통째로 검색 → 0건 ③ 사용자가 말하지 않은 신입·서울을 Gemini가 프로필 보고 채워 넣음(조건이 붙는 원인)
- 15장 대본 "말하지도 않은 신입과 서울을 추측해 넣고"는 ③, "지역은 나눠서 검색"은 ②라 맞음. 다만 "서울, 경기"를 통째로 검색한 부분은 대본에 직접 안 나와서 "나눠서 검색"이 왜 필요했는지 덜 드러남 → 원하면 한 구절 추가

**수정 내용**
- 없음

## 2026-11-04 21:51 — 대본 15장: Gemini가 어떻게 조건을 추측해 넣었는지 설명

**질문**
> (15장 대본 선택) 여기서 어떻게 추측해서 넣었다는지 안 나와서 듣는 사람들이 헷갈려

**답변 요약**
- 순서를 "상황 → 원인(추측) → 왜 0건 → 해결"로 다시 씀: "사용자는 네트워크 엔지니어 공고를 찾아 달라고만 했는데 카드가 0장… 확인해 보니 말하지 않은 조건이 붙어 있었습니다. Gemini가 프로필에 경력이 없는 걸 보고 신입, 그리고 서울까지 스스로 넘겨짚어 검색 조건에 넣은 겁니다. 그런데 경력 칸엔 신입 값이 없고 연차만 있어서 신입 조건이 붙으면 항상 0건… 사용자가 직접 말한 조건만 넣게 하고 …"
- 해결에 "사용자가 직접 말한 조건만 넣게" 추가(원래 대본엔 빠져 있던 해결 하나). 50초 → 60초
- 주의: 서울을 넘겨짚은 근거(프로필의 어떤 값인지)는 기록에 없어 "서울까지 넘겨짚어"로만 씀
- 대본 파일 사용자 수정 없음 확인 후 진행

**수정 내용**
- `docs/발표대본.md` — 15장 대본·시간
- 발표 덱(합친 덱) — case-be 장 발표 노트

## 2026-11-04 21:54 — 사례 끝에 "또 버그가 있었다"로 끝나는 사족 정리

**질문**
> (15장 "그런데 시스템 테스트에서 다른 화면에 같은 버그가 또 있었습니다. 챗봇만 고치고 같은 규칙을 쓰는 곳은 보지 않았던 겁니다." 선택) 자꾸 이런 사족을 다는데 이러면 해결을 못하고 버그만 더 생긴 느낌이잔아 이런거 다 뺴봐

**답변 요약**
- 15장 대본 마지막 두 문장 삭제 → 해결("0건 → 1,890건")로 끝남, 60초 → 50초
- 같은 느낌의 곳 전체 점검해서 해결 쪽으로 바꿈: 15장 화면 숫자 "+1건 · 시스템 테스트가 또 찾음" → "2곳 · 챗봇 + 채용공고 DB 화면을 같은 규칙으로 수정", 아래 줄 "…같이 봤어야 했음" → "같은 규칙을 쓰는 채용공고 DB 화면도 함께 수정" / 17장 대본 "다른 문제 4건도 더 찾았습니다" → "함께 고쳤습니다", 화면 "+4건 · 함께 찾은 문제" → "함께 고친 문제" / 21장 배운 것 02 "신입 필터는 챗봇만 고쳐 다른 화면에서 재발" → "전체를 점검해 13,933개 정리"(대본도 같은 예로)
- 그대로 둔 것: 12장·개요의 "남은 4건 · AI 가끔 재발 2"(사용자가 정한 실제 현황), 21장 03 "하지 마라고 써도 확률적으로 재발"(교훈의 근거), "재발 방지 테스트"(긍정 표현)
- 전체 14분 15초. 대본 파일 사용자 수정 없음 확인 후 진행

**수정 내용**
- `docs/발표대본.md` — 15·17·21장 대본
- 발표 덱(합친 덱) — case-be·case-db·lessons 장

## 2026-11-04 21:57 — 대본 17장: "아티스트와 제작자 문장" → "엉뚱한 키워드"

**질문**
> (17장 "회사 소개의 아티스트와 제작자 문장까지 걸린 겁니다" 선택) 이거 이리 말하면 못알아 들음 이상한 키워드라 해야지

**답변 요약**
- 17장: "…글자로 대조했더니, 회사 소개나 복지 문장에 있던 엉뚱한 키워드까지 기술로 잘못 붙은 겁니다." 바로 앞 문장에 "제작자, 수출 같은 단어"가 이미 나와서 예시는 그걸로 충분
- 사용자가 같은 줄에서 "같은"을 지운 수정이 있었는데, 그 구절이 통째로 바뀌어 결과적으로 반영됨

**수정 내용**
- `docs/발표대본.md` — 17장 대본
- 발표 덱(합친 덱) — case-db 장 발표 노트

## 2026-11-04 21:59 — 자격증 시험 일정은 사용자가 직접 입력하는 방식으로 변경

**질문**
> 자격증 시험일정은 일단 직접 사용자가 추가하는걸로 하자.

**답변 요약**
- 공식 일정 DB(`cert_exam_schedule`)와 Q-Net 공공데이터 API 동기화 스크립트를 뺐다(27번 SQL을 아직 적용 전이라 DB엔 영향 없음). 나중에 다시 필요하면 data.go.kr 15074408 참고라고 CLAUDE.md에 남김.
- 공부 시간 입력 칸에서 자격증마다 원서접수 시작/마감·시험일·합격 발표를 직접 입력(전부 선택). 시험일을 넣으면 그 전날까지 공부가 끝나게 배치하고, 넣은 날짜는 전부 캘린더 일정이 된다. 비우면 기한 없이 공부 일정만.
- 날짜 순서 검사 추가(접수 마감 < 시작, 시험일 ≤ 공부 시작일, 접수가 시험보다 늦음, 발표 < 시험, 시험일 없이 발표만).
- `/api/chat/study/setup`은 이제 Gemini·DB 둘 다 안 쓰고 정리한 항목 + 안내 문구만 돌려준다.
- 검증: pytest 234 passed / 32 skipped, Vitest 61 passed, `vite build` 성공. 27번 SQL 미적용이라 실제 화면·저장은 여전히 확인 못 함.

**수정 내용**
- `frontend/api/chat.py` — 시험 회차 조회·Q-Net 등급 코드 삭제, 안내 문구 변경, setup 응답에서 `exams` 제거
- `docs/supabase_schema.sql` — 27번에서 `cert_exam_schedule` 삭제(⑥→⑤)
- `frontend/src/studySchedule.js` — 입력한 날짜로 시험 일정 만들기(`EMPTY_EXAM`, `buildExamEvents`, `examDeadline`), `examDateProblem` 추가, 회차 선택 함수 삭제
- `frontend/src/studyPlanApi.js`, `pages/ChatStudyWidgets.jsx`·`.css` — 회차 선택 UI → 날짜 4칸 직접 입력
- 삭제: `Claude Code Files/sync_cert_exam_schedule.py`, `tests/test_cert_schedule_sync.py`
- 테스트: `tests/test_chat_study.py`(회차 테스트 → 안내 문구·setup API 테스트), `frontend/src/studySchedule.test.js`(입력 일정·순서 검사)
- `CLAUDE.md`, `docs/api-spec.md`, `.env.example`(DATA_GO_KR_SERVICE_KEY 제거)

## 2026-11-04 22:02 — 21장 배운 것: 구호 같은 제목을 평범한 설명으로

**질문**
> 마지막 21에서 화면은 증거가 아니다! 이러는거 너무 오글거리는데 뭔 명탐정 코난도 아니고 진실은 언제나 하나! 이러는거 같음;

**답변 요약**
- 21장 왼쪽 제목(겪은 일)을 사실 서술로: "화면은 증거가 아니다" → "보이는 것과 저장된 것이 달랐음", "한 건이 보이면 전체를 본다" → "문제 하나 뒤에 같은 원인이 더 있었음", "AI는 프롬프트보다 코드로 막는다" → "AI는 지시를 가끔 따르지 않음", "가짜 환경 밖으로 한 번 더" → "테스트 환경에서만 안 보이던 버그". 오른쪽 원칙(완료 = 화면과 DB 둘 다 확인 등)은 원래 평범한 문장이라 유지. 페이지에서 고친 배치는 그대로, 제목 글자만 교체
- 대본 21장도 "첫째, 화면은 증거가 아닙니다" 식 → "첫째, 화면에 보이는 것과 실제로 저장된 것이 다른 경우가 있어서, 화면과 DB를 둘 다 확인해야 완료로 봅니다" 식(이유 → 원칙)으로
- 같은 톤: 19장 화면 아래 줄 "화면에 안 보인다 ≠ 막혀 있다" → "권한 규칙은 실제 DB 안에만 있어서 가짜 DB를 쓰는 단위테스트로는 확인할 수 없음 — 통합테스트로 찾은 이유". 사용자가 대본 19장 끝 같은 구호 문장을 이미 지운 것 발견 → 원본에 반영

**수정 내용**
- `docs/발표대본.md` — 21장 대본(19장은 사용자 수정 반영)
- 발표 덱(합친 덱) — lessons 장 제목·발표 노트, hole 장 아래 설명 줄·발표 노트

## 2026-11-04 22:02 — 예전 27번을 이미 실행했는데 새 27번을 다시 실행해야 하는지

**질문**
> 근데 지금꺼말고 아까 너가 써준 27번을 이미 실행했었는데 그냥 바로 이 27번 실행해도 돼?

**답변 요약**
- 다시 실행할 필요 없음: 새 27번은 예전 27번에서 `cert_exam_schedule` 테이블만 뺀 것이라, 필요한 건 이미 다 들어가 있음. 실행해도 전부 `if not exists`/`drop policy if exists` 형태라 문제는 없음.
- 실제 DB 확인(service_role로 읽기만): study_plan, learning_todo.study_plan_id, calendar_event.study_plan_id, chat_message.widget 있음, learning_todo.job_id nullable. 예전 버전의 `cert_exam_schedule`도 남아 있음 — 안 쓰는 빈 테이블이라 그대로 둬도 되고, 지우려면 `drop table if exists cert_exam_schedule;`(실행은 사용자에게 맡김).
- 검증: 테이블·컬럼 존재와 nullable만 확인. RLS 정책 내용은 REST로 볼 수 없어 확인 못 함(예전 27번에 같은 정책이 있었음).

**수정 내용**
- `CLAUDE.md` — 27번 적용됨으로 갱신, 남은 빈 테이블 메모

## 2026-11-04 22:14 — 프롬프트로만 막던 AI 문제 2건(A8·A15)을 코드로 막음

**질문**
> 야 이제 아까 2건 그거 해결해봐

**답변 요약**
- A8 무관한 기술의 "필요 이유" 지어내기(`frontend/api/roadmap.py`): `_unlisted_in_job`이 공고 업무·자격·우대 본문("[주요 업무]"~"[혜택 및 복지]" 앞)에 이름이 한 번도 안 나오는 요구 기술을 고름 → ① 비교분석 프롬프트에 "이 기술은 원티드 태그에만 있으니 이유를 만들지 말라" 알림 ② 생성 뒤 `_replace_unlisted_gap_lines`가 [우선 보완할 기술]에서 그 기술만 다룬 줄을 지우고 정해진 문장 한 줄로 바꿈(코드라 모델이 무시해도 결과에 안 남음). 입력 지문에도 넣어 기존 코멘트는 다음에 열 때 새로 생성
- A15 다시 조회 안 하고 이전 답으로 답하기(`frontend/api/chat.py`): `referenced_job_ids`가 질문이 화면 카드를 가리키는지 판단(순서 "두 번째/2번째/3번 공고", 회사 이름, "그 공고·그 회사"는 앞 질문이 가리킨 공고를 이어받거나 카드가 1장이면 그 공고) → `prefetch_job_details`가 상세를 미리 조회해 시스템 프롬프트에 붙임. 조회를 건너뛸 여지 자체가 없어짐. 실패해도 예전처럼 동작. RAGAS용 trace에 `by: server`로 기록
- 구현 중 발견한 기존 버그도 수정: `_drop_invented_gap_lines`가 짧은 기술명 "C"를 "CISCO" 줄에서 찾아 지어낸 줄을 못 빼던 문제 → 짧은 이름(C·R·Go·C#)은 단어 경계로 비교하는 `_mentions`로 통일
- 검증: pytest 244 통과(+29, 커버리지 75%), 통합 28 통과, 실제 Gemini로 에스넷 네트워크 엔지니어 공고(job 10621, 요구 기술 C·C++·C#가 본문에 없음) 비교분석 → [우선 보완할 기술]이 "C, C++, C#: 공고 기술 목록에는 있지만 업무·자격 설명에는 나오지 않아…" 한 줄만 남음 / 챗봇 "첫 번째 공고 자격 요건" 뒤 "그 공고 신입도 돼?" → 서버가 10621 미리 조회, "경력 5~20년 요구라 신입은 어렵다"(임시 계정, 끝나고 삭제)
- 한계: A8은 비교분석 코멘트의 [우선 보완할 기술] 항목 기준(추천학습·다른 항목은 프롬프트 알림만), A15는 순서·회사 이름·지시어 표현만 잡음
- 트러블슈팅 집계: 미해결 4 → 2(F24 뒤로가기, D13 마감 공고). 덱·대본의 "86건 해결·남은 4건·AI 가끔 재발 2"는 아직 그대로 — 사용자 결정 대기

**수정 내용**
- `frontend/api/roadmap.py` — `_job_duty_text`, `_unlisted_in_job`, `_mentions`, `_replace_unlisted_gap_lines`, `_unlisted_note`, 분석·지문·생성 후처리 연결, `_drop_invented_gap_lines` 경계 비교
- `frontend/api/chat.py` — `referenced_job_ids`, `prefetch_job_details`, `prefetched_note`, chat()에 미리 조회 연결
- `tests/test_roadmap_helpers.py`, `tests/test_chat_detail.py` — 테스트 29개 추가(기존 chat() 테스트는 미리 조회를 가짜로)
- `docs/troubleshooting.md` — A8·A15 해결, 합계 4 → 2
- `CLAUDE.md` — 두 문제 설명 갱신
- `docs/test-results/pytest.txt` — 실행 기록 다시 저장

## 2026-11-04 22:17 — 발표 덱·대본: 해결 86 → 88건, 남은 4 → 2건

**질문**
> ㅇㅇ 덱이랑 대본 바꾸자

**답변 요약**
- 덱: PART 2 표지 "86건 해결 · 나머지 4건은 미해결·일부 해결" → "88건 해결 · 나머지 2건은 미해결" / 12장 막대 "AI 16 · 일부 재발 2" → "AI 16", 아래 줄 "미해결·일부 해결 4건 — … AI 가끔 재발 2" → "미해결 2건 — 브라우저 뒤로가기, 마감 공고 정리" / 21장 03 적용 "… · 남은 2건은 자동 평가로 재발률 추적" → "보여준 공고만 조회, 지어낸 줄 제거, 본문에 없는 기술 표시, 가리킨 공고 미리 조회"(페이지에서 고친 장이라 문구만 교체)
- 대본: 11장 "그중 88건을 해결했습니다", 12장 "해결하지 못한 2건은 브라우저 뒤로가기와 마감 지난 공고 정리입니다", 예상 질문 "남은 2건은 뭔가요?"(AI 2건은 지시문 → 코드 검사로 바꿔 해결로 셌다는 설명 포함)
- 그대로 둔 것: 13장 표 AI 줄 "공고에 없는 역량을 지어냄"(겪었던 문제 목록), 21장 03 왼쪽 "AI는 지시를 가끔 따르지 않음"(교훈의 근거)
- 대본 파일 사용자 수정 없음 확인 후 진행

**수정 내용**
- `docs/발표대본.md` — 11·12장 대본, 예상 질문
- 발표 덱(합친 덱) — bridge·overview·lessons 장

## 2026-11-04 23:43 — 캘린더에 할 일(체크리스트) 추가 — 구글 캘린더 Tasks 방식

**질문**
> 캘린더에 일정추가 말고 체크리스트 추가 기능도 있으면 좋겠어. 구글캘린더에 Tasks 같은 느낌으로

**답변 요약**
- 시간이 정해진 일정(calendar_event)과 별개로 날짜에 붙는 "할 일" 테이블 `calendar_task`를 새로 만듦(28번 SQL): 날짜, 시간(선택), 제목, 메모(선택), 완료 여부. 추천학습 할 일(learning_todo)과 섞지 않은 이유: 그쪽은 계획 재생성·자동 미루기·목표기업 필터가 붙어 있어서, 사용자가 직접 만든 할 일이 그 규칙에 휘말리면 안 됨.
- 캘린더: 칸에 "○ 제목"/"✓ 제목", 날짜 상세에 할 일 목록 + 제목만 적고 Enter로 추가, 하루 보기에 "+ 할 일" 버튼과 일정/할 일 전환 탭(시간·메모). 시간 없는 할 일은 타임라인 위, 시간 있는 건 그 시간 행. 안 한 것 → 시간 없는 것 → 시간순(완료는 아래).
- 체크리스트 화면(제목을 "오늘 할 일"로): 맨 위 "✅ 내 할 일"에 오늘 것 + 지난 날짜인데 안 한 것(자동으로 옮기지 않고 "지남" 표시) + 빠른 추가, 다가오는 일주일에도 섞어 표시. 사이드바 "오늘 할 학습" 요약은 그대로.
- 할 일은 목표기업과 무관하게 항상 보임. 28번 테이블이 없는 DB에선 할 일 칸만 숨기고 나머지는 그대로 동작.
- 검증: Vitest 68 passed(새 calendarTasks.test.js 7개), `vite build` 성공. 28번 SQL은 아직 DB에 적용 안 돼서 실제 화면에서 추가·체크·삭제는 확인 못 함.

**수정 내용**
- `docs/supabase_schema.sql` — 28번 `calendar_task` 테이블 + 인덱스 + RLS
- `frontend/src/calendarTasks.js`(신규) — 조회/추가/체크/삭제 + 순수 함수(rowToTask, sortTasks, splitTasks, isMissingTaskTable)
- `frontend/src/pages/CalendarTaskItem.jsx`·`CalendarTasks.css`(신규) — 할 일 한 줄, 빠른 추가 칸
- `frontend/src/pages/Calendar.jsx`·`Calendar.css` — 칸·날짜 상세·하루 보기에 할 일
- `frontend/src/pages/TodayChecklist.jsx` — "내 할 일" 구역, 다가오는 일정에 합치기, 제목 변경
- `frontend/src/calendarTasks.test.js`(신규)
- `CLAUDE.md` — 3번(테이블), 8번(기능 설명)

## 2026-11-05 00:06 — 비교분석: 부족한 기술 체크 → "공부 계획 세우기", "공부계획" 버튼 추가

**질문**
> 지금 공고를 추천해달라하고, 공고가 나오면 클릭을 해. 그러면 해당 기업과 나의 비교분석 페이지가 나오잖아, 여기에서 "이러한 학습을 추천해요"가 나오고 체크를 할수있게 나오고 있는데, 이력서 및 내 스펙에 없는 기술들을 체크를 할수있게 되어있어. 이 체크를 그냥 체크 말고, 누르면 공부 계획 세우기로 바꿔줘.
>
> 그리고 비교분석 페이지에 추가할 것도 있어. "다시 분석하기", "삭제" 버튼 말고도 "공부계획" 버튼도 만들고, 여기에는 체크를 눌러서 공부계획을 세운 항목들을 세세히 설명과 함께 보여주는거야.

**답변 요약**
- 부족한 기술 체크박스 → "📘 공부 계획 세우기" 버튼. 누르면 챗봇 직무 준비와 같은 입력 칸(요일·시간·시작일·공휴일)이 창으로 뜨고, 그 기술 하나로 계획을 만든다. 새 생성기를 만들지 않고 챗봇의 `POST /api/chat/study/plan`에 `jobId`를 추가해 재사용 — 서버가 공고의 주요 업무·자격·우대를 프롬프트에 넣어 계획이 그 공고와 이어지게 함.
- "세세히 설명": Gemini가 계획 설명(overview, 2~3문장)과 할 일마다 설명(detail, 무엇을 어떻게·끝나면 무엇이 남는지)을 같이 쓰게 프롬프트 변경. 챗봇 계획에도 적용, 예전 문자열 형식 답도 그대로 읽음.
- "📘 공부계획" 버튼(다시 분석하기·삭제 옆): 이 공고의 계획 목록 — 진행률, 날짜·요일·시간, 계획 설명, 단계별 할 일 + 설명 + 캘린더 날짜, 체크, 캘린더 보기·다시 세우기·삭제. 계획을 만들면 바로 이 화면으로 이동.
- 설계 결정: 할 일의 `learning_todo.job_id`는 비우고 공고는 `study_plan.job_id`에 둠 — job_id를 채우면 추천학습 "다시 생성하기"가 그 공고 할 일을 통째로 지울 때 같이 지워지기 때문. 대신 오늘 할 학습·캘린더가 계획의 공고로 묶고 거르게 `todoJobId` 추가, 목표기업 삭제 시 core.py·Spring Boot가 계획도 지움.
- 체크박스가 없어져서 "로드맵 완료율"은 계획의 할 일을 다 끝냈는지로 자동으로 맞춤(계획 없는 기술은 예전 체크 값 유지). 같은 기술로 다시 세우면 예전 계획·일정 교체.
- 검증: pytest 244 passed / 32 skipped(새 테스트 10개 + 목표기업 삭제 테스트 갱신), Vitest 77 passed(jobStudyPlans.test.js 7개 등), `vite build` 성공. 실제 공고(디지털엑스 · Software Engineer (React Native)) + Docker로 Gemini를 한 번 불러 계획 설명·할 일 설명이 공고 업무와 이어지게 나오는 것 확인(DB 저장 없이). 29번 SQL이 아직 DB에 없어서(확인함) 실제 화면에서 계획 만들기·공부계획 화면은 확인 못 함.

**수정 내용**
- `docs/supabase_schema.sql` — 29번(study_plan.job_id·item_name·overview, learning_todo.detail)
- `frontend/api/chat.py` — 프롬프트(overview·detail), `job_plan_context`, `study_overviews`, `build_study_todos`(할 일 객체 형식), `create_study_plan`(job 모드·예전 계획 교체·detail 칸 없으면 재시도), API `jobId`·404·503
- `frontend/api/core.py`, `backend/.../RoadmapController.java` — 목표기업 삭제 시 그 공고의 계획도 삭제
- `frontend/src/jobStudyPlans.js`(신규), `pages/CompareStudyPlans.jsx`·`.css`(신규) — 계획 조회·정리·완료 맞추기, 계획 세우기 창·공부계획 목록
- `frontend/src/pages/Compare.jsx` — 체크박스 → 계획 버튼, 공부계획 화면 전환, 완료율 맞추기
- `frontend/src/pages/ChatStudyWidgets.jsx` — `StudySetup` export
- `frontend/src/studyPlanApi.js`, `studySchedule.js` — jobId 전달, 일정 요약 출처(label)
- `frontend/src/learningAgenda.js`, `pages/Calendar.jsx` — 계획의 공고로 묶기·거르기(`todoJobId`)
- `frontend/src/pages/Dashboard.jsx` — 비교분석에 캘린더 바로가기 전달
- 테스트: `tests/test_chat_study.py`, `tests/test_core.py`, `frontend/src/jobStudyPlans.test.js`(신규), `learningAgenda.test.js`, `studySchedule.test.js`
- `CLAUDE.md`(3번 29번 설명, 8번 기능), `docs/api-spec.md`

## 2026-11-05 00:07 — 답변 언어를 한국어로

**질문**
> 한국어로 말해주면 좋겠어..

**답변 요약**
- 바로 전 답변(비교분석 공부 계획 기능 설명)이 영어로 나가서, 같은 내용을 한국어로 다시 정리해 답함.
- 앞으로도 답변·진행 안내를 한국어로 쓰도록 Claude 메모리에 저장함(저장소 파일 아님).
- 검증: 해당 없음(코드 변경 없음).

**수정 내용**
- 없음

## 2026-11-05 00:16 — 프로젝트 전체 구조 파악

**질문**
> 이 프로젝트 싹 한번 학습해놓아줘.

**답변 요약**
- CLAUDE.md를 기준으로 실제 코드를 대조하며 읽음: AI 서버 5개(`frontend/api/chat.py`·`roadmap.py`·`match.py`·`parse-pdf.py`·`core.py`),
  프론트 라우팅(`App.jsx` → `Dashboard.jsx`의 `view` 전환), 비교분석(`Compare.jsx`), 공부 계획·캘린더 모듈, 스키마(1~29번), 로컬 실행(`dev-start.ps1`,
  vite 프록시 8000~8004), Vercel rewrite, CI(`tests.yml`).
- 코드와 CLAUDE.md 사이에 큰 어긋남은 없음. 안 쓰는 걸로 보이는 파일만 확인: `frontend/src/lib/supabaseClient.js`(import하는 곳 없음,
  예전 `VITE_SUPABASE_ANON_KEY` 이름 사용), `frontend/vite-project/`(Vite 기본 템플릿), 루트 `test.py`(URL 1개용 옛 원티드 크롤러). 지우지는 않음.
- 이 PC엔 git이 없어 커밋 기록은 못 봄.
- 검증: 해당 없음(코드를 읽기만 함, 테스트·서버 실행 안 함).

**수정 내용**
- 없음

## 2026-11-05 00:28 — 28·29번 SQL 실행 후 실제 DB 확인

**질문**
> 실행 완료했어. 확인했어?

**답변 요약**
- 실제 DB에 28번(calendar_task)과 29번(study_plan.job_id·item_name·overview, learning_todo.detail)이 모두 있는 것 확인.
- 임시 계정 A·B를 만들어 실제 Supabase + 실제 Gemini(계획 생성 2회)로 13개 항목 확인 → 13/13 통과, 끝난 뒤 계정 삭제(남은 행 0개).
  - 캘린더 할 일: 추가, 화면과 같은 범위 조회, 체크 / B는 A의 할 일 조회·체크·A 이름으로 추가 불가(RLS, 403)
  - 비교분석 공부 계획: 계획에 공고·기술·설명 저장, 할 일 설명 저장 + job_id 비움, 공부계획 화면 쿼리(계획→할 일→캘린더 일정), 오늘 할 학습 쿼리에서 계획의 공고가 보임, B는 A 계획을 못 봄, 다시 세우면 예전 계획·일정 교체, 목표기업 삭제(core.py) 시 계획도 삭제
- 검증: 위 DB·서버 흐름은 확인. 브라우저 화면에서 버튼을 직접 눌러 보는 건 아직 안 함.

**수정 내용**
- `CLAUDE.md` — 28·29번 적용됨, 확인 결과 기록

## 2026-11-05 00:30 — 29번 적용 재확인 + 통합테스트로 고정

**질문**
> 적용까지 완료했어. 다시 확인해줄래?

**답변 요약**
- 29번 확인을 한 번 하고 끝내지 않고 다시 돌릴 수 있게 통합테스트 파일로 만듦(실제 Supabase, Gemini만 가짜라 비용 없음).
  확인 항목: 29번 칸(study_plan.job_id·item_name·overview, learning_todo.detail, calendar_event.study_plan_id) 존재, `create_study_plan`(공고 모드)이
  저장한 계획을 화면(`jobStudyPlans.js`)과 같은 쿼리로 읽으면 계획 설명·할 일 설명·캘린더 날짜가 나옴, 같은 기술로 다시 세우면 교체(예전 할 일·일정 cascade),
  B가 A의 계획에 할 일을 넣거나 A의 할 일에 일정을 붙이려 하면 DB가 거부(27번 ④ 정책), 목표기업 삭제 시 그 공고의 계획만 지워지고 챗봇 직무 준비 계획은 남음.
- 결과: 새 테스트 5/5 통과, 단위+통합 전체 277개 통과(E2E는 안 돌림). 임시 계정은 끝나고 삭제.
- 같은 시각대에 다른 세션이 13개 항목을 실제 Gemini로 이미 확인해 CLAUDE.md에 적어둔 상태였음 — 그 기록은 그대로 두고 테스트 파일 내용만 덧붙임.
- 검증: 브라우저 화면에서 직접 눌러 보는 건 여전히 안 함 — 화면 확인까지 할지 물었더니 사용자가 "여기까지면 돼"라고 해서 이번엔 하지 않음.

**수정 내용**
- `tests/integration/test_study_plan_integration.py` — 신규(5개)
- `CLAUDE.md` — 8번 공부 계획 항목에 테스트 파일 언급, 테스트 개수 갱신

## 2026-11-05 01:35 — 테스트·트러블슈팅 발표 자료 현행화 + RAG·RAGAS 추가

**질문**
> @"C:\Users\minve\Desktop\univ\캡스톤디자인\Future Drive 테스트·트러블슈팅.pdf"
> "Future Drive 테스트·트러블슈팅.pdf" 이 파일을 읽고, 지금 프로젝트랑 맞지 않는 내용은 수정해줘. 그리고, 챗봇에 RAG 적용이랑 RAGAS에 대한 설명은 들어가지 않았을거야. 이것도 추가해줘. 프로젝트 폴더 안에 RAGAS지표 해놓은거 있지? 그걸로 추가해줘.

**답변 요약**
- 같은 폴더의 PPTX가 PDF보다 나중 버전(테스트 3단계·시스템 26개·22/22·해결 88/미해결 2)이라 PPTX를 기준으로 고치고 PDF로 다시 내보냄.
  원본 두 파일은 그대로 두고 `Future Drive 테스트·트러블슈팅 (RAG·RAGAS 추가).pptx/.pdf`(22→26장)를 새로 만듦. PowerPoint COM으로 편집, 발표 노트도 같이 고침.
- 현재 프로젝트와 다르던 숫자(실제로 다시 측정): 단위 233→321(pytest 192→244, Vitest 41→77 — 파일별 표도 11·8개 파일로), 통합 28→33(AI 서버 13→18, 공부 계획 5 행 추가),
  커버리지 단위만 69→73%(통합 포함 87% 그대로), 실행 시간 39.24→45.39초(단위 3.33·통합 22.88 — 화면 흐름 19.18초는 이 PC에 Playwright가 없어 10/31 값 유지),
  RAGAS 카드 0.900(job_detail 6문항) → 33문항 도구 호출 1.000·근거 충실도 0.847, 배포 rewrite 3개→4개 API(챗봇 추가).
- 추가: ① "05 성능 테스트 ② 챗봇 품질 · RAGAS"(지표 4개 뜻·채점 방식, 문항 33개 구성) ② "③ RAGAS 결과"(유형별 표, 0점 문항 해석, 판정 AI 한계)
  ③ "09 심층 사례 ⑦ AI 챗봇 · RAG"(제목에 없는 표현 → 0건, 원인·해결·검증, 6/7→7/7, 회귀 0건) ④ "⑦ RAG 구조 · 전후 비교"(검색 흐름 그림 + 벡터 끔/켬 표).
  수치는 전부 `docs/test-results/rag-vector-search.md`·`eval/chatbot_testset.json`·`eval/ragas_chatbot.py`에서 가져옴.
- 트러블슈팅 개수 90→94(AI 16→18, DB 15→16, 인프라 10→11, 해결 88→92): RAG 작업 중 실제 겪은 4건(제목 검색 한계, "엔지니어" 검색어로 무관한 공고 섞임,
  임베딩 백필 무료 한도 무한 대기, 벡터 검색 첫 호출 4.8초)을 원인별로 1건씩 더함. 테스트·측정 중 찾은 버그 10→11건("엔지니어" 건, RAGAS로 발견).
  이 4건은 사용자 덱의 90건에 없던 것으로 판단(막대 숫자 비교) — 다르게 세고 싶으면 되돌려야 함.
- 확인 못 한 것: 시스템 테스트 26개(22 시나리오, 22/22)와 90건 집계는 저장소에 기록이 없어(`docs/troubleshooting.md`는 11-01 기준 88건) 사용자 덱 값을 그대로 둠.
  "커밋 178개"도 집계 당시 값이라 그대로(현재 180개).
- 제목 글꼴 Do Hyeon이 이 PC에 없어 사용자 허락 받고 Google Fonts 저장소에서 받아 이번 로그인 세션에만 임시 등록(재부팅하면 사라짐, 설정 변경 없음).
- 검증: 26장 전부 이미지로 내보내 넘침·겹침 확인 후 수정(새 표 행 글자색, 제목 겹침, 상자 글꼴), PDF 26쪽·Do Hyeon 포함 확인. pytest 단위 244·통합 33, Vitest 77 통과.

**수정 내용**
- 저장소 파일 수정 없음 (발표 자료는 저장소 밖 `Desktop\univ\캡스톤디자인`에 새 파일 2개)

## 2026-11-06 19:39 — 발표 종료 (조원이 RAG·RAGAS 장까지 추가한 최종본) + 원격 커밋과 겹침 확인

**질문**
> (최종 발표 PDF "Future Drive 테스트·트러블슈팅 (RAG·RAGAS 추가)" 첨부) 조원이 자기 한거까지 추가한거임 발표는 끝났어

**답변 요약**
- 최종본 확인: 조원이 RAG(벡터 검색)·RAGAS 장(05 ②③, 09 ⑦)과 공부 계획 테스트를 더해 단위 321·통합 33·시스템 26 = 380개, 문제 94건 중 92건 해결로 갱신
- 원격 main에 조원 커밋 2개(5e106ce "RAG 및 RAGAS", 04db079 "RAG 및 RAGAS 성능평가지표, 공부계획 …")가 있고, 로컬은 11-02 이후 작업(시스템 테스트, SQL 25, 한도 팝업, 성능 재측정, AI 2건 코드 수정 등)이 커밋 안 된 상태. 겹치는 파일 8개(CLAUDE.md, DEVLOG.md, RoadmapController.java, supabase_schema.sql, chat.py, core.py, Dashboard.jsx, test_core.py) — 합칠 때 충돌 정리 필요, 사용자 확인 후 진행 예정
- 메모리: 합친 덱은 발표 완료로 표시

**수정 내용**
- 없음(메모리 메모만)

## 2026-11-06 19:55 — 로컬 작업 커밋 + 조원 커밋(RAG·공부 계획)과 합치기

**질문**
> 응 일단 커밋하자

**답변 요약**
- 로컬 작업을 먼저 커밋(2485b57: 시스템 테스트·버그 2건, 한도 팝업, AI 2건 코드 수정, 성능 재측정, 발표 대본 등). 커밋 제외: `.vscode/settings.json`(개인 설정), `Capstone-Project/`(저장소 사본), `c63_fetch.json`·`search_out.json`(Notion API 출력)
- 원격의 조원 커밋 2개(5e106ce, 04db079 — RAG 벡터 검색·RAGAS, 공부 계획, 캘린더 할 일)를 merge, 충돌 5개 파일 정리
  - `chat.py`: 양쪽 다 살림 — 조원의 위젯(_last_widget)·직무 분석 도구(analyze_role_requirements) + 내 공고 미리 조회(prefetched)
  - `Dashboard.jsx`: import 둘 다(한도 팝업 + 공부 계획)
  - `supabase_schema.sql`: 둘 다 25번을 써서 충돌 → 조원의 25~29번(코드에서 이미 참조, 실제 DB 적용됨)은 그대로, 내 roadmap_summary 삭제 권한을 **30번**으로 옮김. 내 참조(core.py 주석, CLAUDE.md, 결과서, README, 트러블슈팅 목록, 발표대본)도 30번으로. 원본 실행 출력(system*.txt)과 이전 DEVLOG 항목은 당시 기록이라 그대로(README에 파일명의 25는 옛 번호라고 적음)
  - `CLAUDE.md`: 조원 RAG 2단계 문단 + 내 A15 해결·시스템 테스트 문단 둘 다, 조원의 옛 "남은 점(재조회 안 함)" 줄은 해결돼서 뺌
  - `DEVLOG.md`: 서로 덧붙인 항목이 엇갈려 충돌 → 공통 부분 + 양쪽 새 항목(내 100개, 조원 43개)을 시각순으로 다시 합침
- 합친 뒤 조원 테스트 1개 실패: 목표기업 삭제에서 "마지막 요청이 roadmap 삭제"라고 순서를 가정했는데 내 roadmap_summary 삭제가 뒤에 붙음 → 동작은 맞아서 테스트를 "포함 여부"로 바꿈
- 검증: pytest 296 통과, Vitest 86 통과, 통합테스트 33 통과(실제 DB), Dashboard.jsx 문법 확인. 실행 기록 pytest.txt·vitest.txt 다시 저장
- 푸시는 main 보호 때문에 사용자가 직접(`git push origin main`)

**수정 내용**
- `frontend/api/chat.py`, `frontend/src/pages/Dashboard.jsx`, `docs/supabase_schema.sql`, `CLAUDE.md`, `DEVLOG.md` — 충돌 정리
- `frontend/api/core.py`, `docs/troubleshooting.md`, `docs/발표대본.md`, `docs/test-results/README.md`, `docs/test-results/시스템테스트_결과서.md` — 스키마 25 → 30번
- `tests/test_core.py` — 조원 테스트를 순서 무관하게
- `docs/test-results/pytest.txt`, `vitest.txt` — 다시 저장

## 2026-11-06 20:03 — 발표 피드백: 프로젝트 소개 부족, AI 정확도 지표 요청

**질문**
> 발표가 수업 끝날때쯤이라 대충 넘어가면서 꼼꼼히 했다고 들었는데 초반에 이 프로젝트가 무엇인지 다른 사이트들과의 차별점은 무엇인지 등 설명하라고 하시더라 그리고 중간에 성능테스트 부분에서 AI의 속도가 아니라 챗봇, 학습계획 및 비교분석의 정확도에 대한 지표는 없냐고 물어보셨어

**답변 요약**
- 피드백 두 가지를 메모리에 저장(다음 발표·전시회에 반영): ① 맨 앞에 프로젝트 소개·차별점 ② 속도가 아니라 AI 결과물의 정확도 지표
- 현재 있는 것: 챗봇은 RAGAS(도구 호출 정확도 1.000, 근거 충실도 0.847 등 — 덱에 있었음). 비교분석·학습계획은 수치 지표가 없음 — 부족한 기술 계산은 규칙 코드라 테스트로 검증, 생성 글은 `ai-quality-review.md`에서 사람이 6건 대조한 정성 점검뿐(표본이 작아 % 불가)
- 제안: 비교분석·추천학습 평가 스크립트(`eval/`) — 공고 20~30건을 정해 실제 생성 → ① 코드로 재는 규칙 지표(형식 준수율, [우선 보완할 기술]이 부족한 기술만 다루는 비율, 학습 계획의 기술 커버리지·3단계 순서·기간 표기 비율, 금지 표현 0건) ② 근거 충실도(공고 발췌·프로필 대비, RAGAS 방식 판정 AI) ③ 추천 자격증 실존 비율(Q-Net 목록 대조) ④ 두 사람이 20건 표본을 정확/유용 1~5점으로 직접 채점 — 사용자 결정 대기

**수정 내용**
- 없음(메모리 갱신)

## 2026-11-06 20:07 — 프로젝트 전체 평가와 보완할 곳

**질문**
> 아니 일단은 지금 냅두고 우리 전체적으로 프로젝트 어떤거 같음? 어딜 보완해야하지?

**답변 요약**
- 강점: 핵심 흐름(진단 → 학습 계획 → 캘린더 → 오늘 할 일)이 실제 데이터 12,061건으로 끝까지 동작, 테스트 단계별 근거, 트러블슈팅 기록, 점수를 안 보여주는 정직한 설계
- 전시회(약 2주) 전 우선: ① 배포 사이트 실제 검증(시스템 테스트를 배포 주소로 아직 안 돌림) ② Gemini 비용·한도(11-04 선불 크레딧 소진 402로 AI 전부 실패한 기록, 무료 키는 전체 공용) ③ 처음 온 사람 경험(스펙이 비면 보여줄 게 없음 → 데모 계정·샘플 스펙) ④ 브라우저 뒤로가기
- 졸업(2월) 전: AI 정확도 지표(비교분석·학습계획), 실제 사용자 테스트, 데이터 갱신 파이프라인(재크롤링·마감 처리·임베딩 재백필), 차별점 설명 정리("합격자소서 기반" → 실제는 공고 분석 합성), 코드 정리(chat.py 1,529줄·roadmap.py 1,650줄, Gemini 공통 코드 3~4벌 중복), 수동 시나리오 M01~M03

**수정 내용**
- 없음

## 2026-11-06 20:14 — 비교분석·학습계획 성능이 정말 좋은지

**질문**
> 우리 비교 분석이랑 학습계획 생성 지금 성능 좋은게 맞아?

**답변 요약**
- 솔직한 답: 속도는 측정으로 확인됨(다시 열기 0.27초, 첫 내용 0.3초/1.4초, 추천학습 12.6초), 정확도는 "좋다"고 말할 근거가 아직 없음
- 있는 근거: 부족한 기술 계산은 규칙 코드라 테스트로 맞음 확인 / 생성 글은 10-25 사람 점검(사용자 2명·공고 6건) — 학습 계획 할 일 소실·약어 오해·경력 미언급·고경력 자격증 등을 찾아 고쳤고, 남은 문제(자격 요건 갖췄다고 가정 1/3회)도 있음 / 11-04 무관 기술 이유 지어내기는 코드로 막음
- 없는 것: 여러 공고에서의 비율(%) 지표, 실제 사용자 평가, 조원이 추가한 공부 계획 생성물 점검
- 제안: 바로 공고 5~10건 샘플 생성해 직접 대조(빠른 확인) 또는 앞서 말한 정량 평가

**수정 내용**
- 없음

## 2026-11-06 20:17 — Gemini API 키가 누구 것인지

**질문**
> 지금 제미나이 api 연결 누구껄로 되어있는지 알아?

**답변 요약**
- 키 문자열만으로는 소유 계정을 알 수 없음(Gemini 키엔 계정 정보가 안 들어 있음). 확인한 사실: 이 PC 루트 `.env`에 GEMINI_API_KEY 있음(끝 4자리만 확인, 키 값은 기록 안 함), `frontend/.env`엔 없음, `.env`는 git에 안 올라감 → PC마다 키가 다를 수 있음
- 11-04 "8000원 충전" 기록은 조원 쪽 DEVLOG에서 온 항목(이 PC 기록 아님) → 조원이 쓰는 키의 프로젝트에 충전한 것. 이 PC 키와 같은 키인지는 모름
- 확인 방법: AI Studio(aistudio.google.com) → API keys에서 각자 키 끝 4자리 비교, 배포 사이트는 Vercel → Settings → Environment Variables의 GEMINI_API_KEY 끝자리 비교

**수정 내용**
- 없음

## 2026-11-06 20:20 — 이 PC의 Gemini 키는 사용자 본인 것(무료)

**질문**
> 내꺼구나 내꺼는 지금 아직 무료버전인데

**답변 요약**
- 이 PC 키(끝 …tNbw) = 김현중 계정, 무료 티어. 조원 키는 11-04에 선불 충전한 유료
- 영향: 이 PC에서 돌리는 측정·평가·시스템 테스트는 무료 한도(분당 요청, 대체 모델 하루 약 20회, 임베딩 하루 약 1,000건 — 조원 기록 기준)에 걸릴 수 있음. 무료 티어는 입력이 Google 서비스 개선에 쓰일 수 있어 실제 이력서·개인정보를 넣는 배포엔 부적합
- 전시회: 배포 사이트(Vercel)의 키가 누구 것인지 확인 필요 → 유료(조원 키 또는 결제 연결한 키)로 맞추는 걸 권장. 메모리에 기록

**수정 내용**
- 없음(메모리 추가)

## 2026-11-06 20:22 — 다른 Gemini 키가 있는지 확인

**질문**
> 다른키도 존재함?

**답변 요약**
- 지금 이 PC 파일 중 Gemini 키는 루트 `.env`의 키 1개뿐(사용자 본인 무료 키). `frontend/.env`엔 Gemini 키 없음.
- git 기록 전체에서 실제 키 형식(Google API 키·JWT 서비스 키 등)을 찾았지만 0건. `-S'AIza'`에 걸린 커밋 2개(9/18, 9/22)는
  `Claude Code Files/.env.example`의 자리표시 `AIza...`였고 실제 키가 아님 → GitHub 유출 없음.
- 배포(Vercel) 키는 Vercel 환경 변수라 여기서 확인 불가 — 조원 키(선불 충전)인지 대시보드에서 확인 필요.
- 검증: 로컬 파일 정규식 검색 + `git log --all -p` 검색(키 값은 출력하지 않음).

**수정 내용**
- 없음

## 2026-11-06 20:31 — ChatGPT와 만든 "논문·알고리즘 검토 요청서" 검토

**질문**
> (ChatGPT와 만든 "Future Drive 프로젝트 논문 및 알고리즘 검토 요청" 문서 붙여넣음 — 논문 8편, 고려 중인 알고리즘 7개, 최종 설계안 요청)
> 내가 아까 챗gpt랑 생각했던건데 이거 검토좀 해봐 적용시키지는 말고

**답변 요약**
- 요청서의 "고려 중인 알고리즘"이 지금 코드와 어긋남: BM25+SentenceTransformer는 1학기 계획(폐기), 실제는 Gemini 임베딩 + 키워드·벡터 RRF.
  기술 비교는 코사인이 아니라 이름 정확 매칭(별칭 정규화).
- Cross-Encoder·SentenceTransformer는 Vercel 함수에서 모델을 올리기 어렵고, 협업 필터링·지식그래프 학습경로 논문들은 사용자 행동 로그나
  선수 관계 데이터가 있어야 해서 지금은 데이터가 없음.
- 가장 큰 빈칸은 알고리즘이 아니라 평가(정답 데이터 없음) — 교수님 피드백과도 같음. 소규모 정답셋을 만들어 P@5/NDCG@5로
  키워드·벡터·RRF를 비교하는 걸 1순위로 제안. 학습 로드맵은 갭 계산 정확도 + 사람 평가 기준표.
- 논문 내용은 아직 원문을 안 읽어서 제목 기준 추정만 함(원하면 한 편씩 읽고 확인하겠다고 안내).
- 검증: 코드/CLAUDE.md 대조만, 논문 원문 미확인.

**수정 내용**
- 없음

## 2026-11-06 20:32 — 논문을 찾아서 알고리즘 근거로 삼는 방식에 대한 의견

**질문**
> 저기 있는 논문이 아니라 그냥 저런식으로 찾아보자는 이야기인데 어떻게 생각해?

**답변 요약**
- 좋은 방향이라고 답함. 단 목적을 "새 알고리즘 도입"보다 ① 이미 만든 설계의 근거(관련 연구) ② 평가 방법 차용 ③ 작은 개선 1~2개 순으로 두자고 제안.
- 주의: 대량 사용자 로그·라벨을 전제로 한 논문은 우리 데이터로 재현 불가, AI가 알려준 논문은 실제 존재·내용을 Google Scholar 등에서 확인할 것.
- 우리가 만든 것과 바로 이어지는 주제(사람-직무 적합, 기술 격차 분석, 하이브리드 검색 RRF, RAG 평가, LLM 기반 추천·학습경로)와 검색어 제안. 시기는 전시회 이후 권장.

**수정 내용**
- 없음

## 2026-11-06 20:37 — 관련 연구 정리 + 정확도 평가 설계 문서 작성

**질문**
> 그 3개 어느정도 해서 일단 이거 진행해보자

**답변 요약**
- 앞에서 제안한 3단계(설계 근거, 평가 방법 차용, 작은 개선)를 문서 하나로 정리. 코드는 안 바꿈(평가·개선은 설계안만).
- 논문 13편이 실제로 있는지와 초록·서지 정보만 웹으로 확인, 본문은 미독 — 문서 맨 위와 각 항목에 [논문]/[우리]로 구분해 명시.
- 근거: 설명 가능한 추천(점수 숨김), RRF(키워드+벡터 합치기), RAGAS, SkillSpan(기술 추출), 직무 추천 리뷰 2편.
  평가: 소규모 정답셋(질의 30·프로필 20·공고 30) + pooling + 0/1/2 채점 → P@5·NDCG@5, 채점자 kappa, 코멘트 "지어냄 비율", LLM 채점자는 사람 표본과 일치 확인 후.
  개선: 상위 50~100개 기술 선수 관계 표(Gemini 초안 + 사람 검수 + 반대칭·순환 검사).
- 검증: 논문 존재·서지 웹 검색 확인. 평가는 아직 실행 안 함.

**수정 내용**
- `docs/research/관련연구_및_평가설계.md` — 새로 작성

## 2026-11-06 20:48 — 공고 검색 정확도 평가 도구 + 채점 시트

**질문**
> 좋아 해보자

**답변 요약**
- 평가 설계 문서 2-1절(공고 검색)부터 시작. 질의 30개(기존 RAGAS 검색 16개 + 비개발 직무 등 14개)에 검색 조건을 고정해,
  Gemini 검색어 뽑기는 빼고 검색 방식(제목 키워드 / 벡터 / RRF 합침)만 비교하게 함.
- `pool.py`: 세 방식 상위 10개 순위를 `runs.json`에 저장하고, 방식별 상위 5개를 합쳐 섞은 블라인드 채점 시트(274개) 생성.
  `score.py`: P@5, NDCG@5(Järvelin & Kekäläinen 2002 방식, 단계 점수 0~2), 0건 질의 수, Cohen's kappa(단순·이차 가중). 외부 라이브러리 없음.
- 발견: q05(부산 신입 개발자) 벡터 결과 0건 — 임베딩 실패가 아니라 최고 유사도 0.647이 기준 0.65에 못 미침(부산 신입 공고 35건 있음).
  기준값 적정성도 이 평가로 볼 수 있음.
- 시트를 보니 "네트워크 엔지니어"에 네트워크 장비 영업 공고가 섞여 있어, 그런 경우를 1점 예시로 채점 기준에 넣음.
- 검증: 실제 DB로 시트 생성(임베딩 30회), 공식 손계산 확인 + 무작위 채점으로 kappa≈0 확인(그 출력은 지움). 실제 채점은 아직 안 함.

**수정 내용**
- `eval/retrieval/queries.json`, `pool.py`, `score.py`, `README.md`, `runs.json`, `labels/template.csv` — 새로 작성
- `docs/research/관련연구_및_평가설계.md` — 진행 상황 추가
- `CLAUDE.md` — 저장소 구조의 eval 설명에 eval/retrieval 추가

## 2026-11-06 20:54 — 공고 검색 채점 방법 설명

**질문**
> 채점 어케함?

**답변 요약**
- template.csv 복사 → 엑셀로 열기 → 한 줄(질문 1개 + 공고 1개)마다 주요 업무를 보고 label에 0/1/2 → CSV로 저장 → score.py 실행 순서를 예시와 함께 설명.
- AI가 미리 채점하면 사람 판단이 끌려가서 평가 의미가 없어지므로 사람이 직접, 서로 안 보고 해야 한다고 안내.

**수정 내용**
- 없음

## 2026-11-06 20:58 — 공고 검색 채점을 Claude가 하고 사람은 표본 50줄로 확인

**질문**
> 아 너가 해주면 안됨?

**답변 요약**
- AI 점수만으로는 "사람이 판단한 정답"이 아니라서, LLM-as-a-Judge 방식으로 절충: Claude가 274줄 전부 채점(0·1점은 이유 메모),
  사람은 고정 시드로 뽑은 50줄만 채점해 Claude ↔ 사람 일치도를 보고. 일치도가 낮으면(kappa 0.6 미만 정도) Claude 점수를 쓰지 않음.
- q06(Java Spring)은 주요 업무만으로 판단이 안 되는 5개를 공고 본문·요구 기술로 확인 후 채점.
- 임시 결과(사람 확인 전): 엄격 P@5(2점만) 키워드 0.633 / 벡터 0.873 / RRF(현재 챗봇) 0.747, NDCG@5 0.796 / 0.939 / 0.884.
  현재 챗봇 방식이 벡터 단독보다 낮음 — 키워드 결과가 최신순이라 제목에 단어만 걸린 무관한 공고(예: "게임" → 게임 마케터)가 섞이는 것으로 추정.
  사람 확인 전이라 코드는 안 바꿈.
- 1점까지 관련으로 세면 차이가 묻혀서 엄격 P@5를 score.py 표에 추가.
- 검증: score.py 실행 결과 확인. 사람 표본 채점은 아직 안 함.

**수정 내용**
- `eval/retrieval/labels/claude.csv`, `labels/human_sample.csv` — 새로 작성
- `eval/retrieval/score.py` — `--check`(일부만 채점한 사람 파일과 일치도), 엄격 P@5, 관련/무관 일치율 추가, 기본값으로 claude.csv + human_*.csv 사용
- `eval/retrieval/score.md` — 임시 결과
- `eval/retrieval/README.md`, `docs/research/관련연구_및_평가설계.md` — 방식 변경과 임시 결과

## 2026-11-06 20:59 — 평가 일정 부담 / 공고 최신화와의 관계

**질문**
> 아니 이거 언제 다해 나중에 채용공고 최신화도 해야하는데

**답변 요약**
- 남은 사람 작업은 50줄 한 번(한 명이면 충분, 30분 이내 예상)뿐이고 급하지 않음 — 전시회 이후 아무 때나.
- 공고 최신화와 충돌 없음: 채점 시트에 공고 내용이 같이 저장돼 있고 순위도 runs.json 스냅샷이라, 다시 크롤링해도 이번 채점은 그대로 유효.
  최신화 후 다시 재고 싶으면 pool.py 재실행 + Claude 재채점이면 되고, 사람 확인은 다시 안 해도 됨(채점 기준이 같으므로).
- 우선순위: 전시회 준비 → 공고 최신화 → 사람 50줄 확인.

**수정 내용**
- 없음

## 2026-11-06 20:59 — 사람 표본 채점 위치 안내

**질문**
> 일단 어디서 하면됨?

**답변 요약**
- 채점할 파일을 미리 복사해 둠(`human_현중.csv`) — 탐색기에서 더블클릭해 엑셀로 열고 label 칸만 채우면 됨. 저장은 CSV 형식 유지.

**수정 내용**
- `eval/retrieval/labels/human_현중.csv` — human_sample.csv 복사본(빈 채점 칸)

## 2026-11-06 21:03 — 이 평가로 정확한 판단이 되는지

**질문**
> 이거로 근데 정확한 판단이 됨?

**답변 요약**
- 되는 것: 세 검색 방식의 상대 비교. 질의별 엄격 P@5 부호검정(Claude 채점 기준) — 벡터>RRF 13승 3패 p=0.021, 벡터>키워드 15승 2패 p=0.002,
  RRF>키워드 13승 1패 p=0.002. 질의 30개라도 방향은 우연으로 보기 어려움.
- 안 되는 것: "추천 정확도 87%" 같은 절댓값 주장(질의를 우리가 만듦, 상위 5개만 봄 = 놓친 좋은 공고(재현율) 모름, Gemini 검색어 뽑기 단계 제외,
  "나에게 맞는가"가 아니라 "직무가 맞는가"만 봄). AI 채점이 의미 기반이라 벡터 검색에 유리할 수 있음 → 사람 50줄 확인이 필요한 이유.
  사람 50줄로 잰 일치도도 오차가 큼(대략적인 확인용).
- 발표에선 "방식 비교에서 벡터가 유의하게 높았다 + 한계" 형태로 말하는 게 안전.

**수정 내용**
- 없음

## 2026-11-06 21:05 — 점수 매기는 방법 설명

**질문**
> 야 근데 점수 어케 매김?

**답변 요약**
- ① 공고 하나의 0/1/2: README 기준대로 질문 ↔ 제목·주요 업무 비교(애매한 q06은 본문·요구 기술 확인), 0·1점 이유는 claude.csv 메모 칸.
- ② 방식별 점수: P@5(상위 5개 중 맞는 개수 ÷ 5), 엄격 P@5(2점만), NDCG@5(위에 있을수록 가중, 이상적 순서 대비 비율)를 예시 숫자로 설명.

**수정 내용**
- 없음

## 2026-11-06 21:05 — 채점자가 틀리면 어떻게 되는지

**질문**
> 근데 우리가 틀린거면 어카지

**답변 요약**
- 관련도 판단엔 원래 정답이 없고 사람마다 다름(검색 평가 분야의 전제). 그래서 "틀리지 않기"가 아니라 "틀려도 결론이 안 바뀌게" 설계함.
- 같은 채점자가 세 방식을 다 채점하므로 무작위 실수는 세 방식에 고르게 퍼져 비교 결론에 영향이 작음. Voorhees(2000)도 채점자를 바꾸면
  점수는 달라져도 시스템 간 순위는 거의 유지된다고 보고(원문 미확인, 일반적으로 알려진 결과로 소개).
- 위험한 건 한쪽 방식에만 유리한 치우친 실수 → 방식 숨긴 블라인드 시트 + 사람 확인 + 메모로 근거 남기기로 대응.
  사람과 AI가 다르게 매긴 줄은 같이 보고 기준을 다듬으면 됨.

**수정 내용**
- 없음

## 2026-11-06 21:06 — 네트워크 직무와 보안 업무의 경계 (채점 중 질문)

**질문**
> 야 근데 네트워크 관리사가 보안도함?

**답변 요약**
- 겹침: 방화벽 정책, VPN, ACL, 망 분리 같은 네트워크 보안은 네트워크 엔지니어가 흔히 함(작은 회사일수록 겸업).
- 별개: 보안 관제, 취약점 진단·모의해킹, 보안 솔루션(IPS/WAF/DDoS/DB암호화) 전담 운영, ISMS 인증은 보통 보안 직무.
- 채점 요령: 주요 업무 중 네트워크 구축·운영이 중심인지, 보안 솔루션 운영이 중심인지로 판단, 반반이면 본인 판단 + 메모.
  사람 채점이 끌려가지 않게 해당 줄의 Claude 점수는 알려주지 않음.

**수정 내용**
- 없음

## 2026-11-06 21:07 — 애매한 줄 채점 질문 (q01 / 인프라 네트워크·보안 엔지니어)

**질문**
> 아니 이거 채점 못하겠음.. 1이야 2야;; (채점 시트 한 줄 캡처 첨부 — q01 네트워크 엔지니어 질문 ↔ 1684 인프라 네트워크·보안 엔지니어)

**답변 요약**
- 실제로 1/2 어느 쪽도 말이 되는 경계 사례라고 답함. 사람 채점이 Claude 점수에 끌려가지 않게 Claude 점수는 알려주지 않고,
  판단 질문("이 공고를 받은 사람이 찾던 거라고 느낄까")과 고민 시간 제한(30초), 메모 "애매" 규칙만 안내.
- 이런 줄이 사람·AI 점수가 갈리는 지점이고, 일치도(kappa)가 바로 이걸 재는 것이라 틀려도 평가가 망가지지 않는다고 설명.

**수정 내용**
- 없음

## 2026-11-06 21:09 — DB를 바꾸면 평가를 다시 해야 하는지

**질문**
> 궁금한거 있는데 이거 db 바꾸면 다시해야함?

**답변 요약**
- 지금 결과는 다시 안 해도 유효(채점 시트에 공고 내용, runs.json에 순위가 저장된 "2026-11-06 데이터 기준" 결과).
- 새 DB 기준 숫자가 필요하면 pool.py 재실행 + Claude 재채점(몇 분)만 하면 되고, 사람 50줄 확인은 다시 안 해도 됨
  (같은 기준으로 Claude 채점을 사람과 비교해 둔 근거가 그대로 쓰임). 기준표를 바꾸면 그때만 다시.
- 단, 재크롤링 후 공고 임베딩 백필을 안 하면 새 공고가 벡터 검색에 안 걸려 벡터 쪽 점수가 불리해짐 → 백필 후 재측정.

**수정 내용**
- 없음

## 2026-11-06 21:10 — Java Spring과 Spring Boot 관계 (채점 중 질문)

**질문**
> java spring이 스프링 부트 말하는건가

**답변 요약**
- Spring = Java 서버 개발 프레임워크(묶음 이름), Spring Boot = Spring을 설정 없이 빨리 쓰게 해주는 도구. 채용공고에서 "Java Spring"은
  거의 Spring/Spring Boot 백엔드를 뜻해서 채점에선 같은 것으로 봐도 됨. 우리 backend/도 Spring Boot. Kotlin + Spring도 Spring 사용.

**수정 내용**
- 없음

## 2026-11-06 21:12 — 석사 이상 조건이 붙은 신입 공고 채점 (채점 중 질문)

**질문**
> (채점 시트 캡처 — q08 AI 엔지니어 신입 ↔ 1993 ML 엔지니어(전문연구요원), 자격 요건 석사 이상) 이거 AI 엔지니어인건 맞는데 석사학위 이상이라는 조건이 있어서 신입이여도 조금 애매한 느낌인데 이런건 어캄?

**답변 요약**
- 채점 기준상 지원 자격(학위·연차)은 안 보고 직무만 본다 → 직무로만 채점하고 메모에 "석사 이상".
- 사용자 지적 자체는 맞는 한계: "신입" 필터가 경력 연차 0 시작만 보므로 학부생이 지원 못 하는 공고(석사 이상, 전문연구요원)가 걸림.
  이 평가 범위 밖이라 README에 한계로 기록, 개선 후보(학위 조건 걸러내기 등)로 남김.

**수정 내용**
- `eval/retrieval/README.md` — "알아둘 점"에 학위 조건 한계 추가

## 2026-11-06 21:13 — QA 직무 뜻 (채점 중 질문)

**질문**
> qa가 퀄리티 품질 보증 같은건가

**답변 요약**
- QA = Quality Assurance(품질 보증). 소프트웨어 QA는 출시 전 앱·웹을 테스트(테스트 케이스 작성, 버그 찾기·보고, 자동화 테스트)하는 일.
  QC(품질 관리)와 비슷하게 쓰임. 같은 이름이 제조업(화장품·식품 등) 품질 관리에도 쓰여서, 그런 공고는 질문 맥락으로 판단하라고 안내(Claude 점수는 미공개).

**수정 내용**
- 없음

## 2026-11-06 21:15 — 조건(신입)이 붙은 질문도 조건을 봐야 하는지 (채점 중 질문)

**질문**
> (이전: 백엔드 개발자 공고 찾아줘) 그중에 신입만 다시 보여줘 / 이런거는 신입 조건 붙은지도 봐야하지?

**답변 요약**
- 기준상 조건은 안 보고 직무만 채점(검색 필터가 이미 거름). 확인 결과 q10 후보 11개 전부 경력이 "0"으로 시작(0~1년, 0년 이상, 0~10년 등) → 필터 정상.
- "0~10년"처럼 신입도 되긴 하지만 사실상 경력직 위주인 공고가 섞이는 건 신입 필터의 한계(석사 조건과 같은 종류)라 메모로 남기면 됨.

**수정 내용**
- 없음

## 2026-11-06 21:23 — 데이터 분석가 질문에서 코딩 요구 공고 채점 (채점 중 질문)

**질문**
> (캡처 첨부 — 빈 화면으로 보임) 여기 데이터분석가는 근데 코딩을 한다는 기본 전제로 되어있는데 질문자의 데이터 분석가는 순수 데이터만 분석하는 직업이야? 아니면 R프로그래밍 같은 거로 데이터를 수집 및 분석하는 직업이야?

**답변 요약**
- 질문은 "무슨 일"(데이터 분석 → 개선 제안/리포트)만 말하고 도구는 정하지 않음. 실제 데이터 분석가는 거의 다 SQL·Python·R을 씀 —
  코딩은 도구지 다른 직무가 아니므로 코딩 요구 여부로 감점하지 않음.
- 구분 기준은 결과물: 분석해서 인사이트·리포트를 내면 분석가, 데이터 파이프라인을 만들면 데이터 엔지니어, 모델을 만들면 ML/데이터 사이언티스트.
- 첨부 이미지는 빈 화면으로 보였다고 알림.

**수정 내용**
- 없음

## 2026-11-06 21:27 — 공고 내용 설명 요청 (q15 구독형 보안 상품 기획자, 채점 중)

**질문**
> (자격 요건 붙여넣음 — 출입통제·영상보안 지식, 구독형 보안서비스 BM개발·상품기획 경험, 네트워크 지식, OA 능력 등) 이거 이해가 안됨 공고 뭐하는데임 대체

**답변 요약**
- 출입통제(출입문 카드·지문 인식)와 영상보안(CCTV)을 월 구독 서비스로 파는 상품을 기획하는 자리 — 시장조사, 요금제·사업모델 설계, 협력사 소싱.
  해킹·취약점 같은 정보보안이 아니라 물리보안 "상품 기획" 직무라고 설명. 자격 요건의 네트워크 지식은 CCTV·출입통제 장비가 네트워크로 연결되기 때문.
- 점수는 사용자 판단에 맡김(Claude 점수 미공개).

**수정 내용**
- 없음

## 2026-11-06 21:29 — 메모 길이 (채점 중 질문)

**질문**
> 메모에 '해킹 막는 것은 아니지만 보안 관련 서비스를 운영' 이렇게 길게 적어도 되냐?

**답변 요약**
- 길이 제한 없음, 오히려 좋음(나중에 Claude 점수와 다를 때 이유 비교에 씀). score.py는 메모를 안 읽어서 계산에 영향 없음.
  쉼표가 들어가도 엑셀이 CSV로 저장할 때 알아서 처리함.

**수정 내용**
- 없음

## 2026-11-06 21:40 — 넓은 질문(q16 기술 문제 해결) 채점 기준 (채점 중 질문)

**질문**
> 고객이 겪는 기술 문제를 해결해주는 일 하고 싶은데 공고 있어? / 이거 질문의 폭이 너무 넓은데 직접 만나서 해결하는 설치 기사 느낌을 원하는지 아니면 상담사인지 아니면 관리 보수 쪽인지 너무 넓은데

**답변 요약**
- 질문이 넓으면 "그럴듯한 해석 중 하나에 맞으면 맞음"으로 보는 게 검색 평가의 관례 → 현장 방문·원격 지원·유지보수 모두 핵심이
  "고객의 기술 문제 해결"이면 맞는 공고. 갈리는 지점은 기술 문제냐(장애·설치·오류) 일반 고객 응대냐(환불·문의), 또는 영업·계약 관리냐.
- 사용자 지적은 실제 개선 거리: 이런 넓은 질문엔 챗봇이 "현장/원격/유지보수 중 어떤 쪽?"을 되묻는 게 나을 수 있음(메모·향후 과제).

**수정 내용**
- 없음

## 2026-11-06 21:42 — 채용 사이트(원티드)를 점수에 반영해야 하는지 (q16 기술지원 엔지니어, 채점 중)

**질문**
> (로그프레소 기술지원 엔지니어 공고의 업무·자격 요건 붙여넣음) 아니 보통 이런거 1로 줄거 같은데 채용공고 사이트가 원티드라 2로 줘야할거 같기도 하고;;

**답변 요약**
- 사이트(원티드)는 판단에 넣지 않음 — 공고 내용과 질문만 비교. 자격 요건(리눅스·DB 경험)도 기준상 안 봄.
- 판단은 앞서 준 표(장애 해결·설치·유지보수 = 기술 문제 해결 / 일반 CS / 영업·관리)에 업무 1·2번을 대어 보라고 안내. Claude 점수는 미공개.

**수정 내용**
- 없음

## 2026-11-06 21:43 — 1점의 의미 (채점 중 질문)

**질문**
> 1이 근데 어느정도 관련은 있는 느낌인거임?

**답변 요약**
- 질문자 반응으로 구분: 2 = "이거 찾던 거야", 1 = "비슷한 분야인데 내가 원한 일은 아니네 / 일부만 겹치네", 0 = "이게 왜 나와?".
  1은 같은 분야·다른 직무이거나, 원하는 일이 업무의 일부(절반 이하)인 경우.

**수정 내용**
- 없음

## 2026-11-06 21:52 — 물류 관리 직무 뜻 (채점 중 질문)

**질문**
> 물류 관리는 뭐임? 상하차임?

**답변 요약**
- 물류 관리 = 물건이 들어오고(입고) 쌓이고(재고) 나가는(출고·배송) 흐름을 계획·관리하는 사무·관리직(재고 맞추기, 택배사·3PL 관리, 배송 일정, 비용).
  상하차·피킹은 물류 "현장 작업", 화물 기사는 "운송" — 같은 물류 분야지만 관리와는 다른 일. 점수는 사용자 판단(Claude 점수 미공개).

**수정 내용**
- 없음

## 2026-11-06 22:00 — 메모에 회사 규모 같은 감상을 써도 되는지 (채점 중 질문)

**질문**
> (화이트큐브 재무/관리회계 공고 업무 붙여넣음) 메모에 회사 규모 작아보인다 같은거는 쓰면 안되지?

**답변 요약**
- 써도 됨(계산에 영향 없음). 다만 회사 규모는 점수에 반영하지 않는 항목이라, 메모는 점수 이유를 우선 쓰고 감상은 덧붙이는 정도로.

**수정 내용**
- 없음

## 2026-11-06 22:00 — 채점 확인 (재무 공고 2점)

**질문**
> 점수는 그냥 2점이긴한데

**답변 요약**
- 판단대로 2점 적으면 됨. 2점은 이유가 분명해서 메모는 비워도 되고, 남기고 싶으면 짧게.

**수정 내용**
- 없음

## 2026-11-06 22:05 — 공고 설명이 너무 짧을 때 (채점 중 질문)

**질문**
> (자격 요건 3줄 붙여넣음 — 관련경험 5년 이상, 해외여행 결격사유 없음, 전기·자동제어 개발 경험) 너무 공고 설명이 적어서 판단이 힘든데 어캄

**답변 요약**
- 순서: url로 원문 열어 보기 → 그래도 없으면 제목 + 남은 단서(자격 요건의 "전기·자동제어 개발")로 판단 → 그래도 모르면 낮게 주고 메모 "정보 부족".
  제목이 질문과 분명히 맞고 반대 단서가 없으면 제목 기준 판단도 괜찮다고 안내. Claude 점수 미공개.

**수정 내용**
- 없음

## 2026-11-06 22:06 — 정보가 적은 공고의 확신도와 점수 (채점 중 질문)

**질문**
> 아니 2인거 같은데 약간 적으니까 신뢰도가 좀

**답변 요약**
- 점수는 "얼마나 맞는가", 확신도는 별개 → 2라고 판단되면 2를 주고 메모에 "정보 적음"으로 확신도를 남김.
  "애매하면 낮게"는 내용상 1·2 사이에서 갈릴 때 규칙이고, 정보가 적다는 이유만으로 깎지는 않음.

**수정 내용**
- 없음

## 2026-11-06 22:12 — B2B 영업 뜻 (채점 중 질문)

**질문**
> B2B 영업은 뭐임?

**답변 요약**
- B2B = Business to Business, 개인이 아니라 회사에 제품·서비스를 파는 영업(고객사 발굴, 제안서, 미팅·견적, 계약, 기존 고객사 관리).
  반대는 B2C(개인 소비자). 공고에 "B2B"라는 말이 없어도 파는 대상이 기업·기관이면 B2B 영업. 둘 다 하는 공고는 사용자 판단.

**수정 내용**
- 없음

## 2026-11-06 22:17 — B2B 영업 = 비즈니스맨인지 (채점 중 질문)

**질문**
> 비지니스맨인가

**답변 요약**
- "비즈니스맨"은 회사원 전반을 넓게 부르는 말이라 더 넓음. B2B 영업은 그중 "회사를 상대로 파는 영업사원(세일즈)"이라는 특정 직무.

**수정 내용**
- 없음

## 2026-11-06 22:26 — 사람 표본 50줄 채점 완료 → Claude 채점과 비교

**질문**
> 야 했어

**답변 요약**
- 엑셀이 CSV를 CP949로 다시 저장해서 score.py가 못 읽는 문제 → 파일은 그대로 두고 score.py가 UTF-8 실패 시 CP949로 읽게 수정.
- 일치도: 단순 일치 90%(45/50), 관련/무관 일치 98%, kappa 0.458 / 이차 가중 0.585. kappa가 보통 수준인 건 사람 점수 47/50이 2점으로 몰려
  우연 일치 확률이 높게 잡히는 kappa 특성 때문이라 단순 일치율도 함께 보고.
- 다른 5줄 전부 Claude가 더 엄격(영업·기획·보안관리·물리보안 기획 = "다른 직무 1점"을 Claude는 엄격 적용, 사람은 분야가 맞으면 2점).
  그중 4줄이 키워드 쪽 결과라 민감도 확인: Claude 그대로 / 사람 50줄 반영 / 가장 후하게(1→2) 세 버전 모두 순위 벡터 > RRF > 키워드 동일.
  사람 반영 엄격 기준 벡터 vs RRF 11승 2패 p=0.022, 1점 이상 기준 7승 2패 p=0.18 → "RRF < 벡터"는 다른 직무를 얼마나 감점하느냐에 달림,
  "키워드 최하"는 어느 기준에서도 유지.
- 검증: score.py 실행, 불일치 줄과 출처 방식 확인. 한계: 사람 1명·50줄.

**수정 내용**
- `eval/retrieval/score.py` — CP949로 저장된 채점 파일도 읽기
- `eval/retrieval/score.md` — 사람 일치도 포함해 다시 생성
- `eval/retrieval/README.md`, `docs/research/관련연구_및_평가설계.md` — 사람 확인 결과·민감도 분석

## 2026-11-06 22:32 — 공고 검색 평가 결론 요약

**질문**
> 그래서 뭔데

**답변 요약**
- 세 줄 결론: ① 사람 확인 결과 Claude 채점 믿을 만함(90% 일치) ② 벡터 단독이 가장 정확, 현재 챗봇(키워드+벡터 합침)은 키워드 쪽이
  엉뚱한 공고를 섞어 점수가 깎임 ③ 키워드는 어떤 기준에서도 꼴찌. 할 수 있는 것: 챗봇 검색을 벡터 위주로 바꾸고 재측정(전후 비교) — 결정은 사용자.

**수정 내용**
- 없음

## 2026-11-06 22:32 — 비교분석·학습계획 평가는 아직인지

**질문**
> 아니 비교분석이나 학습 계획은?

**답변 요약**
- 아직 안 함(지금까지는 공고 검색만). 같은 방식(Claude 전체 채점 + 사람 표본)으로 할 계획 안내:
  비교분석 = ① 공고 요구 기술 정확도(공고 30개, 기술마다 "업무에 실제로 필요한가") ② Gemini 코멘트 문장별 근거있음/지어냄/쓸모(공고 10개),
  학습계획 = 누락 기술 수·기간 합(코드로 셈) + 단계 순서·구체성·실재 자료(채점). Gemini 호출 20회 안팎. 비교분석부터 권장.

**수정 내용**
- 없음

## 2026-11-06 22:37 — 평가 기준의 근거 논문

**질문**
> 야 근데 이거 하는 기준이 뭐임? 논문 자료 있음?

**답변 요약**
- 평가 항목별로 "논문에서 빌린 방법"과 "우리가 정한 부분"을 나눠 정리. 새로 확인한 논문 2편: FActScore(Min et al., EMNLP 2023 —
  긴 글을 사실 단위로 쪼개 근거 있는 비율, 코멘트 "지어냄 비율"의 근거), Ng & Fung 2024(arXiv 2407.11773 — LLM 학습경로를 정확성·만족도·
  경로 품질로 평가, 학습계획 평가 근거). 기존: Järvelin 2002(NDCG), Zheng 2023(LLM 채점), SkillSpan 2022(공고 기술 추출 평가), RAGAS(faithfulness).
- 정직하게: 지표·방법은 논문에서 왔지만 구체적 채점 문구(0/1/2, 근거있음/지어냄/쓸모 등)는 우리가 정한 것. 논문은 존재·초록만 확인.

**수정 내용**
- `docs/research/관련연구_및_평가설계.md` — 2-3-1 "평가 항목별 근거" 표 추가

## 2026-11-06 22:55 — 인용할 논문 원문 확인

**질문**
> 보고서에 인용하게 좀 원문도 읽어보란거였는디

**답변 요약**
- 논문 PDF를 받아(웹 읽기 에이전트 5개 병렬) 텍스트 변환이 안 된 건 로컬에 저장된 PDF를 PyMuPDF로 직접 추출해 대조. 13편 중 11편 원문 확인,
  Çelik(출판사 로그인)·Zhang&Chen(10MB 초과)은 못 읽어 초록 수준으로만 쓰기로 함.
- 원문과 달라 고친 것: ① NDCG — score.py는 g/log2(i+1) 변형, Järvelin 원래 식은 1~2위 할인 없음·이후 g/log2(i). 원래 식으로 재계산해도
  순위 동일(벡터 0.938 / RRF 0.891 / 키워드 0.797) → 보고서엔 "변형"이라 표기 ② Liang RefD는 "반대칭"이 아니라 비대칭(asymmetric)·비반사
  ③ 코멘트 평가 단위를 문장 → 사실 단위로(FActScore: 한 문장에 근거 있는/없는 사실 섞임 ChatGPT 40%) ④ Zheng "80%+ 일치"는 무승부 제외 조건,
  사람 확인을 권고한 문장은 원문에서 못 찾음 ⑤ Ng & Fung은 프리프린트·표본/평가자 미기재라 수치 인용 안 함.
- 근거 보강: RRF k=60은 예비실험값·"not critical", 부호검정 사용(우리와 같음) / Järvelin도 이진·최고관련만 가중을 따로 계산(우리 엄격·관대 기준과 같은 방식)
  / FActScore 10% 이중 채점 일치율 88~96%(우리 50줄 표본과 같은 구조) / SkillSpan 채점자 Fleiss κ 0.70~0.75, span-F1 약 60 /
  Le & Abel에서 gemini-2.0-flash가 선수 기술 예측 의미 유사도 최하위 → 선수 기술 표는 사람 검수 필수.

**수정 내용**
- `docs/research/관련연구_및_평가설계.md` — 5절 "원문 확인 노트" 추가, 2-3-1 표·3절·2-2 문구 수정
- `eval/retrieval/score.py` — NDCG 주석에 변형 공식임을 명시

## 2026-11-06 23:13 — 검색 방식을 바꿀지 사례 조사

**질문**
> 여러 사례들을 한번 더 찾아보고 얘기해보자 바꾸는게 맞을지

**답변 요약**
- 사례: BEIR(NeurIPS 2021) — BM25가 강한 기준선이라 보통 하이브리드가 이득 / Bruch et al.(TOIS 2023) — RRF는 설정에 민감, 점수 가중합이 낫고
  적은 정답 데이터로 조정 가능 / LinkedIn 직무 검색을 의미 기반으로 전환(2026 프리프린트) / 업계 글: 한쪽 검색이 약하면 하이브리드가 해침(블로그 수준 근거).
- 원인 해석: 우리 키워드 쪽은 BM25가 아니라 "제목에 단어 포함 + 최신순"이라 순위에 관련도 정보가 없음 → RRF가 임의 순서를 섞는 셈.
- 선택지: A 벡터만(키워드는 실패 대비) / B 키워드는 후보로만 쓰고 전부 벡터 유사도로 재정렬(추천) / C 가중 RRF(30개 질의에 과적합 위험).
  코드 바꾸기 전에 채점 데이터로 A·B·C를 오프라인 계산해 보자고 제안(새로 나오는 공고만 추가 채점). 결정 대기.
- 검증: 웹 검색(초록·요약 수준), 원문 미독.

**수정 내용**
- 없음

## 2026-11-06 23:14 — BM25를 쓰기로 했던 것 아닌지

**질문**
> BM25로 하기로 하지 않았나 원래?

**답변 요약**
- 확인(CLAUDE.md 6번): BM25는 1학기 매칭 공식의 project_score(내 프로젝트 설명 vs 합격자소서, BM25×0.4 + SentenceTransformer×0.6) 계획이었고,
  합격자소서 0건 문제로 2026-10 재설계 때 폐기(→ Gemini 임베딩 relevance_score). 챗봇 공고 검색은 처음부터 BM25가 아니라 제목 ilike + 최신순.
- 지금 다시 쓸 수는 있음(선택지 D: 키워드 후보를 BM25로 순위 매긴 뒤 RRF). 걸림돌은 한국어 띄어쓰기·조사 처리(Postgres 기본 전문검색엔 한국어 분석기 없음)
  → 파이썬에서 후보만 BM25 계산하거나 Supabase 확장(PGroonga, 지원 여부 확인 필요). A·B·C와 함께 오프라인 비교 후보로 제안.

**수정 내용**
- 없음

## 2026-11-06 23:22 — 공고 검색 개선안 4가지 오프라인 비교

**질문**
> ㅇㅇ 해보자

**답변 요약**
- `variants.py`로 코드 변경 없이 같은 질의 30개에 A 벡터만 / B 키워드 후보+벡터 재정렬 / C 가중 RRF(벡터×2) / D BM25(제목+주요 업무, 한글 2글자 토큰,
  전체 12,061건 색인)+벡터 RRF 계산. 새로 나온 공고 66개는 같은 기준으로 Claude가 채점.
- 엄격 P@5: 현재 0.747 → A·B·C 0.880(현재 대비 13승 2패 p=0.007), D 0.847(p=0.096). 사람 50줄 반영해도 A·B·C 0.887, D 0.847.
- A·B·C는 상위 10개 구성이 30개 질의 모두 같음(벡터가 10개 꽉 차면 벡터 공고가 위를 차지, 키워드는 벡터가 적거나 실패할 때만 영향) →
  고르는 기준은 정확도가 아니라 단순성·실패 대비. D는 1점(관련 분야) 공고를 많이 가져오지만 2점은 적고, 부산 신입 개발자에 CS 상담 공고가 섞임(2글자 토큰 잡음).
- 기준값 0.65 때문에 결과가 1개인 q05·q30은 어느 방식으로도 안 풀림 → 별도 과제.
- 검증: variants.py run/score 실행, 벡터 결과가 처음 스냅샷과 30/30 같음 확인. 코드는 안 바꿈(결정 대기).

**수정 내용**
- `eval/retrieval/variants.py` — 새로 작성(개선안 계산·채점 대상 추출·지표)
- `eval/retrieval/variants_runs.json`, `variants.md`, `labels/to_label_variants.csv`, `labels/claude_variants.csv` — 결과
- `eval/retrieval/README.md` — 개선안 비교 결과

## 2026-11-06 23:28 — 챗봇 공고 검색에 가중 RRF(벡터 ×2) 적용

**질문**
> ㅇㅋㅇㅋ

**답변 요약**
- 오프라인 비교에서 고른 C(가중 RRF)를 적용: `VECTOR_WEIGHT = 2.0`, `_rrf_merge(..., weights=)`(기본값은 예전과 같은 1:1이라 다른 호출은 영향 없음).
- 검증: 단위테스트 297개 통과(가중치 테스트 1개 추가, 하이브리드 순서 기대값 [2,1,3] → [2,3,1]로 수정).
  실제 search_jobs로 30개 질의 재실행 → 오프라인 C와 상위 5개 구성 30/30 동일, 엄격 P@5 0.880(변경 전 0.747).
  맞는 공고가 거의 없는 질문(소 키우는 일 / 카페 커피) 전후 비교 → 거의 같음(원래부터 DB에 맞는 공고 없음). 화면에서 챗봇 직접 확인은 안 함.
- 우려했던 점: 예전 주석상 "벡터가 가져온 엉뚱한 공고는 키워드와 합칠 때 밀린다"는 보호 효과가 약해질 수 있었으나 위 확인에서 차이 없었음.

**수정 내용**
- `frontend/api/chat.py` — KEYWORD_WEIGHT/VECTOR_WEIGHT 상수, `_rrf_merge` weights 인자, search_jobs에서 가중치 사용
- `tests/test_chat_search.py` — 가중치 테스트 추가, 순서 기대값 수정
- `eval/retrieval/variants.py`, `score.py` — "현재 챗봇" 표기를 "변경 전 챗봇"으로
- `eval/retrieval/README.md`, `CLAUDE.md`(8번 AI 챗봇) — 적용 사실·결과

## 2026-11-07 00:12 — "결과 1개" 문제 원인 확인 (기준값 탓 아님)

**질문**
> "부산 신입 개발자"처럼 기준값(0.65) 때문에 결과가 1개만 나오는 문제가 아직 남아 있어요. 이건 어케 해결함?

**답변 요약**
- 실제 DB 확인 결과 진단이 틀렸음을 정정: 부산 신입 공고 35건 중 개발자는 풀스택 1건뿐(나머지 CS 상담·영업·마케터, 유사도 0.60 이하),
  서울 신입 1,425건 중 DBA는 1건(비슷한 "DBMS 엔진 개발" 2건). 결과 1개는 정답이고, 기준값을 낮추면 무관한 공고만 늘어남.
- 해결은 검색이 아니라 보여주는 방식의 문제: ① 그대로 두고 챗봇이 "1개뿐"이라고 솔직히 말하는지만 확인 ② 결과가 3개 미만이면 조건 하나(지역·경력·비슷한 직무)를
  넓혀 다시 찾아 "조건을 넓힌 공고"로 따로 표시. 지금은 ①, 여유 있을 때 ② 권장 — 결정 대기.

**수정 내용**
- `eval/retrieval/README.md`, `CLAUDE.md` — "기준값 때문에 결과 1개" 서술을 실제 원인(맞는 공고가 1개뿐)으로 정정

## 2026-11-07 00:16 — 결과가 적은 질문에서 챗봇 답변 확인 → 그대로 두기로

**질문**
> 그래서 냅둬?

**답변 요약**
- 그대로 두기로 하고, 챗봇 답변만 실제 Gemini로 2회 확인(프로필 없이):
  "부산 지역 신입 개발자" → "1건을 찾았습니다" + 풀스택 카드 1장(솔직하게 답함).
  "서울 신입 데이터베이스 관리자" → "관련 직무 포함 3건" + DBA·소프트웨어 기술지원·DBMS 엔진 개발 카드(Gemini가 검색어를 넓게 뽑아 관련 직무까지 가져옴, 그렇다고 밝힘).
- 조건 넓혀 추천하기는 나중 개선 후보로 남김.

**수정 내용**
- 없음

## 2026-11-07 20:09 — 검색 변경 직접 테스트용 명령어 안내

**질문**
> 그럼 테스트 해볼게 그 명령어좀 주라

**답변 요약**
- 화면에서 확인: 프로젝트 루트에서 `.\dev-start.ps1` → 브라우저 localhost:5173 → 챗봇에 비교용 질문(게임 클라이언트 개발자, 데이터 분석 서비스 개선 등).
- 코드 검사: `python -m pytest tests -q`, 평가 재확인: `python eval/retrieval/score.py`, `python eval/retrieval/variants.py score`(Gemini 안 씀).
- 개발 서버는 사용자가 직접 띄움(세션 규칙상 Claude가 띄우지 않음).

**수정 내용**
- 없음

## 2026-11-07 20:19 — 비교분석에서 세운 공부 계획이 추천학습 탭에 안 보이던 문제

**질문**
> 야 근데 지금 구조가 좀 바뀌어서 학습계획 만들면 추천학습 탭에 생성이 안되는디?

**답변 요약**
- 원인 ①: `RecommendedLearning.jsx`가 할 일을 `learning_todo.job_id = 공고`로만 조회. 비교분석 "공부 계획 세우기"의 할 일은 job_id가 비어 있고
  공고가 `study_plan.job_id`에 있어서(29번 설계 — 추천학습 재생성·목표기업 삭제에 휘말리지 않게 일부러 비움) 조회에서 빠짐.
  원인 ②: 추천학습을 한 번도 생성 안 한 공고는 "아직 학습 계획을 안 만들었어요" 화면만 떠서 계획이 있어도 가려짐.
- 수정: 공부 계획 할 일을 `study_plan!inner(job_id, item_name)` + `calendar_event(event_date)`로 따로 읽어 "📘 {기술} 공부 계획" 블록(맨 앞)으로 표시,
  캘린더 날짜 배지도 표시. 체크는 같은 learning_todo 행이라 캘린더·오늘 할 학습·비교분석 공부계획과 같은 상태(체크 시 calendar-events-changed 알림).
  추천학습이 없어도 계획 블록 + "추천학습 생성하기" 버튼을 보여줌. 다시 생성·캘린더 넣기/빼기는 예전처럼 추천학습 할 일만 다룸(계획은 비교분석에서 관리) — 안내 문구 추가.
- 검증: esbuild 문법 검사 통과, Vitest 86개 통과. 실제 DB의 공부 계획 1건(공고 9925 / AWS)으로 예전 조회 0개 → 새 조회 5개(단계·캘린더 4일 포함) 확인(읽기만).
  브라우저 화면은 확인 못 함(개발 서버는 사용자가 실행).

**수정 내용**
- `frontend/src/pages/RecommendedLearning.jsx` — 공부 계획 할 일 조회·블록·날짜 배지·체크, 빈 화면 조건, 생성 버튼 문구
- `CLAUDE.md` — 8번 공부계획 항목 아래에 이번 수정 기록

## 2026-11-07 20:22 — 학습 계획 생성 알고리즘 설명

**질문**
> 야 근데 학습 계획 생성하는게 지금 어떤 알고리즘임?

**답변 요약**
- 코드 확인 후 설명: 경로 3개(추천학습 / 비교분석 공부 계획 / 챗봇 직무 준비), 공통 구조는 ① 규칙으로 "무엇을" 정함(갭 분석·공고 집계)
  ② Gemini가 "어떻게"(단계별 할 일 + 기간) 생성 ③ 코드로 검증·보정(이름 매칭, 빠진 항목 기본 할 일) ④ 순수 함수로 캘린더 배치(기간만큼 공부일,
  시험 빠른 항목 먼저, 모자라면 압축, 밀린 학습 자동 미루기).
- 정직하게 한계: 기술 사이 선수 관계(배우는 순서)·사용자 수준·기간은 근거 데이터 없이 Gemini 판단 → 앞서 제안한 선수 기술 표와 학습계획 평가가 보완점.

**수정 내용**
- 없음

## 2026-11-07 20:24 — 학습 계획이 부실하다는 피드백 → 실제 생성물 점검

**질문**
> 나는 이 학습 계획이 너무 부실해 보이거든? 그냥 자바 공부해라 뭐해라 이런 느낌?

**답변 요약**
- DB의 실제 생성물(최근 learning_todo) 확인. 추천학습(FinOps 클라우드 비용 분석 공고)의 React/Next.js/TypeScript 계획이 공고와 무관한
  게시판·블로그·할 일 API 같은 튜토리얼이고, 할 일 설명(detail) 없음, "인프런 무료 강의" 같은 모호한 자료. 비교분석 공부 계획은 detail이 있고
  한 건은 공고(이커머스 정산)와 연결됐지만 나머지는 VPC·EC2 같은 일반론.
- 원인: ① 기술마다 따로 계획(공고 하나에 장난감 프로젝트 3개) ② 사용자 수준(이미 아는 기술·기존 프로젝트) 입력 없음 → 매번 기초부터
  ③ 할 일 형식이 짧은 한 문장(산출물·완료 기준 없음) ④ 자료는 지어내기 금지라 비어 있음 ⑤ 순서 근거 없음.
- 개선안(효과 큰 순): 공고 업무를 본뜬 통합 포트폴리오 프로젝트 1개를 축으로 기술별 단계 구성 / 내 스펙·프로젝트 반영 / 할 일마다 산출물·확인 기준 /
  검증된 공식 자료 목록에서만 고르기 / 선수 순서. 적용 전후를 학습계획 평가 기준표로 비교 제안. 결정 대기.

**수정 내용**
- 없음

## 2026-11-07 20:26 — 학습 계획이 RAGAS 때문에 바뀐 것인지 이력 확인

**질문**
> 근데 내가알기로 이거 Ragas로 조원이 하면서 바뀐거로 아는데 바꾼 이유가 있을텐데

**답변 요약**
- git·DEVLOG 확인: RAGAS(`eval/chatbot_testset.json` 33문항)는 챗봇 공고 검색·상세·일반·프로필만 평가하고 학습 계획 문항은 없음 → RAGAS 때문에 바뀐 건 아님.
- 조원(MindoolGi) 변경: 10-14 "학습추천에서 보유기술 빼기"(갭 계산), 11-04~05 챗봇 직무 준비 + 비교분석 "공부 계획 세우기"(새 경로, 공고 업무 반영·계획 설명·할 일 설명 추가 — 오히려 품질을 올린 쪽).
  추천학습 프롬프트 자체는 10월 김현중 계정 커밋들(강의 계획서 단계, 세분화, 지어낸 자료 금지, 공고 문맥·경력 반영)로 만들어짐.
- 지금 제약들의 이유와 지켜야 할 것: 짧은 한 문장 content(캘린더 제목·블록 표시용, 자세한 건 detail로), 기술별 묶음(과목 블록·완료율·캘린더 칩이 기술 단위),
  자료 이름 지어내기 금지(10-25 품질 점검). 제안한 개선(공고 맞춤 프로젝트 축·내 스펙 반영·산출물/확인 기준)은 이 구조를 유지한 채 가능 —
  기술별 단계는 그대로 두고 단계들이 공통 프로젝트를 만들어 가게, 길어지는 내용은 detail에.
- 권장: 새 개선은 조원이 만든 공부 계획 생성기(overview·detail·공고 문맥)를 기준으로 맞추고, 추천학습도 같은 형식으로 끌어올리기. 조원과 공유 후 진행.

**수정 내용**
- 없음

## 2026-11-07 20:31 — 학습 계획 개선을 위한 학습경로 논문 조사

**질문**
> 그거 말고 내가 전에 논문 줬는데 그게 학습 계획에 관한 논문도 있었는데 그런거 찾아봐보자

**답변 요약**
- 처음 받은 목록의 학습경로 논문 5편(서베이 2020, 다차원 KG 2020, KGE+CF 2024, KG-PLPPM 2025, LLM 제2교실 2025)이 실재함을 확인(초록·서지 수준 —
  MDPI 403, 서베이 저장소는 빈 페이지). 우리와 더 가까운 LLM·직무 기반 연구 5편은 원문 확인: GenMentor(WWW 2025, 채용공고 목표→갭→경로→세션),
  PlanGlow(L@S 2025, 수준·가용시간 입력, 초안→비평→개선, 날마다 근거·목표·검증된 자료, 교육자 5기준 채점), PathBuilder(ACL 2026, RAG + LLM 판정 루프·재생성),
  Frej et al.(EPFL, 직무시장 기반 강좌 순서), Abu-Rasheed(LAK24, 실제 문제 기반 경로).
- 우리 적용: 공고 업무 기반 공통 프로젝트 / usertech.level·보유 기술 반영 / 할 일마다 목표·근거·산출물 / 자료는 검증된 것만 / 비평·판정 1회 / 평가 기준표 7개.
  KG·협업필터링·강화학습 계열은 학습 기록·보상 데이터가 없어 참고만.
- 주의: GenMentor의 LLM 판정-전문가 상관 0.38~0.52 → 학습 계획 평가도 사람 표본 확인 필수.
- 검증: 웹 에이전트로 arXiv HTML 3편 전문, PDF 2편은 로컬 PyMuPDF 추출로 확인. 코드 변경 없음.

**수정 내용**
- `docs/research/관련연구_및_평가설계.md` — 6절 "학습 계획 관련 연구"(확인 수준, 논문별 표, 적용안, 평가 기준표) + 출처 추가

## 2026-11-07 20:35 — 개선 학습 계획 알고리즘 설계안 (논문별 출처 표시)

**질문**
> 그래서 어떻게 만들겠다는건지 알고리즘을 말해봐라 논문 어디에서 어떤걸 적용했는지랑

**답변 요약**
- "과제 중심 단계형 학습 계획" 7단계 설계: 0 입력(공고·갭·내 프로필+usertech.level·가용시간) → 1 공고 업무 기반 공통 과제(LLM+규칙 검사) → 2 출발 수준(관련 보유 기술이면 기초 생략, 규칙)
  → 3 순서(선수표 위상정렬, 없으면 과제 구성요소 순) → 4 단계별 할 일(학습→실습→과제 조각, detail에 목표·근거·산출물·완료 기준) → 5 코드 검사 + 기준표 판정·1회 재생성
  → 6 검증된 공식 문서 목록에서 자료 부착(LLM 생성 안 함) → 7 기존 일정 배치.
- 단계별 출처를 원문 확인 내용으로 표시: Abu-Rasheed(문제→목표), GenMentor(직무 목표→기술, 인지 상태), PlanGlow(수준·가용시간, 근거·목표·Bloom·ZPD, 자료 검증, 초안→비평→개선),
  PathBuilder(판정 기준 미달 시 피드백 재생성), Liang(선수 관계 성질), Le & Abel(LLM 선수 예측 주의), Frej(기술 수준). 이 조합 자체는 우리 설계라고 명시.
- 확인: usertech.level은 지금 프롬프트 어디서도 안 씀. 스키마 변경 없이 가능(과제는 category='project', 상세는 detail). Gemini 호출 2회 → 3~4회.

**수정 내용**
- `docs/research/관련연구_및_평가설계.md` — 6-5 "개선 학습 계획 알고리즘 설계안" 추가

## 2026-11-07 20:52 — 추천학습을 "과제 중심 단계형 학습 계획"으로 구현

**질문**
> 이렇게 만들어보자

**답변 요약**
- 설계안(docs/research 6-5) 7단계를 `roadmap.py` 추천학습에 구현: 내 프로필(보유 기술·usertech.level·프로젝트·경력) → 공고 업무 기반 공통 과제(LLM + 기술 이름 맞추기)
  → 출발 수준(관련 기술 보유 시 기초 생략) → 순서(과제 구성요소 순) → 기술별 학습→실습→과제, 할 일마다 목표·왜 필요한가·산출물·완료 기준(detail)
  → 코드 검사 + 기준표 판정, 미달이면 피드백 붙여 1회 다시 쓰기 → 검증된 공식 문서 링크(54개 HTTP 200 확인, Photoshop·MySQL·Tableau는 403이라 제외).
- 화면: 할 일 아래 설명·자료 링크, "🎯 공통 과제" 블록, 생성 중 단계 메시지. 스트리밍 이벤트 모양은 예전과 같게(할 일 제목만), 설명은 done에서.
- 실제 Gemini 확인(FinOps 공고 378, 가정 프로필 JS 중급): 판정이 목록 밖 도구(QuickSight)를 권함 → "부족한 기술은 바꿀 수 없다" 추가 /
  다시 쓰기에서 과제 단계가 빠짐 → 다시 쓴 뒤 재검사, 더 나쁘면 처음 계획 사용. 재실행 시 세 기술 모두 과제 단계, TS는 "JS와 차이"부터.
- 정직하게: 같은 공고를 예전 프롬프트(HEAD)로 만들어 보니 이미 공고 연결 할 일이 나옴 — DB의 "게시판" 예시는 10-25 보완 전 생성물로 추정(생성 시각 칸 없어 확인 불가).
  개선 폭은 기준표 전후 평가로 따로 확인 필요. Gemini 호출 2회 → 3~5회.
- 검증: pytest 324 passed(새 27개), Vitest 86, JSX 문법 검사, AI 통합 13개 실제 Supabase 통과(detail 저장·공통 과제 저장). 브라우저 화면은 미확인.
  중간에 새 단계가 기존 스트리밍 테스트에서 실제 Gemini를 부르던 것 발견 → 기존 테스트는 새 LLM 단계를 끄는 도우미로 고정.

**수정 내용**
- `frontend/api/roadmap.py` — 프롬프트(학습 계획·공통 과제·판정), LEARNING_RESOURCES·RELATED_TECHS, _learner_profile/_start_levels/_check_anchor/_order_techs/
  _generate_anchor_project/_todo_parts/_todo_detail/_validate_plan/_judge_learning_plan/_rewrite_plan/_review_plan/_anchor_row/_plan_context, 생성·스트리밍 흐름, detail 저장(칸 없으면 대체)
- `frontend/src/pages/RecommendedLearning.jsx`·`.css` — 설명·자료 링크 표시, 공통 과제 블록, 진행 메시지, detail 조회
- `tests/test_learning_plan_v2.py`(신규 27), `tests/test_roadmap_speed.py`·`test_streaming.py`(새 단계 끄는 도우미), `tests/test_roadmap_helpers.py`(프롬프트 이름),
  `tests/integration/test_ai_integration.py`(가짜 Gemini에 공통 과제·판정 추가, 저장 확인)
- `docs/research/관련연구_및_평가설계.md`, `CLAUDE.md` — 구현 기록

## 2026-11-07 21:20 — 공부 계획이 막막해 보인다 → 세분화 필요성 검토

**질문**
> (비교분석 "공부계획" 화면 캡처 — AWS 계획, 11/9~12/24 평일 20:00~22:00, 할 일 5개: (5일)·(5일)·(7일)·(7일)·(10일)) 근데 이렇게 학습계획 세워주는거 괜찮아 보이기는 하는데 당사자 입장에서 보면 조금 막막해 보이는데 세분화 할 필요 없나?

**답변 요약**
- 캡처는 조원의 비교분석 "공부 계획"(chat.py STUDY_PLAN_SYSTEM_PROMPT) 경로 — 방금 바꾼 추천학습과 다른 생성기.
- 막막한 원인: 할 일 1개가 5~10일(하루 2시간이면 10~20시간), 체크박스 5개로 46일. 캘린더엔 같은 제목이 "(1/7일차)"처럼 날마다 반복돼 그날 할 일이 안 보임.
- 제안: 할 일 1개 = 하루 공부 시간 안에 끝나는 분량((1일) 기본, 최대 (2일)), 그날 할 일이 구체적인 동작+결과물이 되게. 코드로 기간이 긴 할 일을 걸러 다시 쓰기,
  두 생성기(공부 계획·추천학습) 같은 규칙. 트레이드오프: 할 일 수 5개 → 20~25개(체크리스트 길어짐 — 단계별로 접어 보이기 필요). 결정 대기.

**수정 내용**
- 없음

## 2026-11-07 21:22 — 캘린더 학습 일정에 그날 할 일이 안 보임

**질문**
> 근데 막상 보면 (캘린더 일정 붙여넣음: "AWS: AWS 핵심 서비스 개념 정리 (1/5일차) / 오후 8:00 ~ 오후 10:00 / 학습 · 비교분석 · 빅밸류 · AI 에이전트 연구원(전문연구요원)") 이렇게만 떠있는데?

**답변 요약**
- 막막함의 실제 모습: 캘린더 일정엔 할 일 제목 + "n/5일차" + 시간 + 출처만 있고, 할 일 설명(detail)도 그날 할 분량도 안 보임. 5일 동안 같은 제목 반복.
- 해결 두 가지를 같이 제안: ① 할 일을 하루 분량(1일, 최대 2일)으로 세분화해 날마다 다른 구체적 할 일 ② 캘린더 일정을 열면 연결된 할 일의 설명(목표·산출물·완료 기준)도 보이게.

**수정 내용**
- 없음

## 2026-11-07 21:32 — 학습 할 일을 하루 분량으로 세분화 + 캘린더·오늘 할 학습에 설명 표시

**질문**
> ㅇㅇ

**답변 요약**
- (앞 두 질문 "세분화 필요 없나?", "캘린더에 '(1/5일차)'만 떠 있다"에 대한 진행)
- 공부 계획(chat.py)·추천학습(roadmap.py) 프롬프트: 할 일 = 하루 공부 시간 분량, (1일) 기본·최대 (2일), 그날의 구체적 동작+결과물, 큰 일은 하루치로 나누기, 기간을 줄여 맞추지 말 것.
- 코드 검사: 2일 넘는 할 일 / 공부 계획 항목당 할 일 10개 미만(기한 있으면 공부일 절반까지만) → 피드백 붙여 1회 다시 쓰기, 나아지지 않으면 처음 계획. 기본 할 일도 하루 분량.
- 화면: 캘린더(날짜 상세·하루 보기)와 오늘 할 학습에 연결된 할 일 설명 표시, 공부계획 화면 단계별 접기(안 끝난 첫 단계만 펼침, 완료 수 표시).
- 실제 Gemini(빅밸류 AI 에이전트 연구원·AWS): 처음엔 기간만 줄여 7개·13일 → "기간 줄이지 말라"·최소 개수 검사 추가 → 9개(적다고 걸림) → 다시 써서 11개 전부 1일.
  남은 점: 총 일수가 낙관적(예전 34일 → 11일), 모델이 개수 범위 최솟값에 맞춤 → 범위 10~20·최소 10으로. FinOps 추천학습은 9개 모두 1~2일.
- 검증: pytest 331 passed(새 8개), Vitest 86, JSX 문법, vite build 성공. 브라우저 화면 미확인. 조원 코드 수정이라 공유 필요.

**수정 내용**
- `frontend/api/chat.py` — STUDY_PLAN_SYSTEM_PROMPT, _FALLBACK_TODOS 하루 분량, MAX_TODO_DAYS·todo_days·long_study_todos·thin_study_items·_split_long_todos
- `frontend/api/roadmap.py` — 학습 계획 프롬프트 하루 분량, MAX_TODO_DAYS·_todo_days, _validate_plan에 긴 할 일 검사
- `frontend/src/pages/Calendar.jsx`·`.css` — 일정에 할 일 설명(LearningTodoDetail)
- `frontend/src/learningAgenda.js`, `pages/TodayChecklist.jsx`·`.css` — 오늘 할 학습에 설명
- `frontend/src/pages/CompareStudyPlans.jsx`·`.css` — 단계 접기
- `tests/test_chat_study.py`(+8, 기대값 갱신), `tests/test_learning_plan_v2.py`(+1, 기대값 갱신)
- `CLAUDE.md` — 8번에 기록

## 2026-11-07 21:43 — 무엇을 고쳤는지 쉽게 다시 설명

**질문**
> 엥 뭐 고쳤어?

**답변 요약**
- 오늘(11-07) 바꾼 것을 화면 기준으로 다시 정리: ① 추천학습에 공부 계획도 보이게 ② 추천학습 생성 방식(공통 과제·내 수준·설명·자료 링크) ③ 할 일 하루 분량
  ④ 캘린더·오늘 할 학습에 설명 ⑤ 공부계획 단계 접기 ⑥ 챗봇 검색 벡터 가중치 2배. 조원 코드는 chat.py 공부 계획 부분과 CompareStudyPlans.jsx. 모두 아직 커밋 전.

**수정 내용**
- 없음

## 2026-11-07 21:52 — 세분화 후 전체 학습 기간이 줄어든 원인

**질문**
> 기본적으로 전체 학습이 너무 줄었는데? 왜이렇게 된거야?

**답변 요약**
- 원인(내 규칙 설계 실수): 예전엔 할 일 기간(5~10일)이 전체 분량을 정했는데, "할 일당 최대 2일 + 10~20개"로 바꾸자 전체 = 개수 × 1~2일이 됐고,
  모델이 개수 범위의 최솟값·기간 1일로 맞춰 34일 → 11일로 줄어듦. "기간 줄이지 말라"는 기준(원래 분량)이 없어서 효과 없음. 쪼개는 일과 분량 정하는 일을 한 번에 시킨 게 문제.
- 해결안: 두 단계로 분리 — ① 지금처럼(예전 규칙) 분량 포함 계획을 받고 ② 2일 넘는 할 일만 "같은 총 기간"이 되게 하루치로 나누게 해서 코드가 기간 합이 같은지 확인
  (안 맞으면 그 할 일은 원래대로). 개수 최소 검사는 빼고 총 기간 보존으로 대체. 시험 기한 있는 항목은 기존 공부 가능 일수 규칙 유지. 결정 대기.

**수정 내용**
- 없음

## 2026-11-07 21:58 — 학습 계획: 기간을 먼저 정하지 않고 내용에서 기간이 나오게

**질문**
> 기간을 정해두고 분배하지 말고 학습 계획을 만들고 그에 따른 기간을 정하면 좋겠는데

**답변 요약**
- 할 일 기간을 모델이 "(N일)"로 쓰던 것을 없애고, 할 일마다 걸리는 시간(hours)을 추정하게 함 → 코드가 hours ÷ 하루 공부 시간으로 일수 계산(합 = 전체 기간).
  개수 범위·최소 개수 검사(thin_study_items) 제거. 2일 넘는 할 일만 "시간 합 유지"로 나누게 1회 다시 쓰기, 총 일수가 80% 미만으로 줄면 버림.
- 실제 Gemini(빅밸류 AWS): 시간만 추정시키니 7개·20시간으로 내용이 빈약 → "공고 업무에 쓰이는 하위 주제를 빠짐없이, 주제마다 이해하기·직접 해 보기" + 시간 추정 기준
  (개념 2~3h, 실습 3~4h, 기능 4~8h) 추가 → 32시간, 나눠서 10개·20일. 추천학습(FinOps) 9개·18일, 모두 2일 이하.
- 남은 점: 실행마다 분량이 달라짐(모델 판단), 예전 34일이 정답이라는 근거도 없음 — 실제 사용자가 해 보며 확인 필요.
- 검증: pytest 335 passed(시간 계산·나누기 보존·축소 거부 테스트 추가, 최소 개수 테스트 삭제), 브라우저 화면 미확인.

**수정 내용**
- `frontend/api/chat.py` — STUDY_PLAN_SYSTEM_PROMPT(내용 먼저·hours·하위 주제·시간 기준), daily_study_hours·apply_study_hours·study_total_days, _split_long_todos(시간 보존·축소 거부),
  _study_plan_prompt([목표 직무]·[공부 시간] 시간 수·[지원자 수준]), thin_study_items 제거
- `frontend/api/roadmap.py` — 학습 계획 프롬프트(hours·하위 주제·시간 기준), _apply_hours, 받을 때·다시 쓸 때 적용
- `tests/test_chat_study.py`, `tests/test_learning_plan_v2.py` — 시간 기반 테스트로 교체·추가
- `CLAUDE.md` — 8번 해당 단락을 최종 방식으로 고쳐 씀

## 2026-11-07 22:11 — 추천학습 학습 계획 성능 평가 (예전 vs 새)

**질문**
> 성능 평가 해보자

**답변 요약**
- `eval/learning/`: 공고 8개(백엔드·프론트·데이터분석·클라우드PM·ML·QA·디자이너·마케터), 같은 가정 프로필(JS 중급·Python 기초·SQL)로
  예전(커밋 106d8e2 코드를 git에서 꺼내 그대로) vs 새 방식 생성(Gemini 약 40회, DB 읽기만). 공고마다 X/Y 순서를 섞은 채점 시트.
- 자동 지표: 2일 이하 41→100%, 산출물·완료 기준 0→100%, 공고 단어 포함(거친 근사) 56→71%, 공식 문서 링크 0→6, 총 기간 45.8→26.2일.
- 기준표 7개(Claude 채점, 1~5): 평균 2.95→4.16(공고 8/8 우위, 부호검정 p=0.008). 목표·활동·진도·공고 연결 8/8, 순서 6/0/2(p=0.031),
  일정 현실성 4/1/3(p=0.375)·수준 적합 4/0/4(p=0.125)는 유의하지 않음.
- 한계: 채점자가 새 방식을 만든 Claude(겉모양으로 구분됨) → 사람 2~3개 공고 확인 필요, 1회 생성·8개, 총 기간 단축(시간 추정 낙관적),
  순서 문제 남음(배포를 API보다 먼저 등 — 선수 기술 표 미구현).
- 검증: run.py/score.py 실행, 채점 후 key.json으로 X/Y 매핑 확인.

**수정 내용**
- `eval/learning/run.py`, `score.py`, `README.md`(신규), `runs.json`·`sheet.md`·`key.json`·`score.md`·`labels/claude.json`(결과)
- `docs/research/관련연구_및_평가설계.md`(6-5 평가 결과), `CLAUDE.md`(8번 추천학습 단락에 평가 요약)

## 2026-11-07 22:35 — 예전/새 학습 계획 예시 보여주기

**질문**
> 전이랑 후 각각 학습 계획 어떻게 짠지 보여주라

**답변 요약**
- eval/learning/runs.json의 백엔드 공고(핵클, 12218) 예전/새 계획을 나란히 보여줌. 전체 8개는 sheet.md(X/Y 정답은 key.json).

**수정 내용**
- 없음

## 2026-11-07 22:59 — 평가에서 나온 순서·빠듯한 일정 고치기 + 2차 평가

**질문**
> 고칠 방법없어?

**답변 요약**
- 순서: 원인은 _order_techs가 공통 과제에 안 들어간 기술(JPA)을 맨 뒤로 보낸 것. 기술 계층(도구→언어→프레임워크→데이터→배포, 표에 없는 기술은 자리 유지)
  + 선수 관계 표(TECH_PREREQS — 비대칭·비반사·사이클 없음 테스트)로 정하고, 저장 순서도 코드가 다시 정렬(_sort_plan).
- 시간: 단계별 최소 시간(roadmap MIN_TODO_HOURS 입문 3/4/4·기초 생략 2/3/3, chat STUDY_MIN_HOURS — 경험값), 판정에 time(일정 현실성) 추가.
  재생성 중 발견·수정: ① 과제 바닥 6시간(3일)이 "2일 이하" 규칙과 충돌 → 4시간 ② 다시 쓰다 Spring Framework가 빠졌는데 채택됨 → 빠진 기술은 처음 계획에서 채움
  ③ "시간 늘려라" 판정에 모델이 할 일을 길게 늘려 검사에 걸려 버려짐 → "나눠서 늘려라" 지시 추가(재작성 채택 6/8).
- 2차 결과(eval/learning, 1차는 v1/에 보관): 총 기간 26→29.8일(예전 45.8), 2일 이하 99%, 커버율 100%, 순서 8개 공고 모두 자연스러움(JPA→AWS, Django→MySQL→Ubuntu).
  기준표(Claude) 평균 4.16→4.32, 일정 3.38→4.00(8/0/0), 순서 3.75→4.25(8/0/0), 수준 3.50→3.88(7/0/1).
- 한계: 고친 걸 아는 Claude가 채점 → 편향 가능, 사람 확인 필요. 총 기간은 여전히 예전보다 짧음(정답 불명).
- 검증: pytest 342 passed(순서·선수 사이클·바닥값·time 판정·빠진 기술 채움 테스트 추가), 실제 Gemini 재생성 3회(약 60회 호출).

**수정 내용**
- `frontend/api/roadmap.py` — _TECH_LAYERS·TECH_PREREQS·_order_techs 재작성, _sort_plan, MIN_TODO_HOURS·_min_hours·_apply_hours(level), 판정 time 기준,
  _rewrite_plan 나눠서 늘리기 지시·levels, _review_plan 빠진 기술 채움
- `frontend/api/chat.py` — STUDY_MIN_HOURS·_study_min_hours, apply_study_hours 바닥값
- `tests/test_learning_plan_v2.py`, `tests/test_chat_study.py` — 테스트 추가·기대값 갱신
- `eval/learning/run.py`(--only-new), `runs.json`·`sheet.md`·`score.md`·`labels/claude.json`(2차), `v1/`(1차 보관), `README.md`
- `docs/research/관련연구_및_평가설계.md`, `CLAUDE.md`

## 2026-11-07 23:04 — 사람 채점 방법 안내 (학습 계획 평가)

**질문**
> 뭘 매겨줘?

**답변 요약**
- sheet.md에서 공고 2~3개를 골라 계획 X·Y 각각 7개 기준을 1~5점으로 매겨 채팅으로 알려주면 labels/human_현중.json으로 저장·일치도 계산하겠다고 안내.
  기준을 쉬운 질문으로 풀어 설명, key.json은 보지 말 것.

**수정 내용**
- 없음

## 2026-11-07 23:30 — 사람 채점 1개(백엔드 공고) + "Java를 저렇게 빨리?" 의견

**질문**
> x: 2,1,2,2,3,4,3 / y: 4,3,4,3,4,4,3 — 야 매기긴 했는데 솔직히 잘 모르겠다 y가 더 좋아보이긴 하는데 Java를 저렇게 빠르게 다 공부해서 할 수가 있나? 막상 변수 데이터 타입 이런거 공부하는거니 쉬워보이는데 저렇게 개념만 아는게 아니라 실전으로 들어가서 딮하게 가면 좀 빡세지 않나?

**답변 요약**
- 12218(백엔드) 점수로 저장(labels/human_현중.json). 사람 평균 X 2.43 / Y 3.57, Claude 3.00 / 4.57 — 방향은 같지만 Claude가 새 방식을 평균 1점 높게 줌
  (같은 점수 1/7, 일정·진도 확인 차이 큼) → 채점자 편향 우려가 실제로 보임. 공고 1개라 통계 의미 없음.
- 사용자 지적은 맞음: 계획은 Java·Kotlin·Spring·JPA·AWS를 약 40일(하루 2시간)에 "과제 하나 만들어 보는 입문 수준"까지만 가는데, 그 목표 깊이를 화면에 안 밝혀
  '다 배운다'처럼 보임. 실무 수준 깊이는 훨씬 오래 걸림.
- 제안: ① 계획 맨 위에 "이 계획을 마치면 어디까지 / 실무 수준까지 더 필요한 것" 명시 ② 사용자가 깊이 선택(맛보기·과제 완성·실무 대비)
  ③ 실제 진행 속도로 다음 기간 조정(밀린 학습 자동 미루기 확장, GenMentor식). 결정 대기.

**수정 내용**
- `eval/learning/labels/human_현중.json`(신규), `eval/learning/README.md`(사람 확인 1차)

## 2026-11-08 00:06 — 학습 계획 목표 깊이 선택 + "마치면 할 수 있는 것 / 더 필요한 것" 표시

**질문**
> 2번까지 하자

**답변 요약**
- 앞서 제안한 ①(도달 수준 밝히기) ②(깊이 선택)를 추천학습·공부 계획 둘 다에 적용. ③(실제 진행 속도로 기간 조정)은 보류.
- 깊이 3개: 맛보기 / 과제 완성(기본) / 실무 대비 — 프롬프트에 "[목표 깊이]" 줄과 규칙, 모델이 outcome·beyond를 같이 써서 화면에 보여줌.
  맛보기는 "과제 단계 필수" 검사를 건너뜀. 모델이 도달 수준을 안 주면 예전처럼 설명만 나옴. DB 칸 추가 없음(기존 detail·overview에 줄로 붙임).
- 실제 Gemini 1회(12218 백엔드): 추천학습 28 / 38 / 40일, 공부 계획 Java 14 / 22일. 과제 완성↔실무 대비 차이가 작고 실무 대비 문구가 조금 과장될 때가 있음(1회라 단정 못 함).
- 검증: pytest 349 통과(깊이 테스트 7개 추가), Vitest 86, vite build 성공. 브라우저 화면은 확인 못 함.
- 조원 코드(chat.py 공부 계획, ChatStudyWidgets.jsx, studyPlanApi.js, CompareStudyPlans.css) 수정 — 공유 필요.

**수정 내용**
- `frontend/api/roadmap.py` — LEARNING_DEPTHS·depth_key·depth_line, 공통 과제 outcome/beyond, 깊이를 프롬프트·검사·판정·다시 쓰기·API(`depth`)까지 전달, 공통 과제 설명 맨 위에 깊이·도달 수준
- `frontend/api/chat.py` — 같은 깊이 정의, 공부 계획 프롬프트 규칙·JSON에 outcome/beyond, `study_overviews`가 줄로 붙임, StudyPlanRequest `depth`
- `frontend/src/pages/DepthPicker.jsx`(신규), `ChatStudyWidgets.jsx`(StudySetup에 깊이), `studyPlanApi.js`(depth 전송), `RecommendedLearning.jsx`(생성/다시 생성에 깊이), `CompareStudyPlans.css`(설명 줄바꿈)
- `tests/test_learning_plan_v2.py`, `tests/test_chat_study.py` — 깊이 테스트, 가짜 함수 인자 맞춤
- `CLAUDE.md`, `docs/research/관련연구_및_평가설계.md`

## 2026-11-08 00:20 — 커밋·푸시

**질문**
> 일단 커밋 고고

**답변 요약**
- 지금까지 작업(가중 RRF·검색 평가, 과제 중심 학습 계획·평가, 시간 기반 기간, 목표 깊이, 추천학습 공부 계획 표시 등)을 커밋 `bc090b8`로 main에 푸시.
- 제외: `Capstone-Project/`(저장소 안의 옛 복사본 폴더), `c63_fetch.json`·`search_out.json`(10-13 임시 파일), `.vscode/settings.json`(개인 에디터 설정) — 커밋 안 함.
- 조원(정민수) 코드 수정분(chat.py 공부 계획·RRF, CompareStudyPlans, Calendar, learningAgenda, ChatStudyWidgets, studyPlanApi) 공유 필요.

**수정 내용**
- `DEVLOG.md` — 이 항목

## 2026-11-08 14:16 — 회원 탈퇴 기능 추가

**질문**
> 야 회원 탈퇴기능 우리 안만들었지? 그것도 만드랒

**답변 요약**
- 없었음 → 추가. 마이페이지 맨 아래 "회원 탈퇴"(실수로 안 누르게 작은 글자) → 경고·비밀번호·확인 체크 창.
- 서버 `DELETE /api/core/user/me`: 로그인 토큰 + 비밀번호 재확인(자리 비운 사이 남이 누르는 경우 대비, 틀리면 403) → 프로필 사진 삭제 →
  service_role로 Supabase Auth 계정 삭제. 개인 테이블은 전부 user FK가 on delete cascade라 계정 하나만 지우면 같이 지워짐(스키마로 확인).
  공유 사전·공고·회사 가치 분석은 개인 데이터가 아니라 남김. Auth 관리자 API라 core.py가 service_role 키를 쓰게 됨(브라우저엔 안 보냄).
- Spring Boot(보관용)엔 안 넣음 — core.py 전용으로 api-spec에 표시.
- 검증: 단위 4개 + 실제 Supabase 통합 1개 통과(임시 계정에 이력서·기술·프로젝트·로드맵·할 일·캘린더·채팅·사진을 넣고 탈퇴 → 9개 테이블·사진 모두 비고,
  틀린 비밀번호는 아무것도 안 지움, 남은 토큰은 401, 다른 사용자 그대로). pytest 353, Vitest 86, vite build 성공. 브라우저 화면은 확인 못 함.

**수정 내용**
- `frontend/api/core.py` — WithdrawRequest, `_service_headers`, `DELETE /api/core/user/me`
- `frontend/src/pages/MyPage.jsx`, `MyPage.css` — 회원 탈퇴 버튼·확인 창
- `tests/test_core.py`(탈퇴 단위 4개), `tests/integration/test_withdraw_integration.py`(신규)
- `docs/api-spec.md`, `CLAUDE.md`

## 2026-11-08 14:43 — 개발 서버 창 6개 → 창 하나로

**질문**
> 야 그리고 명령어 창을 여러개 띄우는데 그 창 한개로 합칠수 없나

**답변 요약**
- `dev_all.py` 신규: 서버 6개(chat·roadmap·parse-pdf·match·core·vite)를 한 창에서 자식 프로세스로 띄우고, 줄마다 색깔 이름표(`[chat]`, `[core]` …)를 붙여 섞어 출력.
  Ctrl+C 한 번이면 전부 끔(npm은 cmd→node라 taskkill /T로 자식까지). 서버 하나가 죽으면 "꺼짐 (종료 코드 N)"만 알리고 나머지는 계속.
  `python dev_all.py chat core`처럼 일부만 켤 수도 있음. 포트는 그대로라 vite 프록시 변경 없음.
- `dev-start.ps1`은 기본으로 이걸 실행하고, `-Separate`면 예전처럼 창 6개(서버 하나만 껐다 켤 때 편함).
- 검증: ps1 파싱 오류 0, 가짜 서버 2개로 실행기 시험(한글 출력·이름표·종료 코드 표시·전부 종료 정상). 실제 서버 6개로는 안 띄워봄(이미 켜둔 서버와 포트 충돌 우려) — Ctrl+C 종료도 직접 확인 못 함.

**수정 내용**
- `dev_all.py`(신규), `dev-start.ps1` — 기본 창 하나, `-Separate` 옵션
- `CLAUDE.md` — 저장소 구조에 실행 방법

## 2026-11-08 14:55 — 회원 탈퇴 버튼 위치 확인

**질문**
> 야 근데 회원 탈퇴 버튼은 안만들었어?

**답변 요약**
- 만들어져 있음: `MyPage.jsx` 기본 화면 맨 아래(이력서 수정 및 제출 줄 밑, 오른쪽) 작은 밑줄 글씨 "회원 탈퇴". 이력서 목록·편집 화면에선 안 보임.
- 확인 시점에 로컬 vite(5173)가 떠 있지 않았고 커밋·푸시 전이라, 배포 사이트·조원 PC에선 아직 안 보임. 로컬에서 `.\dev-start.ps1`로 다시 띄워 확인 안내.

**수정 내용**
- 없음

## 2026-11-08 14:57 — 회원 탈퇴 버튼을 사이드바 로그아웃 아래로 이동

**질문**
> 거기 말고 사이드바에 로그아웃쪽에 만들어줘

**답변 요약**
- 확인 창을 `WithdrawModal.jsx`로 분리하고, 사이드바 하단(다크 모드·로그아웃 버튼 밑)에 작은 밑줄 글씨 "회원 탈퇴" 추가 — 데스크톱 사이드바와 모바일 메뉴 탭이 같은 조각(`sidebarFooter`)이라 둘 다 나옴.
- 마이페이지 맨 아래 버튼·창 코드는 제거. 서버 API(DELETE /api/core/user/me)는 그대로.
- 검증: vite build 성공, Vitest 86 통과. 브라우저 화면은 확인 못 함.

**수정 내용**
- `frontend/src/pages/WithdrawModal.jsx`(신규), `Dashboard.jsx`·`Dashboard.css`(버튼·스타일), `MyPage.jsx`·`MyPage.css`(마이페이지 버튼 제거, 창 스타일은 유지)
- `CLAUDE.md`

## 2026-11-08 15:00 — 회원 탈퇴 버튼을 로그아웃 버튼과 같은 모양으로

**질문**
> 아니;; 그 버튼처럼 만들어줘;;

**답변 요약**
- 작은 밑줄 글씨 대신 다크 모드·로그아웃과 같은 `theme-toggle` 알약 버튼 + 아이콘(사람·빼기, `WithdrawIcon`)으로 변경. 전용 CSS(`.sidebar-withdraw`) 제거.
- 검증: vite build 성공. 브라우저 화면은 확인 못 함.

**수정 내용**
- `frontend/src/pages/Dashboard.jsx`, `Dashboard.css`

## 2026-11-08 15:04 — 브라우저 뒤로가기 수정 방법 설계(설명만)

**질문**
> 이제 그럼 그 뒤로가기하면 사이트나가지는거 고치자 스택 쓰는거라 배웠는데 어케 만들거임?

**답변 요약**
- 원인: 화면 전환을 React state로만 해서 브라우저 방문 기록(스택)에 쌓인 게 사이트 진입 1칸뿐 → 뒤로가기가 그 칸을 꺼내며 사이트를 나감.
- 제안: react-router 전면 교체 대신, 지금 state 구조를 그대로 두고 화면이 "앞으로" 바뀔 때마다 history.pushState로 스택에 한 칸 쌓고,
  popstate(뒤로가기)가 오면 꺼낸 칸의 상태로 화면을 되돌리는 방식. 앱 안 "뒤로" 버튼도 history.back()을 불러 스택 하나만 쓰게.
  대상 층: Dashboard view → Compare(목표기업 상세·공부계획), RecommendedLearning(목표기업·과목 블록), MyPage(이력서 목록·편집). 모바일 탭 전환은 쌓지 않음(replace).
  주의: 이력서 편집 중 뒤로가기는 저장 안 한 내용 확인 필요, 로그아웃/탈퇴 때 스택 정리, 새로고침 시 위치 유지는 선택(URL 해시).
- 사용자 결정 대기.

**수정 내용**
- 없음

## 2026-11-08 15:20 — 브라우저 뒤로가기로 사이트를 나가던 문제 수정(방문 기록 스택)

**질문**
> 일단 만들자

**답변 요약**
- `frontend/src/navHistory.js` 신규: 화면 state가 바뀌면 `history.pushState`로 스냅샷 한 칸 push, 뒤로가기(`popstate`)면 꺼낸 칸대로 각 화면 state 복원.
  화면마다 `useNavLayer(key, value, restore, …)` 한 줄만 붙임 — App(로그인 전 화면), Dashboard(메뉴 화면), 비교분석(공고 상세·공부계획),
  추천학습(목표기업·과목), 마이페이지(이력서 목록·편집). react-router 전면 교체 대신 기존 state 구조 유지(조원 코드 변경 최소).
- 앱 안 "뒤로" 버튼이 바로 아래 칸과 같은 화면으로 가면 push 대신 history.back() → 앱 버튼·브라우저 뒤로가기가 같은 스택.
- 이력서 편집 중 뒤로가기는 확인창(취소하면 다시 쌓아 제자리). 사용자 id로 칸을 구분해 로그아웃 뒤 뒤로가기로 이전 계정 화면이 안 보임.
  새로고침해도 보던 화면 유지(덤). 모바일 탭 전환·모달·경력 수정 펼침은 쌓지 않음.
- 검증: E2E(실제 브라우저, 전용 포트) 새 4개 + 기존 4개 = 8개 통과(`docs/test-results/e2e.txt`). 스택 쌓기를 끄면 새 테스트 3개 실패(로그아웃 테스트는
  원래 통과 — 되돌아갈 기록이 없으니) → 되돌려서 통과. pytest 353, Vitest 86, vite build 성공. 모바일 화면에서의 뒤로가기는 직접 확인 못 함.
- 조원 코드(Compare.jsx, RecommendedLearning.jsx) 한 줄씩 추가 — 공유 필요.

**수정 내용**
- `frontend/src/navHistory.js`(신규), `App.jsx`, `pages/Dashboard.jsx`, `pages/Compare.jsx`, `pages/RecommendedLearning.jsx`, `pages/MyPage.jsx` — useNavLayer 연결
- `tests/e2e/test_back_navigation.py`(신규 4개), `docs/test-results/e2e.txt`
- `CLAUDE.md` — 8번 라우팅 항목, 10번 트러블슈팅에 해결 기록

## 2026-11-08 15:51 — 다음 할 일 정리

**질문**
> 이제 뭐해야하지?

**답변 요약**
- 우선순위 제안: ① 지금까지 작업 커밋·푸시 + 조원 공유 ② 브라우저로 직접 확인(목표 깊이·회원 탈퇴·뒤로가기·공부 계획 화면 등 "미확인" 항목)
  ③ 배포(Vercel) 최신 코드로 동작 확인 + Gemini 키 상태 ④ 채용공고 재크롤링(마감 공고 정리·임베딩 백필) ⑤ 2학기 산출물 빈칸(Docker, 배포 파이프라인, ERD 재작성, 시스템 테스트 수동 M01~M03).
- 검증: 해당 없음(설명만).

**수정 내용**
- 없음

## 2026-11-08 16:18 — 채용공고 최신화(마감 정리 + 새 공고 수집)

**질문**
> 채용공고 최신화 하자

**답변 요약**
- 점검: DB 12,061건(9/23 수집)이 전부 is_closed=false였고 마감일 지난 것만 1,260건. collect_wanted.py는 새 공고만 추가하고 마감 처리는 안 하는 구조였음.
- `Claude Code Files/refresh_wanted.py` 신규: 원티드 진행 중 목록 전체(11,400건)를 끝까지 받아 DB에 있는데 목록에 없는 공고를 마감 처리.
  안전장치 — 목록 요청이 하나라도 실패하면 중단, 마감 후보 무작위 20건을 상세 API로 확인(2건 넘게 진행 중이면 중단 → 실제 0건), 되돌리기용 id 목록 저장
  (`closed_2026-11-08.json`). 공고 행은 안 지움(목표기업·채팅 카드가 가리킴, 검색·추천만 is_closed로 거름).
- 결과: 5,852건 마감 처리. 새 공고 5,191건은 collect_wanted.py로 수집 중(차단 방지 딜레이로 4~5시간 예상, 진행 중).
- 크롤러 수정: 경력 0~0년을 "신입"으로 저장하면 신입 검색 규칙(career like '0%')에서 빠져서 "0년(신입)"으로(기존 데이터엔 0건).
- 남은 일: 수집 끝나면 backfill_jobtech.py → backfill_job_embedding.py(유료 크레딧 소량). 검색 평가(eval/retrieval)·RAGAS 공고 id 문항은 공고가 바뀌어 재실행하면 이전 결과와 비교 불가(저장된 채점은 그대로 유효).

**수정 내용**
- `Claude Code Files/refresh_wanted.py`(신규), `Claude Code Files/closed_2026-11-08.json`(되돌리기용), `Claude Code Files/collect_wanted.py`(신입 표기)
- DB: job 5,852건 is_closed=true, status='close'

## 2026-11-08 17:22 — 채용공고 최신화 후 이전 공고 데이터는 어떻게 되는지

**질문**
> 이전 데이터는 어떻게 됨?

**답변 요약**
- 이전 12,061건은 하나도 지우지 않았다. 원티드 진행 중 목록에 없는 5,852건만 `is_closed=true`·`status='close'`로 표시하고, 나머지 6,209건은 그대로(본문·jobtech·임베딩도 그대로, 내용 재수집은 안 함).
- 마감 공고가 빠지는 곳(코드로 확인): 챗봇 키워드 검색(`chat.py` 551)·벡터 검색 RPC(`match_jobs`, schema 639/691)·추천 공고 후보(`match.py` 304)·공고 검색 API(`core.py` 272). 채용공고 DB 화면은 "마감" 배지로 보임.
- 이미 목표기업·추천학습·공부 계획·채팅 카드로 연결된 공고는 마감돼도 그대로 열림(공고 행이 남아 있어서). 되돌리기 목록: `Claude Code Files/closed_2026-11-08.json`.
- 진행 상황: 새 공고 수집 1,091/5,191건.

**수정 내용**
- 없음

## 2026-11-08 17:34 — 수집 끝나면 알려달라는 요청

**질문**
> 다 수집되면 말좀 해주라

**답변 요약**
- 백그라운드 수집이 끝나면 완료 알림이 오도록 돼 있어서, 알림이 오면 결과(신규 저장 건수)를 확인해 알리고 jobtech 보정 → 임베딩 백필로 이어가기로 함.

**수정 내용**
- 없음

## 2026-11-08 19:28 — 수집 남은 시간 확인

**질문**
> 얼마나 더 기다려?

**답변 요약**
- 16:18 시작 → 19:28 기준 3,214/5,191건(분당 약 17건). 남은 약 1,980건 → 약 2시간, 21시 30분쯤 수집 완료 예상. 이후 jobtech 보정·임베딩 백필 15~20분.

**수정 내용**
- 없음

## 2026-11-08 20:00 — 데이터셋 교체로 동작이 달라질 가능성

**질문**
> 근데 데이터셋 바꾼다고 갑자기 동작 달라질 가능성 있어?

**답변 요약**
- 코드·규칙은 그대로라 기능이 깨질 일은 낮고, 달라지는 건 "어떤 공고가 나오느냐"(검색 결과·추천 공고).
- 주의 1: 수집 직후~백필 전까지 새 공고는 jobtech·임베딩이 비어 있어 비교분석 요구 기술 없음·벡터 검색 미노출 → 백필로 해결. backfill_jobtech.py는 업무·자격·우대 구간만 대조하는 고친 버전인 것 확인.
- 주의 2: 평가 재실행 시 결과가 달라짐. RAGAS job_detail 문항 공고 6개 중 11411만 마감(상세 조회는 마감도 되므로 문항 자체는 동작), 검색 평가(eval/retrieval)는 다시 돌리면 채점 무효.
- 주의 3: VECTOR_MIN_SIMILARITY 0.65·벡터 가중치 2.0은 예전 공고로 맞춘 값 — 공고 성격이 비슷해 크게 달라지진 않을 것으로 보지만 수집 후 몇 개 질문으로 확인 예정.

**수정 내용**
- 없음

## 2026-11-08 20:09 — 공고 교체로 성능 개선이 사라지는지

**질문**
> 아 그러면 지금까지 성능 업그레이드 한거 다 사라짐?

**답변 요약**
- 안 사라짐. 개선은 전부 코드(가중 RRF·검색어 정리·신입/지역 필터·프롬프트·캐시·스트리밍 등)라 새 공고에도 똑같이 적용됨. 이미 측정한 전후 수치도 "그 시점 공고 12,061건 기준" 결과로 유효.
- 데이터에 걸린 것(jobtech 보정, 임베딩)은 새 공고에 백필 스크립트로 같은 방식으로 다시 채우면 됨 — 원래 계획한 다음 단계.
- 달라지는 건 평가를 다시 돌렸을 때의 숫자뿐(공고가 바뀌어서).

**수정 내용**
- 없음

## 2026-11-08 21:35 — (이어서) 채용공고 최신화: 수집 완료 → 요구 기술 보정 → 임베딩

**질문**
> (백그라운드 수집 완료 알림 — "다 수집되면 말좀 해주라"의 후속 작업)

**답변 요약**
- 수집 완료: 신규 5,185건 저장, 6,200건 건너뜀(이미 있음). 2건은 기술 태그 중복으로 저장 실패 로그("ON CONFLICT DO UPDATE ... a second time") — 공고 자체는 들어가 있어 이번 본문 보정으로 기술이 채워짐. 전체 17,248건.
- backfill_jobtech.py: 공고 17,000건 넘자 offset 11000에서 DB 시간 초과(500) → id 순서로 이어 읽기(keyset) + 재시도, jobtech는 정렬 고정(정렬 없는 offset은 행 누락 가능).
- 미리보기에서 이번 수집으로 사전에 새로 들어온 일반 단어("협업"이 새 공고 3,864건 중 1,938건, "문제 해결"·"행동"·"예산"·"세금" 등)가 대량으로 걸림 → 제외 목록에 16개 추가. 예전 공고 414건(10-24 정리 때 비워진 것)은 이제 CPA·PMI·Cadence 등 10건만 붙음.
- 반영: 3,714개 공고에 jobtech 19,362건 추가, 564건은 여전히 빔.
- 임베딩 백필(새 공고 5,187건) 백그라운드 시작 — 이 PC 키가 무료 티어면 하루 1,000건에서 멈출 수 있음.

**수정 내용**
- `Claude Code Files/backfill_jobtech.py` — keyset 페이지 읽기·재시도, jobtech 정렬, 제외 단어 16개 추가
- (추가) 임베딩 백필이 두 번 "GEMINI_API_KEY 없음"으로 멈춤 — `load_dotenv()`가 스크립트 옆 `Claude Code Files/.env`(Supabase 키만 있음)를 먼저 찾아서 루트 `.env`를 안 읽었다. 루트 `.env`도 같이 읽도록 고치고 다시 시작.
  - `Claude Code Files/backfill_job_embedding.py` — 루트 .env 추가 로드
- (추가) 임베딩 960/5,187건에서 무료 티어 하루 한도(1,000건)로 멈춤 — 남은 4,227건은 한도 초기화(11/9 한국 17시 무렵) 뒤 같은 명령을 다시 실행하면 빈 것만 이어서 채움. 그때까지 챗봇 질문 임베딩도 같은 한도라 챗봇은 키워드 검색만.
  - `CLAUDE.md` — 8번에 "채용공고 최신화" 절차·결과 문단 추가

## 2026-11-09 01:09 — 남은 임베딩은 유료 키로 진행하기로

**질문**
> 내일 유료키 받아서 할게

**답변 요약**
- 남은 임베딩 4,227건은 조원 유료 키를 받아 한 번에 채우기로 함(사용자 결정). 루트 .env의 GEMINI_API_KEY를 바꾼 뒤 프로젝트 루트에서 backfill_job_embedding.py --tpm 300000 실행 → 빈 것만 이어서 채움.
- 그 전까지 새 공고 4,227건은 벡터 검색에 안 걸리고 키워드 검색으로만 나옴.

**수정 내용**
- 없음

## 2026-11-09 01:09 — 무료/유료 키 임베딩 성능 차이

**질문**
> 근데 무료버전이랑 유료버전 성능도 차이나나? 임베딩 채우는거?

**답변 요약**
- 결과 품질은 같음 — 같은 모델(gemini-embedding-001)·같은 차원(1024)·같은 입력이면 같은 벡터. 차이는 한도(하루 1,000건·분당 토큰)와 속도뿐이라, 무료로 채운 960건과 유료로 채울 나머지를 섞어 써도 검색에 문제없음.
- 참고: 무료 티어는 구글이 입력 데이터를 서비스 개선에 쓸 수 있다는 약관 차이가 있음(공고는 공개 데이터라 백필엔 무관, 실서비스 챗봇 질문·프로필엔 유료 키가 나음).

**수정 내용**
- 없음

## 2026-11-09 01:11 — 남은 임베딩을 무료 키로 조금씩 채우기로

**질문**
> 음 그럼 그냥 조금씩 조금씩하자 나 빨리 잠들어서 지금 일어난거라 4시간 꺠어있을거 같은데

**답변 요약**
- 무료 키 하루 한도는 미국 태평양 자정 = 한국 17시에 초기화 — 어제 21시대 실행분이 아직 같은 날로 잡혀 있어서 지금(01:11)~17시 전엔 1건도 못 채움(돌려도 바로 한도 안내 후 종료). 4시간 안에 할 수 있는 건 없음.
- 제안: 매일 17시 10분에 `--limit 900`(챗봇 질문용 100건 남김)으로 자동 실행하는 Windows 작업 스케줄러 등록 — 시스템 설정 변경이라 사용자 확인 후 진행. 남은 4,227건 → 약 5일.

**수정 내용**
- 없음

## 2026-11-09 01:18 — 임베딩은 결국 유료 키로

**질문**
> 아 오케이 그럼 유료키 받아서함

**답변 요약**
- 무료 키로 나눠 하는 안·작업 스케줄러 등록은 하지 않고, 조원 유료 키를 받으면 한 번에 채우기로 확정. 절차는 01:0x 항목과 같음(루트 .env 키 교체 → 루트에서 --tpm 300000 실행).

**수정 내용**
- 없음

## 2026-11-09 01:28 — 공고가 5,000개뿐인지 확인

**질문**
> 야 근데 공고가 5000개밖에 없어? 전에 할때는 13000개는 됐는데

**답변 요약**
- 5,000개는 "새로 추가된" 수. DB 실제 조회: 전체 17,248 / 진행 중 11,396 / 마감 5,852. 예전 12,061건은 9/23 한 번 수집 후 마감 처리를 안 해서 이미 내려간 공고까지 전부 진행 중으로 잡혀 있던 숫자.
- 원티드에 지금 올라와 있는 공고 자체가 약 11,400건이라 진행 중 11,396건과 맞음. 진행 중 중 임베딩 있는 것 7,169건(나머지 4,227건이 유료 키로 채울 대상).

**수정 내용**
- 없음

## 2026-11-09 01:30 — 공고 총개수 + 전시회(11/18) 전 마감 공고 규모 확인

**질문**
> 그니까 총 몇개인거야? 안지난거랑 지난거 합치면
> 그리고 18일에 전시회라 얼마 안남은 채용공고는 쳐내고 싶은데 그거까지 해서 한번 얼마나 되나 봐봐

**답변 요약**
- 총 17,248건(진행 중 11,396 + 마감 5,852).
- 진행 중 공고 마감일 분포: 마감일 없음(상시) 9,989 / 11/18까지 마감 553(그중 이미 지난 날짜 314) / 11/24까지 693 / 11/29까지 798.
- 이미 지난 314건은 원티드 목록엔 아직 있는 공고 — 예전 수집분이라 마감일이 연장됐는데 DB 값이 옛날 그대로일 가능성. 전시회 기준(11/18까지 마감) 553건을 쳐내면 10,843건. 반영은 사용자 확인 후.

**수정 내용**
- 없음

## 2026-11-09 20:05 — 유료 키로 남은 임베딩 채우기

**질문**
> (사용자가 조원 유료 Gemini API 키를 채팅에 붙여 넣음 — 키 값은 기록하지 않음)

**답변 요약**
- 키를 .env에 저장하지 않고 이번 실행의 환경 변수로만 넘겨 backfill_job_embedding.py --tpm 300000 실행(이 PC의 무료 키는 그대로). load_dotenv는 이미 있는 환경 변수를 덮지 않아서 넘긴 키가 쓰임.
- 키가 대화 기록에 남았으니 백필이 끝나면 조원에게 키 재발급(교체)을 권장.

**수정 내용**
- 없음
- (추가) 백필 완료: 4,227/4,227건, 407초. DB 확인 — 임베딩 빈 공고 0건, 진행 중 11,396건 전부 임베딩 있음. 실제 챗봇 벡터 검색은 이 PC 무료 키 한도(17시 초기화) 때문에 아직 못 돌려 봄.
  - `CLAUDE.md` — 채용공고 최신화 문단의 임베딩 상태 갱신

## 2026-11-09 21:02 — 채용공고 최신화 후 동작 점검

**질문**
> 야 동작에 문제 없는지 확인해봐

**답변 요약**
- 단위 353 통과, 실제 DB 통합 34 통과.
- 실제 검색 5개(네트워크 신입·게임 클라이언트·백엔드 서울/경기·제목 없는 벡터 질의·서울 신입 DBA, 유료 키로 임베딩): 마감 공고 0건, 신입 조건 위반 0건, 새 공고가 섞여 나옴. 새 공고 5,186건 career/title/url/company/description 빈 값·"None" 0건, 진행 중 jobtech 96.7%.
- 시스템 테스트(실제 AI) 첫 실행 9개 실패 → 원인 2개 다 테스트 쪽: ① S11 카드 "가운데" 클릭이 이번 공고에선 원티드 링크 줄에 걸려 새 창으로만 열림(기록 달아 보니 화면 이동·오류 0) → 제목 클릭으로 수정(뒤 S12~S20은 줄줄이 실패) ② S22 로그아웃 후 새로고침하면 로그인 화면에 머묾(navHistory로 "새로고침해도 보던 화면 유지"가 된 뒤 정상) → 기대값 수정. 중간 한 번은 AI 응답이 느려 S11이 180초 초과한 회차도 있었음(바로 다시 돌리면 6초).
- 재현용 E2E `test_chat_card_compare.py` 3개 추가(채팅 카드 → 비교분석, 다른 화면 → 로고 홈 → 카드, 이력서 만든 뒤 → 카드).
- 최종: 시스템 22/22(1분 15초), E2E 11/11. 시스템 테스트·검색 확인은 조원 유료 키를 실행 환경 변수로만 넘겨 돌림(키 기록 안 함).

**수정 내용**
- `tests/system/test_system.py` — S11 카드 제목 클릭, S22 새로고침 후 로그인 화면 기대
- `tests/e2e/test_chat_card_compare.py` — 새 E2E 3개
- `docs/test-results/system.txt`, `docs/test-results/e2e.txt` — 다시 저장
- `CLAUDE.md` — 최신화 후 점검 결과

## 2026-11-09 21:05 — 커밋·푸시

**질문**
> 일단 커밋 고고

**답변 요약**
- 40a9baa(main 푸시): 회원 탈퇴·navHistory 뒤로가기·dev_all.py·채용공고 최신화 스크립트·크롤러 신입 표기·테스트(탈퇴/뒤로가기/카드→비교분석 E2E, 시스템 테스트 수정)·결과 파일·문서. 26개 파일.
- 커밋 전 스테이징 내용에서 API 키·토큰 패턴 검사 — 0건.
- 제외: Capstone-Project/, c63_fetch.json, search_out.json, .vscode/settings.json(작업과 무관한 로컬 파일).
- 조원(정민수) pull 필요 — Compare.jsx·RecommendedLearning.jsx 등 조원 코드도 바뀜.

**수정 내용**
- 없음(커밋만)

## 2026-11-09 21:24 — 전시회 전 마감 임박 공고 마감 처리

**질문**
> 마감처리 할건데 어떻게 하지?

**답변 요약**
- 기준: 진행 중이면서 마감일이 11/18 이전(< 2026-11-19)인 공고 553건(그중 314건은 마감일이 이미 지남). 마감일 없는 상시 채용은 대상 아님.
- 지우지 않고 is_closed=true만 — 목표기업·채팅 카드가 가리킬 수 있어서. status는 그대로 둬서 원티드에서 실제로 내려간 공고(status='close')와 구분. 되돌리기 목록 저장.
- 결과: 진행 중 11,396 → 10,843, 마감 6,405. 마감 공고는 챗봇·벡터 검색·추천 공고·공고 검색 API에서 빠짐(코드로 확인한 필터 그대로).

**수정 내용**
- `Claude Code Files/close_due_jobs.py` — 새 스크립트(미리보기 / --apply / --restore)
- `Claude Code Files/close_due_2026-11-19.json` — 되돌리기 목록
- `CLAUDE.md` — 채용공고 최신화 문단에 추가

## 2026-11-09 21:26 — 원래 총 공고 수 확인

**질문**
> 엥 원래 총 공고 수 15000개 정도 아니였음?

**답변 요약**
- 기록상 9/23 첫 수집은 12,061건(CLAUDE.md·db-audit 기준). 15,000건이었던 적은 없음.
- 지금 DB 전체 17,248 = 예전 12,061 + 이번 신규 5,185(+2). 그중 진행 중 10,843(원티드에서 내려간 5,852 + 전시회 대비 553 마감 처리).

**수정 내용**
- 없음

## 2026-11-10 20:31 — 마감 처리 스크립트 커밋

**질문**
> 커밋고고

**답변 요약**
- close_due_jobs.py·되돌리기 목록(close_due_2026-11-19.json)·CLAUDE.md·DEVLOG 커밋 후 main 푸시. 로컬 전용 파일(Capstone-Project/, c63_fetch.json, search_out.json, .vscode/settings.json)은 제외. 키·토큰 패턴 검사 0건.

**수정 내용**
- 없음(커밋만)

## 2026-11-10 20:34 — 남은 할 일 정리

**질문**
> 이제 뭐해야하지? 그냥 이대로 끝인가?

**답변 요약**
- 전시회(11/18) 전: ① 배포 사이트(Vercel)에 최신 코드가 실제로 동작하는지 확인(최신 코드로 배포 확인 안 됨 — 탈퇴 API·뒤로가기·마감 처리) ② Vercel의 Gemini 키가 무료/유료인지·한도 ③ Supabase 일시정지 여부 ④ 화면으로 아직 직접 눌러 보지 않은 것(깊이 선택·탈퇴·모바일 뒤로가기) ⑤ 조원 유료 키 재발급(대화에 노출) ⑥ 시연 시나리오 리허설.
- 학교 2학기 산출물 갭: Docker(Dockerfile/compose 없음), CD 파이프라인(배포 자동화), ERD 이미지 최신화, 시스템 테스트 수동 항목 M01~M03(회원가입·비밀번호 찾기/변경), 버그 리포트 문서 형식.
- 우선순위 추천: 전시회 준비(배포 확인) → 산출물 갭.

**수정 내용**
- 없음

## 2026-11-10 20:35 — 유료 키 재발급이 왜 필요한지

**질문**
> 딴건 알겠는데 5번은 뭐임?

**답변 요약**
- 조원 유료 Gemini 키를 채팅에 붙여 넣어서 대화 기록(이 PC의 Claude Code 대화 파일)에 남음. 저장소·스크래치 파일엔 없음(검색 0건). 유출되면 남이 그 키로 조원 선불 크레딧을 쓸 수 있어서, AI Studio에서 그 키를 삭제하고 새로 만들기를 권장. 그 키를 Vercel에도 쓰고 있다면 Vercel 환경 변수도 새 키로 바꿔야 함. 위험도는 낮은 편(기록이 이 PC와 서비스 안에만 있음)이라 필수는 아니고 권장.

**수정 내용**
- 없음

## 2026-11-10 20:39 — 제작 관련 남은 일 여부

**질문**
> 일단 그럼 제작 관련은 아무것도 이제 할게 없네

**답변 요약**
- 새 기능 개발은 필수로 남은 것 없음. 다만 "만드는 일"로 남은 건: Docker 파일(산출물), 배포 사이트 최신 코드 동작 확인(안 되면 수정 필요), 브라우저로 직접 안 눌러 본 기능 확인. 최종 제출 전 Gemini preview 모델(gemini-3.1-flash-lite)의 정식 버전 여부 확인(CLAUDE.md 2번에 적힌 항목).

**수정 내용**
- 없음

## 2026-11-10 20:39 — Docker 설명

**질문**
> Docker가 뭐야?

**답변 요약**
- 개념 설명: 프로그램 + 실행에 필요한 환경(Python 버전, 라이브러리, 설정)을 "컨테이너"로 통째로 포장해 어느 컴퓨터에서든 같은 명령 하나로 똑같이 실행하게 해 주는 도구. 우리 프로젝트에선 PC마다 py310/z310 환경을 따로 맞추고 Application Control로 패키지가 막히던 문제가 이 종류. 배포는 Vercel이 대신 해서 서비스 자체엔 필수 아님 — 학교 산출물(개발환경 구축) 항목이라 필요. 만들면 Dockerfile(서버별 포장 방법) + docker-compose.yml(서버 6개 한 번에) 정도.

**수정 내용**
- 없음

## 2026-11-10 20:43 — Docker 보류, 전시회 준비 시작

**질문**
> 일단 냅두고 전시회 준비할까?

**답변 요약**
- Docker는 보류(산출물이라 나중에). 전시회 준비부터 — 첫 단계로 배포 사이트 확인이 필요한데 저장소·문서에 Vercel 주소가 없고(GitHub 저장소는 비공개라 API로도 못 찾음) 사용자에게 주소 요청.

**수정 내용**
- 없음

## 2026-11-10 20:51 — 졸업작품 전시회 안내 확인

**질문**
> 이거 주던데 (졸업작품전시회설명.pdf 첨부 — 11/18~19 10~17시, 60x90 보드에 PPT 8장 A4 인쇄·첫 장 제목, 교수님 수시 방문 평가, 데모 없으면 미완성 판정·12월 재평가, 평가 못 받으면 졸업 불가)

**답변 요약**
- 할 일 두 갈래로 정리: ① 보드용 PPT 8장(구성안 제안) ② 이틀 내내 언제든 돌아가는 데모(유료 Gemini 키, Supabase 켜짐 확인, 전시장 인터넷 대안=휴대폰 핫스팟, 데이터 미리 채운 데모 계정, 장애 대비 녹화 영상, 데모 순서 3~5분).
- 데모 방식(배포 사이트 vs 노트북 로컬)과 PPT 작업 여부를 사용자에게 물음.

**수정 내용**
- 없음 (메모리에 전시회 일정·요건 저장)

## 2026-11-10 20:55 — 보드 구성 다시 제안

**질문**
> 엥? 보드에 저런걸 넣어?

**답변 요약**
- 처음 제안이 발표 슬라이드처럼 숫자·기술 위주라 보드(포스터, 지나가며 보는 용도)와 안 맞음을 인정. 보드는 화면 캡처·그림 위주, 장당 한 메시지, 글은 짧게. 화면 위주 구성안으로 다시 제안하고 사용자가 생각한 방향을 물음.

**수정 내용**
- 없음

## 2026-11-10 20:59 — 보드 크기

**질문**
> 보드 사이즈 몇임?

**답변 요약**
- 안내문 기준 60x90cm. A4(21x29.7cm) 8장 배치 계산: 보드를 세로로 세우면 가로 A4 2열x4행 = 59.4x84cm로 딱 맞음(위아래 6cm 여유). PPT 기본(가로 슬라이드)과 맞음. 보드를 가로로 쓰면 세로 A4 4열x2행(84x59.4cm)이라 슬라이드를 세로로 만들어야 함 — 조교에게 보드 방향 확인 권장.

**수정 내용**
- 없음

## 2026-11-10 21:06 — 보드 맨 위 제목 띠 + 8장 배치

**질문**
> 근데 제목은 맨위에 붙이고 밑에 8장 구성할건데

**답변 요약**
- 공간 계산: 가로 A4 2x4 = 84cm라 90cm 보드에 제목 띠는 6cm뿐(얇음). 대안: 슬라이드를 90%로 줄여 인쇄(2x4가 약 53.5x75.6cm → 제목 띠 약 12cm). 안내문상 8장 중 첫 장에 제목이 있어야 하므로 제목 띠와 별개로 1번 슬라이드에도 제목 유지 권장.

**수정 내용**
- 없음

## 2026-11-10 21:10 — A4 8장 대신 큰 포스터 한 장

**질문**
> a4 8장 붙이는것보다 그냥 한장으로 구성 끝낼건데

**답변 요약**
- 안내문은 "PPT 8장을 A4로 인쇄해 붙인다, 첫 장에 제목"이라 한 장 포스터는 규정과 다름 — 조교/지도교수 확인 권장(감점·재작업 위험). 한 장으로 가더라도 안쪽을 8칸(제목 + 7구역 또는 제목 띠 + 8칸)으로 나눠 규정 취지를 살리면 안전.
- 인쇄: A1(59.4x84.1cm)이 보드(60x90)에 거의 딱 맞음 — 인쇄소 대형 출력, PPT 사용자 지정 크기 59.4x84.1cm 세로로 제작.

**수정 내용**
- 없음

## 2026-11-10 21:11 — 포스터 예시(번호 붙은 구역형) 보고 구성 맞추기

**질문**
> 보통 이렇게 하지 않음? (예시 사진 첨부 — "기상청 일기예보의 정확도" 포스터: 맨 위 큰 제목, 아래 01 탐구동기·02 탐구목적·03 선행 연구 고찰·04 탐구절차 및 방법·05 탐구결과(표·그래프)·06 결론·07 활용법 구역)

**답변 요약**
- 맞음 — 한 장 포스터에 번호 붙은 구역형이 흔한 방식. 우리 작품에 맞춘 8구역 구성 제안(개발 동기·목표·차별점·시스템 구조·핵심 기능 화면·데이터/AI·성과·기대효과), 화면 캡처가 들어가는 05가 가장 크게. 구역 8개로 맞추면 "8장" 규정 취지도 살림. 그래도 조교 확인은 한 번 권장.

**수정 내용**
- 없음

## 2026-11-10 21:17 — 전시회 포스터 시안

**질문**
> 아니 일단 대충 어떻게 될지 포스터 예상 그림좀 그려줄수있나? 나중에도 이 그림 수정하도록 만들수있음?

**답변 요약**
- claude.ai 디자인 캔버스(비공개 Artifact "Future Drive 전시회 포스터")로 A1 비율 세로 포스터 시안 1장 제작: 맨 위 제목 띠 + 01 개발 동기·02 목표·03 차별점 표·04 시스템 구조 그림·05 핵심 기능(화면 캡처 자리 4칸, 가장 크게)·06 데이터와 AI·07 결과 숫자 4개·08 기대 효과. 화면 캡처는 아직 빈칸(점선 자리).
- 결과 숫자는 기록된 실제 값만: 검색 정확도 74.7→88.0%, 비교분석 다시 열기 6.02→0.27초, 테스트 420개(단위 353+통합 34+E2E 11+시스템 22), 학습 계획 기준표 2.95→4.32(Claude 채점이라 표기 주의).
- 수정: 캔버스에서 직접 글자 고치기·Tweaks로 색 바꾸기 가능, 말로 요청하면 같은 링크에 다시 반영. 최종 인쇄는 PDF 내보내기 또는 PPT로 옮기기.

**수정 내용**
- 없음 (저장소 밖 claude.ai 아티팩트)

## 2026-11-10 21:28 — 포스터 아래쪽 넘침 수정

**질문**
> 보면 화면 살짝 나오는데 저건 실제 삐져나오는거야? 아니면 그냥 사이트에 저 맞는 사이즈가 없어서 저렇게한거야?

**답변 요약**
- 높이 계산상 실제 넘침(내용 약 1,696px > 포스터 1,682px) — 맨 아래 08 띠가 살짝 잘림. 화면 캡처 칸 300→250px, 바깥 여백·간격 축소, 남는 공간은 구역 사이에 고르게 분배(space-between). 계산상 약 70px 여유. 실제 화면은 직접 렌더링해 확인하지 못함 — 사용자 확인 요청.

**수정 내용**
- 없음 (claude.ai 포스터 아티팩트만 수정)

## 2026-11-10 21:52 — 포스터에 시스템 구조를 넣는 이유

**질문**
> 시스템 구조는 왜 설명해 근데?

**답변 요약**
- 평가자가 소프트웨어 전공 교수라 "화면만 만든 게 아니라 어떻게 만들었는지(서버·DB·AI 연결)"를 보는 경우가 많아 캡스톤 포스터에 흔히 넣는 구역이라는 이유. 다만 관람객(저학년)에겐 덜 중요하니 빼거나 06(데이터와 AI)에 합치고 그 자리를 "사용 흐름" 등으로 바꾸는 선택지 제시 — 사용자 결정 대기.

**수정 내용**
- 없음

## 2026-11-10 21:53 — 포스터 대상: 교수 vs 모든 사람

**질문**
> 이거 포커싱을 근데 교수한테 맞춰야하냐 아니면 모든 사람에게 상품 설명하듯이 해야하냐

**답변 요약**
- 추천: 겉모습은 상품 설명(누구나 5초에 이해 — 위·가운데 큰 영역), 교수용 기술 내용은 작게·아래로. 이유: 점수는 교수가 주지만 교수는 학생 설명+데모를 직접 듣고 보드는 설명을 돕는 그림 역할이고, 이틀 내내 보드를 보는 건 대부분 일반 관람객. 기술 깊이는 말과 데모로 보여주면 됨. 이 방향으로 포스터 재배치 제안.

**수정 내용**
- 없음

## 2026-11-10 22:04 — 전시회 준비 내용 저장

**질문**
> 일단 지금까지 한거 저장하자

**답변 요약**
- 포스터는 claude.ai 캔버스에 이미 자동 저장(버전 3). 그와 별도로 저장소에 사본과 정리 문서를 남김: docs/exhibition/README.md(안내문 요약·결정 사항·포스터 숫자 근거·남은 일 체크리스트), docs/exhibition/poster/(poster.dc.html, canvas.json). 메모리에도 결정 사항 기록. 커밋·푸시.

**수정 내용**
- `docs/exhibition/README.md` — 새 문서
- `docs/exhibition/poster/poster.dc.html`, `docs/exhibition/poster/canvas.json` — 포스터 시안 사본

## 2026-11-12 10:06 — 논문을 적용한 부분 정리

**질문**
> 이 프로젝트 폴더에서 논문을 적용한 부분이 뭐야?

**답변 요약**
- `docs/research/관련연구_및_평가설계.md`와 코드 주석(`chat.py`, `roadmap.py`, `eval/`)을 찾아 정리: ① 챗봇 공고 검색의 RRF 합치기(Cormack 2009, k=60) + 가중 RRF(Bruch 2023) ② 평가 방법(NDCG — Järvelin & Kekäläinen 2002, RAGAS — Es 2024, LLM 채점자 — Zheng 2023, kappa) ③ 추천학습 "과제 중심 단계형 학습 계획"(GenMentor·PlanGlow·PathBuilder·Abu-Rasheed·Frej, 선수 관계 성질 — Liang 2015) ④ 목표 깊이 선택(GenMentor·PlanGlow 목표 명료화).
- 그 외 설명 가능한 추천·SkillSpan·채용 추천 서베이 등은 코드 적용이 아니라 이미 만든 설계의 근거로만 인용. 최소 시간·기술 계층 등은 문서에 "논문 근거 아님(경험값)"으로 구분돼 있음.
- 검증: 문서·코드 읽기만 함(실행 없음).

## 2026-11-12 10:10 — 공고 적합도 평가 xlsx 파일 찾기

**질문**
> 공고 적합도 평가 방법 파일이 여기 있어?
> xlsx파일이래

**답변 요약**
- 저장소 전체와 git 기록(모든 브랜치), 바탕화면·다운로드·문서 폴더에서 .xlsx/.xls를 찾았지만 없음. 비슷한 것은 공고 검색 채점용 CSV(eval/retrieval/labels/ — 엑셀로 열어 채점하던 파일, 사람 채점본 human_현중.csv)와 채점 기준·결과(eval/retrieval/README.md, score.md).
- 추천 공고(match.py) 적합도 평가(가상 프로필 20개)는 docs/research 2-1에 계획만 있고 파일은 아직 없음. 조원이 따로 만든 xlsx일 수 있어 받아야 함.
- 검증: 파일 검색만 함.
- (추가) 사용자 정정 "csv 파일이래" → 있음: eval/retrieval/labels/ 의 CSV 6개(template.csv 채점 시트 274줄, claude.csv Claude 전체 채점, human_sample.csv 사람 확인용 무작위 50줄, human_현중.csv 김현중 채점본, to_label_variants.csv·claude_variants.csv 개선안 비교용). 채점 기준은 eval/retrieval/README.md "채점 기준" 절, 계산은 score.py → score.md.

**질문(추가)**
> csv 파일이래

**수정 내용**
- 없음

## 2026-11-12 20:30 — 로그인 화면 디자인 개편

**질문**
> 이거 로그인창이 살짝 구식 느낌이라, 조금 세련되게 바꿀 수 있을까?

**답변 요약**
- 구식으로 보이던 원인: 넓은 크림색 카드(650×720)에 내용이 듬성듬성, 라벨 없는 회색 입력칸, 96px 원형 화살표 버튼, 링크 두 개가 아래에 따로 떨어져 있음.
- 바꾼 것: 시작 화면 사진 위 반투명 유리 카드(420px, 배경 흐림), "FD" 로고 + Future Drive, 제목 "다시 오신 걸 환영해요", 라벨·아이콘(메일/자물쇠) 붙은 입력칸(포커스 시 청록 테두리·자동완성 배경 정리), "비밀번호 찾기"는 비밀번호 라벨 옆, 글자 있는 가로 "로그인 →" 버튼(대시보드 메뉴와 같은 청록, 로딩 중 회전 표시), 오류는 빨간 안내 상자, 아래 "아직 계정이 없으신가요? 회원가입". 다크 모드·모바일(입력칸 16px로 iOS 확대 방지) 대응.
- 예전 Login.css의 .field/.links/.submit-button이 회원가입 화면에도 섞여 적용되고 있어서 로그인 클래스를 전부 login-로 분리하고, 회원가입이 받아쓰던 .links 값은 Signup.css로 옮겨 회원가입 화면 모양은 그대로 둠. 그래서 회원가입·비밀번호 찾기 화면은 아직 예전 디자인.
- 테스트(E2E·시스템)가 쓰는 입력칸 안내 문구("이메일"/"비밀번호" 포함), "로그인" 버튼 이름, .form-error는 유지.
- 검증: vite build 성공. 화면 확인을 위해 z310 환경에 Playwright·Chromium 설치(tests/requirements-e2e.txt) 후, 빌드한 화면을 띄워 데스크톱·오류 표시·다크 모드·모바일(390px)·회원가입 화면 스크린샷 확인 — 의도대로 나오고 회원가입은 예전 그대로. 실제 로그인 성공(계정 입력)은 이번에 해 보지 않음.

**수정 내용**
- `frontend/src/pages/Login.jsx` — 새 구조(로고·라벨·아이콘·가로 버튼·오류 상자·회원가입 안내), useFitScale 제거
- `frontend/src/pages/Login.css` — 전면 교체(login- 접두사, 유리 카드, 다크·모바일)
- `frontend/src/pages/Signup.css` — 로그인 CSS에서 받아쓰던 .links 값 옮김(모양 변화 없음)
- `frontend/src/components/icons.jsx` — MailIcon, LockIcon 추가
- `CLAUDE.md` — 8번에 로그인 화면 개편, 두 번째 PC에 Playwright 설치 기록

## 2026-11-12 20:39 — 로컬 서버 실행 방법 안내

**질문**
> 이거 서버 실행이랑 다 어떻게 해?

**답변 요약**
- `dev-start.ps1`(기본은 `dev_all.py`로 창 하나에 서버 6개: chat 8000·roadmap 8001·pdf 8002·match 8003·core 8004·vite 5173, Ctrl+C로 전부 종료) 사용법을 이 PC 기준으로 안내.
- 이 PC 상태 확인(읽기만): 실행 정책 RemoteSigned, `frontend/node_modules` 있음, node v26, z310 Python 있음, `.env`·`frontend/.env`에 필요한 키 이름 다 있음(값은 안 봄). 이 터미널에선 `conda` 명령이 안 잡혀서 `FD_PYTHON`으로 z310 경로를 지정하는 방법을 안내.
- 검증: 서버를 실제로 띄워 보지는 않음.

## 2026-11-12 20:43 — 메인 화면·전체 페이지 디자인 개편 방법 상담

**질문**
> 메인 화면도 세련되게 바꾸려면 어떻게 해야할까, 모든 페이지

(직전 요청 ".\\dev-start.ps1"은 서버를 띄우려다 사용자가 중단 — 서버는 안 띄움)

**답변 요약**
- 현재 모습 확인: E2E 방식(빌드한 화면 + core.py, 임시 계정에 예시 스펙·프로젝트·목표기업·할 일을 넣고 끝나면 삭제)으로 메인·메뉴·마이페이지·경력 수정·비교분석·추천학습·캘린더·체크리스트·채용공고 DB·모바일 스크린샷.
- 진단: 강조색이 4가지(라벤더 버튼·청록 메뉴·파란 챗봇 버튼·빨간 시작 버튼)로 기준이 없음, 가운데 크림색 패널이 흰 양쪽 패널과 따로 놂, "WELCOME"/"MYPAGE" 같은 영문 대문자 제목과 페이지마다 다른 제목 형식, 이모지 아이콘 + 검은 세로 막대 소제목, 점선 빈 상자 반복, 왼쪽 위 큰 빈 원(이 PC엔 `frontend/public`이 없어 `logo.png`·`avatar.png`가 404 — 다른 PC엔 있는지 확인 필요), 메인 화면에 채팅이 있는데도 떠 있는 챗봇 버튼.
- 규모: CSS 20개 파일 약 5,000줄, 직접 박힌 색 126곳. 제안: ① 색·글자·모서리·그림자 기준값(index.css 변수)부터 정리 — 대부분 페이지가 변수를 써서 한 번에 바뀜 ② 버튼·입력칸·카드·소제목·빈 상태 공통 모양 ③ 메인 틀(왼쪽 메뉴·오른쪽 요약·채팅 첫 화면) ④ 페이지별 다듬기 + 회원가입·비밀번호 찾기를 로그인과 맞춤 ⑤ 매 단계 데스크톱·다크·모바일 스크린샷 전후 비교 + E2E/시스템 테스트(클래스 이름은 유지). 방향(로그인 화면의 청록 기준으로 통일할지)을 사용자에게 확인 요청.
- 검증: 코드 수정 없음, 스크린샷만.

**수정 내용**
- 없음

## 2026-11-12 21:20 — 포스터 04 시스템 구조·06 데이터와 AI 필요성

**질문**
> 근데 전시회에서 4 시스템 구조와 6 데이터와 AI 이 두개 필요할까?

**답변 요약**
- 둘 다 따로 둘 필요는 없음 — 관람객에겐 덜 중요하고 교수님 질문은 말·데모로 답하면 됨. 다만 "직접 수집한 공고 1.7만 건 + AI로 분석"은 작품의 차별점이라 완전히 빼기보단 둘을 하나의 작은 구역("이렇게 만들었어요")으로 합치는 것을 추천. 남는 자리는 "이렇게 써요(사용 흐름 3단계)" 또는 화면 캡처 확대. 사용자 결정 대기, 포스터 수정 안 함.

**수정 내용**
- 없음

## 2026-11-12 21:28 — 포스터 B안 추가

**질문**
> ㅇㅇ (포스터 B안 만들어 비교하자는 제안에 동의)

**답변 요약**
- 같은 캔버스에 A안(처음 시안) 옆으로 B안 추가: 04를 "이렇게 써요"(스펙 등록 → 공고 고르기 → 부족한 점·학습 계획 받기 3단계)로 바꾸고, 기존 04 시스템 구조와 06 데이터와 AI를 06 "이렇게 만들었어요"(작은 구조 한 줄 + 공고 17,248건·키워드+벡터 검색 한 문장)로 합침. 나머지 구역은 A안과 같음. A안은 그대로 둠.
- 캔버스 버전이 4를 건너뛰어 5가 됨 — 그 사이 캔버스에서 직접 고친 내용이 있었을 수 있음(A안 파일은 이번에 안 보내서 그대로 유지).

**수정 내용**
- 없음 (claude.ai 포스터 아티팩트만)

## 2026-11-12 21:32 — 포스터 B안에서 "이렇게 써요" 삭제

**질문**
> 4 이렇게 써요가 뭔가 5번이 있는데 굳이 있을 필요성을 못느끼겠어

**답변 요약**
- 핵심 기능 화면 캡처(①→④)가 이미 사용 흐름이라 겹침에 동의. B안에서 "이렇게 써요" 삭제, 01·02를 왼쪽에 위아래로 줄여 쌓고 03 차별점 표를 오른쪽에 둬서 한 줄을 없앰 → 남은 높이로 화면 캡처 칸 250→420px. 번호 다시 매김(01 동기·02 목표·03 차별점·04 핵심 기능·05 이렇게 만들었어요·06 결과·07 기대 효과, 7구역). 높이는 계산으로만 맞춤(렌더링 확인 못 함).

**수정 내용**
- 없음 (claude.ai 포스터 아티팩트 B안만)

## 2026-11-12 21:32 — 메인 화면·전체 디자인 개편 1차

**질문**
> 한번 해줘

(직전 상담 "메인 화면도 세련되게 바꾸려면 어떻게 해야할까, 모든 페이지"에서 제안한 방향 — 청록 하나 + 흰색·연회색 바탕, 로고는 "FD" — 으로 진행)

**답변 요약**
- 1단계 기준값: `index.css` 변수 값만 바꿔 전체 분위기를 통일 — 강조색 청록 하나(라벤더 `--accent` 자리 → 옅은 청록, `--accent-check` → 진한 청록), 가운데 크림색 패널 → 흰색, 글자·테두리·그림자 정리, `--brand`·`--brand-soft`·`--focus-ring`·`--danger`·`--radius-*` 추가. 변수 이름은 그대로라 다른 화면 CSS를 안 고쳐도 따라옴. 다크 모드 값도 같이.
- 메인 틀: "FD" 로고, 메뉴 선 아이콘(새 `components/uiIcons.jsx`) + 펼침은 옅은 청록 면, "MENU"→"메뉴", 아래 버튼 3개는 구분선 아래 목록, 채팅 첫 화면 제목·추천 질문 3개(누르면 입력칸에만 채움), 입력칸+보내기 버튼을 테두리 상자 하나로, 말풍선 그림자 제거, 오른쪽 요약 소제목 이모지 → 청록 아이콘, 빈 상태 점선 → 옅은 면, 프로필 사진 없으면 이름 첫 글자, 날짜 없는 프로젝트의 "? — 진행중" 숨김, 양쪽 패널 폭 축소(가운데 넓힘).
- 챗봇 버튼: 눌러도 아무 동작이 없었고 채팅 화면에서도 떠 있었음 → 채팅 화면 밖에서만 보이고 누르면 채팅으로, 색 청록.
- 마이페이지: "MYPAGE" → "마이페이지"(경력 수정 화면도), 회색 줄 → 테두리 카드, 업로드 버튼 테두리.
- 테스트가 이모지 소제목("🎯 목표 기업", "🛠️ 내 스펙", "📋 오늘 할 학습")으로 찾던 부분을 글자만으로 바꿈. 클래스 이름은 유지.
- 검증: `vite build` 성공, Vitest 86 passed, E2E 11 passed(실제 DB·브라우저). 임시 계정에 예시 데이터를 넣고 메인(라이트·다크)·메뉴 펼침·마이페이지·경력 수정·비교분석·추천학습·캘린더·체크리스트·채용공고 DB·모바일 전후 스크린샷 비교(계정 삭제). 시스템 테스트(실제 AI)는 안 돌림, 채팅 대화가 쌓인 화면·하위 상세 화면(이력서·추천학습 상세·캘린더 하루 보기)은 직접 보지 못함.
- 남은 것: 회원가입·비밀번호 찾기를 로그인과 맞추기, 하위 화면 세부, 페이지 CSS에 직접 박힌 색 정리.

**수정 내용**
- `frontend/src/index.css` — 기준값(라이트·다크)
- `frontend/src/components/uiIcons.jsx` — 새 선 아이콘 모음
- `frontend/src/pages/Dashboard.jsx` / `Dashboard.css` — 로고·메뉴·채팅 첫 화면·입력칸·오른쪽 요약·하단 버튼·모바일 헤더
- `frontend/src/components/ChatbotButton.css` — 청록
- `frontend/src/pages/TodayChecklist.jsx` — 사이드바 소제목 아이콘
- `frontend/src/pages/MyPage.jsx` / `MyPage.css` / `SpecPool.jsx` — 제목·줄 카드·사진 기본·업로드 버튼
- `tests/e2e/test_flows.py`, `tests/system/test_system.py` — 이모지 빠진 소제목으로 찾기
- `CLAUDE.md` — 8번에 개편 기록

## 2026-11-12 21:33 — 포스터 구역이 7개라 8장 규정과 안 맞음

**질문**
> 그럼 8장이 아닌데?

**답변 요약**
- 맞음 — B안은 7구역. 한 장 포스터 자체가 이미 "A4 8장" 형식과 달라 구역 수가 규정을 만족시키진 않지만, 8칸으로 맞춰 두면 조교/교수가 물어도 "8장 분량"이라 말할 수 있음. 8번째 후보 제시: 팀 역할 분담 / 향후 발전 방향 / 어려웠던 점·해결(트러블슈팅) / QR 코드(데모·시연 영상). 사용자 선택 대기.
**수정 내용**
- 없음

## 2026-11-12 21:36 — 포스터에 근거 논문을 기능 설명으로 넣기

**질문**
> 약간 어떤 논문을 참조하여 만들었는지를 나타내어 공신력을 주고 싶은데
> 각주마냥 달자는게 아니라 챗봇에는 해당 논문의 이 기술을 적용하여~ 이런식으로

**답변 요약**
- docs/research/관련연구_및_평가설계.md에서 실제 적용·원문 확인한 논문만 골라 B안에 05 "연구를 바탕으로 만들었어요" 구역 추가(구역 8개가 됨): 챗봇 검색 = RRF(Cormack 외 SIGIR 2009) + 평가 NDCG(Järvelin & Kekäläinen 2002)·RAGAS(Es 외 EACL 2024) / 비교분석 = 설명 가능한 추천(Zhang & Chen 2020) 원칙 / 학습 계획 = GenMentor(WWW 2025)·PlanGlow(L@S 2025). 문구는 "적용했다/원칙에 따라"로, 논문 그대로 구현했다고 과장하지 않음.
- 자리 확보: 화면 캡처 칸 420→260px, 구역 간격 24→20px. 결과의 학습 계획 품질에 "AI 채점" 표기. 높이는 계산으로만 맞춤.
- 주의: Zhang & Chen 2020은 원문 미확인(초록 수준) — 교수 질문 대비로 알아둘 것.

**수정 내용**
- 없음 (claude.ai 포스터 아티팩트 B안만)

## 2026-11-12 21:37 — 포스터 B안 크기 안 맞음 수정

**질문**
> 사이즈가 안맞아

**답변 요약**
- 화면 캡처 칸을 고정 높이(260px) 대신 남는 높이를 채우게(flex) 바꿈 — 핵심 기능 구역이 나머지 구역을 뺀 공간을 차지하고 캡처 칸이 늘어나므로 글 길이가 바뀌어도 포스터(1188x1682)에 맞음. 최소 120px, 바깥은 넘치면 잘리도록. 계산상 캡처 칸 약 250px. 렌더링 확인은 못 함.

**수정 내용**
- 없음 (claude.ai 포스터 아티팩트 B안만)

## 2026-11-12 21:41 — 상단 일자 바 등 디자인 포인트 추가

**질문**
> 이렇게 이 홈페이지처럼 상단에 일자 포인트도 만들 수 있을까? 그리고 다른 포인트가 어떤게 있으면 좋을까, 일단 만들어줘. 별로면 되돌려달라고 할게
> (강남대학교 홈페이지 스크린샷 첨부 — 화면 맨 위 남색 일자 띠, "공지사항"처럼 제목 아래·옆 선)

**답변 요약**
- 되돌리기 쉽게 전부 새 파일 `frontend/src/accents.css` 하나에 넣고 `main.jsx`에서 불러옴 — 되돌리려면 그 import 한 줄만 지우면 됨.
- 넣은 포인트: ① 화면 맨 위 5px 청록 그라데이션 띠(모든 화면, 시작·로그인 포함) ② 화면 제목 밑 짧은 청록 밑줄(비교분석·추천학습·오늘 할 일·마이페이지·채용공고 DB) ③ 구역 소제목 뒤로 이어지는 가는 선(오른쪽 요약, "목표기업 목록" 등 — 강남대 "공지사항 ────" 느낌) ④ 지금 보고 있는 메뉴 왼쪽 청록 세로 띠 ⑤ 모바일 하단 선택 탭 위 청록 띠.
- 추가로 고를 만한 것(안 넣음): 가운데 패널 위쪽 청록 테두리, 하단 "자주 찾는 기능" 바로가기 줄.
- 검증: `vite build` 성공, 임시 계정으로 비교분석·채용공고 DB·체크리스트·모바일·로그인 스크린샷 확인(계정 삭제). 체크리스트 소제목의 선은 스크린샷에서 잘 안 보여서 빌드된 CSS로 계산값을 따로 확인(선 있음). CSS만 바꿔서 E2E는 다시 안 돌림.

**수정 내용**
- `frontend/src/accents.css` — 새 파일(포인트 5가지)
- `frontend/src/main.jsx` — accents.css 불러오기
- `CLAUDE.md` — 8번에 포인트·되돌리는 법

## 2026-11-12 21:45 — 창을 줄이면 글자가 전체적으로 작아지는 문제 상담

**질문**
> 창 크기를 줄이면 내부 글자들도 전체적으로 작아져버리는데, 이거 어떻게 해결할까?

**답변 요약**
- 원인 확인: `Dashboard.jsx`의 `useFitScale(1600)`이 화면 폭 1600px 미만이면 `.dashboard` 전체에 `zoom`(폭÷1600, 최소 0.6)을 걸어 통째로 축소함 — 1440px에서 90%, 1280px에서 80%, 1024px에서 64%. 768px 이하는 모바일 레이아웃이라 축소 안 함. 처음엔 "고정 px 3단 화면을 레이아웃 변경 없이 좁은 화면에 맞추려고" 넣은 장치.
- 해결안 제시: ① 추천 — 축소를 없애고 폭에 따라 배치를 바꾸는 반응형(넓으면 3단, 중간 폭은 오른쪽 요약을 버튼으로 여는 서랍, 좁으면 기존 모바일 탭 화면을 1023px까지 확대), 글자 크기는 항상 100% ② 간단 — 축소는 남기되 최소 90%까지만, 그보다 좁으면 모바일 화면으로 일찍 전환. 사용자 선택을 물음.
- 검증: 코드 수정 없음(원인 코드 확인만).

**수정 내용**
- 없음

## 2026-11-12 21:52 — 창을 줄여도 글자가 작아지지 않게(zoom 축소 폐지, 폭별 배치)

**질문**
> 1번 고고

(직전 상담에서 제안한 ① "축소 없애고 폭에 따라 배치 바꾸기")

**답변 요약**
- `useFitScale`(1600px 미만이면 `.dashboard` 전체에 zoom — 1280px 80%, 1024px 64%)을 삭제하고 폭별 배치로 바꿈. 글자 크기는 어느 폭에서나 그대로.
  - 1280px 이상: 3단, 양쪽 패널 폭을 `clamp`로 창에 맞춰 조금씩 줄임.
  - 1024~1279px: 메뉴 + 가운데 2단. 오른쪽 요약은 화면 오른쪽 가장자리 "요약" 세로 탭(또는 메뉴 > 간단 요약)으로 여는 서랍 — Esc·뒤 배경·× 버튼으로 닫히고, 서랍 안 바로가기로 화면을 옮기면 자동으로 닫힘.
  - 1023px 이하: 기존 하단 탭바 화면(예전 기준 768px → 1023px로 넓힘, `useIsMobile.js`에 `COMPACT_QUERY`·`useMediaQuery` 추가). 휴대폰 여백 조정(페이지 CSS의 768px)은 그대로.
- 탭바 화면의 요약 탭도 `.side-right`를 써서, 서랍 CSS는 `.dashboard` 안에만 걸리게 범위를 좁힘.
- 검증: `vite build` 성공, Vitest 86 passed, E2E 11 passed(1440px). 임시 계정으로 1600·1366·1280·1150·900·390px 스크린샷 — 모든 폭에서 채팅 제목 26px·zoom 1, 1150px에서 요약 서랍 열기/Esc 닫기 확인, 1280px 채용공고 표는 표 안 가로 스크롤(지역 칸이 잘림), 캘린더 정상. 계정 삭제. 시스템 테스트는 안 돌림.

**수정 내용**
- `frontend/src/useIsMobile.js` — `COMPACT_QUERY`(1023px), `useMediaQuery` 추가
- `frontend/src/useFitScale.js` — 삭제(쓰는 곳 없음)
- `frontend/src/pages/Dashboard.jsx` — 축소 제거, 탭바 화면 기준 변경, 요약 서랍(상태·Esc·세로 탭·닫기·배경), 간단 요약 메뉴가 서랍도 엶
- `frontend/src/pages/Dashboard.css` — zoom 제거, 3단 폭 clamp, 1024~1279px 서랍 스타일, 예전 960px 규칙 삭제
- `frontend/src/components/ChatbotButton.css` — 주석
- `CLAUDE.md` — 8번 모바일 레이아웃 항목에 변경 기록

## 2026-11-12 23:47 — 전시회용 기술 설명 자료(알고리즘 중심)

**질문**
> 그럼 이제 우리 프로젝트 보고서 써주라
> 최종보고서는 아니고 우리 전시회때 혹시 기능적인면에서 물어보면 해당 자료 보여드리면서 설명드리게 자세히 우리 알고리즘적으로 설명을 해주면 좋아

**답변 요약**
- claude.ai 문서 "Future Drive 기술 설명 자료"(비공개)로 작성: 전체 구조 그림(화면·서버 5개·Supabase·Gemini·수집 스크립트, 렌더 확인함) / 1 데이터(수집·마감·요구 기술 보정·임베딩) / 2 챗봇 검색(조건 필터, 가중 RRF 수식 k=60·벡터 2배, 0.65 기준) / 3 공고 상세 RAG(보여준 공고만, 미리 조회) / 4 추천 공고 점수식(0.50·0.35·0.15, 중립값 0.5) / 5 비교분석(집합 차, 회사 단위 가치 캐시, 입력 지문, 생성 후 코드 검사) / 6 학습 계획 8단계(판정 7점 기준·1회 재작성, 시간→일수, 링크 54개, 목표 깊이) / 7 일정 배치·밀린 학습 / 8 안정성(12초 대체 모델, 스트리밍, 한도) / 9 평가 결과 표(주의점 포함) / 10 예상 질문과 답 / 11 참고 논문 링크.
- 수치는 코드 상수와 CLAUDE.md·docs/research·평가 기록에서만 가져옴. AI 채점 수치·Zhang & Chen 초록만 확인 등 한계도 문서에 적음.

**수정 내용**
- `docs/exhibition/README.md` — 기술 설명 자료 위치·목차 추가

## 2026-11-13 00:55 — 기술 설명 자료에 그림 7개 추가

**질문**
> 좀 더 이해하기 편하게 그림같은거 없니?

**답변 요약**
- claude.ai 문서 "Future Drive 기술 설명 자료"의 각 절 첫 설명 아래에 흐름 그림 7개를 넣었다: 데이터 준비 4단계, 챗봇 검색(키워드·벡터 → 가중 RRF → 카드), 공고 상세 RAG(보여준 공고만 조회), 추천 공고 점수(세 점수 가중합), 비교분석(코드가 계산·AI는 설명, 입력 지문 재사용), 학습 계획 8단계(다시 쓰기 1회 고리), 밀린 학습 자동 미루기(일주일 예시 전/후).
- 비교분석·학습 계획 그림은 코드(규칙) 단계와 AI 단계를 색으로 구분 — "AI가 지어내면?" 질문에 바로 가리킬 수 있게.
- 그림 속 숫자는 문서 본문에 이미 있는 측정값만 사용. 밀린 학습 그림의 A·B·C 일정은 설명용 예시.
- 같은 문서의 오타 "캨린더" 3곳을 "캘린더"로 고침.
- 검증: 7개 모두 렌더 화면을 캡처해서 글자가 상자 안에 들어가고 화살표가 상자를 지나지 않는 것을 확인함.

**수정 내용**
- 없음(저장소 파일 수정 없음, claude.ai 문서만 수정)

## 2026-11-13 01:15 — 전시회 보드를 A4 8장 슬라이드로 변경

**질문**
> (학교에 붙어 있던 다른 팀 보드 사진 3장 첨부) 학교에 예시가 있어서 가져왔어 그리고 그냥 a4용지로 8장 하는게 나을거 같아 / 교수님이 그냥 돈드니까 a4용지로하래

**답변 요약**
- A1 한 장 포스터 계획을 접고, 학교 안내문 원래 형식인 가로 슬라이드 8장(A4 인쇄, 2열 × 4줄)으로 새로 만들었다. 예시 보드들도 표지 → 제작 의도 → 기능 → 차별점 → 결론 흐름이라 같은 틀을 따름.
- 구성: 1 표지 / 2 개발 동기 / 3 서비스 흐름 5단계 / 4 챗봇 공고 검색 / 5 비교분석 / 6 학습 계획·캘린더 / 7 시스템 구조·데이터 / 8 결과와 기대 효과. 포스터에서 사용자가 원했던 "기능마다 적용한 논문을 문장으로" 방식을 4~6번 아래 줄에 유지.
- A4에 인쇄해서 1m 떨어져 읽게 본문 최소 26~30px(인쇄 시 약 11pt 이상)로 잡음.
- 4~6번 왼쪽은 "[화면 캡처]" 빈칸 — 데모 계정 화면으로 바꿔야 함. 숫자는 측정값만, 4.32점은 "AI 채점"으로 표시.
- 검증: 화면 렌더 확인은 안 함(슬라이드 형식 규칙상 요청 시에만). 글자 넘침이 있으면 알려 달라고 안내.

**수정 내용**
- `docs/exhibition/README.md` — 보드 형식을 A4 8장으로 변경, 슬라이드 구성·숫자 근거·남은 일 갱신

## 2026-11-13 01:25 — 보드 8장 구성을 팀 계획대로 변경

**질문**
> 음.. 우리는 근데 / 1. 제목 2. 개발 동기 3~5. 알고리즘 및 동작 화면 6. 테스트 결과 7. 차별점 8. 결론 / 이렇게 하려고 했는데 순서는 일단 상관없이

**답변 요약**
- 서비스 흐름·시스템 구조·결과 장을 빼고 테스트 결과·차별점·결론 장을 새로 만듦. 3~5번(챗봇·비교분석·학습 계획)은 머리말을 "알고리즘 · 동작 화면"으로 바꾸고 쪽 번호를 다시 매김.
- 6 테스트 결과: 테스트 4단계 표(353/34/11/22) + 개선 전후 표(88.0%·0.27초·12.58초·4.32점, AI 채점 표시) + 테스트로 찾은 버그 3건.
- 7 차별점: 링커리어·사람인·잡코리아 비교 표(스펙 비교 기준, 학습 계획·To-Do — 1학기 조사 내용만, 타사에 대해 새로 단정한 내용 없음) + 점수 대신 이유 / 믿을 수 있는 AI / 재방문.
- 8 결론: 만든 것·기대 효과·앞으로 할 일 + 두 사람 느낀 점 빈칸(각자 작성).
- 빠진 시스템 구조 내용은 기술 설명 자료 문서에 그대로 있음.
- 검증: 화면 렌더 확인 안 함.

**수정 내용**
- `docs/exhibition/README.md` — 보드 구성과 남은 일 갱신

## 2026-11-13 01:35 — 보드 6장을 "AI 정확도 평가"로 변경

**질문**
> 근데 테스트를 실제 동작 테스트보다 AI의 정확성 같은걸 넣어주면 안되나?

**답변 요약**
- 6장을 자동 테스트 표 대신 AI 기능 3개의 정확도 평가로 바꿈: 공고 검색(딱 맞는 공고 비율 74.7%→88.0%, 질의별 13승 2패, 사람 50줄 확인 90% 일치), 챗봇 답변 RAGAS(기능 호출 정확도 1.000/33문항, 공고 상세 6문항 맞는 공고 조회 1.000·근거 충실도 0.900), 학습 계획(기준표 2.95→4.32, 산출물·완료 기준 있는 할 일 0%→100%, Claude 채점 참고용 표시).
- 아래 줄: 생성(Gemini)과 채점(Claude) 모델을 나누고 사람이 표본 확인. 자동 테스트 420개는 발표 노트로만 남김.
- 숫자는 eval/retrieval/README.md·CLAUDE.md 기록값만 사용. NDCG@5는 기록마다 현재 RRF 값이 0.884/0.874로 달라 넣지 않음.
- 검증: 화면 렌더 확인 안 함.

**수정 내용**
- `docs/exhibition/README.md` — 6장 이름 변경

## 2026-11-13 01:45 — 보드 알고리즘 3장의 적용 연구를 자세히

**질문**
> 알고리즘에 적용 연구 부분 좀 자세히 써봐

**답변 요약**
- 3~5장의 한 줄짜리 "적용 연구"를 상자로 바꾸고, 논문마다 "논문이 한 것 → 우리가 적용한 것"(파란 굵은 글씨) 형식으로 씀. 자리를 내려고 화면 캡처 칸 폭을 860→700px로 줄이고 요점 줄을 3~4개로 줄임.
  - 챗봇: Cormack 외 RRF(학습 데이터 없이 순위로 합침 → 채택, k=60, 벡터 2배는 직접 평가), Es 외 RAGAS(근거 충실도 → 33문항 평가, 0.900)
  - 비교분석: Zhang & Chen 설명 가능한 추천(→ 점수 대신 겹치는/부족한 기술과 이유) + "계산할 수 있는 건 AI에게 맡기지 않는다"는 우리 설계 원칙(논문 아님으로 표시)
  - 학습 계획: GenMentor(공고 목표 기술과 이력서 차이), Abu-Rasheed 외(문제 중심 경로 → 공통 과제), PlanGlow(목표·근거·검증된 자료), PathBuilder(기준 미달 시 재생성 → 7점 미만 1회)
- 내용 출처는 docs/research/관련연구_및_평가설계.md의 원문 확인 기록. Zhang & Chen은 초록만 확인했다는 점과 "이 조합을 제안한 논문은 없음"은 발표 노트에 적음.
- 검증: 화면 렌더 확인 안 함(글자 넘침 가능성 있음).

**수정 내용**
- 없음(저장소 파일 수정 없음, claude.ai 슬라이드만 수정)

## 2026-11-13 01:55 — 보드 적용 연구를 "적용 전 → 후" 숫자로

**질문**
> 아니 저렇게 말고 그 이전과 비교해서 얼마나 좋아졌는지 써봐

**답변 요약**
- 3~5장 연구 상자를 논문 설명 대신 "연구 적용 전 → 후" 표로 바꿈(논문 이름은 한 줄로만).
  - 챗봇: 딱 맞는 공고 비율 63.3%(제목 키워드 검색만) → 88.0%(가중 RRF), 제목에 없는 표현 7문항 6/7 → 7/7. 출처 eval/retrieval/README.md(키워드 엄격 P@5 0.633, 가중 RRF 0.880), CLAUDE.md(벡터 검색 도입 RAGAS 비교).
  - 비교분석: 비교분석 가능한 공고(요구 기술 정보 있음) 25.8% → 96.7%(진행 중 공고, 11/9 기준), 다시 열기 6.02초 → 0.27초, 근거 없는 합격 점수 표시 있음 → 없음. 이 장은 연구 효과라기보다 개선 효과라 머리를 "개선 전/후"로 씀.
  - 학습 계획: 품질 2.95 → 4.32(AI 채점), 산출물·완료 기준 0% → 100%, 2일 이하 할 일 41% → 100%, 자료 링크 AI 작성 → 확인된 54개.
- 주의: 25.8%는 12,061건 당시 값이고 96.7%는 진행 중 공고 기준이라 모집단이 다름. 63.3%→88.0% 사이엔 1:1 RRF 74.7% 단계가 있었음(발표 노트에 설명 가능).
- 검증: 화면 렌더 확인 안 함.

**수정 내용**
- 없음(claude.ai 슬라이드만 수정)

## 2026-11-13 02:00 — 보드 연구 상자: 연구 설명 + 적용 전후 둘 다

**질문**
> 아니 연구가 뭔지는 냅둬야지

**답변 요약**
- 3~5장 연구 상자에 "논문이 한 것 → 우리 적용"(이전 버전) 설명을 되살리고, 그 아래에 적용 전 → 후 표를 같이 둠.
- 자리가 모자라 요점 목록(점 3~4줄)은 빼고 내용을 연구 줄과 발표 노트로 옮김. 5장은 소제목도 빼고, 표에서 "학습 자료 링크" 줄은 PlanGlow 줄의 "확인된 공식 문서 링크만"으로 대신함.
- 검증: 화면 렌더 확인 안 함 — 5장이 가장 빽빽함.

**수정 내용**
- 없음(claude.ai 슬라이드만 수정)

## 2026-11-13 23:05 — 보드 알고리즘 장: 동작 단계 추가, 연구 상자 줄이기

**질문**
> 근데 이러면 너무 연구 내용만 있네;;

**답변 요약**
- 3~5장 오른쪽 칸이 연구 상자뿐이라, 위에 "어떻게 동작하는지" 번호 단계 3개(①②③)를 넣고 연구 상자는 논문당 한 줄로 줄임.
- 3장: 조건 추출 → 제목·벡터 순위 합쳐 5개 → 상세 질문은 원문만. 4장: 요구−보유=부족(코드) → AI가 이유 설명 → 목록 밖 기술은 코드가 지움. 5장(소제목 "기간은 AI가 아니라 코드가 계산해요" 추가): 과제·할 일·시간 → 시간÷하루 공부 시간=기간·캘린더 → 못 한 날은 다시 이어 붙임.
- 자리 때문에 뺀 것은 발표 노트로: 3·4장 표 아래 설명 줄, 5장 "2일 이하 할 일 41%→100%" 줄, 논문 학회·연도(5장).
- 검증: 화면 렌더링은 확인 안 함. 5장이 가장 빽빽함.

**수정 내용**
- 보드 덱(scratchpad `board/project`) — `deck.css`에 `.flow` 단계 스타일, `slides/chatbot.html`·`compare.html`·`plan.html` 재구성. 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-14 17:10 — 프로젝트 폴더 전체 점검·파악

**질문**
> 이 프로젝트 폴더를 전부 한번 체크하고 학습해줘.

**답변 요약**
- 저장소 전체(추적 파일 267개, 커밋 192개)를 훑고 CLAUDE.md 설명과 실제 구조를 대조함: `frontend/api/` 5개 FastAPI(chat 1,724줄·roadmap 2,298줄·core·match·parse-pdf, 엔드포인트 26개), `frontend/src/` React 화면 20여 개 + 순수 함수 모듈(Vitest), `backend/`(Spring Boot, 보관용), `Claude Code Files/`(크롤러·백필·마감 처리), `tests/`(단위·통합·E2E·시스템), `eval/`(RAGAS·검색 정확도·학습 계획 평가), `perf/`, `docs/`.
- 점검 중 발견한 것(수정은 안 함):
  - `tests/system/test_system.py`가 파일 맨 위에서 `playwright`를 import해서, playwright가 없는 환경에선 `python -m pytest tests`가 수집 단계에서 통째로 에러(skip 이전에 터짐). CI(`.github/workflows/tests.yml`)는 `tests/requirements.txt`(pytest·pytest-cov만)를 설치하고 `pytest tests`를 돌리므로 CI도 같은 이유로 실패하고 있을 가능성이 높음 — 저장소가 비공개라 Actions 결과는 직접 확인 못 함.
  - 안 쓰는 파일로 보이는 것: `frontend/src/lib/supabaseClient.js`(옛 환경 변수 이름, import하는 곳 없음), `frontend/vite-project/`(Vite TS 기본 템플릿), 루트 `gg.txt`·`test.py`(초기 원티드 크롤러 PoC)·`package.json`.
  - 이 PC 환경: conda `z310`은 비어 있고 `py310`에 서버·테스트 의존성이 있음(CLAUDE.md의 "두 번째 PC = z310" 설명과 다름). `frontend/node_modules`에 vitest가 없어 `npx vitest`가 최신판(5.1)을 받아 실행됨 — `npm install` 필요.
- 검증: `py310`으로 pytest(시스템 테스트 제외) 353 passed·45 skipped(통합·E2E는 환경 변수 없어 skip), Vitest 86 passed. 통합·E2E·시스템 테스트와 화면은 안 돌림.
- 후속: 시스템 테스트 playwright import 문제 수정을 제안했으나 사용자가 "지금은 괜찮아"로 보류함(2026-11-14).

**수정 내용**
- 없음(이 DEVLOG 항목만 추가)

## 2026-11-14 17:39 — 전시 보드 A4 패널 5장 디자인

**질문**
> 이제 이걸 졸업작품으로 사용할건데, 전시회에서 백보드에 8장정도 설명을 붙여놔야돼.
>
> 제목
> 동기
> 알고리즘 2장
> 테스트 결과
> 차별점
> 결론
>
> 지금 이렇게 7장을 채울건데, 일단 알고리즘 2장 빼고 만들거야. 이 5장을 디자인해줘. 내용도 만들어주고

(이어서 "취업하자뇽 캐릭터는 빼줘" — 캐릭터 이미지는 안 씀)

**답변 요약**
- claude.ai 디자인 캔버스 "Future Drive 전시 보드 패널"에 A4 세로(794×1123px) 5장을 만듦: 01 제목(한 줄 소개, 4단계 흐름, 팀원·지도교수·사용 기술), 02 개발 동기(문제 3가지 → 한 곳에서 이어 주는 흐름, "근거 없는 합격 확률은 안 보여줌"), 05 테스트 결과(테스트 420개 피라미드, 테스트가 찾은 버그, 개선 전후 숫자 4개), 06 차별점(기존 채용 플랫폼과 비교표 + 핵심 세 가지), 07 결론(성과 숫자, 한계, 앞으로, 마무리 문장).
- 숫자는 전부 저장소의 측정 원본에서 확인: 검색 74.7→88.0%(13개 개선·2개 하락), 학습 계획 2.95→4.32(Claude 채점이라고 명시), 비교분석 다시 열기 6.02→0.27초, 첫 화면 2.1→0.3초, 테스트 420개, 공고 17,248건, 트러블슈팅 90건.
- 경쟁사 비교는 CLAUDE.md 1번 항목(스펙 비교 기준, To-Do 기능 없음)만 근거로 썼고, 회사별 단정은 피하고 "기존 채용 플랫폼"으로 묶음.
- 디자인: 앱 청록(#0f766e) + Noto Sans KR, 위쪽 청록 띠, 장마다 번호 배지와 같은 바닥글. 강조색은 캔버스 Tweaks에서 바꿀 수 있음.
- 남은 것: 지도교수 성함 빈칸, 03·04 알고리즘 장, 인쇄 출력. 검증: 캔버스 렌더링·인쇄 미리보기는 확인 안 함(글자 넘침은 높이 계산으로만 맞춤).

**수정 내용**
- `docs/exhibition/panels/` — 5장 사본(`*.dc.html`)과 `canvas.json` 추가
- `docs/exhibition/README.md` — "A4 패널" 항목 추가

## 2026-11-15 18:58 — 보드 구성이 맞는지 의견

**질문**
> 아니 보드 구성을 저렇게 하는게 맞을지 고민되는데

**답변 요약**
- 큰 틀(제목 → 동기 → 알고리즘·화면 3장 → AI 정확도 → 차별점 → 결론)은 학교 예시 보드와 같고, 핵심 기능 3개에 3장을 쓰는 비중도 맞아서 유지를 권함.
- 고칠 점 3가지를 제안: ① 3~5장은 화면 캡처를 주인공으로, 연구는 보조로(지나가며 보는 사람은 그림·큰 숫자만 봄) ② 3장과 6장에 88.0%가 겹침 → 6장은 "어떻게 채점했나" 중심 ③ 전체 시스템 구성도(화면·API·DB·Gemini)가 없음 → 2장이나 7장 한쪽에 작게 넣는 안.
- A4 인쇄 시 24px 글자는 약 3.7mm(10~11pt)라 가까이서만 읽힘 — 큰 글씨만 봐도 이해되게 해야 함.
- 사용자 선택을 기다림. 수정 없음.

## 2026-11-15 19:20 — 보드 고치기: 화면 중심, 채점 방법, 시스템 구성

**질문**
> 고쳐보자

**답변 요약**
- 직전에 제안한 3가지를 모두 반영.
- ① 3~5장: 표를 빼고 핵심 숫자 하나를 크게(`.kpi`) — 3장 63% → 88%(딱 맞는 공고), 4장 "합격 점수 ✕"(근거 없는 숫자 대신 이유), 5장 0% → 100%(산출물·완료 기준, 코드로 센 값이라 AI 채점 4.32점 대신 선택). 연구 상자는 논문당 한 줄로 줄이고, 5장은 PlanGlow·PathBuilder를 한 줄로 합침. 뺀 숫자(6/7→7/7, 25.8→96.7%, 6.02→0.27초, 4.32점, 41→100%)와 논문 학회는 발표 노트로.
- ② 6장: 결과 숫자 대신 "어떻게 채점했나" 중심 — 큰 숫자를 채점 규모(150건 · 33문항 · 공고 8개)로 바꾸고 결과는 작은 한 줄로. 제목 "정답이 없는 AI, 이렇게 직접 채점했어요".
- ③ 7장: 카드 3→2개("믿을 수 있는 AI"는 3~5장과 겹쳐서 뺌), 아래에 시스템 구성 줄(화면 React/Vercel → 서버 FastAPI 5개 → DB Supabase+pgvector, 공고 17,248건 ↔ AI Gemini). 발표 노트에 Spring Boot → FastAPI 이전 이유.
- 게시 전 원격에 더 최신 버전이 있다고 해서 읽어 보니 슬라이드 내용은 내 마지막 버전과 같았음 → 그대로 게시(버전 11).
- 검증: 렌더링 확인 안 함. 7장(표 + 카드 + 구성도)이 가장 길어 넘칠 수 있음.

**수정 내용**
- 보드 덱(scratchpad `board/project`) — `deck.css`(`.kpi`, `.research.slim`, `.arch`), `slides/chatbot.html`·`compare.html`·`plan.html`·`tests.html`·`diff.html`. 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-15 19:26 — 보드 퍼센트 뜻 풀어 쓰기

**질문**
> 각 퍼센트가 뭘 뜻하는지 모르겟음

**답변 요약**
- 퍼센트만 있고 "무엇 중 몇 개"인지가 안 보여서, 개수로 풀어 씀.
- 3장 63% → 88%: "보여 준 공고 중 질문에 딱 맞는 공고, 150개 중 95개 → 132개"(질의 30개 × 상위 5개 = 150개, 2점 받은 비율).
- 5장 0% → 100%: "'무엇을 만들면 끝'인지 적힌 할 일 — 예전엔 하나도 없었고 지금은 모든 할 일에".
- 6장: 13승 2패 → "30개 질문 중 13개 좋아지고 2개만 나빠짐", 90% 일치 → "사람이 50개 다시 채점 → 45개가 같은 점수", 기능 호출 100%·충실도 0.900 → "33문항 모두 알맞은 기능을 불렀고, 답 문장의 평균 90%가 공고 원문에 있는 내용", 상세 조회 100% → "6문항 모두 그 공고를 찾아 읽음".
- 검증: 렌더링 확인 안 함.

**수정 내용**
- 보드 덱 `slides/chatbot.html`·`plan.html`·`tests.html`(버전 12). 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-15 19:44 — 보드 숫자 설명 짧게

**질문**
> 너무 풀어서 쓰지말고 간단하게 써줘

**답변 요약**
- 직전에 풀어 쓴 문구를 짧은 명사형으로 줄임: 3장 "딱 맞는 공고 비율 / 추천 공고 150개 중 95 → 132개", 5장 "완료 기준이 있는 할 일 / 예전 계획 대비", 6장 "질문 30개 중 13개 개선, 2개 하락", "사람 재채점 50개 중 45개 일치", "기능 선택 100% 정확 · 답변의 90%가 원문 근거", "공고 상세 질문 6문항 모두 정확히 조회".
- 검증: 렌더링 확인 안 함.

**수정 내용**
- 보드 덱 `slides/chatbot.html`·`plan.html`·`tests.html`(버전 13). 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-15 20:57 — 보드 숫자 라벨을 지표 이름으로

**질문**
> 딱 맞는 공고 비율-> 공고 적합도 비율
> 이런식으로 좀 한눈에 알아보기 쉽게 써달라고

**답변 요약**
- 문장형 설명을 "○○률/○○ 정확도" 같은 지표 이름으로 바꿈: 3장 "공고 적합도 비율 / 추천 공고 150개 기준", 5장 "완료 기준 포함률 / 할 일 기준, 이전 계획 대비", 6장 "질문별 개선 13 · 하락 2", "사람 검증 일치율 90%", "기능 선택 정확도 100% · 답변 근거율 90%", "공고 상세 조회 정확도 100%", "품질 점수 2.95 → 4.32 (5점 만점)". 6장 카드 설명 줄도 짧게("질문 30개 × 상위 5개, 3단계(0·1·2점) 채점", "RAGAS로 기능 선택·답변 근거 측정", "이전·새 계획 블라인드 비교, 7개 기준 채점").
- 앞으로 보드 문구는 지표 이름 위주로 짧게 쓰기(사용자 선호) — 이번 덱에 한정.
- 검증: 렌더링 확인 안 함.

**수정 내용**
- 보드 덱 `slides/chatbot.html`·`plan.html`·`tests.html`(버전 14). 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-15 21:10 — 전시 보드: 좋은 점만 담기

**질문**
> 4페이지에 근거없는 합격점수 X 이거 빼는게 좋아보임 그리고 7페이지 화면구성도 빼자
>
> 지금 하는거에 저렇게 우리 프로젝트의 트러블 슈팅 이런 느낌을 담을게 아니라 좋은점만 담아야한다고
> 교수한테 평가받는거라지만 이거는 전시를 목적으로 하는거니까

**답변 요약**
- 4장 "합격 점수 ✕" 박스 → 다른 장과 같은 개선 숫자 "6.0초 → 0.3초 비교분석 응답 속도(다시 열 때)"로 교체. 4장 3단계의 "목록에 없는 기술은 코드가 지움"(방어적 내용) → "부족한 기술마다 바로 공부 계획".
- 7장 시스템 구성 줄 삭제, 카드 3개로 복원: 부족한 이유까지 / 검증된 AI(공고 적합도 88%, 답변 근거율 90%) / 매일 다시 찾게.
- 같은 기준으로 다른 장도 정리: 2장 콜아웃의 "근거 없는 숫자 대신" 삭제, 6장 "채점자는 AI라 참고용" → "완료 기준 포함률 0% → 100%", "자기 답 편들기를 막고" → "공정하게 평가하고", 8장 "앞으로 할 일"에서 한계처럼 보이는 항목(스캔본 이력서, 정식 모델 교체) → "학습 진행에 맞춘 계획 자동 조정, 더 많은 채용 사이트 공고 연결".
- 보드 방향(장점만, 지표 이름으로 짧게)을 전시회 메모리에 기록.
- 검증: 렌더링 확인 안 함.

**수정 내용**
- 보드 덱 `slides/compare.html`·`diff.html`·`motive.html`·`tests.html`·`conclusion.html`(버전 15). 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-16 12:49 — 전시 보드를 Canva 템플릿 스타일로 새로 만들기

**질문**
> 음.. 일단 해당 템플릿으로 만들어보자

**답변 요약**
- "해당 템플릿" = 바탕화면의 `제목 없는 디자인.pdf`(오늘 받은 Canva 비즈니스 템플릿, 23장, 글자 없는 이미지 PDF)로 판단. 페이지를 이미지로 뽑아 레이아웃을 보고 색을 직접 추출(남색 #2B3449, 빨강 #C6324B, 주황 #FA9C4E, 노랑 #F7CB5D, 초록 #156F64, 파랑 #406EB8, 밑줄 #DD673C).
- 기존 보드는 비교용으로 두고 새 덱 "Future Drive 전시회 보드 (템플릿)"을 만듦. 내용(8장, 장점 위주·지표 이름)은 그대로, 모양만 템플릿 페이지에 맞춤:
  - 1 표지: 남색 + 오른쪽 색 타일 4칸(템플릿 1장, 사진 대신 아이콘 타일)
  - 2 개발 동기: 왼쪽 동그라미 아이콘 목록 3개 + 오른쪽 주황 패널 "우리의 목표"(템플릿 5장)
  - 3~5 알고리즘: 왼쪽 화면 캡처 칸 + 오른쪽 남색 "어떻게 동작하나요"(3단계) → 노랑 화살표 → 빨강 "적용 결과" 큰 숫자(템플릿 18장 Before/After). 적용 연구는 머리말 오른쪽 회색 설명 칸으로.
  - 6 AI 정확도: 남색 카드 3장 + 색 동그라미 숫자(템플릿 4장)
  - 7 차별점: 남색 머리줄 표 + 색 타일 3개(템플릿 9·15장)
  - 8 결론: 남색 배경 + 2×2 색 타일(만든 것·기대 효과·앞으로 할 일·느낀 점, 템플릿 21장)
- 제목은 짧게("비교분석" 등), 설명 문장은 밑줄 옆 부제로. 템플릿 사진은 쓰지 않음(저작권·우리 자료 아님).
- 주황·노랑 위 글자는 대비 때문에 흰색 대신 남색.
- 검증: 렌더링 확인 안 함.

**수정 내용**
- 새 아티팩트(Slides) — scratchpad `board_tpl/project`(deck.json, deck.css, slides 8개). 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-16 13:08 — 템플릿 보드에 템플릿 사진 배경 넣기

**질문**
> ???
> 그거 맞는데 바탕화면 그림이라던가 그런게 다 다른데

**답변 요약**
- 템플릿 PDF에서 사진을 원본 그대로 뽑아냄(23장 안의 사진·도형 이미지, 사진은 고층빌딩·비행기·건물·도시 야경·노을 도시·악수 등).
- 표지: 템플릿 1장처럼 고층빌딩 사진 전체 배경 + 왼쪽이 어두운 남색 그라데이션, 큰 제목·부제·아래 두 칸 글. (이전 버전의 색 타일 4칸은 뺌)
- 결론: 템플릿 19장처럼 왼쪽 절반 노을 도시 사진 위에 "결론" 큰 제목, 오른쪽은 주황 네모 점이 붙은 4항목(만든 것·기대 효과·앞으로 할 일·느낀 점).
- 사진 2장은 JPG로 줄여 덱 자산으로 올림(583KB·124KB).
- 처음으로 실제 렌더링 확인(로컬 Playwright, JS 끔): 6장 카드 아래·2장 목록 아래가 비어 보여 카드를 세로로 늘리고 간격을 넓힘. 미리보기는 웹 폰트를 못 불러 기본 한글 글꼴로 그려졌고, 표지 글자는 미리보기 방식 때문에 사진 뒤로 가려 보였는데 실제 덱에서는 배경이 맨 뒤라 문제없을 것으로 봄(미확인).
- 3~5장 사진 자리는 우리 화면 캡처로 채울 예정이라 템플릿 사진을 넣지 않음.

**수정 내용**
- 템플릿 보드 덱 `deck.css`, `slides/cover.html`, `slides/conclusion.html` + 사진 자산 2개. 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-16 13:12 — 템플릿 보드 결론 장 사진 배치

**질문**
> 야 사진 배치좀 잘 해봐 마지막페이지

**답변 요약**
- 템플릿 19장과 나란히 렌더링해 비교: 내 버전은 사진 전체를 어둡게 덮고(위→아래 진한 그라데이션) 제목을 아래쪽 어두운 도시 위(위에서 600px)에 둬서 템플릿과 달랐음.
- 덮개를 왼쪽만 살짝 어두운 옅은 그라데이션으로 바꿔 노을 하늘이 밝게 보이게 하고, 제목 묶음을 템플릿처럼 하늘·스카이라인 높이(위에서 330px)로 올림. "결론" 120px, 부제는 두 줄, 위 작은 글씨는 노랑.
- 다시 렌더링해 템플릿 19장과 배치가 거의 같은 것 확인(로컬 미리보기, 웹 폰트 대신 기본 한글 글꼴).

**수정 내용**
- 템플릿 보드 덱 `deck.css`(.half-shade, .left-copy), `slides/conclusion.html`. 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-16 13:15 — 템플릿 보드 결론 장 글 겹침 수정

**질문**
> 아니 글이 다 겹치고 사진떔에 잘 안보인다고 (실제 덱 8장 캡처 첨부: 오른쪽 목록이 왼쪽 사진·"결론" 제목 위에 겹쳐 그려짐)

**답변 요약**
- 원인: 오른쪽 칸을 `padding-left: 1040px`로 밀어 뒀는데, Slides는 padding을 최대 256px까지만 받아서 실제 덱에선 목록이 사진 위로 올라옴. 로컬 미리보기(일반 브라우저)는 이 제한이 없어서 정상으로 보였음 — 미리보기만 믿은 실수.
- 고침: 패딩 대신 장을 가로 배치로 바꾸고 사진 폭만큼 빈 칸(920px) + 오른쪽 칸(760px)을 둠. 사진 위 글이 잘 읽히게 왼쪽 덮개를 조금 더 진하게(0.35→0.5).
- 다른 장은 패딩 256px 넘는 곳 없음(표지 96·120px).
- 검증: 실제 덱 화면은 아직 다시 확인 못 함.

**수정 내용**
- 템플릿 보드 덱 `deck.css`(.split-photo, .photo-spacer, .right-col, .half-shade), `slides/conclusion.html`. 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-16 13:17 — 템플릿 보드가 마음에 안 듦 (방향 확인)

**질문**
> 아 뭔가 마음에 안든다

**답변 요약**
- 무엇이 걸리는지 특정되지 않아 수정하지 않고, 원인 후보(전체 느낌 / 결론 장 / 사진 / 글 양)와 방향 선택지를 물어봄.

**수정 내용**
- 없음

## 2026-11-16 13:25 — 전시 보드를 새 템플릿(청록 IR Deck)으로 다시

**질문**
> 그냥 전체적으로 디자인이 별로임 이거로 다시 해보자

**답변 요약**
- "이거" = 13:18에 바탕화면 `제목 없는 디자인.pdf`가 새 Canva 템플릿(청록색 금융 IR Deck, 15장)으로 바뀐 것으로 판단.
- 새 템플릿은 미리보기라 "CANVAS/MIRI" 워터마크가 페이지·사진 전체에 찍혀 있어 사진은 쓰지 않고 레이아웃·색만 따라 함(청록 #2FA599·#007F7E·#7EC6BF·#B0D2CF, 짙은 회색 알약 #2A2A2A, 흰 바탕).
- 같은 링크(템플릿 보드)에 덮어씀: 공통 = 왼쪽 세로 띠(위 청록·아래 회색), 오른쪽 위 "FUTURE DRIVE", "Chapter N | 이름" 검은 알약 + 큰 제목 + 가는 줄. 1 표지 = 청록 큰 제목 + 오른쪽 오르는 막대·화살표(템플릿 1장), 2 = 동그라미 3개(마지막만 청록, 템플릿 4장) + 검은 띠, 3~5 = 두 칸+세로선(템플릿 3장): 왼쪽 번호 동그라미 01~03 + 연청록 결과 상자, 오른쪽 화면 캡처 칸 + 적용 연구 한 줄, 6 = 청록 머리줄 카드 3장(템플릿 10장), 7 = 검은 머리줄 표 + 청록 윗줄 회색 카드 3개, 8 = 왼쪽 청록 막대 + 오른쪽 제목·두 칸(템플릿 15장). 글씨체는 Noto Sans KR 하나로.
- 로컬 렌더링으로 확인하며 3곳 수정: 표지 화살표가 소개 문장과 겹침 → 오른쪽으로, 7장 아래 빈 공간 → 카드로 채움, 8장이 padding 1040px류(Slides는 256px까지만)로 또 겹칠 뻔 → 빈 칸 + 오른쪽 칸 가로 배치.
- 이전 디자인의 사진 자산 2개는 덱에 남아 있지만 안 씀.
- 검증: 로컬 미리보기(아이콘은 안 그려짐)로 8장 확인, 실제 덱 화면은 미확인.

**수정 내용**
- 템플릿 보드 덱(scratchpad `board_tpl/project`) — deck.json(글꼴), deck.css 전체, slides 8개 전부 다시 씀. 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-16 13:27 — 청록 템플릿 보드 확정

**질문**
> 오 괜찮은데?

**답변 요약**
- 청록 IR 템플릿 디자인(https://claude.ai/artifact/5F1rZnJFZAUbzQpBWiptK7)을 전시 보드 기본으로 삼음. 남은 일: 3~5장 화면 캡처, 8장 느낀 점, A4 가로 8장 컬러 인쇄.

**수정 내용**
- 메모리(전시회) 기본 보드 링크 갱신. 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-16 13:30 — 청록 보드 꾸미기

**질문**
> 야 근데 여기서 너가 좀더 꾸며봐

**답변 요약**
- 템플릿 분위기를 유지하며 정보가 눈에 들어오게 장식 추가:
  - 1 표지: 부제 아래 청록 짧은 줄, 기능 태그 4개(AI 챗봇 검색·비교분석·학습 계획·캘린더).
  - 3~5: 번호 동그라미에 그림자 + 동그라미 사이 연결선, 결과 상자 왼쪽 청록 띠 + 이전/현재 막대그래프(63→88%, 6.0→0.3초, 0→100%).
  - 6: 카드 머리줄에 아이콘, 지표를 템플릿 13장 같은 가로 막대(적합도 88%, 사람 일치 90%, 기능 선택 100%, 근거율 90%, 품질 2.95→4.32/5)로.
  - 2~7: 오른쪽 아래 쪽 번호 "03 / 08".
- 로컬 렌더링으로 8장 확인(겹침 없음, 아이콘은 미리보기에서 안 그려짐).

**수정 내용**
- 템플릿 보드 덱 deck.css, slides 7개(cover·motive·chatbot·compare·plan·tests·diff). 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-16 13:32 — 청록 보드 표지 되돌리기

**질문**
> 1장표지는 이전으로 돌리자

**답변 요약**
- 꾸미기 때 표지에 넣은 청록 짧은 줄과 기능 태그 4개를 빼고 바로 전 상태(제목·부제·소개 문장·이름 + 막대그래프·화살표)로 되돌림. 다른 장의 꾸미기는 그대로.

**수정 내용**
- 템플릿 보드 덱 slides/cover.html, deck.css(.tagline 여백). 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-16 13:34 — 청록 보드 표지 소개 문장 삭제

**질문**
> 가고 싶은 공고를 고르면, 부족한 역량과 공부 일정까지 만들어 줍니다.
>
> 이것도 빼자

**답변 요약**
- 표지의 소개 문장을 지움. 표지엔 제목·부제·이름·막대그래프만 남음(발표 노트의 한 줄 소개는 그대로).

**수정 내용**
- 템플릿 보드 덱 slides/cover.html. 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-16 13:38 — 청록 보드 결론 장을 템플릿 15장처럼 (입체 계단 막대)

**질문**
> (템플릿 15장 "다음 단계로의 도약" 캡처 첨부) 마지막 결론페이지를 사진처럼 입체적이게 단계적으로 상승으로 바꾸고 전체적으로 바꿔줘

**답변 요약**
- 왼쪽: 템플릿처럼 청록 바탕 위에 지붕 모양(밝은 면 + 어두운 면)의 막대 3개가 계단처럼 오르는 그림을 SVG로 그림(#2FA599 바탕, #84CBC3 밝은 면, #007F7E 어두운 면).
- 오른쪽 전체도 템플릿 배치로: 오른쪽 위 검은 알약 "2026 캡스톤 전시회", 큰 2줄 제목 "목표 공고까지 가는 길, 매일 함께 걷는 Future Drive", 두 칸(● 만든 것 + 큰 청록 숫자 17,248건 / ● AI 정확도 칸 막대 4줄: 기능 선택 100·답변 근거율 90·사람 검증 일치율 90·공고 적합도 88), 가는 줄 아래 "// FUTURE DRIVE · 정민수 · 김현중 · 강남대학교 ICT융합공학부".
- 템플릿에 자리가 없어 기대 효과·앞으로 할 일·느낀 점은 장에서 빼고 발표 노트로 옮김(느낀 점 칸 없어짐).
- 로컬 렌더링으로 확인하고 제목·칸 간격을 줄여 아래 줄이 잘리지 않게 맞춤.

**수정 내용**
- 템플릿 보드 덱 deck.css(.fin-* 추가), slides/conclusion.html 전체. 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-16 13:41 — 청록 보드 결론 장: 챕터 알약과 제목 아래 줄

**질문**
> 좋다 디자인 저렇게 하고 위에 2026 캡스톤 전시회 저거 다른 장들 처럼 결론으로 해서 제목 윗부분에 놔줘
> 그리고 전체적으로 제목 밑에 줄있는데 저렇게 해주고

**답변 요약**
- 오른쪽 위에 따로 떠 있던 "2026 캡스톤 전시회" 알약을 없애고, 다른 장과 같은 "Chapter 7 | 결론" 알약을 제목 바로 위에 둠.
- 제목 아래에 다른 장과 같은 가는 회색 줄 추가.
- 로컬 렌더링으로 확인하며 위 여백을 줄여 맨 아래 줄·이름 줄이 잘리지 않게 맞춤.

**수정 내용**
- 템플릿 보드 덱 slides/conclusion.html, deck.css(.fin-head, 간격). 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-16 13:42 — 결론 장 4항목이 어디 갔는지 질문

**질문**
> 야 근데 아까 결론장에 4개 아니였어?

**답변 요약**
- 맞음: 이전엔 만든 것·기대 효과·앞으로 할 일·느낀 점 4개였고, 템플릿 15장 배치로 바꿀 때 자리가 없어 만든 것만 남기고 나머지 3개는 발표 노트로 옮김(오른쪽 칸은 AI 정확도 막대). 되살리는 방법 2가지를 제안하고 선택을 기다림. 수정 없음.

**수정 내용**
- 없음

## 2026-11-16 13:47 — 결론 장 4항목 복원

**질문**
> 1로 고고

**답변 요약**
- 오른쪽 AI 정확도 막대를 빼고(6장과 겹침, 발표 노트로), 두 칸에 2개씩: 왼쪽 만든 것(공고 17,248건 청록 강조) + 기대 효과, 오른쪽 앞으로 할 일 + 느낀 점(자리표시). 큰 숫자 17,248건은 문장 안 강조로 대체.
- 로컬 렌더링으로 확인(겹침·잘림 없음).

**수정 내용**
- 템플릿 보드 덱 slides/conclusion.html, deck.css(.fin-l/.fin-r 비율, .fin-blk, .fin-hl). 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-16 13:57 — git에 올릴 것 확인

**질문**
> git에 지금 올릴꺼 없긴하지?

**답변 요약**
- 아직 커밋 안 된 것: DEVLOG.md(11/13~11/16 전시 보드 작업 기록), docs/exhibition/README.md(A4 8장 구성). 둘 다 올릴 만함. 코드 변경은 없음(보드는 claude.ai에 있음). 올리지 않는 것: .vscode/settings.json, Capstone-Project/, c63_fetch.json, search_out.json.
- README의 보드 원본 이름을 새 청록 보드 "(템플릿)"으로 고쳐 둠.

**수정 내용**
- docs/exhibition/README.md — 보드 편집 원본을 새 보드로.

## 2026-11-16 14:01 — 조원 커밋 가져올지 확인

**질문**
> 일단 조원이 한거 여기 커밋해올까?

**답변 요약**
- git fetch 결과 원격에 정민수 커밋 5개(11/14~15: UI 수정 — 대시보드·로그인 화면 등 프론트 28개 파일, "백보드" — docs/exhibition/panels/ A4 세로 7장 시안, DEVLOG·CLAUDE.md·README 갱신)가 있음. 가져오는 걸 권함.
- 내 로컬의 DEVLOG.md·docs/exhibition/README.md가 조원 것과 같은 곳(파일 끝)을 고쳐서 그냥 pull하면 막힘 → 먼저 내 기록을 커밋하고 pull, DEVLOG 충돌은 양쪽 다 남기기로 해결하는 순서를 안내.
- 주의: 조원도 별도로 보드 시안(A4 세로 7장, claude.ai 디자인 캔버스)을 만들어 둠 — 내 청록 보드(A4 가로 8장)와 겹치므로 어느 쪽으로 갈지 조원과 정해야 함.

**수정 내용**
- 없음 (fetch만)

## 2026-11-16 14:02 — 조원 커밋 가져오기 (병합)

**질문**
> 너가 가져와

**답변 요약**
- 내 기록(DEVLOG·전시 README)을 먼저 커밋(76a6f0a)하고 origin/main(정민수 커밋 5개: UI 수정, 백보드 패널, DEVLOG 등)을 merge로 가져옴.
- 충돌은 DEVLOG.md만(양쪽이 파일 끝에 항목 추가). 11/12 이후 항목을 양쪽에서 모두 모아 같은 항목은 하나만 남기고 시간순으로 정렬해 해결(항목 수: 내 쪽 399, 조원 쪽 373 → 합친 결과 410, 빠진 항목 없음). README·CLAUDE.md는 자동 병합.
- push는 하지 않음.
- 검증: 프론트 빌드·테스트는 돌리지 않음(조원 UI 변경분).

**수정 내용**
- DEVLOG.md — 병합 충돌 해결. 나머지는 조원 커밋 그대로.

## 2026-11-16 14:46 — 6번(AI 정확도) 퍼센트 근거를 어떻게 보여 줄지

**질문**
> 6번 슬라이드에서 각 퍼센트의 근거가 없는데 해당 근거는 따로 자료를 준비해서 물어볼때 보여드리는게 낫나?

**답변 요약**
- 그게 맞다고 답함: 전시 보드는 좋은 점만 짧게(사용자 방침), 근거는 질문받을 때 보여 줄 별도 자료로. 다만 보드에 "어디서 나온 숫자인지" 한 줄(측정 대상·표본 수)은 남기는 걸 권함.
- 근거 자료에 들어갈 것: 지표별 무엇을 쟀나·표본·채점 방법·원래 수치(예: 150개 중 132개)·원자료 위치(eval/retrieval, eval/ragas, eval/learning)·한계(학습 계획 4.32점은 Claude 채점, kappa 0.458 이유). 기존 "기술 설명 자료" 문서에 평가 근거 절로 넣거나 A4 한 장 근거표로 만드는 안을 제안. 수정 없음.

**수정 내용**
- 없음

## 2026-11-16 15:11 — 전시 보드 장별 근거 보고서

**질문**
> 그럼 슬라이드 페이지 별로 근거 보고서 만들어보자

**답변 요약**
- claude.ai 문서 "Future Drive 전시 보드 근거 보고서"(비공개, 김현중 계정) 작성: 1·2장(타사 비교 출처), 3장(공고 적합도 63.3%=95/150 → 74.7% → 88.0%=132/150, 채점 기준·채점자·RRF 식), 4장(6.02→0.27초 측정 방법, speed-improvement.md), 5장(완료 기준 0→100% 코드 집계, 논문 4편 표), 6장(지표별 측정 대상·표본·원래 수치·원자료 경로 표 + 한계), 7장, 8장(17,248건 = 전체·진행 중 10,843, 테스트 420개), 예상 질문과 답.
- 원자료와 대조하다 보드 표기 문제 2개 발견: ① 6장 "답변 근거율 90%"는 33문항 전체가 아니라 공고 상세 6문항 값(전체 평균 0.847) ② 6장 "질문별 개선 13·하락 2"는 63%가 아니라 74.7%(1:1 RRF) 대비. 문서에 적고 보드 수정을 제안(아직 안 고침).
- 검증: 수치는 eval/retrieval/score.md·variants.md, eval/learning/score.md·README.md, docs/test-results/speed-improvement.md·rag-vector-search.md, eval/chatbot_testset.json(18·6·4·5문항), CLAUDE.md에서 직접 확인.

**수정 내용**
- 없음 (claude.ai 문서만 새로 만듦)

## 2026-11-16 15:30 — 프로젝트 폴더 용량 정리

**질문**
> 이 프로젝트 폴더에서 큰 용량을 차지하고, 쓸모 없는것들을 지워줘.

**답변 요약**
- 폴더별 용량을 재 보고, 어디서도 안 쓰거나 다시 만들어지는 것만 지움 — 약 240MB → 175MB.
- `frontend/vite-project`(약 58MB, 대부분 node_modules): 2026-09-11에 만든 Vite 기본 템플릿(카운터 예제)을 그대로 둔 것. 코드·설정 어디서도 참조 안 함 → git에서도 삭제(커밋은 안 함).
- 다시 만들어지는 것: `frontend/dist`(E2E·시스템 테스트가 실행할 때 `vite build`로 새로 만듦), `__pycache__` 6곳, `.pytest_cache`, `.coverage` — 전부 gitignore 대상.
- 안 지운 것: `frontend/node_modules`(개발 서버·빌드에 필요), `Image Files`(42MB, git에 올라간 캐릭터 이미지 — 전시회 자료일 수 있어 사용자 판단), `.git`(58MB, 기록 자체), `gg.txt`·`test.py`·`analysis.md`·`Captures`(작은 파일, 쓰는지 사용자 확인 필요).
- 검증: 삭제 후 용량만 확인. 빌드·테스트는 다시 돌리지 않음(지운 것 중 코드가 읽는 건 없음).

**수정 내용**
- `frontend/vite-project/` — 폴더 통째로 삭제(git rm)
- `frontend/dist/`, `__pycache__/`, `.pytest_cache/`, `.coverage` — 삭제(git 추적 대상 아님)

## 2026-11-16 15:48 — 보드 6·7장 근거율 표기 수정

**질문**
> 고치자

**답변 요약**
- 근거 보고서에서 찾은 2곳 반영: 6장 "답변 근거율 90%" → "공고 상세 답변 근거율 90%"(33문항 전체가 아니라 공고 상세 6문항 값), "질문별 개선 13 · 하락 2" → "가중치 조정 후 질문별 개선 13 · 하락 2"(74.7% 대비라서). 7장 "검증된 AI" 카드의 근거율 문구도 같게.
- 근거 보고서 6장 절에 반영했다고 표시.
- 검증: 렌더링 확인 안 함(글이 조금 길어짐 — 6장 카드 한 줄).

**수정 내용**
- 청록 보드 slides/tests.html, diff.html. 근거 보고서 문서 한 줄. 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-16 15:52 — 근거 보고서 1·2장 "1학기 조사" 출처 확인

**질문**
> 우선 보고서에 1,2장에 1학기 조사내용이라 되어있는데 한번 확인해봐

**답변 요약**
- 확인 결과 "1학기에 직접 조사했다"는 건 내 추정이었음. 저장소에 남은 근거는 docs/Future_Drive_프로젝트_개요.pdf 1쪽(2026-09-12, "기존 서비스(링커리어·사람인·잡코리아) 대비 차별점 — 타사는 유저평균 / 실제 지원자 데이터 / 최종합격자 데이터")과 CLAUDE.md 1절(첫 커밋 24a1936, 2026-09-19, "발표자료(PPT)를 반영"이라고 적힌 문서)뿐. 1학기 PPT 원본·조사 날짜·캡처는 저장소에 없음.
- 보고서 1·2장·7장 문구를 "1학기 발표자료(PPT)의 비교 내용을 옮겨 적은 것, 조사 시점·방법 기록 없음"으로 고치고, 원자료를 개요 PDF로 바꿈. 전시 전에 세 사이트를 다시 보고 캡처를 남기길 권함.

**수정 내용**
- 없음 (claude.ai 근거 보고서 문서만 수정)

## 2026-11-16 15:55 — 타사(링커리어·사람인·잡코리아) 기능 직접 확인

**질문**
> 너가 한번 확인도 해봐주라

**답변 요약**
- 웹 검색 + 공지·기사 원문 5개를 열어 확인: 링커리어 관심 유저 통계(2024-12-30, 스크랩 유저 평균 스펙과 비교), 사람인 입사지원 AI리포트(2020-01-15, 지원자 평균 스펙·역량 키워드와 비교, 부족한 부분 표시), 사람인 AI 커리어 진단(2024-05-03 보도, 동일 수준 경쟁자와 비교해 부족한 점 + 부트캠프·직무 교육 콘텐츠 연결, 경력직 로드맵), 잡코리아 커리어첵첵 AI가이드(합격 이력서 170만 건과 비교, 필요한 스킬·역량), 잡코리아 AI 추천 3.0(2026-03-12 보도, 행동 기반 공고 추천).
- 결론: 보드의 "스펙 비교 기준" 행은 지금도 맞음. "학습 계획·To-Do 없음"은 사람인이 부족한 점 + 교육 콘텐츠 추천을 하므로 과장 — 세 서비스 모두 없는 건 "날짜별 학습 계획·할 일·캘린더". 보드 표 행 이름을 그렇게 좁히길 제안(아직 안 고침).
- 근거 보고서 1·2장 절에 출처 링크 달린 비교표 추가. 한계: 로그인 후 화면은 못 봄, 사람인 AI리포트 공지는 2020년 글.

**수정 내용**
- 없음 (claude.ai 근거 보고서만 수정)

## 2026-11-16 15:58 — Vercel 배포 LAMBDA_SIZE_EXCEEDED(586MB) 해결

**질문**
> vercel에 배포하려는데, 
> Error: [LAMBDA_SIZE_EXCEEDED] Total bundle size (586.78 MB) exceeds the maximum function size (500 MB).
> 이런 오류가 나 .

**답변 요약**
- 원인 ①: `frontend/requirements.txt`의 `pymupdf`가 버전 고정이 없어서 새로 나온 2.1이 설치됨. 2.x는 레이아웃 분석용 `pymupdf_layout`·`pymupdf4llm`·`onnxruntime`·`numpy`·`networkx`를 같이 깔아서, Linux(Python 3.12) 기준으로 측정해 보니 의존성 전체가 340MB(pymupdf 114MB, onnxruntime 76MB, numpy 61MB …). 1.x(로컬·테스트 환경 1.28.2)로 고정하면 129MB.
- 원인 ②(추정): 남은 약 250MB는 Vercel이 Python 함수에 Root Directory(frontend) 파일을 같이 넣으면서 빌드 때 설치한 `node_modules`, `src/assets` 이미지 등이 들어간 것으로 보임 → `vercel.json`의 `functions."api/*.py".excludeFiles`로 node_modules·src·dist·public 제외(API 코드는 이 폴더들을 읽지 않음, 확인함).
- 검증: pytest 353 통과(시스템·E2E는 이 PC에 playwright가 없어서 제외). **실제 Vercel 재배포는 아직 안 함** — 배포 후 함수 크기·PDF 업로드 동작 확인 필요.

**수정 내용**
- `frontend/requirements.txt` — `pymupdf` → `pymupdf>=1.24,<2` + 이유 주석
- `frontend/vercel.json` — `functions` 항목에 `excludeFiles` 추가
- `CLAUDE.md` — 8번 구조도의 requirements.txt·vercel.json 설명에 한 줄씩 추가

## 2026-11-16 16:10 — 보드 7장 비교표 행 이름 좁히기

**질문**
> ㅇㅇ 그렇게하자

**답변 요약**
- 7장 비교표 "학습 계획 · To-Do" 행을 "날짜별 학습 계획 · 캘린더"로 바꿈(사람인은 부족한 점 + 교육 콘텐츠 추천은 있어서, 세 곳 모두 없는 것만 남김). 근거 보고서 7장 표도 같게.

**수정 내용**
- 청록 보드 slides/diff.html. 근거 보고서 한 줄. 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-16 16:12 — 비교표에서 "학습 계획 생성" 표현 질문

**질문**
> 학습 계획 생성도 해준다고 근데?

**답변 요약**
- Future Drive 칸은 여전히 "자동 생성 + 캘린더"라 계획 생성이 들어 있음을 설명. 타사는 확인한 자료 기준으로 학습 계획을 만들어 주지 않음(사람인은 교육 콘텐츠 연결, 경력직 커리어 로드맵 = 선호 기업으로 가는 커리어 경로이지 공부 계획 아님). 행 이름을 "공고 맞춤 학습 계획 생성 · 캘린더"로 바꾸면 둘 다 드러난다고 제안. 수정 없음.

**수정 내용**
- 없음

## 2026-11-16 16:21 — 학습 상세보기(차시별 수업 노트) 추가 + 공부 계획 제목 구체화

**질문**
> (캘린더 학습 일정 스크린샷 첨부: "AWS: AWS 핵심 클라우드 개념 및 주요 서비스 구성 파악 (3/4일차) · 20:00~22:00 · 학습 · 비교분석 · 루모스 · AI/ML 엔지니어")
> 여기에 공부 계획을 세워주는것이 있잖아, 이 공부 계획을 세우는 것이 너무 단촐해보여. 좀 상세하게 진짜 선생님, 교수님처럼 계획을 세워주게 만들고 싶어. 프로젝트도 무엇을 어떻게 어떻게 하는 것이 좋을까? 예를 들어 사진처럼 너무 학습을 막연하게 세워줬어. 진짜 상세하게 뭘 진행해야 하는지 만들고싶어. 좌측 메뉴에 학습 상세보기 등을 만들어야 할 것 같아.

**답변 요약**
- 계획 전체를 한 번에 길게 만들면(할 일 20~40개) 느리고 대부분 안 읽혀서, **할 일(차시) 하나를 처음 열 때 그 차시의 수업 노트를 만들어 저장**하는 방식으로 결정.
  수업 노트 = 학습 목표 / 왜 배우나(공고 업무와 연결) / 수업 진행표(분 배분, 합은 그 할 일의 캘린더 공부 시간에 코드가 맞춤) / 따라 하기(단계별 방법·명령 예시·확인 방법) /
  핵심 개념 / 프로젝트 설계(프로젝트·과제 단계만: 기능·구성·폴더·전체 진행 순서·README·면접 소개, 같은 과목에서 정한 프로젝트를 이어감) / 결과물·완료 기준 /
  스스로 점검(면접 질문 + 힌트) / 자주 막히는 점 / 다음 차시 / 찾아볼 키워드 + 검증된 공식 문서 링크.
- 프롬프트에 강의 계획표 전체·앞뒤 차시·계획 설명·공고 업무·내 보유 기술을 넣어 차시끼리 이어지고 겹치지 않게 함. 모델이 쓴 외부 URL은 코드로 지움(실제 실행에서 calculator.aws를 넣어서 발견).
- 왼쪽 메뉴 "취업 로드맵 > 학습 상세보기": 과목 목록 → 강의 계획표(n차시, 체크) → 수업 노트(이전/다음 차시, 다시 만들기). 캘린더·오늘 할 일·비교분석 공부계획·추천학습 할 일에 "📖 수업 노트" 바로가기.
- 공부 계획 생성 프롬프트(chat.py)도 보강: "핵심 개념·주요 서비스·파악" 같은 막연한 제목 금지(스크린샷 제목을 나쁜 예로), 미니 프로젝트 단계는 프로젝트 하나를 정해 계획 설명에 "미니 프로젝트: …" 줄로.
- 스키마 파일 30번 본문이 조원 브랜치 병합 때 잘려 제목 줄만 남아 있어서 2485b57 버전에서 복구.
- 검증: pytest 366 통과(시스템 테스트는 playwright 없음으로 제외), Vitest 92 통과, vite build 성공. 실제 Gemini로 스크린샷과 같은 AWS 차시(5.6초)·프로젝트 차시(5.7초) 노트 생성 확인(DB 미사용 가정 컨텍스트) —
  EC2·S3·IAM·VPC를 이름으로 다루고 진행표 합 480분 일치. 프로젝트 소개 문장이 과장("획기적으로")돼서 프롬프트 보완 후 재확인.
- **확인 못 한 것**: 31번 SQL 실제 DB 적용(없어도 동작하지만 매번 새로 만들어 Gemini 비용 발생), 브라우저 화면(이 PC py310에 Playwright 없음), 기존에 만든 계획의 제목은 그대로(새로 세운 계획부터 구체화).

**수정 내용**
- `frontend/api/roadmap.py` — 수업 노트 생성(`LESSON_SYSTEM_PROMPT`, `_lesson_context`, `_lesson_prompt`, `_clean_lesson`, `_scale_timeline`, `generate_lesson`) + `POST /api/roadmap/lesson`
- `frontend/api/chat.py` — 공부 계획 프롬프트(막연한 제목 금지, 미니 프로젝트 이름), `study_overviews`에 "미니 프로젝트:" 줄
- `frontend/src/learningCourses.js`(+ `.test.js`) — 과목 묶기·조회·수업 노트 요청
- `frontend/src/pages/LearningDetail.jsx`, `LearningDetail.css` — 학습 상세보기 화면(신규)
- `frontend/src/pages/Dashboard.jsx` — 메뉴 항목·화면 연결·`openLesson`
- `frontend/src/pages/Calendar.jsx`, `TodayChecklist.jsx`, `RecommendedLearning.jsx`, `Compare.jsx`, `CompareStudyPlans.jsx` — "📖 수업 노트" 바로가기
- `tests/test_lesson.py` — 단위테스트 13개(신규)
- `docs/supabase_schema.sql` — 30번 본문 복구, 31번(`learning_todo.guide jsonb`) 추가
- `docs/api-spec.md` — `/api/roadmap/lesson` 추가
- `CLAUDE.md` — 3번(guide 칸)·8번(학습 상세보기 문단)·두 번째 PC 파이썬 환경(py310) 갱신

## 2026-11-16 16:54 — 사람인 실제 사이트엔 적성검사·자소서 쓰는 법만 보임

**질문**
> 사람인 그 사이트 줘봐 / 야 찾아보는데 적성검사나 자소서 쓰는법 이런건데?

**답변 요약**
- 사람인 근거 링크 2개(디지털투데이 2024-05 기사, 사람인 2020 공지)를 줌. 사용자가 사이트에서 찾아보니 적성검사·자소서 작성법 같은 일반 콘텐츠만 보임 → 다시 검색해도 사람인 안의 "AI 커리어 진단" 페이지는 못 찾음(인적성검사·자소서 진단·AI 모의면접 메뉴만 확인). 2024년 기사 속 기능이 이름이 바뀌었거나 없어졌을 가능성.
- 결론: 사람인의 "부족한 점 + 교육 콘텐츠 연결"은 지금 확인되지 않음 → 우리 차별점(공고 맞춤 학습 계획 생성 + 캘린더)은 더 분명해짐. 근거 보고서 사람인 행에 "2024 기사 기준, 2026-11-16 사이트에선 메뉴 못 찾음" 표기 추가.

**수정 내용**
- 없음 (근거 보고서 한 줄)

## 2026-11-16 16:57 — 타사 확인 결과에 맞춰 보드·보고서·CLAUDE.md 정리

**질문**
> 일단 이에 맞춰서 다시 전반적 수정 ㄱㄱ

**답변 요약**
- 보드 2장 "기존 취업 서비스" 원: "공고 목록과 지원자 평균 비교까지만" → "다른 지원자·합격자와 스펙 비교까지만. 무엇을 언제 공부할지는 알려 주지 않아요"(잡코리아는 합격자와 비교하므로). 발표 노트에 서비스별 비교 기준 명시.
- 보드 7장 표 행 "날짜별 학습 계획 · 캘린더" → "공고 맞춤 학습 계획 · 캘린더"(계획 생성 자체가 차별점). 발표 노트에 사람인 2024 기사 기능을 지금 사이트에서 못 찾은 사실 기록.
- 근거 보고서: 1·2장 주장 문구·결론 bullet, 7장 표(행 이름·근거 "2026-11-16 재확인", 근거율 범위), 7장 안내 문장, 예상 질문 2개(타사도 스펙 비교하는데? / 사람인도 학습 추천?) 추가.
- CLAUDE.md 1절 차별점 아래 2026-11-16 재확인 결과 한 줄 추가.

**수정 내용**
- `CLAUDE.md` — 1절 타사 비교 재확인 결과.
- 청록 보드 slides/motive.html, diff.html. 근거 보고서 여러 곳.

## 2026-11-16 17:00 — 비교표 행 이름 한 줄로

**질문**
> 공고 맞춤 학습 계획 · 캘린더 이거 두줄로 되는데 맞춤 학습 계획으로 할까?

**답변 요약**
- 7장 비교표 행 이름을 "맞춤 학습 계획"으로 줄임. 캘린더는 Future Drive 칸("자동 생성 + 캘린더")에 그대로 남음. 근거 보고서도 같게.

**수정 내용**
- 청록 보드 slides/diff.html, 근거 보고서 두 곳. 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-16 17:01 — 비교표 행에 캘린더 다시 넣기

**질문**
> 아니 캘린더는 넣어야지;

**답변 요약**
- 행 이름을 "맞춤 학습 계획 · 캘린더"로 하고, 두 줄로 넘어가지 않게 첫 열을 22% → 28%로 넓힘(회사 열 16% → 14%). 로컬 렌더링으로 한 줄인 것 확인. 근거 보고서도 같게.

**수정 내용**
- 청록 보드 slides/diff.html, 근거 보고서 두 곳. 저장소 파일 수정 없음(DEVLOG만).

## 2026-11-16 19:32 — 3~5장 적용 연구 한 줄 설명 추가 여부

**질문**
> 345 페이지에 %에지 빼고 적용 연구에 대한 간단히 써둘까?

**답변 요약**
- 지금 3~5장 오른쪽 아래엔 논문 이름만 있어서(예: "RRF (Cormack 외, SIGIR 2009)") 보는 사람이 무엇을 가져왔는지 알 수 없음 → "연구 내용 → 우리 적용" 한 줄씩 붙이는 걸 추천.
- 질문의 "%에지 빼고"가 "% 숫자는 그대로 두고"인지 "% 숫자 상자를 빼고"인지 불분명해서, 문구 안을 먼저 보여 주고 어느 쪽인지 확인 요청.
- 검증: 해당 없음(제안만).

**수정 내용**
- 없음

## 2026-11-16 19:35 — 3~5장 숫자 상자 빼고 적용 연구 설명으로 교체

**질문**
> %숫자 상자가 의미가 없어보이는데 3페이지는 결국 6페이지랑 겹치고 4페이지는 응답속도 같은건 교수같은 평가원들한테는 의미 있겠지만 이 프로젝트가 뭔지 소개받는 사람 입장에선 별로 필요 없어보임
> 5페이지도 같고

**답변 요약**
- 3~5장 왼쪽 아래 숫자 상자(63→88%, 6.0→0.3초, 0→100%)를 지우고 "● 적용 연구" 칸으로 바꿈. 연구마다 "연구 내용 → 우리 적용" 한 줄(3장 RRF·RAGAS, 4장 설명 가능한 추천, 5장 4편은 2×2 칸).
- 오른쪽 아래의 논문 이름 줄(.ref)은 내용이 겹쳐서 지움. 5장이 넘쳐서 3~5장의 "어떻게 동작하나요" 번호 원·글자를 조금 줄임(3장 모두 같게).
- 숫자들은 6장과 근거 보고서, 슬라이드 메모(aside)에 그대로 남아 있어 질문받으면 보여 줄 수 있음.
- 검증: 로컬 렌더로 3·4·5장 겹침·넘침 없음 확인. 보드 버전 24 게시.

**수정 내용**
- 전시 보드(claude.ai Slides) chatbot/compare/plan.html, deck.css — 숫자 상자 → 적용 연구 칸, 타임라인 크기 조정

## 2026-11-16 19:38 — 근거 보고서 3~5장 절을 바뀐 보드에 맞춰 다시 쓰기

**질문**
> 보고서도 다시 쓰자 이걸로

**답변 요약**
- 근거 보고서(claude.ai 문서) 3·4·5장 절을 "보드 문구 → 연구가 한 것 → 우리 구현·근거(코드 경로)" 표를 맨 앞에 두는 순서로 바꿈. 숫자(63→88%, 6.0→0.3초, 0→100%)는 지우지 않고 "물어보면 보여 줄 수치"로 뒤에 둠.
- 3·4장의 예전 "적용 연구" 목록은 새 표로 합치고 삭제, 5장 논문 표는 숫자 표 앞으로 옮김. 머리말에 3~5장 구성 설명 한 줄, 6장 "3장의 63%→88%"는 "3장 절의"로 고침.
- 확인해 둘 점: 보드 3장 RAGAS 문구 "챗봇 답변을 공고 원문으로 검증"은 실행 중 검사가 아니라 개발 중 평가에 쓴 것 — 보고서에 그렇게 밝혀 둠.
- 검증: 문서 목차를 다시 읽어 절 순서 확인.

**수정 내용**
- 전시 보드 근거 보고서(claude.ai 문서) 3·4·5장 절, 머리말, 6장 한 줄

## 2026-11-16 20:20 — 근거 보고서에 장마다 보드 내용 전부 적기

**질문**
> 지금 추가 설명만 적혀있는데 해당 페이지에 관한 내용을 전부 써달란거야
> 예를들어 3장에는 지금 연구만 써있는데 동작방식도 써줘

**답변 요약**
- 근거 보고서 모든 장 절 맨 앞에 "보드 내용"을 추가: 1·2장(표지 문구, 세 원, 띠), 3~5장(제목 + "어떻게 동작하나요" 3단계를 보드 문구 · 실제 동작 · 코드 경로 표로 + 동작 화면·시연 순서), 6장(카드 3개 문구·평가 방식), 7장(비교표 2행·카드 3개가 어느 장과 연결되는지), 8장(만든 것·기대 효과·앞으로 할 일·느낀 점·팀 정보).
- 3~5장 순서: 보드 내용 → 어떻게 동작하나요 → 동작 화면 → 적용 연구 → 물어보면 보여 줄 수치. 5장 중복된 "적용 연구" 소제목 하나 삭제.
- 실제 동작 설명은 CLAUDE.md 8절 구현 기록 기준(코드 경로 함께). 검증: 문서 반영 응답 확인, 브라우저로 문서 화면은 안 봄.

**수정 내용**
- 전시 보드 근거 보고서(claude.ai 문서) 1·2·3·4·5·6·7·8장 절에 "보드 내용" 추가

## 2026-11-16 20:23 — 근거 보고서 적용 논문에 링크 달기

**질문**
> 적용 논문에 논문 링크좀 걸어주라

**답변 요약**
- 근거 보고서 3~5장 적용 연구 표의 논문 7편 이름에 링크를 걺. 주소는 docs/research/관련연구_및_평가설계.md "출처" 목록 그대로(조사 당시 접속 확인한 주소). RRF만 PDF 대신 공식 DOI(10.1145/1571941.1572114, 같은 문서 1절에 적힌 값) 사용.
- 검증: 문서 반영 응답에서 7곳 모두 링크로 바뀐 것 확인. 링크를 오늘 다시 열어 보진 않음.

**수정 내용**
- 전시 보드 근거 보고서(claude.ai 문서) 3·4·5장 적용 연구 표

## 2026-11-16 20:28 — 근거 보고서 맨 아래에 적용 논문 7편 설명 추가

**질문**
> 야 그리고 각 논문에 대한 내용 설명을 맨 밑에 다 추가해

**답변 요약**
- 근거 보고서 맨 끝에 "적용 논문 설명" 절 추가: RRF·RAGAS·설명 가능한 추천·GenMentor·Abu-Rasheed 외·PlanGlow·PathBuilder 각각 서지+링크, 무엇을 한 연구인지, 결과, 우리가 가져온 것, 다르게 하거나 안 가져온 것.
- 내용은 docs/research/관련연구_및_평가설계.md 5·6절(원문 확인 노트) 기준. Zhang & Chen은 원문을 못 읽고 초록 수준이라는 점, RAGAS는 개발 중 평가용이라는 점을 밝혀 둠.
- 주의: GenMentor 영문 제목은 저장소에 없어 기억으로 적음(링크로 확인 필요).

**수정 내용**
- 전시 보드 근거 보고서(claude.ai 문서) 맨 끝 "적용 논문 설명" 절

## 2026-11-16 21:20 — 적용 논문 7편 공신력 확인

**질문**
> 근데 각 논문들이 믿음직한건지 확인 가능한가? 얼마나 공신력 있는지?

**답변 요약**
- 학회·발표 트랙과 인용 수(OpenAlex 2026-11-16 조회, RRF는 Semantic Scholar)로 확인. RRF(SIGIR 2009, 1,672회)·Zhang & Chen(FnTIR 서베이, 1,177회)·RAGAS(EACL 2024 데모, 972회)는 공신력 높음. GenMentor(WWW 2025, 84회)는 중간. PlanGlow(L@S 2025, 12회)·PathBuilder(ACL 2026 데모, 0회, 대조군 없음)는 최신이라 검증 부족. Abu-Rasheed(LAK24 워크숍 4쪽, 1회)는 가장 약함.
- GenMentor 영문 제목이 보고서에 적은 것과 같음을 확인.
- 권장: 전시에선 5장 근거를 "여러 연구의 아이디어를 조합"으로 말하고, 효과 근거는 우리 평가(0→100%, 사람 표본)로.

**수정 내용**
- 없음

## 2026-11-16 21:22 — 근거 보고서에 논문 공신력 표 넣기

**질문**
> 응

**답변 요약**
- 바로 앞 답변의 논문 7편 공신력 표(실린 곳·인용 수·평가)와 "5장은 아이디어 조합 + 효과는 우리 평가로" 권장 문구를 근거 보고서 "적용 논문 설명" 절 첫머리에 넣음.

**수정 내용**
- 전시 보드 근거 보고서(claude.ai 문서) "적용 논문 설명" 절

## 2026-11-16 21:26 — Zhang & Chen 서베이 원문 읽고 "초록 기준" 근거 보강

**질문**
> 야 근데 초록 기준이면 너무 안읽고 그냥 넣은거아님?

**답변 요약**
- 맞는 지적. 예전엔 PDF가 커서 초록만 보고 인용했음. 오늘 arXiv 전문(104쪽, 16.8MB)을 받아 PyMuPDF로 글자를 뽑고 우리 구현과 관련된 1.1·1.3·1.4·2.2·2.4·2.7·3.8·4.5절을 원문으로 읽음(모델별 3.1~3.7절은 안 읽음).
- 확인한 것: 특징 기반 설명(2.2, 사용자 연구에서 효과·신뢰와 관련), 비추천 설명을 같이 주면 설득력이 오른다는 문장 설명(2.4), 사후 설명도 사실이어야 한다("not fake", 3.8). 우리 "겹치는 기술 / 부족한 기술과 이유 / 지어낸 줄 삭제"와 대응. 한계: 서베이라 자체 실험 없음, 채용 추천은 직접 다루지 않음.
- 이 PC 전역 Python에 PyMuPDF 설치함(pip install pymupdf, 추출용).

**수정 내용**
- 전시 보드 근거 보고서(claude.ai 문서) — "적용 논문 설명" 3번 전면 재작성, 4장 표 "(초록 기준 인용)" 문구 교체
- 전시 보드 4장(compare.html) 슬라이드 메모 — "초록 기준 인용" 삭제, 원문 절 번호로 근거 표기(버전 25)
- `docs/research/관련연구_및_평가설계.md` — 5절 Zhang & Chen 행 "못 읽음" → 원문 확인 내용

## 2026-11-16 21:31 — 적용 논문 7편이 우리 프로젝트에 얼마나 맞는지 검토

**질문**
> 그러면 우리 프로젝트에 이게 얼마나 적합한지 봐봐

**답변 요약**
- 문제 설정·방법·데이터가 우리와 얼마나 같은지로 판단. 매우 적합: RRF(학습 데이터 없는 키워드+벡터 합치기 그대로), GenMentor(공고 목표 기술 vs 이력서 → 갭 → 학습 경로, 가장 가까운 연구). 적합: RAGAS(우리 챗봇이 RAG 구조, 단 영어 데이터로 검증된 도구), PlanGlow(날짜별 계획·근거·검증 자료·하루 시간 입력). 부분 적합: Zhang & Chen(개념 근거는 맞지만 서베이 핵심인 행동 데이터 기반 설명 모델은 안 씀, 채용 분야 아님), PathBuilder(판정 후 다시 쓰기 구조만), Abu-Rasheed(문제에서 출발하는 아이디어만, 지식그래프·MDP는 안 씀).
- 논문 근거가 없는 우리 설계: 회사 가치 분석, 시간 ÷ 하루 공부 시간 = 기간, 밀린 학습 재배치 — "직접 설계"라고 말해야 함.
- 검증: 분석만, 수정 없음.

**수정 내용**
- 없음

## 2026-11-16 21:38 — "적용 정도"가 아니라 "논문 자체가 우리 프로젝트에 맞는지"로 다시 평가

**질문**
> 그 논문을 얼마나 적용시켰냐가 아니라 해당 논문이 우리 프로젝트에 적합한지인데 그거 말한거 맞지?

**답변 요약**
- 앞 답변은 "얼마나 가져다 썼나"가 섞여 있었음을 인정하고, 논문이 다루는 문제·상황이 우리와 맞는지(인용 근거로 타당한지)만으로 다시 평가.
- 매우 적합: GenMentor(공고 목표 기술 vs 이력서 → 학습 경로, 같은 문제), RRF(정답 데이터 없는 하이브리드 검색 합치기). 적합: RAGAS(정답 없는 RAG 챗봇 평가, 영어 검증 한계), PlanGlow(개인 맞춤 날짜별 학습 계획), Zhang & Chen(점수 대신 이유를 보여 주는 추천 분야 그 자체 — 앞 답변의 "부분 적합"을 올림). 보통: Abu-Rasheed(학습 경로 추천은 같지만 학습자가 쓴 문제 기반·소규모 워크숍), PathBuilder(학습 경로 품질 관리는 같지만 진단 시험 기반 교과 학습).
- 검증: 분석만.

**수정 내용**
- 없음

## 2026-11-16 21:43 — "설명 가능한 추천" 표기를 "Explainable Recommendation"으로

**질문**
> Explainable Recommendation: A Survey and New Perspectives
> 제목 이거인데 Explainable Recommendation 이렇게 바꾸자

**답변 요약**
- 보드 4장 적용 연구 칸 이름을 "Explainable Recommendation"으로(한 줄에 들어가는 것 로컬 렌더로 확인, 버전 26). 근거 보고서도 논문 이름으로 쓰인 4곳(4장 표, 공신력 표, 그 아래 문장, 논문 설명 제목)을 바꾸고, 설명 문단 첫 언급은 "Explainable Recommendation(설명 가능한 추천)"으로 뜻을 남김.

**수정 내용**
- 전시 보드 compare.html, 전시 보드 근거 보고서(claude.ai 문서)

## 2026-11-16 22:12 — 적용 논문만 다루는 새 보고서 작성

**질문**
> 보고서 새로 만들어서 논문 연구에 대한것만 써봐 자세하게
> 해당 논문은 어떠한 논문인지 자세히 쓰고 어느부분을 가져와서 사용했다 이렇게

**답변 요약**
- 새 claude.ai 문서 "Future Drive 적용 논문 보고서" 작성. 논문 7편(RRF·RAGAS·Explainable Recommendation·GenMentor·PlanGlow·PathBuilder·Abu-Rasheed 외)마다 서지·링크·공신력, "어떤 논문인가"(방법·평가 결과·한계), "우리가 가져온 부분"(코드 위치 포함), "가져오지 않은/다르게 한 부분". 마지막 정리 표(인용·공신력·적합도·가져온 핵심)와 논문 근거 없는 우리 설계 4가지.
- 근거: docs/research/관련연구_및_평가설계.md 5·6절(원문 확인 노트), 오늘 Explainable Recommendation 원문 확인, OpenAlex로 PlanGlow·PathBuilder·Abu-Rasheed 정식 제목·저자 확인. 논문 수치는 원문 확인 노트에 있는 것만 씀. RAGAS의 답변 관련성·근거 관련성 계산 방식 설명은 원문 노트에 없어 기억 기반(확인 필요).

**수정 내용**
- 새 문서(claude.ai) — 저장소 파일 수정 없음

## 2026-11-16 22:50 — 논문별로 코드로 구현했는지, 프롬프트로만 했는지 확인

**질문**
> 야 근데 RPF 같은건 함수가 있어서 저거 적용한거 알겠는데 나머지는 뭐 프롬프트로 해놓은거임?

**답변 요약**
- frontend/api/roadmap.py를 확인해 논문별로 구분. 코드만: RRF(_rrf_merge), RAGAS(eval 스크립트, 서비스 밖). 코드 + 프롬프트: Explainable Recommendation(일치·부족 기술은 코드 계산, 이유 문장은 프롬프트, 지어낸 줄은 코드 삭제), GenMentor(갭 계산·_learner_profile·RELATED_TECHS 출발 수준은 코드, 계획 작성은 프롬프트), PlanGlow(목표·이유·산출물·완료 기준은 프롬프트로 쓰게 하고 _validate_plan이 빠졌는지 검사, 자료 링크는 LEARNING_RESOURCES 코드, 기간은 _apply_hours 코드), PathBuilder(판정은 LEARNING_JUDGE_PROMPT, 기준 7점·다시 쓰기·나빠지면 버리기는 코드), Abu-Rasheed(공통 과제는 ANCHOR_PROJECT_PROMPT, _check_anchor가 기술 이름 맞추기·빠진 기술 확인).
- 프롬프트로만 된 부분: 할 일 내용 자체, AI 코멘트 이유 문장, 공통 과제 내용, 판정 점수. 실제로 지켜졌는지는 코드 검사와 eval/learning 평가(완료 기준 0→100%)로 확인.

**수정 내용**
- 없음

## 2026-11-16 22:56 — 적용 논문 보고서에 "어떻게 적용했나" 절 추가

**질문**
> 어떻게 적용한건지 자세하게 설명하는 구역을 만들어서 설명좀

**답변 요약**
- "Future Drive 적용 논문 보고서"의 정리 절 앞에 "어떻게 적용했나 — 코드와 프롬프트의 역할 나눔" 절 추가. 논문별 코드/프롬프트/확인 방법 요약 표, RRF(검색 처리 순서·상수), RAGAS(평가 스크립트 흐름), Explainable Recommendation(코드 사실 계산 → 프롬프트 이유 → 코드 후처리), 학습 계획 0~7단계 표(단계마다 코드·프롬프트 구분, 함수·프롬프트 이름, 출처 논문), 프롬프트에만 맡긴 부분과 확인 방법.
- 근거: frontend/api/chat.py(_rrf_merge, RRF_K, VECTOR_WEIGHT), roadmap.py(_learner_profile, ANCHOR_PROJECT_PROMPT, _check_anchor, _start_levels, _order_techs, _apply_hours, _validate_plan, LEARNING_JUDGE_PROMPT, _review_plan, LEARNING_RESOURCES, _anchor_row/_plan_rows)를 직접 읽고 작성.

**수정 내용**
- 적용 논문 보고서(claude.ai 문서) — 저장소 파일 수정 없음

## 2026-11-16 23:13 — 적용 논문 보고서에 "코드 해설" 탭 추가

**질문**
> 그럼 전체 코드도 써서 어느부분이 어디를 담당하는지까지 가능?

**답변 요약**
- 적용 논문 보고서에 두 번째 탭 "코드 해설" 추가(본문 "어떻게 적용했나" 절에서 탭 링크). chat.py 1,724줄·roadmap.py 2,298줄 전체는 논문과 무관한 코드가 대부분이라, 논문과 이어진 함수는 통째로, 긴 프롬프트는 핵심 줄만 옮기고 줄마다 ①② 번호 + 번호별 "담당 / 논문과의 관계" 표.
- 다룬 코드: RRF(search_jobs·_vector_job_ids·_rrf_merge·상수), RAGAS(eval/ragas_chatbot.py build_metrics·evaluate_case), Explainable Recommendation(_gap_analysis·_tech_key·_explain·_drop_invented_gap_lines·_replace_unlisted_gap_lines), 학습 계획 0~3단계(_learner_profile·ANCHOR_PROJECT_PROMPT·_generate_anchor_project·_check_anchor·_start_levels·_order_techs), 4·6단계(LEARNING_PLAN_SYSTEM_PROMPT·_apply_hours·LEARNING_RESOURCES·_todo_detail), 5단계(_validate_plan·LEARNING_JUDGE_PROMPT·_judge_learning_plan·_review_plan·_rewrite_plan).
- 코드를 읽다 확인한 점: search_jobs는 RRF로 뽑은 최대 10개를 "내 기술과 겹치는 기술 수"로 다시 정렬해 카드 순서를 정함 → 화면 순서는 RRF만으로 정해지지 않음. 검색 평가(eval/retrieval/pool.py)는 _rrf_merge를 직접 불러 재정렬 전 순위를 채점함(보드 63→88%는 RRF 순위 성능). 보고서에 명시.

**수정 내용**
- 적용 논문 보고서(claude.ai 문서) "코드 해설" 탭 — 저장소 파일 수정 없음

## 2026-11-17 00:10 — Explainable Recommendation이 기계학습을 요구하는지 설명

**질문**
> 3번째 연구가 잘 이해가 안되는데 결국 이 논문에서 기계학습을 시켜야한다는거야?

**답변 요약**
- 아니라고 설명. 서베이는 "설명을 무엇으로 어떻게 보여 주나"(정보원·표시 방식)와 "무슨 모델로 만드나" 두 축으로 연구를 분류할 뿐, 학습을 요구하지 않음. 소개된 방법 중 다수가 기계학습 모델이지만, 내용 기반 특징 매칭(2.2, Vig 영화 태그), 템플릿 문장(2.4), 사후 통계 설명(3.8 "친구 70%가 구매")처럼 학습 없는 방식도 포함.
- 우리 위치: 표시 방식 축 = 특징 기반 설명(겹치는·부족한 기술) + 생성형 문장 설명(Gemini, 이미 학습된 모델을 그대로 씀). 모델 축 = 규칙 기반 비교 + 사후 설명에 가까움, 우리가 학습시킨 모델은 없음. 학습 기반 방법은 클릭·평점 데이터가 없어 안 씀(보고서 "가져오지 않은 부분"에 이미 적음).
- 검증: 설명만.

**수정 내용**
- 없음

## 2026-11-17 00:13 — Explainable Recommendation "우리와 관련 있는 내용" 쉽게 다시 쓰기 + 특징 추출 질문

**질문**
> (보고서의 "우리와 관련 있는 내용" 목록 붙여넣기) 이거 너무 뭐라는지 헷갈려
> • 특징 기반 설명 (2.2절): ...
> 이거는 특징을 추출한다는건데 사용자의 프로필에서 특징 추출하는법에 대해선 안나옴?

**답변 요약**
- 원문 2.2절을 다시 확인: 이 절은 "겹치는 특징을 보여 주는 방식"만 다루고 추출 방법은 다루지 않음. 예시는 영화 장르·태그·나이·성별처럼 이미 데이터로 있는 특징. 리뷰에서 특징을 뽑는 방법(감성 분석 + 행렬 분해 학습, EFM)은 3.2절 모델 쪽 개별 연구로 소개됨.
- 우리는 특징을 추출하지 않음: 사용자 기술은 직접 입력(usertech), 공고 기술은 원티드 태그 + 본문을 기술 사전(997개)과 대조(jobtech, backfill_jobtech.py).
- 보고서 "우리와 관련 있는 내용" 4항목을 쉬운 말 + "우리 경우" 하위 줄로 다시 쓰고, 특징 추출 설명을 2.2절 항목에 추가. Vig 예시는 원문에 없는 태그 이름을 넣지 않게 일반 설명으로 고침.

**수정 내용**
- 적용 논문 보고서(claude.ai 문서) 3번 논문 절 — 저장소 파일 수정 없음

## 2026-11-17 00:16 — "사실만 쓰게" 코드로 어떻게 막았는지 설명

**질문**
> 부족한 기술 목록은 코드가 계산하고 AI는 그 사실 위에서만 이유를 씁니다. 공고 본문에 없는 기술을 "필요하다"고 지어낸 줄은 코드가 지우거나 정해진 문장으로 바꿉니다.
> 어떻게 사실만 만들게 코드로 지정한거?

**답변 요약**
- roadmap.py 확인 후 3겹으로 설명: ① 입력을 코드가 정함(_gap_analysis의 gap·owned·missing_in_resume, _unlisted_in_job으로 업무·자격·우대 본문에 이름이 없는 요구 기술 선별) ② 프롬프트로 "목록 이름만" 지시 ③ 생성 뒤 코드 후처리(1248~1249줄): _drop_invented_gap_lines(부족한 기술 이름이 하나도 없는 줄 삭제), _replace_unlisted_gap_lines(본문에 없는 기술만 다룬 줄 → UNLISTED_LINE 고정 문장). 이름 비교는 _mentions(짧은 이름은 단어 경계).
- 한계도 명시: 후처리는 [우선 보완할 기술] 항목에만 적용, 이름이 들어 있는지만 보고 이유 문장의 참·거짓은 검사 못 함, 다른 항목(강점·이력서 보완·자격증·프로젝트)은 프롬프트에만 의존. 그래서 보고서의 "사실 위에서만 이유를 씁니다"는 과장 — 고칠지 물어봄.

**수정 내용**
- 없음

## 2026-11-17 00:18 — 적용 논문 보고서의 "사실만 쓴다" 과장 문구 고치기

**질문**
> ㅇㅇ

**답변 요약**
- 앞 답변 제안대로 적용 논문 보고서 3번 논문 절 수정: "AI는 그 사실 위에서만 이유를 씁니다" → "재료는 코드가 정하고, 지어낸 것 중 이름으로 잡을 수 있는 일부를 코드가 걸러낸다"(+ _unlisted_in_job 함수명). "우리 경우" 줄, "어떻게 적용했나"의 "사실 아닌 문장 제거" → "지어낸 줄 일부 제거"로 맞춤.
- 한계 2개 추가(논문 절 "가져오지 않은 부분과 한계", "어떻게 적용했나" 3번): 검사는 [우선 보완할 기술] 항목만, 이름 있는 줄의 이유가 맞는지는 못 봄.

**수정 내용**
- 적용 논문 보고서(claude.ai 문서) — 저장소 파일 수정 없음

## 2026-11-17 00:21 — GenMentor "상관 0.38~0.52" 뜻 설명 + 보고서 문구 수정

**질문**
> 4 연구에서 (평가·주목할 결과 두 줄 인용) 이렇게 되어있는데 연구 결과 gpt로 생성한 것이 상관관계가 0.5로 절반이였다는거임?

**답변 요약**
- 아님. 0.38~0.52는 GPT가 만든 결과물의 정답률이 아니라, 같은 학습 경로를 GPT-4o(채점자)와 사람 전문가가 각각 채점한 점수 사이의 상관계수. 0~1 범위에서 "대체로 같이 오르지만 어긋나는 경우가 꽤 많다" 수준이고 "절반이 맞았다"는 뜻이 아님. 예전 문구 "약했습니다"는 보통 '중간 정도'로 보는 값이라 표현을 고침.
- 확인 못 한 점: 원문 노트에 상관계수 종류(피어슨/스피어먼)와 계산 단위가 적혀 있지 않음.

**수정 내용**
- 적용 논문 보고서(claude.ai 문서) 4번 GenMentor "주목할 결과" 문장

## 2026-11-17 00:24 — GenMentor 원문에서 상관계수 확인 + 보고서·연구 문서 수정

**질문**
> 해줘

**답변 요약**
- arXiv 2501.15749 PDF를 받아 원문 확인. 부록 A.2 표 3: **피어슨** 상관, 출력 항목마다 20개(파이썬 개발자 직무) 표본, 사람 2명 독립 채점 평균과 GPT-4o 점수 비교. 목표 정렬 0.51·진행성 0.47·학습 경로 몰입 0.39·내용 품질 0.52·목표 관련성 0.46·내용 몰입 0.38·개인화 0.42, 7개 중 5개 유의(경로 몰입·개인화는 비유의). 저자 해석은 "비교적 일치" — 예전 우리 문구 "약함"은 저자 해석과 반대 뉘앙스였음.
- 같이 확인하다 발견한 오류: "사람 선호 30건 중 22건"은 부족한 기술 항목만의 값. 실제는 5명×목표 6개=30건씩, 부족한 기술 22·학습 경로 17·학습 내용 24. "직원 20명 4.3/5"는 배포 설문 전체 만족도 4.3±0.7로 맞음.
- 보고서 GenMentor 평가 항목을 원문 기준으로 다시 쓰고(자동 채점 / 사람 선호 / 배포 설문 / AI-사람 상관), "우리가 가져온 부분"의 "상관이 약하다" 문구도 고침.

**수정 내용**
- 적용 논문 보고서(claude.ai 문서) 4번 GenMentor 절
- `docs/research/관련연구_및_평가설계.md` — 6-2절 GenMentor 행, 6-4절 주의 문장

## 2026-11-17 00:26 — GenMentor 수치 오류가 적용 자체의 문제인지 답변

**질문**
> 엥 그럼 우리 지금 연구 적용 제대로 못한거임?

**답변 요약**
- 아님. 고친 건 논문 수치를 "옮겨 적은" 부분(30건 중 22건 범위, 상관 해석 문구)이고, 코드·설계에 가져온 것(공고 목표 기술 − 내 기술에서 출발, 아는 것 건너뛰기, 평가 기준 2개, 사람 표본 확인)은 그대로 유효. 상관 해석이 "약함"이든 "비교적 일치"든 사람 확인을 둔 결정은 보수적이라 문제없음. 보드에는 GenMentor 수치를 쓰지 않음.
- 진짜 약점은 따로: 사람 확인 표본이 작음(학습 계획 1건), 퀴즈 결과로 경로 재조정은 안 가져옴.

**수정 내용**
- 없음

## 2026-11-17 00:28 — GenMentor 정정·약점을 두 보고서에 반영

**질문**
> 오케이 그럼 이거 반영좀 해주라

**답변 요약**
- 적용 논문 보고서: GenMentor 평가 목록 아래 "수치 정정(2026-11-16)" 인용 상자(소개 문장만 고쳤고 가져온 코드·설계는 변동 없음, 보드엔 GenMentor 수치 없음), "정리" 절에 "알려진 약점" 2개(학습 계획 사람 확인 공고 1건 — Claude 8건 채점 2.95→4.32 vs 사람 1건 2.43→3.57, 퀴즈 기반 재조정 없음).
- 전시 근거 보고서에도 같은 오류(30건 중 22건, 상관 "약함")가 있어 원문 기준으로 고침.

**수정 내용**
- 적용 논문 보고서(claude.ai 문서) GenMentor 절, 정리 절
- 전시 보드 근거 보고서(claude.ai 문서) 적용 논문 설명 GenMentor 2항목

## 2026-11-17 00:33 — LEARNING_RESOURCES(공식 문서 링크 54개) 설명과 목록 제공

**질문**
> 미리 접속을 확인한 공식 문서 링크 54개(LEARNING_RESOURCES) 중에서 코드가 붙이고, 목록에 없으면 링크를 달지 않습니다.
> 이거는 뭐임? 나도 링크 줘봐

**답변 요약**
- roadmap.py 1352줄 LEARNING_RESOURCES: 기술 이름 → 공식 문서/튜토리얼 주소 사전. 추천학습 할 일 설명(learning_todo.detail)에 "자료: 링크"로 붙음. AI가 강의·책 이름을 지어내던 문제(10/25 점검) 때문에 AI는 자료를 안 쓰고 코드가 이 사전에서만 붙임(PlanGlow 방식). 54개 키, 주소는 52개(Spring/Spring Framework, Vue/Vue.js가 같은 주소). 11/7에 전부 접속 확인, Photoshop·MySQL·Tableau는 접속 거부로 뺌.
- 오늘(11/17) 다시 접속 확인: 51개 200, Adobe Illustrator만 403(자동 접속 차단으로 보임, 브라우저 확인 필요). 목록 전체를 채팅에 제공.

**수정 내용**
- 없음

## 2026-11-17 00:45 — 공식 문서 링크 목록을 보고서에 추가

**질문**
> 이것도 넣자

**답변 요약**
- 적용 논문 보고서 "코드 해설" 탭 5절(PlanGlow) 표 아래에 "자료 링크 전체 목록 LEARNING_RESOURCES" 소절 추가: 54개 기술 · 52개 주소를 분야별 표로, 11/7 접속 확인·제외 3개(Photoshop·MySQL·Tableau)·11/17 재확인(Adobe Illustrator만 403) 기록.

**수정 내용**
- 적용 논문 보고서(claude.ai 문서) 코드 해설 탭 — 저장소 파일 수정 없음

## 2026-11-17 01:58 — 적용 논문 6편 다운로드 + 절별 번역 문서

**질문**
> 야 논문 읽어보게 다운해서 번역좀 해주라
> (범위 질문에) 긴거 빼고 해줘 그럼 / 절별 상세 번역

**답변 요약**
- 104쪽 서베이(Explainable Recommendation)를 뺀 6편(RRF·RAGAS·GenMentor·PlanGlow·PathBuilder·Abu-Rasheed) PDF를 C:\Users\User\Downloads\FutureDrive_적용논문 에 1~6번으로 받음(저장소엔 안 올림 — 저작권). PyMuPDF로 글자를 뽑아 절별 상세 번역(표·수치·식은 원문 그대로, 참고문헌 제외, 〔 〕는 번역자 설명, 탭 끝에 "우리와의 연결").
- 새 claude.ai 문서 "적용 논문 번역 (6편)": 목록 탭 + 논문별 탭 6개.
- 번역하며 발견한 기존 보고서 오류 2건 수정: ① PathBuilder 제1저자는 Arana(Alis는 8번째) — 적용 논문 보고서 서지 고침 ② PlanGlow 계획 품질은 교육자 2명이 기준을 만들고 1명(E1)이 채점(5.5절) — 적용 논문 보고서·전시 근거 보고서·docs/research 문서의 "교육자 2명이 채점" 고침. 그 밖에 기록: GenMentor 기술 식별기는 LinkedIn 채용공고 1만 건으로 미세조정한 LLM, PathBuilder 채점자 결과는 사람이 따로 검증하지 않음(논문 한계 3번째).

**수정 내용**
- 새 문서(claude.ai) "적용 논문 번역 (6편)"
- 적용 논문 보고서·전시 근거 보고서(claude.ai) — 위 2건
- `docs/research/관련연구_및_평가설계.md` — 6-2절 PlanGlow 채점자 수

## 2026-11-17 02:29 — 서베이 논문(Explainable Recommendation) 번역 추가

**질문**
> 이제 나머지 그것도 번역좀

**답변 요약**
- 앞서 "긴 거 빼고"로 제외했던 Zhang & Chen(2020) 서베이 "Explainable Recommendation: A Survey and New Perspectives"(104쪽)를 논문 번역 문서(claude.ai 문서)의 7번 탭으로 절별 번역함 — 초록, 1장(소개)~7장(결론) 전부.
- 3장(모델) 중 논문마다 하나씩 소개하는 부분은 논문당 1~2문장으로 줄였고, 참고문헌은 뺐음. 끝에 "우리와의 연결"(특징 기반 설명 2.2절, 생성형 문장 설명·비추천 설명 2.4절, "사후 설명도 사실이어야 한다" 3.8절, 사용자 연구는 아직 안 함)을 붙임.
- 목록 탭에 7번 행을 추가하고 소개 문구와 문서 제목을 "7편"으로 고침(적용 논문 번역 (7편)).
- 검증: 원문 PDF 텍스트(arXiv 1804.11192)를 장별로 읽고 번역. PDF는 로컬 다운로드 폴더에 저장하지 않음(저작권 — GitHub에도 안 올림).

**수정 내용**
- 없음 (claude.ai 문서만 수정)

## 2026-11-17 03:07 — 논문 번역 7편마다 "쉽게 풀어 쓴 설명" 추가

**질문**
> 야 각각의 논문 마지막에 해당 논문을 쉽게 풀어서 써봐 그렇다고 너무 생략하지는 말고 어떤 원리인지는 알도록 해줘야함

**답변 요약**
- 번역 문서(claude.ai, "적용 논문 번역 (7편)")의 1~7번 탭 맨 끝에 "쉽게 풀어 쓴 설명" 절을 하나씩 붙임. 각 절은 어떤 문제를 푸나 → 작동 원리(단계별) → 얼마나 잘 됐나 → 느슨하게 봐야 할 점·우리와의 관계 순서.
- 원리가 보이도록 예시를 넣음: RRF는 공고 3개로 1/(60+r) 직접 계산, k=60의 이유, RAGAS는 충실도·답변 관련성·문맥 관련성 계산 예(오펜하이머·PSLV), GenMentor는 미세조정이 기술 찾기 한 곳뿐이라는 점과 가상 학생 피드백 루프, PlanGlow는 초안→비평→개선과 유튜브 링크 확인, PathBuilder는 숙달도·Hake g 계산 예와 채점자 루프, Abu-Rasheed는 지식 그래프·임시 연결·MDP, 서베이는 설명 종류 표·EFM·사후 설명의 위험.
- 약점도 같이 적음: PathBuilder는 대조군 없음 + 채점자 통과율 100%라 다시 쓰기가 실제로 돈 예가 없음, Abu-Rasheed는 팀원 3명·문제 10개 개념 증명이고 MDP 점수 계산법이 논문에 없음, PlanGlow는 계획 자체의 성능 차이는 유의하지 않음.
- 검증: 각 탭 번역 본문과 대조해서 씀. 서베이의 EFM 설명은 원문 그림 3.1 설명으로 확인. PathBuilder 배포처를 "대학·자격시험"이라고 썼다가 원문에 그런 말이 없어 "필리핀 연구진이 실제 학생에게 배포"로 고침. 오타(짰는지·없앴다·꾸리고) 같이 수정.

**수정 내용**
- 없음 (claude.ai 문서만 수정)

## 2026-11-17 03:15 — RRF 설명에 약점 절 추가

**질문**
> RRF는 약점 없음?

**답변 요약**
- 있음. 앞 요청에서 RRF 탭만 "느슨하게 봐야 할 점"을 빠뜨려서 다른 탭과 맞춰 추가함.
- 논문 안에서 확인되는 약점: TREC 3·LETOR에서 CombMNZ가 더 높았고 TREC 9에선 사람이 개입한 시스템이 훨씬 높음(항상 1등은 아님), 2쪽 논문이라 잘 되는 이유는 저자 추측뿐, k=60은 예비 실험 하나로 정함, 시스템 30개 안팎을 합친 실험이라 2개만 합치는 우리와 환경이 다름.
- 식의 성질에서 오는 약점: 점수 크기를 버림(0.95와 0.66이 거의 같은 대우), 목록 하나가 엉망이면 그대로 섞임(우리 키워드 검색이 최신순이라 "게임 마케터"가 섞였고 → 벡터 가중치 2배), 맞는 게 없어도 상위 결과를 내놓음(→ 유사도 기준값 0.65, 그래도 "소 키우는 일" 사례), 한 목록에만 있는 좋은 문서가 불리함.
- 검증: 수치는 논문 표 2·3 원문으로 확인.

**수정 내용**
- 없음 (claude.ai 문서 1번 탭만 수정)

## 2026-11-17 03:21 — 적용 논문 보고서에 "AI 동작별 알고리즘" 탭 추가

**질문**
> 야 그럼 이제 각 AI동작들 알고리즘을 쓰고 어느부분애 해당 연구가 적용되는지 보고서에 써줘

**답변 요약**
- "Future Drive 적용 논문 보고서"(claude.ai 문서)에 세 번째 탭 "AI 동작별 알고리즘"을 만들고 첫 탭에서 링크함. 기존 탭은 논문 기준 정리라, 이번엔 반대로 AI 동작 8개(챗봇 공고 검색·공고 상세 질문·직무 준비 분석·공부 계획, 비교분석, 추천 공고, 추천학습 학습 계획, 이력서 PDF 분석)마다 알고리즘을 단계별로 쓰고 각 단계에 [코드]/[AI] 표시와 적용 논문(📄)을 붙임. 맨 위에 동작 × 논문 표, 맨 아래에 "코드로 들어간 연구 / 프롬프트로 들어간 연구 / 평가에 쓴 연구 / 논문 근거 없는 우리 설계" 정리.
- 근거: chat.py(search_jobs, referenced_job_ids/prefetch, analyze_role_requirements, create_study_plan), roadmap.py(_roadmap_events, _gap_analysis, _learning_events, _plan_context, _review_plan, _validate_plan), match.py(candidate_job_ids, tech_score, 가중치 0.50/0.35/0.15)를 직접 읽고 씀.
- 주의: 추천 공고(match.py)·PDF 분석은 적용 논문이 없다고 명시. GenMentor의 직무 준비 연결은 "채용공고에서 목표 기술을 뽑는다"는 발상 수준(그쪽은 LLM 미세조정, 우리는 공고 수 집계)이라고 적음.

**수정 내용**
- 없음 (claude.ai 문서만 수정)

## 2026-11-17 03:26 — AI 동작별 알고리즘 탭: 논문 적용 단계 제목을 빨간색으로

**질문**
> 우리 설계 아닌부분에 두 순위 합치기 제목 색 빨갛게 해줘

**답변 요약**
- "두 순위 합치기"처럼 논문이 적용된 단계 제목 15개를 빨간 글씨로 바꿈(①의 두 순위 합치기·내 스펙 순 재정렬, ③의 공통 요구 항목 세기·이미 가진 것 빼기, ④ 입력 칸, ⑤ 부족한 기술 계산·이유 설명·사실 아닌 줄 정리, ⑥ 이유 표시, ⑦ 0·1·2·4·5·6단계). "우리 설계" 단계는 검은색 그대로.
- 표시 규칙에 "빨간 제목 = 논문 적용 단계" 한 줄 추가.
- 검증: 문서 편집 결과(ack)에서 15개 모두 색 표시 확인. 화면 렌더링은 직접 보지 못함.

**수정 내용**
- 없음 (claude.ai 문서만 수정)

## 2026-11-17 03:27 — "내 스펙과 일치" 표시가 설명 가능한 추천 적용이 맞는지 질문

**질문**
> • 📄 설명 가능한 추천(2.2절, 특징 기반 설명) — 카드에 점수 대신 "내 스펙과 일치: Java, Python"처럼 겹치는 기술 이름을 보여 줍니다.
> 이부분 근데 그냥 코사인 유사도처럼 단순 비교 아냐?

**답변 요약**
- 맞음. 계산은 코사인 유사도보다도 단순한 기술 이름 집합의 교집합(chat.py search_jobs의 matchedSkills, match.py의 job_tech_names & user_tech_names). 서베이에서 가져온 건 알고리즘이 아니라 "점수 대신 겹치는 특징을 이유로 보여 준다"는 표시 방식뿐. 서베이의 특징 기반 설명(EFM 등)은 리뷰에서 특징·감성을 뽑고 사용자별 특징 중요도를 학습하는데, 우리는 그 계산 없이 공고 기술 태그와 내 기술을 그대로 비교. 보고서에 "형식만 따름, 계산은 단순 교집합"으로 낮춰 쓰는 게 정확하다고 제안.
- 덤으로 발견: 이 교집합은 이름이 글자까지 같아야 맞음("aws"/"AWS", "NodeJS"/"Node.js"는 불일치). 비교분석(roadmap.py)은 _tech_key로 대소문자·점·하이픈을 무시하는데 챗봇 카드·추천 공고는 안 함 — 같은 기술이 비교분석에선 보유, 카드에선 미일치로 보일 수 있음. 수정은 안 함(사용자 확인 대기).

**수정 내용**
- 없음

## 2026-11-17 03:31 — "내 스펙과 일치" 이름 비교 규칙 통일 + 보고서 문구 낮춤

**질문**
> 둘다 해주라

**답변 요약**
- (앞 질문의 두 제안 실행) ① 코드: 챗봇 공고 카드(search_jobs·get_job_detail의 matchedSkills)와 추천 공고(match.py의 tech_score·matchedTechNames)가 기술 이름을 글자 그대로 비교하던 것을 비교분석과 같은 키(대소문자·공백·점·하이픈·밑줄 무시, +/#은 유지)로 바꿈. 화면엔 공고 쪽 표기를 그대로 보여 줌. 그래서 "aws"로 등록해도 "AWS" 공고에서 일치로 나오고, 비교분석(보유)과 카드(미일치)가 어긋나던 문제가 없어짐. 부수 효과: 추천 공고 정렬용 tech_score가 표기 차이만큼 조금 올라갈 수 있음(점수는 화면 비노출).
- ② 보고서(적용 논문 보고서): "AI 동작별 알고리즘" 탭 ①6단계·⑤1단계·⑥4단계와 첫 탭 "우리가 가져온 부분"에 "서베이에서 가져온 건 보여 주는 형식뿐, 계산은 이름 교집합이라 특징 중요도를 학습하지 않음"을 적음.
- 검증: 회귀 테스트 4개 추가(test_match.py 3개 — 표기 차이, 공고 쪽 표기 반환, C와 C#/C++ 구분 / test_chat_search.py 1개 — 카드 matchedSkills). pytest 357 통과·67 skip(통합·E2E는 키 필요해 skip). 이 PC엔 py310 환경이 없어 전역 Python 3.14로 돌림. 실제 화면·실제 DB로는 확인 안 함.

**수정 내용**
- `frontend/api/chat.py` — search_jobs·get_job_detail의 matchedSkills를 _tech_key 비교로
- `frontend/api/match.py` — tech_key·matched_tech_names 추가, tech_score와 두 응답의 matchedTechNames가 사용
- `tests/test_match.py`, `tests/test_chat_search.py` — 회귀 테스트 4개
- `CLAUDE.md` — 8번 챗봇 카드 설명에 비교 규칙 추가

## 2026-11-17 03:37 — 직무 준비 자격증 추출이 "○○기사"면 아무거나 잡는지 질문

**질문**
> 1.  [코드] 공통 요구 항목 세기 — 기술은 공고의 jobtech를, 자격증은 자격 요건·우대 사항 구간에서 이름 목록과 "○○기사/관리사" 끝말 규칙으로 찾아(extract_certificates) 공고 수로 셉니다. 살펴본 공고의 10% 이상(최소 2건)에 나온 것만, 기술 최대 8개·자격증 최대 6개(aggregate_role_requirements).
> 이러면 근데 이상한 전자 기사 막 이런 상관없는것도 나옴? 뒤에 기사니까?

**답변 요약**
- 아무 "기사"나 만들어 내지는 않음: 그 직무 공고들의 자격 요건·우대 사항에 실제로 적힌 글자에서만 찾고, 2건 이상 공고에 나와야 버튼에 뜸. 실제 DB(키워드 검색만, 읽기 전용)로 확인 — 백엔드 100건: 정보처리기사·정보보안기사 각 1건이라 안 뜸, 회계 100건: 전산회계 11·전산세무 10·재경관리사 7(뜸).
- 다만 끝말 규칙 오류 발견: ① 기사 앞 띄어쓰기를 허용해서 "홍보 기사 작성 경험" → "홍보기사"로 잡힘(테스트 문장), ② 실제 회계 공고에서 "경험회계사"가 잡힘(1건이라 화면엔 안 뜸), ③ 반대로 "공인회계사"·"세무사"·"회계사"는 앞 글자 정리 규칙 때문에 아예 못 잡음. 또 벡터 검색으로 비슷한 다른 직무 공고가 섞이면 그쪽 자격증이 2건을 넘을 수 있음(이번 확인은 벡터 검색 제외).
- 보고서 오류 정정: "10% 이상(최소 2건)"은 기술에만 해당하고 자격증은 고정 2건 기준이었음 → "AI 동작별 알고리즘" 탭 ③ 3단계 문구 수정.
- 코드는 안 고침(사용자 확인 대기).

**수정 내용**
- 없음 (claude.ai 문서 1곳만 수정)

## 2026-11-17 03:41 — 직무 준비 자격증 추출 규칙 보정

**질문**
> 일단 해줘

**답변 요약**
- (앞 질문에서 찾은 구멍 수정) `extract_certificates`: ① 끝말("기사" 등)은 이름에 붙어 있어야 함 — "홍보 기사 작성"→"홍보기사" 오매칭 제거 ② 앞말이 "경험·경력·업무·홍보·산업" 같은 일반 단어면 버림 ③ 공인회계사·세무사·공인노무사를 이름 목록으로 찾음(전엔 "공인"이 지워져 못 잡음, "회계사무소/세무사무실"은 제외). `aggregate_role_requirements`: 자격증 기준을 고정 2건 → 살펴본 공고의 5% 이상(최소 2건, `ROLE_MIN_CERT_SHARE`).
- 실제 DB로 수정 전후 확인(뜻 검색 포함, 읽기만, 질문 임베딩 4회 사용) 중 추가 발견·수정: 마케팅 공고의 "CPA"(전환당 비용 지표)가 공인회계사로 3건 잡힘 → 영문 CPA 제외, 네트워크 공고의 단독 "산업기사"가 자격증 이름으로 잡힘 → "산업" 앞말 제외.
- 최종 결과: 회계 121건 → 전산세무 11·전산회계 11·재경관리사 9·세무사 8·공인회계사 7(세무사·회계사는 전엔 안 잡히던 것), 네트워크 59건 → CCNP 13·CCNA 12·정보보안기사 5·CCIE/CISSP/네트워크관리사 4, 마케팅 148건 → 없음(JLPT 3건은 5% 미달). 트레이드오프: 백엔드 136건에서 정보처리기사는 2건이라 이제 안 뜸(예전 기준이면 떴음).
- 검증: pytest 360 통과·67 skip(회귀 테스트 3개 추가). 화면은 확인 안 함.

**수정 내용**
- `frontend/api/chat.py` — _KNOWN_CERTS에 공인회계사·세무사·공인노무사, _CERT_SUFFIX 띄어쓰기 제거·회계사/세무사/노무사 끝말 제거, _GENERIC_CERT_PREFIXES 추가, ROLE_MIN_CERT_SHARE=0.05
- `tests/test_chat_study.py` — 테스트 3개 추가
- `CLAUDE.md` — 직무 준비 설명에 보정 내용
- 적용 논문 보고서(claude.ai) "AI 동작별 알고리즘" 탭 ③ 3단계 문구

## 2026-11-17 03:45 — 보고서들에 오늘 코드 변경 반영

**질문**
> 보고서도 업데이트해

**답변 요약**
- 세 문서에서 오늘 바뀐 내용(자격증 추출 보정, 기술 이름 비교 규칙, "특징 기반 설명은 형식만")과 관련된 문구를 검색해 맞춤.
- 적용 논문 보고서 첫 탭: GenMentor "우리가 가져온 부분"에 챗봇 직무 준비 항목 추가(채용공고에서 목표 기술 뽑기 — GenMentor는 미세조정, 우리는 공고에 적힌 것을 코드로 집계, 기술 10%·자격증 5% 기준). "AI 동작별 알고리즘" 탭 ③ 3단계는 앞 작업에서 이미 수정(보정 규칙·5% 기준).
- 전시 보드 근거 보고서: 설명 가능한 추천 "우리가 가져온 것"의 "내 스펙과 일치"를 "특징 기반 설명의 형식(계산은 이름 비교, 특징 중요도 학습 안 함)"으로 낮추고, 오타("격치는"→"겹치는") 수정.
- 코드 해설 탭의 search_jobs 코드 발췌는 카드 만드는 부분을 "..."로 생략해서 바뀐 줄이 없어 그대로 둠.

**수정 내용**
- 없음 (claude.ai 문서 2개만 수정)

## 2026-11-17 03:47 — 비교분석 1단계의 논문 표시 2줄 삭제

**질문**
> • 📄 GenMentor(4.1.3절) — 필요 기술 − 보유 기술 = 기술 격차. 우리는 이 뺄셈을 LLM이 아니라 코드로 해서 "AI가 지어낸 부족 기술"이 나올 수 없습니다.
> • 📄 설명 가능한 추천(2.2절) — 가진 기술은 "보유"로 체크된 채, 부족한 기술은 체크리스트로 보여 줍니다(특징 기반 설명 형식 — 보유/부족 판단은 위의 이름 비교 코드).
> 이두개는 그냥 아예 뺴버리면 안되냐? 이게 논문 내용이라 보기도 어렵고 단순 비교하는거라 특별한 내용도 아니고

**답변 요약**
- 적용 논문 보고서 "AI 동작별 알고리즘" 탭 ⑤ 비교분석 1단계 밑의 두 줄 삭제, 1단계 제목을 빨강 → 검정(논문 적용 아님), 설명 끝에 "우리 설계(단순 비교라 논문 적용으로 보지 않음)" 표시, 맨 위 표 ⑤ 행의 GenMentor ● 삭제(⑤에는 5·6단계의 설명 가능한 추천만 남음).
- 같은 이유가 적용되는 곳이 더 있다고 알림(수정은 안 함): ③ 4단계 GenMentor(이미 가진 것 빼기), ① 6단계·⑥ 4단계 설명 가능한 추천 2.2절(겹치는 기술 이름), 첫 탭 GenMentor·설명 가능한 추천 절, 전시 보드 근거 보고서의 같은 문장.

**수정 내용**
- 없음 (claude.ai 문서만 수정)

## 2026-11-17 03:53 — 단순 비교를 논문 적용으로 적은 곳 전부 삭제

**질문**
> 어 이런거 다 빼

**답변 요약**
- 기준: 기술 이름 비교·뺄셈 같은 단순 비교는 논문 적용으로 보지 않는다.
- 적용 논문 보고서 "AI 동작별 알고리즘" 탭: ① 6단계·③ 4단계·⑥ 4단계의 논문 줄(설명 가능한 추천 2.2절, GenMentor 4.1.3절) 삭제, 세 단계 제목 빨강→검정, 맨 위 표에서 ①·⑥의 설명 가능 추천 ● 삭제(⑥ 추천 공고는 이제 적용 논문 없음), 정리의 "코드로 들어간 연구"에서 GenMentor 항목을 "채용공고 기반 목표 기술 뽑기"로 바꾸고 "논문 근거 없는 우리 설계"에 부족한 기술 계산·이미 가진 것 빼기·겹치는 기술 이름 표시 추가.
- 같은 문서 첫 탭: 설명 가능한 추천의 "우리 경우: 내 스펙과 일치" 줄과 "우리는 특징을 따로 추출하지 않습니다" 줄, "우리가 가져온 부분"의 특징 기반 설명 항목 삭제, 비교분석 코드 설명의 "→ 논문의 특징 기반 설명"을 "단순 비교라 논문 적용 아님"으로, 정리 표의 "특징 기반·비추천 설명"을 "비추천 설명"으로, GenMentor 항목 제목 "공고의 목표 기술 − 내 기술 = 부족한 기술에서 출발"을 "부족한 기술에서 출발해 학습 경로를 짜는 흐름"으로.
- 전시 보드 근거 보고서: 설명 가능한 추천 "우리가 가져온 것"의 겹치는 기술 이름 문장 삭제, 표의 "특징 기반 설명(2.2절)과" 삭제, GenMentor "우리가 가져온 것"에서 뺄셈 공식과 "LLM이 아니라 코드가 계산" 문장 삭제.
- 전시 보드 4장(비교분석): 적용 연구 문구 "점수 대신 가진·부족한 기술과 그 이유를 표시" → "점수 대신 부족한 이유를 문장으로 설명", 발표 메모에서 2.2절 언급 삭제. 보드에 내가 모르는 새 버전이 올라가 있어 현재 버전의 4장 파일을 받아 그 위에 고쳐 4장만 다시 올림(다른 장 그대로). 화면 캡처로 확인은 안 함(문구가 짧아져 넘칠 일은 없음).

**수정 내용**
- 없음 (claude.ai 문서 2개 + 전시 보드 4장)

## 2026-11-17 03:55 — 직무 준비의 GenMentor 연결도 삭제

**질문**
> (AI 동작별 알고리즘 탭 ③ 3단계 "공통 요구 항목 세기"와 그 밑 GenMentor 4.1절 줄을 붙여넣고) 야 이것도 근데 우리 많이 바뀢 ㅣ않음?

**답변 요약**
- 맞음. GenMentor 4.1절의 핵심은 채용공고 1만 건에 생각 과정(직무 → 핵심 업무 → 필요 기술)을 붙여 LLM을 미세조정한 것(재현율 0.42 → 0.67)이고, 우리는 공고 기술 태그를 공고 수로 세는 단순 집계라 학습·추론·AI가 없음. 겹치는 건 "필요 기술을 채용공고에서 찾는다"는 문제 설정뿐이라 앞서 뺀 단순 비교와 같은 기준으로 삭제.
- 적용 논문 보고서 "AI 동작별 알고리즘" 탭: ③ 3단계 GenMentor 줄 삭제, 제목 빨강→검정, 맨 위 표 ③ 행 GenMentor ● 삭제(③ 직무 준비는 이제 적용 논문 없음 — 뜻 검색 재사용 표시만), 정리의 "코드로 들어간 연구"에서 GenMentor 항목 삭제, "논문 근거 없는 우리 설계"에 "직무 공고의 기술·자격증 집계" 추가.
- 같은 문서 첫 탭: GenMentor "우리가 가져온 부분"의 "채용공고로 목표 기술 뽑기 (4.1절)" 항목 삭제.
- GenMentor로 남은 것: 추천학습 0단계 학습자 프로필(4.2절)·4단계 목표 정렬(프롬프트), 학습 계획 평가 기준(목표 정렬·개인화)과 AI 채점 사람 확인 절차(부록 A.2), "부족한 기술에서 학습 경로를 짜는 흐름".

**수정 내용**
- 없음 (claude.ai 문서만 수정)

## 2026-11-17 04:00 — 조원 커밋 받아오기 (병합)

**질문**
> 야 맞다 조원이 새로 한거 있어서 그거 부터 받아오자

**답변 요약**
- origin/main의 조원 커밋 2개(5c0d40f "배포용 수정" — Vercel 함수 크기 초과 해결: pymupdf<2 고정·vercel.json excludeFiles, 안 쓰는 frontend/vite-project 삭제 / 41537b3 "상세 공부계획 작성" — 학습 상세보기(차시별 수업 노트, POST /api/roadmap/lesson), 공부 계획 프롬프트 구체화)를 받아옴.
- 순서: 오늘 고친 미커밋 작업을 stash → pull(merge) → stash 다시 얹기. 로컬에 원격에 없는 커밋 2개(전시회 보드 작업 기록 등)가 있어서 병합 커밋 7b9d68f가 생김.
- 충돌은 DEVLOG.md만 두 번(병합 때, stash를 얹을 때) — 양쪽이 파일 끝에 항목을 붙여서. 두 번째는 양쪽 항목(조원 3·내 51)을 하나도 빼지 않고 시간순으로 섞어 합침. chat.py(조원은 공부 계획 프롬프트 1037~1260줄, 나는 검색·자격증 660~900줄)·CLAUDE.md는 자동 병합.
- 검증: pytest 373 통과·67 skip(조원 test_lesson 13개 포함), Vitest 92 통과. push는 안 함. 오늘 작업(chat.py·match.py·테스트·CLAUDE.md·DEVLOG)은 여전히 미커밋.
- 참고: 조원이 새 AI 기능(수업 노트 생성)을 넣어서 적용 논문 보고서 "AI 동작별 알고리즘" 탭에 아직 없음. 31번 SQL(learning_todo.guide) 실제 DB 적용 여부는 조원 기록상 미확인.

**수정 내용**
- DEVLOG.md — 병합 충돌 해결(시간순 합치기)

## 2026-11-17 04:03 — 공부 계획에 회사 업종 반영(웹 조사) 기능이 있는지 확인

**질문**
> 야 그 조원이 공부 계획 생성할때 해당 회사가 뭐하는지 웹으로 조사해서 예를들어 한국단자면 커넥터 연결 관련 전자 부품 프로젝트 이런거 생성하도록 한다했는데 그런거 있냐?

**답변 요약**
- 없음. main(오늘 받은 41537b3 포함)과 원격 브랜치 전부(dev_minsoo·hyeonjung0105·ccr-*)에서 웹 검색·Google Search 그라운딩 코드를 찾았지만 없음. DEVLOG·CLAUDE.md에도 그런 계획 기록 없음.
- 지금 공부 계획(chat.py job_plan_context)·수업 노트(roadmap.py _lesson_context)·추천학습(_job_context)이 받는 건 회사 이름 + 공고의 주요 업무·자격 요건·우대 사항뿐이고, 회사가 무엇을 하는지는 일부러 뺀 상태("[주요 업무]부터" 자름). 모델이 회사 이름만 보고 업종을 짐작할 수는 있지만 근거 없음.
- 그런데 웹 조사 없이도 쓸 재료가 DB에 이미 있음: 원티드 원본의 "회사·포지션 소개" 구간(예: 카이트다이나믹스 "공중 로보틱스 시스템을 개발하는 스타트업", 니어스랩 "자율비행 드론 + AI SaaS"). 이걸 300~400자로 잘라 프롬프트에 넣고 "미니 프로젝트는 이 회사의 제품·도메인을 닮게"라고 지시하는 안을 제안. 웹 검색(Gemini google_search)은 비용·지연·출처 검증 부담이 있어 회사 소개가 빈 공고에만 보조로 쓰는 안. 한국단자는 현재 DB에 공고가 없음.
- 코드는 안 고침(사용자 결정 대기).

**수정 내용**
- 없음

## 2026-11-17 04:04 — 조원 커밋이 기존 AI 코드를 고쳤는지 확인

**질문**
> 일단 그럼 냅두고 조원이 한게 기존 ai 코드를 수정한거임?

**답변 요약**
- 대부분 새로 추가. 커밋 9d41482..41537b3의 frontend/api 변경: roadmap.py +385줄(삭제 0 — 수업 노트 생성 LESSON_SYSTEM_PROMPT·_lesson_context·_lesson_prompt·_clean_lesson·_scale_timeline·_save_lesson·generate_lesson·POST /api/roadmap/lesson을 파일 중간에 새로 붙임), chat.py 기존 코드 2곳 수정(STUDY_PLAN_SYSTEM_PROMPT에 막연한 제목 금지·미니 프로젝트 규칙 추가 + JSON 형식에 project 칸, study_overviews에 "미니 프로젝트:" 줄), requirements.txt pymupdf<2 고정, vercel.json excludeFiles.
- 새 코드는 기존 함수(_generate_content, _learner_profile, _job_context, LEARNING_RESOURCES, _quota_info 등)를 재사용만 하고 바꾸지 않음. 기존 추천학습·비교분석·챗봇 검색 동작은 그대로. 공부 계획 생성만 프롬프트가 바뀌어 결과(할 일 제목, 계획 설명)가 달라짐.
- 보고서 관점: 수업 노트는 새 AI 동작, 공부 계획(④)은 프롬프트 규칙 추가 — 둘 다 적용 논문 근거는 없음.

**수정 내용**
- 없음

## 2026-11-17 04:08 — 적용 논문 보고서에 조원 작업(수업 노트·공부 계획 보강) 반영

**질문**
> 보고서 업데이트하자 해당 내용으로

**답변 요약**
- 적용 논문 보고서 "AI 동작별 알고리즘" 탭에 반영. ① ④ 공부 계획 2단계 설명에 조원 보강 규칙 추가(막연한 제목 금지·실제 이름 넣기, 미니 프로젝트 하나를 정해 만드는 순서로, 계획 설명에 "미니 프로젝트:" 줄) + 남아 있던 별표(** **) 표시 정리 ② "⑨ 수업 노트(학습 상세보기) — generate_lesson" 절 신설: 저장된 노트 재사용 → 재료 모으기(강의 계획표·공부 시간·이미 정한 프로젝트·공통 과제·학생 수준) → AI 노트 쓰기(교수 역할, 이번 차시 범위만) → 코드 정리·검사(따라 하기 없으면 재생성, 진행표 분 합 맞추기, 외부 URL 삭제) → 검증된 문서 링크 → 저장. 논문 근거는 자료 링크 단계(PlanGlow 영상 검증과 같은 원칙, ⑦ 6단계와 동일)만 빨간 제목, 나머지는 우리 설계 ③ 맨 위 표에 ⑨ 행(PlanGlow ●) ④ 정리의 "논문 근거 없는 우리 설계"에 수업 노트 생성 추가.
- 근거: 오늘 받은 roadmap.py의 LESSON_SYSTEM_PROMPT·_lesson_context·_lesson_prompt·_scale_timeline·_clean_lesson·_save_lesson·generate_lesson을 직접 읽고 씀. 확인 상태(테스트 13개, 실제 Gemini 2회, 31번 SQL·화면 미확인)는 조원 DEVLOG 기준.

**수정 내용**
- 없음 (claude.ai 문서만 수정)

## 2026-11-17 04:09 — 추천학습 1단계(공통 과제)와 Abu-Rasheed 연결 설명

**질문**
> (AI 동작별 알고리즘 탭 ⑦ 1단계 "공통 과제"와 그 밑 Abu-Rasheed 줄을 붙여넣고) 이거 뭔소리냐

**답변 요약**
- 1단계 쉽게: 기술을 따로따로 공부시키지 않고, 공고 주요 업무를 닮은 포트폴리오 과제 하나를 AI가 정함(이름·목표·구성요소 3~5개, 구성요소마다 쓰는 부족한 기술). 코드는 AI가 쓴 기술 이름을 부족한 기술 목록 이름으로 맞추고("Linux/UNIX"→"Linux"), 어느 구성요소에도 안 들어간 기술을 따로 표시(_check_anchor). 이후 할 일의 "과제" 단계가 이 과제를 조금씩 만드는 일이 됨.
- 논문 연결: Abu-Rasheed는 학습자가 쓴 현실 문제 글에서 배울 주제를 뽑아 경로를 짜는 연구 → "학습 기록이 아니라 풀어야 할 문제에서 출발"이 겹침(우리는 공고 업무를 그 문제로). 실제 방법(지식 그래프·MDP 경로 선택)은 안 가져옴.
- 짚은 점: 두 번째 문장 "프롬프트에 실제 데이터를 넣어 엉뚱한 출력을 줄이는 방식도 같다"는 LLM 쓰면 흔히 하는 일이라 논문 고유의 내용이라 보기 어려움 — 앞서 단순 비교를 뺀 기준이면 빼는 게 맞다고 제안. 수정은 안 함.

**수정 내용**
- 없음

## 2026-11-17 04:12 — 추천학습 1단계의 Abu-Rasheed 두 번째 문장 삭제

**질문**
> 어 해줘

**답변 요약**
- 적용 논문 보고서 "AI 동작별 알고리즘" 탭 ⑦ 1단계 Abu-Rasheed 줄에서 "프롬프트에 실제 데이터를 넣어 엉뚱한 출력을 줄이는 방식도 같습니다" 삭제(LLM 사용 시 일반적인 방법이라 논문 고유 내용 아님) — "문제(공고 업무)에서 출발"만 남김. 첫 탭·전시 근거 보고서에는 같은 주장이 없어 그대로.
- 확인 중 발견해 같이 고침: 전시 근거 보고서 Abu-Rasheed "가져오지 않은 것"의 "강화학습 경로 선택" → 논문 표현대로 "MDP(마르코프 결정 과정) 경로 선택", 이유도 "학습 기록·보상 데이터 없음" → "강좌를 잇는 지식 그래프가 없음".

**수정 내용**
- 없음 (claude.ai 문서 2개만 수정)

## 2026-11-17 04:12 — 추천학습 2단계(출발 수준) 설명 + 학습 생성이 막히는지 질문

**질문**
> (AI 동작별 알고리즘 탭 ⑦ 2단계 "출발 수준"과 PlanGlow 줄을 붙여넣고) 이부분은 뭔소리임? 알고있으면 우리 학습 생성 막히지 않음?

**답변 요약**
- 안 막힘. 계획 대상은 처음부터 "부족한 기술"(내가 안 가진 기술)이고, 2단계는 그 기술 자체가 아니라 관련 기술을 가졌는지만 봄. 예: 부족한 Kotlin + 보유 Java → Kotlin 계획은 그대로 만들되 "기초 생략"으로 표시. Kotlin을 이미 가졌으면 애초에 부족한 기술 목록에 없음.
- "기초 생략"의 효과(roadmap.py): 프롬프트에서 그 기술의 "학습" 단계 할 일을 1개 이하로 줄이고 아는 관련 기술과 비교해 설명하게 함(LEARNING_PLAN_SYSTEM_PROMPT), 최소 시간 바닥도 낮춤(학습 3→2·실습 4→3·과제 4→3시간, MIN_TODO_HOURS) → 기간이 짧아짐.
- 관련 기술 표(RELATED_TECHS)는 사람이 손으로 만든 짝 목록(TypeScript↔JavaScript, Kotlin↔Java 등)이라, 표에 없는 기술은 전부 "입문".
- 짚은 점: PlanGlow 연결은 "아는 것과 연결해 알맞은 난이도에서 시작"이라는 교육 이론(근접 발달 영역·스키마) 발상 수준이고, 구현은 짝 목록 조회라 앞서 뺀 단순 비교와 비슷한 수준 — 빼는 안을 제안. 수정은 안 함.

**수정 내용**
- 없음

## 2026-11-17 04:14 — 추천학습 2단계(출발 수준)의 논문 연결 삭제

**질문**
> 빼자

**답변 요약**
- 출발 수준(관련 기술 짝 목록 RELATED_TECHS로 "기초 생략/입문")은 짝 목록 조회라 논문 적용으로 보지 않기로 함.
- 적용 논문 보고서 "AI 동작별 알고리즘" 탭: ⑦ 2단계 PlanGlow(근접 발달 영역·스키마) 줄 삭제, 제목 빨강→검정, 정리의 "논문 근거 없는 우리 설계"에 "출발 수준(관련 기술 짝 목록)" 추가.
- 같은 문서 첫 탭: PlanGlow "우리가 가져온 부분"의 "내 수준에서 출발(ZPD 발상)" 항목 삭제, GenMentor "이미 아는 것은 건너뛰기" 항목을 "이미 아는 것을 계획에 반영"(보유 기술·수준·프로젝트·경력을 프롬프트에 넣음, 4.2절 학습자 프로필)으로 바꾸고 RELATED_TECHS 언급 제거, 학습 계획 단계 표 "2. 출발 수준" 행의 논문 칸 "GenMentor·PlanGlow" → "없음(우리 설계)". PlanGlow 논문 소개 표의 ZPD 설명은 논문 내용 설명이라 그대로.
- 전시 보드 근거 보고서: GenMentor "우리가 가져온 것"의 "이미 아는 것은 건너뛰는 구조" → "부족한 기술에서 학습 계획을 출발하는 구조".

**수정 내용**
- 없음 (claude.ai 문서 2개만 수정)

## 2026-11-17 04:15 — 추천학습 3단계(기술 순서) 설명

**질문**
> 기술 계층(도구 → 언어 → 프레임워크 → 데이터 → 배포)과 선수 관계 표로 순서를 정합니다(_order_techs, TECH_PREREQS). — 우리 설계
> 이거는 뭐임 근데? 학습 순서임?

**답변 요약**
- 맞음, 부족한 기술 여러 개를 어떤 순서로 공부할지 정하는 단계(roadmap.py _order_techs). 이 순서대로 할 일이 만들어지고 캘린더에도 이 순서로 배치됨.
- 3단계로 정렬: ① 공통 과제 구성요소 순서(먼저 쓰이는 기술 먼저) ② 계층표(_TECH_LAYERS)에 있는 기술끼리는 도구(Git) → 언어(Java) → 프레임워크(Spring Boot) → 데이터(MySQL·JPA) → 배포(AWS·Docker) 순으로 자리 재배치(표에 없는 기술은 자리 그대로) ③ 선수 관계표(TECH_PREREQS, 예: Kubernetes←Docker, JPA←Spring Boot)에서 선수 기술이 뒤에 있으면 그 뒤로 옮김.
- 실제 실행 예: [AWS, Spring Boot, MySQL, Java, Docker, Git, JPA] → [Git, Java, Spring Boot, MySQL, JPA, AWS, Docker].
- 생긴 이유: 2026-11-07 평가에서 과제 순서만 보니 JPA가 AWS 배포 뒤로 가거나 Ubuntu 배포를 Django API보다 먼저 배우는 순서가 나와서 추가(CLAUDE.md 기록). 논문 근거 없는 경험 규칙. 한계: 같은 계층 안(AWS와 Docker)은 원래 순서 유지라 Docker보다 AWS가 먼저 올 수 있음.

**수정 내용**
- 없음

## 2026-11-17 04:18 — 보고서 한 차례 전체 검토 마무리

**질문**
> 휴 한번 다 살펴 봤다

**답변 요약**
- 오늘 검토 결과 정리와 남은 일만 안내(작업 없음). 남은 일: 오늘 코드 수정(chat.py·match.py·테스트 4개 파일·CLAUDE.md·DEVLOG) 미커밋, 로컬 커밋(전시회 보드 기록 + 병합 2개) 미push, 조원 31번 SQL(learning_todo.guide) DB 적용 확인, 공부 계획에 회사 소개 반영 안(보류), 보드 3~5장 화면 캡처·8장 느낀 점.

**수정 내용**
- 없음

## 2026-11-17 04:19 — GenMentor 적용이 얼마 안 남았다는 의견

**질문**
> 이렇게 되니 은근 GenMentor 적용한게 별로 없네

**답변 요약**
- 맞음. 남은 GenMentor 연결: ① 내 기술·수준·프로젝트·경력을 학습 계획 프롬프트에 넣기(4.2 학습자 프로필, 프롬프트 수준) ② 할 일이 공고 업무와 이어지게(목표 정렬, 프롬프트 수준) ③ 학습 계획 평가 기준 목표 정렬·개인화 + AI 채점을 사람이 표본 확인(부록 A.2) ④ "부족한 기술 → 학습 경로" 흐름. GenMentor의 핵심 구현(미세조정 기술 식별기, 퀴즈로 갱신되는 동적 프로필, 가상 학생 피드백, 웹 검색 교재)은 하나도 없음.
- 정리 방향 제안: GenMentor는 "가장 가까운 선행 연구 — 문제 설정과 평가 방법을 참고"로 위치를 낮춰 쓰는 게 정직함. 전시(11/18)가 내일이라 새 구현은 비추천. 보드 5장 GenMentor 칸은 "부족한 기술에서 출발"이라 그대로 둬도 과장은 아님.
- 수정은 안 함(사용자 결정 대기).

**수정 내용**
- 없음

## 2026-11-17 04:23 — 적용 논문 번역 문서의 "우리와의 연결" 다시 쓰기

**질문**
> 음 그냥 두고 적용 논문 번역에 논문마다 우리와의 연결부분 다시 업데이트 해볼래?

**답변 요약**
- (GenMentor를 "선행 연구"로 낮추는 안은 그냥 두기로 함.) 번역 문서(claude.ai, 적용 논문 번역 7편)의 탭별 "우리와의 연결"과 쉽게 풀어 쓴 설명 속 "우리" 문장을 오늘 기준(단순 비교·짝 목록 조회는 논문 적용 아님)에 맞춤.
- GenMentor: "이미 아는 것은 건너뛰기(4.1.3절)" 삭제, 실제로 가져온 4가지(부족한 기술 → 학습 경로 흐름, 학습자 프로필을 프롬프트에, 평가 기준 목표 정렬·개인화, AI 채점 사람 확인 A.2)와 안 가져온 핵심 구현(미세조정 식별기·동적 프로필·가상 학생·웹 검색 교재)을 명시, 부족한 기술 계산은 단순 비교라 적용 아님. "기억할 점"도 같은 내용 + "구현을 가져온 논문보다 같은 문제를 푼 선행 연구에 가깝다".
- PlanGlow: 출발 수준(ZPD·스키마) 항목을 빼고 "발상은 비슷하지만 짝 목록 조회라 적용 아님"으로, 자료 검증에 수업 노트 추가, 하루 가능 시간은 공부 계획 입력 칸으로 명시.
- Abu-Rasheed: "프롬프트에 규칙과 맥락을 넣어 무관한 출력을 줄였다"와 쉽게 풀어 쓴 설명의 ②번 발상 삭제 — "문제(공고 업무)에서 출발" 하나만.
- Explainable Recommendation: 특징 기반 설명(2.2절, "내 스펙과 일치")을 적용 목록에서 빼고 "형식은 닮았지만 이름 비교라 적용 아님"으로, "점수 대신 이유" 방향 + 생성형 문장 설명 + 비추천 설명 + 3.8절 사실성 원칙만 남김. 쉽게 풀어 쓴 설명의 "우리에게 대입하면"도 같게.
- RRF·RAGAS·PathBuilder와 목록 탭은 이미 기준에 맞아 그대로.

**수정 내용**
- 없음 (claude.ai 문서만 수정)

## 2026-11-17 04:31 — 교수님용 "동작별 흐름과 적용 연구" 요약 추가

**질문**
> 야 좀 복잡해서 그런데 교수님한테 딱 흐름으로 보여주려고 하는데 알고리즘 보고서에 추천학습 학습 계획 : PlanGrow로 초안→비평→개선 방향으로 학습계획을 짜도록 하였고 PathBuilder로 정확성·사실 근거 평균이 9점 미만이면 최대 2회 재생성하고, 우리는 공고 연결·수준·구체성·일정 중 최저점이 7 미만이면 1회 다시 쓴다 이런식으로 연동해서 간단하게 동작별로 설명해주라 위에 예시는 그냥 내가 막 쓴거니까 형식만 참고해줘

**답변 요약**
- 적용 논문 보고서 "AI 동작별 알고리즘" 탭 맨 위(한눈에 보기 표 앞)에 "요약: 동작별 흐름과 적용 연구" 절 추가. 동작마다 처리 순서 + "논문은 이렇게 / 우리는 이렇게"를 1~3문장으로: ① 공고 검색(RRF 1÷(60+등수), 뜻 검색 2배, 74.7%→88.0%, RAGAS 평가) ② 공고 상세(RAGAS 충실도 0.90) ④ 공부 계획(PlanGlow 입력 칸 → 코드가 시간으로 기간 계산) ⑤ 비교분석(Explainable Recommendation 2.4·3.8절: 점수 대신 이유, 부족한 기술은 코드, 지어낸 줄 삭제) ⑦ 추천학습(Abu-Rasheed 문제에서 출발 → GenMentor 부족한 기술·프로필 → PlanGlow 목표·이유, 초안→비평→개선 → PathBuilder 9점·최대 2회 vs 우리 최저 7점·1회 → PlanGlow 검증 자료, 평가는 PlanGlow 기준·GenMentor 기준·사람 확인) ⑨ 수업 노트(PlanGlow 자료 원칙). 논문 없는 동작 ③⑥⑧은 마지막 한 줄.
- 숫자는 모두 앞서 확인한 값(코드 LEARNING_JUDGE_THRESHOLD=7·1회, VECTOR_WEIGHT=2.0, 채점 실험, RAGAS 결과)만 사용.

**수정 내용**
- 없음 (claude.ai 문서만 수정)

## 2026-11-17 04:36 — 전시 보드 근거 보고서를 없애도 되는지

**질문**
> 이러면 전시 보드 근거 보고서 이거는 없애도 되려나? 적용 논문 보고서랑 번역이 훨씬 알기 쉽게 정리 되었는디?

**답변 요약**
- 통째로 지우는 건 비추천. 근거 보고서에만 있는 것: 1·2장 기존 서비스 비교 근거(링커리어·사람인·잡코리아 공지·기사 원문 확인 표 — CLAUDE.md 1번이 이 보고서 1·2장을 출처로 가리킴), 3~5장 "물어보면 보여 줄 숫자"(6.02→0.27초, 비교분석 가능 공고 25.8→96.7% 등), 6장 AI 정확도 숫자 근거·보드 표기 정정 2곳·한계(kappa 0.458 설명), 7장 비교표 출처, 8장 결론 숫자 출처, 예상 질문과 답. 적용 논문 보고서·번역은 논문만 다룸.
- 겹치는 건 맨 아래 "적용 논문 설명"(논문별 공신력 표 + 7편 설명) 절뿐 → 이 절만 지우고 적용 논문 보고서 링크로 대신하는 안 제안. 삭제는 되돌릴 수 없어 사용자 결정 대기.

**수정 내용**
- 없음

## 2026-11-17 04:37 — 문서를 PDF로 받으면 제목 눌러 이동이 되는지

**질문**
> 일단 다운하려는데 pdf로 해도 옆에 탭처럼 각 제목눌러서 이동 가능함?

**답변 요약**
- 직접 확인: 적용 논문 보고서 "AI 동작별 알고리즘" 탭을 PDF(A4)로 내보내 PyMuPDF로 열어 봄 → 8쪽, 책갈피(북마크) 13개(제목 1개 + 절 제목 12개, 쪽 번호 연결)가 들어 있음. PDF 뷰어(크롬·엣지·Acrobat)의 책갈피/개요 패널에서 제목을 누르면 그 쪽으로 이동 가능. 본문 안 링크(다른 탭으로 가는 칩 등)는 0개라 동작 안 함.
- 한계: 내보내기는 열린 탭 하나씩만 됨(doc 이름 → Export). 탭 여러 개를 한 PDF로 받으려면 탭마다 받아서 합쳐야 함 — 탭별 PDF를 합치고 탭 이름을 큰 책갈피로 넣어 주는 작업을 제안.
- 확인용 PDF는 scratchpad의 ai_algo_tab.pdf에 있음(임시).

**수정 내용**
- 없음

## 2026-11-17 04:41 — 적용 논문 보고서·번역 문서를 책갈피 달린 PDF 하나씩으로

**질문**
> 둘다 해줘

**답변 요약**
- 두 문서의 탭 11개를 탭마다 PDF(A4)로 내보낸 뒤 PyMuPDF로 합침. 탭 이름을 1단계 책갈피로, 각 탭의 절 제목을 그 아래로(탭의 큰 제목은 탭 이름과 겹쳐서 뺌).
  - Downloads\Future Drive 적용 논문 보고서.pdf — 43쪽, 책갈피 76개(1. 논문별 정리 / 2. 코드 해설 / 3. AI 동작별 알고리즘)
  - Downloads\Future Drive 적용 논문 번역 (7편).pdf — 71쪽, 책갈피 165개(목록 + 논문 7편)
- 내보내기 중 렌더링 횟수 제한(분당)에 걸려 RAGAS·GenMentor·목록 탭은 잠시 뒤 다시 받음. 목록 탭 큰 제목이 "적용 논문 번역 (6편)"으로 남아 있어 "(7편)"으로 고친 뒤 다시 받음.
- 확인: 37쪽(AI 동작별 요약·한눈에 보기 표)을 그림으로 떠서 한글·표·굵은 글씨 정상 확인. 쪽 아래 "Page n of m"은 탭별 번호라 합친 파일 전체 쪽수와 다름. 본문 안 링크(다른 탭 칩)는 PDF에서 동작 안 함.
- 발견: 보고서 "코드 해설" 탭 제목·내용이 오늘 정리 전 기준("4. 학습 계획 0~3단계 — GenMentor·Abu-Rasheed" 등, 출발 수준을 논문 적용으로 설명)으로 남아 있음 — 수정 안 함.

**수정 내용**
- 번역 문서(claude.ai) 목록 탭 제목 6편→7편

## 2026-11-17 12:23 — 전시 보드 주소 안내

**질문**
> 야 보드 ppt 주소좀 주라

**답변 요약**
- 지금 쓰는 청록 템플릿 보드(Slides 아티팩트, 8장): https://claude.ai/artifact/5F1rZnJFZAUbzQpBWiptK7 — 오늘 4장 적용 연구 문구까지 반영된 버전. 예전 보드(FkxDF7DN…)는 이전 디자인이라 안 씀. 슬라이드 아티팩트라 화면에서 .pptx/PDF로 내려받을 수 있음.

**수정 내용**
- 없음

## 2026-11-17 12:31 — 프로젝트에 쓴 기술 정리

**질문**
> 우리 이 프로젝트 하면 사용한 기술 뭐가있어?

**답변 요약**
- 분야별 정리(설명만): 프론트(React 18 + Vite 5, Supabase JS SDK, Vitest), 백엔드(FastAPI + Uvicorn — core.py 일반 API·chat/roadmap/match/parse-pdf AI API, Spring Boot는 보관), DB·인증(Supabase PostgreSQL + pgvector HNSW, RLS, Supabase Auth OTP, Storage), AI(Gemini gemini-3.1-flash-lite·대체 모델, gemini-embedding-001 1024차원, 함수 호출, NDJSON 스트리밍), 검색·알고리즘(키워드+벡터 RRF, RAG, 가중합 정렬, 학습 계획 검토 루프), 데이터 수집(원티드 크롤러 httpx, Playwright+PaddleOCR PoC, PyMuPDF), 배포(Vercel), 테스트·평가(pytest·Vitest·Playwright E2E·시스템 테스트, RAGAS, GitHub Actions). 버전은 frontend/package.json·requirements.txt로 확인.

**수정 내용**
- 없음

## 2026-11-17 12:33 — 사용 기술 한 줄 요약

**질문**
> 그 사이트 프로젝트에 넣어보려하는데 한줄로 써줘봐

**답변 요약**
- 앞 답변의 기술 목록을 사이트 프로젝트 소개용 한 줄로 압축(기본형 + 짧은 태그형 + 문장형).

**수정 내용**
- 없음

## 2026-11-17 12:35 — 보드 2장 사진용 챗봇 질문 추천

**질문**
> 보드 2장에 들어갈 사진으로 어떤 질문 해야할까

**답변 요약**
- 2장(개발 동기)은 지금 사진 칸이 없음(사진 칸은 3·4·5장). 2장 문구("이 회사에 붙으려면 뭘 더 해야 하지? / 무엇을, 언제 공부할지")와 이어지게, 챗봇 직무 준비 질문("백엔드 개발자가 되려면 뭘 준비해야 해?")을 추천 — 실제 공고 N건을 세어 기술·자격증 버튼("M건에 적힘")이 뜨는 화면이라 "무엇을 공부할지 알려 준다"를 한 장으로 보여 줌. 3장용(공고 카드)은 "서울 신입 백엔드 공고 3개 찾아줘" + "두 번째 공고 자격 요건 알려줘".
- 찍기 전 준비: 경력 수정에 기술 몇 개 등록(카드의 "내 스펙과 일치"·이미 가진 것 빼기가 보이게), Gemini 한도 확인. 2장에 사진 칸을 넣으려면 레이아웃 수정 필요 — 제안만 함.

**수정 내용**
- 없음

## 2026-11-17 12:36 — 보드 장 번호 혼동 정리(챕터 vs 쪽)

**질문**
> 3장은 근데 비교분석 넣어야하지 않음?>

**답변 요약**
- 보드는 챕터 번호와 쪽 번호가 하나씩 어긋남: 표지(1쪽) → Chapter 1 개발 동기(2쪽) → Chapter 2 AI 챗봇(3쪽) → Chapter 3 비교분석(4쪽) → Chapter 4 학습 계획·캘린더(5쪽) → Chapter 5 AI 정확도(6쪽) → Chapter 6 차별점(7쪽) → Chapter 7 결론(8쪽). 사용자는 챕터 번호로, 앞 답변은 쪽 번호로 말해서 어긋남.
- 챕터 기준 정리: Chapter 2 사진 = 챗봇 공고 카드(질문 "서울 신입 백엔드 공고 3개 찾아줘" + "두 번째 공고 자격 요건 알려줘"), Chapter 3 사진 = 비교분석(질문이 아니라 화면 — 카드를 누르거나 목표기업 검색으로 열어 체크리스트 + AI 코멘트). 비교분석은 보유·부족 기술이 둘 다 보이는 공고를 고르고 코멘트가 다 써진 뒤 캡처하라고 안내. 챕터 번호를 쪽 번호에 맞추는 안 제안(수정 안 함).

**수정 내용**
- 없음

## 2026-11-17 12:44 — 전시 보드 Chapter 2(챗봇)에 실제 화면 캡처 넣기

**질문**
> (챗봇에 "서울 신입 백엔드 공고 3개 찾아줘" → 카드 3장, "두 번째 공고 자격 요건 알려줘" → 답변인 전체 화면 스크린샷 첨부) 이거 보드 넣어줄래?
> (작업 중 추가) 야 그냥 사진 그대로 넣고 나머지를 조정해

**답변 요약**
- 처음엔 사진 칸에 맞추려고 대화 부분만 잘라 세로·2단으로 붙였는데, 사용자 요청대로 원본 스크린샷(2559×1313)을 그대로 넣고 슬라이드 배치를 조정함.
- 조정: Chapter 2(3쪽)만 왼쪽 칸을 560px로 좁히고 오른쪽 사진 칸을 넓힘, 왼쪽 단계·적용 연구 글자를 조금 줄임(단계 28→26px, 연구 설명 25→23px). 사진은 테두리 없이 칸에 맞춰(object-fit: contain) 넣음. deck.css에 #chatbot 전용 규칙만 추가해 다른 장은 그대로.
- 보드에 내가 모르는 새 버전이 올라가 있어 최신 2장 파일을 받아 그 위에 고침. 중간에 올렸던 합성 이미지 2개는 보드 저장소에서 삭제.
- 확인: 로컬 미리보기(Playwright)로 3쪽을 그려 사진·글자 넘침 없음 확인. 주의: 전체 화면이라 사진 속 글자가 작아 A4 인쇄 시 카드 내용은 거의 안 읽힘(화면 구성 정도만 보임).

**수정 내용**
- 전시 보드(claude.ai) project/slides/chatbot.html — 사진 칸에 원본 캡처
- 전시 보드 project/deck.css — #chatbot 칸 폭·글자 크기 규칙 추가

## 2026-11-17 12:57 — 보드 Chapter 2: 사용자가 옮긴 사진 위치에 맞춰 배치 다시 조정

**질문**
> 내가 화면 좀 옮겼으니 저거에 맞춰 다시해줘

**답변 요약**
- 최신 보드를 받아 보니 사용자가 편집기에서 사진을 오른쪽으로 100px 옮김(img에 transform: translate(100px, 0)). 그대로면 사진이 오른쪽 여백을 넘고 세로줄·"동작 화면" 제목과 어긋남.
- 이동 효과를 지우고 같은 자리를 칸으로 만듦: 오른쪽 칸을 오른쪽 여백까지 100px 넓히고(#chatbot .col-r margin-right:-100px), 왼쪽 칸을 560→660px로 넓혀 세로줄·제목이 사진과 함께 이동. 왼쪽이 넓어져 앞서 줄였던 글자 크기는 원래대로 되돌림.
- 확인: 로컬 미리보기로 3쪽 렌더링 — 사진 오른쪽 끝이 슬라이드 가장자리 30px 안쪽, 왼쪽 글자 넘침 없음. 최신 버전(사용자 편집본)을 받아 그 위에 고쳐서 chatbot.html·deck.css만 교체, 다른 편집 손실 없음.

**수정 내용**
- 전시 보드(claude.ai) project/slides/chatbot.html — 사진의 transform 제거
- 전시 보드 project/deck.css — #chatbot 왼쪽 칸 660px, 오른쪽 칸 100px 확장, 글자 축소 규칙 제거

## 2026-11-17 13:11 — 비교분석 상세 화면 스크롤 막힘 수정 (+ 메뉴 화면 스크롤 E2E)

**질문**
> 야 지금 그리고 비교분석에서 스크롤이 막혔는데 조원이 UI 바꾸면서 이상해졌거든 한번 다 확인해봐야할듯 이거

**답변 요약**
- 재현: E2E로 임시 계정에 목표기업 8개를 넣고 메뉴 화면 8개에서 휠을 굴려 봄 → 목록 화면들(비교분석·캘린더·채용공고 DB 등)은 정상. 비교분석 상세(분석 API를 가짜로 길게 돌려줌)는 1440×900·1150×800에서 내용이 잘리고 스크롤 영역이 아예 없음.
- 원인: 상세 화면의 체크리스트·AI 코멘트 카드(.roadmap-card)에 모서리용 overflow:hidden(10/04부터)이 있어서, flex 항목 기본값 때문에 패널 높이에 맞춰 찌그러짐(내용 894px → 보이는 576px). 패널 입장에선 넘칠 게 없어 스크롤이 안 생김. 조원 UI 개편(4b0b285)이 직접 바꾼 건 아니고, 여백·글자 크기가 바뀌며 내용이 길어져 드러난 것으로 보임(추정).
- 수정: Roadmap.css에 .roadmap > * { flex-shrink: 0 } — 같은 .roadmap을 쓰는 추천학습·학습 상세보기·체크리스트도 같이 막힘.
- 검증: 새 E2E tests/e2e/test_scroll.py(메뉴 8개 화면 휠 스크롤 1개 + 비교분석 상세 창 크기 3개) — 고치기 전 상세 3개 실패, 고친 뒤 1440·1150에서 320px·229px 끝까지 내려감, 2048×1050은 다 들어가서 스크롤 불필요. E2E 전체 15개 통과. 모바일(탭바) 화면과 실제 개발 서버 화면은 확인 안 함.

**수정 내용**
- `frontend/src/pages/Roadmap.css` — .roadmap 안 블록 줄어듦 방지
- `tests/e2e/test_scroll.py` — 신규(스크롤 E2E 4개)
- `CLAUDE.md` — 10번 트러블슈팅에 항목 추가

## 2026-11-17 13:16 — 화면 확인·테스트 실행 명령어 안내

**질문**
> 그 명령어 줘봐

**답변 요약**
- 앞 답변의 "개발 서버 화면에서 직접 확인" 및 테스트 실행 명령어 안내: 서버 띄우기(.\dev-start.ps1 → http://localhost:5173), 스크롤 E2E(RUN_E2E=1 pytest tests/e2e/test_scroll.py -s), E2E 전체·단위 테스트. 이 PC는 py310이 없어 전역 python 사용.

**수정 내용**
- 없음

## 2026-11-17 13:17 — 로컬 개발 서버 실행

**질문**
> .\dev-start.ps1

**답변 요약**
- 포트(5173·8000~8004·8080) 비어 있는 것 확인 후 dev-start.ps1을 백그라운드로 실행. vite(5173)·chat(8000)·roadmap(8001)·pdf(8002)·match(8003)·core(8004) 6개 모두 "running" 확인. 끄려면 이 세션에 끄라고 하거나 작업 관리자에서 종료.

**수정 내용**
- 없음

## 2026-11-17 13:26 — 전시 보드 Chapter 3(비교분석)에 실제 화면 캡처 넣기

**질문**
> (비교분석 상세 화면 스크린샷 첨부 — 부족한 기술 목록 + 공부 계획 세우기 버튼 + AI 코멘트) 이거 보드 3에 넣자

**답변 요약**
- Chapter 3(4쪽)에 원본 스크린샷(2559×1314)을 그대로 넣고, Chapter 2와 같은 배치(왼쪽 칸 660px, 사진 칸을 오른쪽 여백까지 100px 확장)를 #compare에도 적용 — 두 장의 사진 위치·크기가 같게 맞춰짐.
- 최신 보드 버전을 받아 그 위에 고침(4쪽 파일·deck.css만 교체). 로컬 미리보기로 4쪽 렌더링 확인(사진·왼쪽 글자 넘침 없음). 사진 속 글자는 작아 A4 인쇄 시 화면 구성 정도만 보임(2장과 같음).

**수정 내용**
- 전시 보드(claude.ai) project/slides/compare.html — 사진 칸에 원본 캡처
- 전시 보드 project/deck.css — #chatbot 규칙을 #compare에도 적용

## 2026-11-17 13:55 — 전시 보드 5장(Chapter 4)에 공부계획 화면 캡처 넣기

**질문**
> (스크린샷 13.png 첨부 — 비교분석 "공부계획" 화면: TypeScript·AWS 계획, 단계별 할 일, 수업 노트 바로가기. 글 없음)

**답변 요약**
- 2·3장과 같은 방식으로 5장 "동작 화면" 자리에 원본 캡처를 그대로 넣음(자르지 않음, 비율 유지·위 정렬). 왼쪽 칸 660px·오른쪽 칸 100px 확장 규칙을 5장에도 적용.
- 왼쪽 칸이 좁아지면서 적용 연구 카드 4개(2x2)가 아래 여백을 넘어서, 5장 카드 글자만 줄임(이름 25px·연도 18px·설명 21px).
- 캡처가 화면 전체라 보드에선 글자가 아주 작게 보임 — A4로 뽑으면 읽기 어려울 수 있음(필요하면 공부계획 부분만 크게 다시 캡처).
- 검증: 로컬 미리보기(1920x1080 렌더)로 넘침 없음 확인, 보드 게시(버전 41).

**수정 내용**
- 전시 보드(claude.ai Slides) `project/slides/plan.html` — 캡처 이미지로 교체
- 전시 보드 `project/deck.css` — `#plan` 칸 폭 규칙 추가, 5장 적용 연구 카드 글자 축소
- 저장소 파일 수정 없음

## 2026-11-17 14:18 — 전시 보드를 설명 없이 이해할 수 있는지 점검

**질문**
> 일단 사진 냅두고 현재 보드 내용만으로 사람들이 이해할수 있을까? 설명없이?

**답변 요약**
- 8장 미리보기를 처음 보는 사람 입장에서 다시 봄. 1·2쪽(문제→해결), 3~5쪽 제목·단계, 7쪽 비교표는 설명 없이 이해됨.
- 막히는 곳: ① 8쪽 "느낀 점" 자리표시가 그대로 남음 ② 6쪽 큰 숫자(150건·33문항·8건)가 무엇을 센 건지 모르고, RAGAS·기능 선택 정확도·블라인드·가중치 등 전문 용어 ③ 3~5쪽 적용 연구 문구(RRF·뜻 검색·순위 합치기) ④ 캡처 글자는 안 읽힘(사진 유지 결정) ⑤ 7쪽 카드 동그라미 안이 미리보기에서 비어 있음(실제 보드 확인 필요) ⑥ 7쪽 "공고 적합도 88%"도 같은 문제.
- 제안: 6쪽은 결과 숫자를 크게 쓰고 그 뜻을 문장으로("10개 중 9개가 딱 맞음"), 적용 연구는 화살표 뒤를 쉬운 말로. 진행 여부는 사용자 답 대기.
- 검증: 로컬 미리보기 이미지로만 봄.

**수정 내용**
- 없음

## 2026-11-17 14:22 — 전시 보드 이해 어려운 부분 고칠 방법 제안

**질문**
> 음 어케 고칠까

**답변 요약**
- 원칙: 숫자는 그대로, 그 뜻을 문장으로. 6쪽 큰 숫자를 센 개수(150건·33문항·8건)에서 결과(88%·90%·2.95→4.32)로 바꾸고 한 줄 풀이를 붙이고, 막대는 전후 비교로, 표본 수와 방법은 아래 작은 글씨로 내리고, RAGAS·블라인드·가중치 같은 용어는 화면에서 빼는 안.
- 3쪽 단계·RRF·RAGAS 상자 문구를 쉬운 말로 바꾼 안, 7쪽 "검증된 AI" 문구를 6쪽과 맞추는 안, 빈 동그라미에 숫자 넣기, 8쪽 느낀 점은 팀원이 직접 써야 함.
- 반영 여부는 사용자 답 대기.

**수정 내용**
- 없음

## 2026-11-17 14:25 — 전시 보드 숫자·연구 문구를 쉬운 말로 고침

**질문**
> 이렇게 해보자 일단

**답변 요약**
- 6쪽: 큰 숫자를 결과로(88% / 90% / 2.95→4.32) 바꾸고 아래에 한 줄 뜻. 막대는 전후 비교 — 공고 검색 "개선 전"은 제안 때 말한 75%(1:1 합치기)가 아니라 보드 메모·3쪽과 같은 기준인 제목 검색만 63%로 맞춤. 표본 수·방법은 회색 작은 글씨로 내리고 RAGAS·블라인드·가중치 용어는 화면에서 뺌(메모에는 그대로).
- 3쪽: 단계 02와 RRF·RAGAS 상자 설명을 쉬운 말로. 7쪽 "검증된 AI" 문구를 6쪽과 맞춤.
- 7쪽 동그라미는 아이콘 자리(x-icon)라 로컬 미리보기에서만 비어 보이는 것으로 보고 그대로 둠 — 실제 보드에서 확인 필요. 8쪽 느낀 점은 팀원 문장 대기.
- 검증: 로컬 미리보기로 3·6·7쪽 넘침 없음 확인, 보드 게시(버전 42).

**수정 내용**
- 전시 보드 `project/slides/tests.html`, `chatbot.html`, `diff.html`, `project/deck.css`(`.card-s` 작은 글씨 추가)
- 저장소 파일 수정 없음

## 2026-11-17 14:31 — 보드 8쪽 느낀 점 문장 후보

**질문**
> 해당 프로젝트를 하면서 만들면 만들수록 부족한 부분이나 문제들이 생겨서
> 이런식으로 느낌점 쓰고 싶은데 뭐라하지

**답변 요약**
- "만들수록 부족한 점·문제가 보였다"는 느낌을 한 줄 문장 후보 4개로 제안(배우는 과정 / 고치며 단단해짐 / 완성은 새 문제의 시작 / 직접 확인하는 습관). 선택과 정민수 님 문장 대기, 보드는 아직 안 고침.

**수정 내용**
- 없음

## 2026-11-17 14:31 — 느낀 점 문단으로 작성

**질문**
> 아니 한문장 말고 느낌점 그냥 써봐

**답변 요약**
- 김현중 시점 느낀 점 한 문단 작성: 만들수록 문제가 보임 → 실제 사례(화면만 바뀌고 DB 미저장, 신입 검색 0건, 테스트 통과 후 시스템 테스트로 찾은 버그, 합격 확률 예측 방향 전환) → "돌아간다 ≠ 제대로 동작한다", 직접 채점·끝까지 써 보는 습관 → 완성은 새 문제를 찾는 시작.
- 보드 8쪽 칸엔 너무 길어서 마지막 문장 축약본을 넣고 전체는 발표·보고서용으로 제안. 보드는 안 고침.

**수정 내용**
- 없음

## 2026-11-17 14:32 — 느낀 점을 "만들수록 기능이 부족해 보였다" 방향으로 다시 작성

**질문**
> 근데 트러블 슈팅보단 약간 만들수록 기능들이 부족해보인다라해야하나

**답변 요약**
- 버그·트러블슈팅 대신 기능 확장 흐름으로 다시 씀: 공고 추천만으론 기존 서비스와 같아 보임 → 비교분석(부족한 이유) → 공부 계획 → 캘린더·오늘 할 일 → 수업 노트. "부족해 보인다 = 사용자에게 필요한 게 보이기 시작했다"로 마무리.
- 보드 한 줄 요약 제안: "하나를 만들면 다음에 필요한 것이 보였고, 그걸 채우며 서비스가 자랐어요". 보드는 안 고침.

**수정 내용**
- 없음

## 2026-11-17 14:33 — 느낀 점 간단 버전

**질문**
> 간단히 써봐 그걸

**답변 요약**
- "만들수록 기능이 부족해 보였다" 느낀 점을 두 문장 버전과 두 줄 버전으로 줄여 제안. 보드는 안 고침.

**수정 내용**
- 없음

## 2026-11-17 14:36 — 느낀 점 사용자 초안 다듬기

**질문**
> 아니 이런 느낌이 아닌데
> 프로젝트를 하면서 만들면 만들수록부족한 부분이나 문제들이 생겨서 해당 부분을 해결하기 위해 새로운 기능이나 해당 기능이 정말 성능이 있는지 얼마나 믿음직한지(공신력이 있는지?) 고민하게 되었습니다.
> 이를통해 계획 단계에서 좀 더 짜임새 있게 계획을 수립해야겠다고 생각했습니다.
>
> 약간 이런느낌

**답변 요약**
- 사용자 초안 흐름(만들수록 문제 → 새 기능·성능·신뢰성 고민 → 계획 단계부터 짜임새 있게) 그대로 문장만 다듬은 버전 + 짧은 버전 제안. "공신력"은 기관·출처에 쓰는 말이라 "믿을 수 있는지(신뢰성)"로 바꿈. 보드는 안 고침.

**수정 내용**
- 없음

## 2026-11-17 14:38 — 보드 8쪽 "만든 것·기대 효과" 삭제 여부

**질문**
> 8페이지 만든것 기대효과 지울까? 그냥 이전에 다 나온것들인데

**답변 요약**
- 지우는 것 추천: 기대 효과는 2쪽 반복, 만든 것은 3~5쪽 반복. 단 "원티드 공고 17,248건"은 8쪽에만 있는 숫자라 오른쪽 칸에 한 줄로 남기고, 왼쪽 칸 전체를 두 사람 느낀 점(문단)으로 쓰는 배치 제안. 반영 여부는 사용자 답 대기.

**수정 내용**
- 없음

## 2026-11-17 14:39 — 보드 8쪽 "만든 것·기대 효과" 빼고 느낀 점 중심으로

**질문**
> 바꾸자

**답변 요약**
- 8쪽 왼쪽 칸 전체를 "느낀 점"으로(이름 + 문단, 김현중 문장은 앞서 다듬은 버전, 정민수는 "[느낀 점]" 자리 유지), 오른쪽은 "앞으로 할 일" + "규모: 원티드 공고 17,248건으로 실제 서비스 배포". 발표 메모도 맞춤.
- 사용자가 2분 전 편집기에서 김현중 느낀 점을 직접 쓰던 중이던 최신본(260d)을 받아 그 위에 고침 — 쓰다 만 문장은 다듬은 버전으로 대체.
- 주의: 정민수 문단이 김현중만큼 길면 아래 이름 줄과 붙을 수 있어 문장을 받으면 다시 확인 필요.
- 검증: 로컬 미리보기로 넘침 없음 확인, 보드 게시(버전 73).

**수정 내용**
- 전시 보드 `project/slides/conclusion.html`, `project/deck.css`(`.fin-who` 등 8장 규칙)
- 저장소 파일 수정 없음

## 2026-11-17 14:46 — 보드 8쪽 김현중 느낀 점 짧은 버전으로

**질문**
> 조원도 써야하니까 짧은 버전으로

**답변 요약**
- 정민수 칸 자리를 남기려고 김현중 느낀 점을 앞서 제안한 짧은 두 문장 버전으로 교체. 최신본(014b)을 받아 그 위에 고침, 보드 게시(버전 74). 미리보기는 더 짧아진 문장이라 생략.

**수정 내용**
- 전시 보드 `project/slides/conclusion.html` — 김현중 느낀 점 문장 교체
- 저장소 파일 수정 없음

## 2026-11-17 14:50 — 보드 3~8쪽 제목 짧게

**질문**
> 목표 공고까지 가는 길, 매일 함께 걷는 Future Drive
> 이 위에 제목들 너무 길어 2페이지는 그나마 좋고
> 3페이지는 말로 물어보면, 맞는 공고를 골라 줘요
> 이런식 보다는 AI에게 물어보는 간단한 취업 설계 이러느낌으로

**답변 요약**
- 문장형 제목을 짧은 명사형으로: 3쪽 "AI에게 물어보는 간단한 취업 설계"(사용자 예시 그대로), 4쪽 "내 스펙과 목표 공고 비교", 5쪽 "공고 맞춤 학습 계획", 6쪽 "직접 채점한 AI 정확도", 7쪽 "공고 검색을 넘어 취업 준비로", 8쪽 "목표 공고까지 / 매일 함께하는 Future Drive". 2쪽은 그대로.
- 사용자가 편집기에서 고친 최신본(4768, 6쪽 숫자 위치 조정 등)을 받아 제목만 바꿈. 미리보기 확인 후 게시(버전 75).

**수정 내용**
- 전시 보드 `project/slides/` chatbot·compare·plan·tests·diff·conclusion.html — 제목만
- 저장소 파일 수정 없음

## 2026-11-17 14:53 — 보드 3~8쪽 제목을 광고풍으로

**질문**
> 이번엔 너무 단순함 약간 광고처럼 과장을 조금 하자
> 개인별 맞춤 학습 계획 이런식으로

**답변 요약**
- 3쪽 "말 한마디로 시작하는 AI 1:1 취업 설계", 4쪽 "내 스펙 vs 목표 공고, AI 정밀 진단", 5쪽 "나만을 위한 개인별 맞춤 학습 계획", 6쪽 "직접 채점으로 증명한 AI 정확도", 7쪽 "공고 검색을 넘어, 취업 준비의 전 과정을 한 곳에서", 8쪽 "목표 공고까지, 매일 곁에서 / 함께 달리는 Future Drive".
- 과장하되 "합격 보장·합격률" 같은 표현은 피함(점수·합격 예측을 안 보여 준다는 프로젝트 원칙과 부딪힘). 최신본(cd43) 위에 제목만 바꿈, 미리보기로 한 줄에 들어가는 것 확인, 게시(버전 76).

**수정 내용**
- 전시 보드 `project/slides/` chatbot·compare·plan·tests·diff·conclusion.html — 제목만
- 저장소 파일 수정 없음

## 2026-11-17 14:59 — 지금까지 작업 커밋

**질문**
> 지금까지 한거 커밋좀 해주라

**답변 요약**
- 두 커밋으로 나눔: aef1095 기술명 비교 규칙 통일 + 자격증 추출 보정(chat.py·match.py·테스트 3개·관련연구 문서), bfe601e 비교분석 스크롤 수정 + 스크롤 E2E(Roadmap.css·test_scroll.py·CLAUDE.md·DEVLOG.md).
- 제외: .vscode/settings.json, Capstone-Project/, c63_fetch.json, search_out.json(개인 설정·임시 파일). 푸시는 안 함 — main이 origin보다 5커밋 앞섬.
- 이 항목은 커밋 뒤에 추가해서 아직 커밋 안 됨.

**수정 내용**
- 없음(커밋만)

## 2026-11-17 15:08 — GitHub에 푸시

**질문**
> 너가 해주라

**답변 요약**
- `git push origin main` 성공(41537b3..bfe601e) — 병합 커밋 포함 로컬 커밋 5개가 GitHub main에 올라감. 이 항목과 바로 앞 커밋 기록 항목은 DEVLOG에만 있고 아직 커밋 안 됨.
- 백그라운드 개발 서버(dev-start.ps1)는 이전 세션 종료로 꺼진 상태.

**수정 내용**
- 없음(푸시만)

## 2026-11-17 16:55 — 학습 상세보기에서 과목·차시 삭제(캘린더·체크리스트에서도 빠지게)

**질문**
> 지금 이 프로젝트에서, "학습 상세보기"에 있는 학습일정들이 캘린더와 체크리스트에 자동으로 들어가잖아, 그런데 이 "학습 상세보기"에서 공부항목들을 임의로 삭제할수 있게 만들어줘. 삭제하면 캘린더와 체크리스트에서도 빠지게.

**답변 요약**
- 삭제 단위 두 가지: 과목 통째로(과목 목록의 ×, 강의 계획표 위 "🗑 과목 삭제"), 차시 하나(강의 계획표 줄 끝 ×, 수업 노트의 "🗑 이 차시 삭제"). 둘 다 확인창을 띄움.
- 동작: `learning_todo`를 지우면 캘린더 학습 일정은 DB가 같이 지움(`calendar_event.learning_todo_id` on delete cascade, 22번) — 캘린더·오늘 할 일(체크리스트)·사이드바 요약·비교분석 공부계획은 같은 일정을 읽고 `CALENDAR_CHANGED` 이벤트로 다시 불러와서 자동으로 빠짐. 새 API·SQL 없음(본인 것만 RLS로 직접 삭제).
- 정리: 공부 계획의 할 일이 하나도 안 남으면 계획째 지움(계획에 직접 붙은 자격증 시험 일정·빈 공부계획 카드가 남지 않게). 챗봇 "직무 준비"처럼 한 계획에 여러 과목이 섞여 있을 때 자격증 과목만 지우면 그 자격증의 시험 일정(📝 원서접수·✏️ 시험·📢 합격 발표)만 제목으로 골라 지우고 계획은 유지.
- 주의: 추천학습 할 일은 추천학습에서 "다시 생성하기"를 누르면 다시 생김. 지운 건 되돌릴 수 없음(확인창에 안내).
- 검증: Vitest 95 passed(+3 — 비게 되는 계획 고르기, 과목에 계획 id, 시험 일정 제목이 생성 쪽과 같은지), `vite build` 성공, E2E 새 3개(차시 삭제 → DB 할 일·일정 삭제 + 체크리스트 화면에서 빠짐·번호 당겨짐 / 과목 삭제 → 빈 계획 삭제 / 섞인 계획에서 자격증 과목만 → 그 시험 일정만 삭제, Git 과목·계획 유지) 포함 전체 E2E 18 passed(실제 DB·브라우저, 임시 계정 삭제). 캘린더 화면 자체는 테스트에서 직접 보진 않았고 DB 일정 삭제로 확인.

**수정 내용**
- `frontend/src/learningCourses.js` — 과목·차시에 계획 id, `emptiedPlanIds`·`examEventTitles`·`deleteLearningTodos` 추가
- `frontend/src/pages/LearningDetail.jsx` / `LearningDetail.css` — 과목·차시 삭제 버튼, 확인창, 삭제 후 화면 정리
- `frontend/src/learningCourses.test.js` — 삭제 관련 단위 테스트 3개
- `tests/e2e/test_lesson_delete.py` — 새 E2E 3개
- `CLAUDE.md` — 8번 학습 상세보기에 삭제 기록

## 2026-11-17 17:52 — 전시 발표 대본 작성

**질문**
> 야 그럼 이제 대본좀 만들어주라

**답변 요약**
- claude.ai 문서 "Future Drive 전시 대본" 작성: 사용법, 1분 짧은 버전, 3분 전체 버전(보드 1~8쪽 쪽별 해요체 멘트 + 시연 ①챗봇 ②비교분석 ③공부계획·수업 노트·캘린더 지시), 시연 준비 체크리스트(미리 분석·계획 만들어 두기, Gemini 한도·Supabase 일시정지 확인, 캡처 백업), 예상 질문 13개 표.
- 숫자는 보드·CLAUDE.md 값만 사용(17,248건, 진행 중 약 1만 800건(11/9), 88%·63%·75%, 90%, 2.95→4.32, 테스트 420개, 공식 문서 링크 54개). 진행 중 공고 수를 처음에 잘못 써서 바로 고침.

**수정 내용**
- 없음(claude.ai 문서만 새로 만듦)

## 2026-11-17 18:22 — AI로 일자리 줄인다고 발표한 은행 찾기

**질문**
> 야 그 무슨 은행에서 일자리 몇개가 사라졌다고 발표했는데 어디지

**답변 요약**
- 웹 검색으로 후보 정리: 바클레이스(2026년 말까지 약 5,000명, 직원 약 5%, 3분기 실적 발표), 스탠다드차타드(2026년 5월 7,000명 이상), HSBC(최대 2만 명 감축 검토 보도, 확정 아님). 국내는 KB금융 업무 AI 대체 가능성 점검 등 감축 발표라기보다 채용 축소·희망퇴직 위주.
- 어느 기사인지 특정 못 해 후보만 제시. 기사 원문은 열어 보지 않고 검색 결과 요약으로만 답함.

**수정 내용**
- 없음

## 2026-11-17 18:23 — 국내 "은행" AI 일자리 감소 발표 찾기

**질문**
> 우리나라임

**답변 요약**
- 국내 시중은행이 AI 때문에 몇 명 줄인다고 발표한 사례는 검색으로 확인 못 함. 대신 한국은행 보고서("AI 확산과 청년고용 위축" 등)가 "줄어든 청년 일자리 대부분(98.6% 또는 94%로 보도)이 AI 노출 높은 업종"이라고 발표한 것이 해당 기사일 가능성이 높다고 답함. 한은은 AI만의 원인으로 단정하지 않았다는 점도 같이 전함. 원문 미확인, 검색 요약 기준.

**수정 내용**
- 없음

## 2026-11-17 18:25 — 한국은행 청년 고용 자료를 개발 동기에 넣을지

**질문**
> 이걸 동기에 덧붙이려하는데 어떰?

**답변 요약**
- 추천: "신입이 뭘 준비해야 할지 모른다"는 2쪽 동기에 외부 근거(공신력 있는 기관 숫자)가 붙어 설득력이 커짐. 단 ① 숫자(98.6% vs 94%)와 보고서 이름·날짜를 원문에서 확인 후 출처 표기 ② "AI가 일자리를 없앴다"가 아니라 "줄어든 청년 일자리가 AI 영향 큰 업종에 몰렸다"로(한은도 AI 단독 원인으로 단정 안 함) ③ 2쪽은 이미 꽉 차서 맨 아래 띠나 첫 동그라미에 한 줄로만 넣는 안 제시. 반영 여부 대기.

**수정 내용**
- 없음

## 2026-11-17 18:27 — 한국은행 청년 일자리 숫자를 대본에만 넣기

**질문**
> 보고서에 따르면 2022년 6월부터 2026년 6월까지 청년층(15∼29세) 일자리가 28만5천개 감소했는데 이 가운데 26만8천개(94.0%)가 AI 고노출 업종이었다.
> 퍼센트로 보면 안되고 28만 5천개가 감소했다고 보면됨
> (작업 중 추가) 야 근데 그 발표 자료에는 넣지말고 대본으로만 하려고

**답변 요약**
- 처음엔 보드 2쪽에 한 줄 띠로 넣다가(미리보기만, 게시 안 함) 사용자 요청으로 취소 — 로컬 복사본은 게시된 원본으로 되돌림, 보드는 바뀐 것 없음.
- 대본 문서 3분 버전 2쪽 멘트 앞에 "한국은행 보고서에 따르면 2022년 6월~2026년 6월 청년(15~29세) 일자리 28만 5천 개 감소…" 추가, 예상 질문 표 아래에 26만 8천 개(AI 영향 큰 업종)·AI 단독 원인 아님 답변 메모 추가. 숫자는 사용자가 준 보고서 인용 기준(원문 미확인).
- 사용자가 대본 1쪽 멘트를 직접 고친 상태라 그 부분은 건드리지 않음.

**수정 내용**
- 없음(claude.ai 대본 문서만)

## 2026-11-17 18:34 — 2쪽 대본 도입 문장 검토

**질문**
> 최근 한국은행 보고서에 따르면 2022년 6월부터 2026년 6월까지 청년(15~29세) 일자리가 28만 5천 개나 줄었습니다. 코로나 이후 AI의 도입으로 인해 많은 사람들이 취업에 대해 많은 고민을 안고 살아갑니다. 그래서 저희는
> 이런식 어떰?

**답변 요약**
- 흐름 좋음. 고칠 점: "코로나 이후 AI의 도입으로 인해"가 원인을 AI로 단정하는 것처럼 들림(한은도 단정 안 함) → "코로나 이후 채용이 줄고 AI가 신입 업무를 대신하면서"로, "많은…많은" 반복 정리, "그래서 저희는" 뒤를 서비스 한 줄 소개로 잇는 다듬은 버전 제시. 문서는 안 고침.

**수정 내용**
- 없음

## 2026-11-17 18:35 — 회원가입 화면을 로그인과 같은 배경·카드로

**질문**
> 일단 회원가입 창도 배경이 바뀌지 말고, 처음 로그인 화면에서처럼 열리게 해줘.

**답변 요약**
- 원인: 로그인은 시작 화면 사진(`IntroBackdrop`) 위 유리 카드인데, 회원가입은 App.jsx가 배경 없이 따로 그려서 넘어갈 때 배경이 단색으로 바뀌었다.
- App.jsx: 회원가입도 `<IntroBackdrop />` + 화면을 같은 모양(Fragment 첫 번째가 배경)으로 반환 → React가 배경 요소를 그대로 재사용해 로그인 ↔ 회원가입을 오가도 배경은 그대로, 카드만 로그인처럼 아래에서 올라오며 열림.
- Signup.jsx: 카드·입력칸·버튼을 Login.css의 `.login-` 클래스로(FD 로고, 라벨 + 아이콘 입력칸, 청록 포커스, 글자 있는 "회원가입" 가로 버튼, 아래 "이미 계정이 있으신가요? 로그인"). 회원가입에만 있는 인증번호 버튼·비밀번호 규칙·생년월일 칸·안내 문구는 Signup.css의 새 `.signup-` 클래스. 카드 폭 460px(로그인 420px). 이메일 인증 전엔 버튼 아래 "이메일 인증을 마치면 가입할 수 있어요" 안내. 가입 로직(OTP·ephemeralAuthClient 등)은 그대로.
- 비밀번호 찾기 화면은 예전 Signup.css(`.signup-card`/`.field` 등)를 계속 쓰므로 그 규칙은 남겨 둠 — 이번엔 손대지 않음(모양 그대로).
- 검증: `vite build` 성공, Playwright로 1440px·390px에서 시작 → 로그인 → 회원가입 → 로그인 이동 시 배경 요소가 같은 요소로 유지되는 것 확인 + 화면 캡처 확인(비밀번호 규칙·불일치 문구 표시 포함). 실제 가입(이메일 인증번호)까지는 해 보지 않음.

**수정 내용**
- `frontend/src/App.jsx` — 회원가입에도 IntroBackdrop
- `frontend/src/pages/Signup.jsx` — 로그인과 같은 카드·입력칸 구조로 마크업 교체
- `frontend/src/pages/Signup.css` — 회원가입 전용 `.signup-` 규칙 추가(예전 규칙은 비밀번호 찾기용으로 유지)
- `frontend/src/components/icons.jsx` — UserIcon·KeyIcon 추가
- `CLAUDE.md` — 로그인 화면 개편 항목에 회원가입 반영

## 2026-11-17 18:40 — 대본 2쪽에 기존 취업 사이트 이야기 추가

**질문**
> 근데 (보드 2쪽 "기존 취업 서비스: 다른 지원자·합격자와 스펙 비교까지만. 무엇을 언제 공부할지는 알려 주지 않아요" 붙여넣음) 라고 보드에 있으니까 이거 관련 문구도 넣어야하니까
> 중간에 취업을 하기위해서는 보통 사람인, 잡코리아와 같은 사이트들을 이용하여 공고를 찾아보지만 ~ 이러면서 얘기 추가하자

**답변 요약**
- 대본 3분 버전 2쪽 멘트를 세 문단으로 다시 씀: ① 한국은행 28만 5천 개 감소 + 코로나 이후 채용 감소·AI가 신입 업무 대신(단정 피함) → "이 회사에 붙으려면 뭘 더 해야 하지?" ② 사람인·잡코리아 같은 사이트는 스펙 비교까지만, 무엇을 언제 공부할지는 안 알려 줌(보드 2쪽 두 번째 동그라미와 대응) ③ 그래서 Future Drive. 사용자가 쓰던 합니다체로 맞춤. 예전 문장에 남아 있던 글자 그대로의 별표(**)도 이번에 없어짐.

**수정 내용**
- 없음(claude.ai 대본 문서만)

## 2026-11-17 18:42 — 대본 전체를 합니다체로

**질문**
> 습니다 체로 전부 바꿔주라 대본

**답변 요약**
- 대본 문서의 1분 버전, 3분 버전 2~8쪽 멘트, 예상 질문 답변 13개, 한국은행 답변 메모, 시연 실패 시 멘트, 사용법의 말투 안내까지 합니다체로 바꿈("~해 드립니다", "~했습니다", 질문은 "~나요?/~인가요?" 유지).
- 1쪽은 사용자가 직접 쓴 문장 그대로 둠(이미 합니다체). 글자로 보이던 별표(**) 3곳과 "캐처" 오타도 같이 고침.

**수정 내용**
- 없음(claude.ai 대본 문서만)

## 2026-11-17 18:44 — 대본 4쪽에서 "합격 확률 일부러 안 보여 준다" 문장 빼기

**질문**
> 합격 확률 같은 점수는 일부러 보여 드리지 않습니다. 근거 없는 숫자보다 이유를 설명하는 추천이 더 믿을 만하다는 연구를 따랐습니다.
> 이 합격 확률 일부로 안보여줬다는 이야기 하지 말아주라

**답변 요약**
- 4쪽 멘트 두 번째 문단을 "이렇게 이유를 문장으로 보여 드리는 것은 이유를 설명하는 추천이 더 믿을 만하다는 연구를 따른 것입니다."로 바꿔 합격 확률 언급 제거, 연구 근거만 남김.
- 예상 질문 표의 "합격 확률도 알려 주나요?" 행은 관람객이 물을 때만 쓰는 답이라 남겨 둠(빼려면 말해 달라고 안내).

**수정 내용**
- 없음(claude.ai 대본 문서만)

## 2026-11-17 18:45 — 대본에서 합격 확률 이야기 완전히 빼기

**질문**
> 결국 프로젝트 없는 내용인데 괜히 우리 능력이 부족해서 구현 못했다라는 이야기 같음

**답변 요약**
- 동의: 없는 기능을 먼저 꺼내면 "못 만들었다"로 들림. 예상 질문 표에서 "합격 확률도 알려 주나요?" 행을 빼고, 표 위 안내 문장의 대표 질문을 "AI 답을 어떻게 믿나요?"·"기존 서비스와 무엇이 다른가요?"로 바꿈. 이제 대본에 합격 확률 언급 없음.
- 혹시 관람객이 직접 물으면 "이 회사에 무엇이 부족한지와 그 이유를 알려 드리는 데 집중했다"고 기능 쪽으로 돌려 답하도록 채팅으로만 안내.

**수정 내용**
- 없음(claude.ai 대본 문서만)

## 2026-11-17 18:45 — 대본 4쪽 연구 이름을 논문 원제목으로

**질문**
> 이유를 설명하는 추천이 더 믿을 만하다
> 이거 원 제목으로 써줘

**답변 요약**
- 4쪽 멘트를 "이렇게 이유를 문장으로 보여 드리는 것은 Explainable Recommendation: A Survey and New Perspectives(Zhang & Chen, 2020) 연구를 따른 것입니다."로 바꿈(보드 4쪽 적용 연구 상자와 같은 논문).

**수정 내용**
- 없음(claude.ai 대본 문서만)

## 2026-11-17 18:48 — 보드에 적힌 논문 7개가 코드에 실제로 쓰였는지 재확인

**질문**
> 야 근데 우리 프로젝트에서 논문 다 제대로 쓰인게 맞는지 한번 더 확인해봐 만약 미미한 수준이면 그냥 뺴는게 나으니까

**답변 요약**
- 코드로 확인: RRF(chat.py `_rrf_merge`, k=60·벡터 가중 2배, 검색 63→88% 평가) 확실 / RAGAS(eval/ragas_chatbot.py가 Faithfulness·ToolCallAccuracy 등 실제 사용) 확실 / Zhang&Chen 설명 가능한 추천은 원칙 수준이지만 "설명은 사실이어야" 부분을 코드로 강제(`_drop_invented_gap_lines`·`_replace_unlisted_gap_lines`)해서 보통 / Abu-Rasheed(공통 과제 `ANCHOR_PROJECT_PROMPT`)·PlanGlow(할 일마다 목표·이유·산출물·완료 기준, 검증 링크 54개)·PathBuilder(`_judge_learning_plan` 7점 미만 다시 쓰기)는 roadmap.py 추천학습에 실제 구현.
- 문제 ① GenMentor "부족한 기술에서 출발"은 보고서에서 단순 비교라 뺀 그 내용 → 보드에서도 빼는 것 추천. ② 5쪽 화면·시연 ③은 비교분석 "공부계획"(chat.py)인데, 공통 과제·AI 판정 다시 쓰기는 "추천학습"(roadmap.py)에만 있음 → 보드·대본에서 추천학습 기준이라고 밝히거나 시연에 추천학습을 넣어야 함. 반영 여부 대기.

**수정 내용**
- 없음

## 2026-11-17 18:48 — 메인 화면 사이드바 색 #FFDAB9 + 좌상단 로고 이미지

**질문**
> 메인화면 사이드바 색깔을 #FFDAB9	로 바꿔줘. 그리고, 메인화면 좌상단에 로고를 그냥 FD써있는상자 말고 Image Files 폴더 안에 퓨처 드라이브 로고.png로 써줘

**답변 요약**
- 사이드바 색: 왼쪽 메뉴·오른쪽 요약 패널 둘 다 "사이드바"로 보고 `#FFDAB9`(피치) 적용 — `index.css`에 `--sidebar-bg`/`--sidebar-border` 변수를 두고 `Dashboard.css`가 `.side-left`/`.side-right`/탭바 화면 메뉴 목록(`.m-menu`)에 씀. 한쪽만 원하면 선택자 한 줄만 빼면 됨.
  피치 위에선 회색 면(빈 상태 안내·채팅 기록 hover)이 탁해 보여서 사이드바 안에서만 반투명 흰색 + 피치 테두리로. 다크 모드는 피치가 너무 밝아 예전 패널색 유지.
- 로고: `Image Files/퓨처 드라이브 로고.png`(1672×941, 배경 투명, 여백 큼)의 여백을 잘라 160px 높이로 줄여 `frontend/src/assets/future-drive-logo.png`로 넣고 import(빌드에 포함 — 예전 `/logo.png`처럼 파일이 없어 빈 칸 되는 일 없음). 로고에 "Future Drive" 글자가 들어 있어 옆 글자는 빼고 "당신의 꿈을 현실로!"만 아래에 남김. 탭바 화면(1023px 이하) 위쪽 로고도 같은 이미지. 다크 모드에선 로고의 남색 글자가 안 보여서 흰 바탕을 깔음.
  원본 파일은 그대로 둠. 로그인·회원가입 카드의 "FD" 표시는 요청 범위 밖이라 그대로.
- 검증: `vite build` 성공, 임시 계정으로 로그인한 실제 화면을 1440px(밝은/다크 모드)·390px(요약 탭)으로 캡처해 확인. 테스트가 로고 글자를 찾는 곳은 없음.

**수정 내용**
- `frontend/src/index.css` — `--sidebar-bg`·`--sidebar-border`(밝은/다크)
- `frontend/src/pages/Dashboard.css` — 사이드바 바탕색, 사이드바 안 회색 면 조정, 로고 이미지 스타일(예전 FD 상자·글자 스타일 삭제)
- `frontend/src/pages/Dashboard.jsx` — 좌상단·탭바 화면 로고를 이미지로
- `frontend/src/assets/future-drive-logo.png` — 새 파일(원본에서 여백 자르고 축소)
- `CLAUDE.md` — 디자인 개편 항목에 기록

## 2026-11-17 18:50 — 4쪽 Explainable Recommendation도 약한지

**질문**
> 4번은 근데 당연히 사실에 기반해야하는거 아님? 그것만이면 이것도 좀 그런데

**답변 요약**
- 동의: 우리가 쓴 건 "점수 대신 이유를 문장으로"·"설명은 사실이어야"라는 원칙뿐이고, 설문 논문의 분류·기법(특징 기반 설명 등)은 쓰지 않음 → 논문 "적용"이라 하기엔 약함. 4쪽 적용 연구 상자 빼기 추천.
- 빈자리 대안: 실제로 잰 숫자 상자(비교분석 가능한 공고 25.8% → 96.7%, 다시 열기 6.02초 → 0.27초). 대본 4쪽 논문 문장도 같이 빼야 함. 반영 여부 대기.

**수정 내용**
- 없음

## 2026-11-17 18:51 — 사이드바 색 #E6E6FA로 변경 + 로고 파일 이름 FutureDriveLogo.png 반영

**질문**
> 아니야, 사이드바 색상 	#E6E6FA	 이걸로 바꿔줘.
> 그리고 퓨처드라이브로고 이미지파일 이름도 FutureDriveLogo.png로 바꿨어. 수정해줘

**답변 요약**
- 사이드바 색: `--sidebar-bg`를 #FFDAB9 → `#E6E6FA`(라벤더), 테두리 `--sidebar-border` #d3d3ef. 적용 범위(왼쪽 메뉴·오른쪽 요약·탭바 화면 메뉴 목록)와 다크 모드 처리는 그대로.
- 로고: 사용자가 원본을 `Image Files/FutureDriveLogo.png`로 이름을 바꿈(이미지 내용은 같음 — 크기·여백 위치 동일). 그 파일에서 다시 잘라 `frontend/src/assets/FutureDriveLogo.png`로 만들고 예전 `future-drive-logo.png`는 삭제, Dashboard.jsx import·주석과 CLAUDE.md 경로 수정.
- 검증: `vite build` 성공, 임시 계정 로그인 화면 1440px 캡처로 라벤더 사이드바·로고 표시 확인.

**수정 내용**
- `frontend/src/index.css` — 사이드바 색 변수 값
- `frontend/src/pages/Dashboard.jsx` — 로고 import 경로
- `frontend/src/pages/Dashboard.css` — 주석만
- `frontend/src/assets/FutureDriveLogo.png` — 새 이름으로 다시 생성(`future-drive-logo.png` 삭제)
- `CLAUDE.md` — 색·파일 이름 갱신

## 2026-11-17 18:52 — 약한 논문(GenMentor·Explainable Recommendation) 보드·대본에서 빼기

**질문**
> 뺀채로 다 수정해봐

**답변 요약**
- 보드 4쪽: "적용 연구"(Zhang & Chen) → "개선 결과" 상자 2개(분석 가능한 공고 25.8% → 96.7%, 다시 열 때 6.02초 → 0.27초), 발표 메모도 맞춤.
- 보드 5쪽: GenMentor 빼고 Abu-Rasheed·PlanGlow·PathBuilder 세로 3개로, 아래 여백 넘쳐서 5쪽 상자 글자·여백 줄임. 메모에 "공통 과제·AI 판정 다시 쓰기는 추천학습(roadmap.py)에서, 캡처의 공부계획(chat.py)은 미니 프로젝트·할 일 설명까지" 추가. 미리보기 확인 후 게시(버전 77).
- 대본: 4쪽 논문 문장 → 25.8% → 96.7% 개선 문장, 5쪽 시연 뒤 [참고](공통 과제·AI 다시 쓰기는 추천학습 메뉴, 질문 오면 추천학습 화면) 추가, 시연 준비에 "추천학습도 미리 생성" 추가(5쪽 화면 불일치는 (나)안으로 처리). 글자로 남아 있던 별표 5곳 정리. 사용자가 5쪽에서 "기간은 AI가 아니라 코드가"를 직접 지운 것은 그대로 둠.
- 남은 것: 관련연구 보고서·번역 문서에는 두 논문이 아직 있음(이번엔 안 건드림).

**수정 내용**
- 전시 보드 `project/slides/compare.html`·`plan.html`·`deck.css`, claude.ai 대본 문서
- 저장소 파일 수정 없음

## 2026-11-17 18:57 — 대본 6쪽 멘트 자연스럽게

**질문**
> (대본 6쪽 멘트 붙여넣음 — "AI는 정답이 없어서 저희가 직접 채점했습니다. … 사람이 다시 봐도 90% 같은 판단이 나왔습니다.") 뭔가 말이 좀 어색한디

**답변 요약**
- 어색한 곳: "AI는 정답이 없어서"(AI가 아니라 AI의 답에 정답이 없는 것), "하나씩 채점해 88%가"(무엇을 몇 개), 괄호 속 63%(말로 읽기 어려움), "Claude가 맡아 공정하게 했고", "90% 같은 판단". 이 부분을 고쳐 다시 씀(150개, 처음 63%, 답을 만든 Gemini가 아니라 Claude에게 채점, 사람이 일부 다시 채점해도 90% 같은 결과). 숫자는 그대로.

**수정 내용**
- 없음(claude.ai 대본 문서만)

## 2026-11-17 19:01 — 보드 4쪽 "개선 결과"가 트러블슈팅 같다는 지적

**질문**
> 4페이지에 개선 결과는 보드에 들어가기 적절하지 않지 않아? 애초에 결과물인데 저건 너무 트러블 슈팅 느낌인데 이미 문제 해결은 알아서 다하고 우리 결과물에 대한걸 발표해야하지 않아?

**답변 요약**
- 동의: 25.8%→96.7%(데이터 보충), 6.02초→0.27초(속도)는 개발 과정 이야기라 전시 보드엔 안 맞음. 대신 사용자가 받는 결과물인 AI 코멘트 구성(한 줄 요약·이미 갖춘 강점·우선 보완할 기술·이력서·자기소개 보완·추천 자격증·추천 프로젝트)을 "분석 결과에 담기는 것"으로 넣는 안 제시(캡처 글자가 작아 보완 효과도 있음). 대본 4쪽 25.8% 문장도 빼는 안. 반영 여부 대기.

**수정 내용**
- 없음

## 2026-11-17 19:01 — 비교분석 슬라이드 개선 결과가 RAG 덕분인지, 토큰 절약인지

**질문**
> (발표 슬라이드 첨부 — "Chapter 3 | 비교분석, 내 스펙 vs 목표 공고, AI 정밀 진단", 개선 결과: 분석 가능한 공고 25.8% → 96.7%, 다시 열 때 6.02초 → 0.27초) RAG를 사용해서 이 사진의 개선결과가 나온 것 맞지? 이걸로 토큰도 아낄 수 있게 된건가?

**답변 요약**
- 둘 다 RAG가 아님. ① 25.8%→96.7%: `backfill_jobtech.py`가 공고 본문(업무·자격·우대 구간)을 기술 사전과 정규식으로 글자 대조해 비어 있던 jobtech를 채운 것(AI·임베딩 호출 없음). ② 6.02초→0.27초: `roadmap.py`의 입력 지문(`roadmap_summary.input_hash`)이 같으면 Gemini를 안 부르고 저장된 분석을 재사용하는 캐싱.
- 이 프로젝트의 RAG는 챗봇 쪽(공고 상세 조회 `get_job_detail`, 벡터 검색 `match_jobs`) — 슬라이드 숫자와 무관. 굳이 따지면 비교분석 프롬프트에 공고 발췌·회사 가치 분석을 넣는 건 "검색해서 넣는다"는 넓은 의미에 가깝지만, 개선 수치의 원인은 아님.
- 토큰: ②는 절약 맞음(다시 열 때 Gemini 호출 0회 → 그 분석의 입력·출력 토큰 0). 회사 단위 acceptedprofile 캐시도 같은 효과. ①은 토큰 절약과 무관(원래 AI를 안 씀) — 오히려 분석 가능한 공고가 늘어 전체 호출은 늘 수 있음. 절약량을 숫자로 잰 적은 없음.
- 검증: 코드 확인만(`_input_hash`/`_reuse_saved_roadmap`, backfill의 `re.compile` 대조). 새 측정은 안 함.

**수정 내용**
- 없음

## 2026-11-17 19:02 — 4쪽 결과 항목 상자를 넣을 이득이 있는지

**질문**
> 그냥 뺴는게 낫지 않음? 저거 넣어서 얻는 이득이 뭐임?

**답변 요약**
- 이득은 작음: ① 캡처 글자가 작아 코멘트 내용을 글로 보여 주는 정도 ② 왼쪽 아래 빈자리 채우기. 대본에서 말로 설명하면 ①은 대체 가능 → 빼도 됨.
- 빼면 왼쪽 아래가 절반 가까이 비므로 단계 01~03을 크게 키우거나 위아래 가운데 정렬로 배치 조정 필요. 진행 여부 대기.

**수정 내용**
- 없음

## 2026-11-17 19:03 — 보드 4쪽 "개선 결과" 빼고 단계 키우기

**질문**
> 그렇게 하자

**답변 요약**
- 보드 4쪽에서 "개선 결과" 상자(25.8%→96.7%, 6.02초→0.27초)를 빼고, 비는 왼쪽 칸은 단계 01~03을 키워 채움(동그라미 104px·글자 32px 굵게·연결선 64px). 발표 메모도 맞춤. 미리보기 확인 후 게시(버전 78).
- 대본 4쪽의 25.8% 문장 → "분석 결과에는 한 줄 요약, 이미 갖춘 강점, 우선 보완할 기술, 이력서·자기소개 보완, 자격증·프로젝트까지 담겨 있습니다"로 교체(캡처에 안 보이는 결과물을 말로 설명).

**수정 내용**
- 전시 보드 `project/slides/compare.html`·`deck.css`, claude.ai 대본 문서
- 저장소 파일 수정 없음

## 2026-11-17 19:03 — 분석 가능한 공고가 25.8% → 96.7%로 늘어난 이유

**질문**
> 그럼 분석가능공고 왜 25.8에서 96.7까지 늘어난거야?

**답변 요약**
- 원인: 비교분석은 공고의 요구 기술(jobtech)이 있어야 가능한데, jobtech의 유일한 원천인 원티드 API `skill_tags`를 회사가 안 채운 공고가 많아 12,061건 중 3,111건(25.8%)만 있었음. 본문엔 기술이 적혀 있어도 구조화 필드만 빈 것(크롤러 버그 아님).
- 해결 과정: ① `backfill_jobtech.py`로 jobtech 0건 공고만 본문을 기술 사전(997개)과 대조해 채움 → 98.8%(기존 데이터는 안 건드림) ② 2026-10-24 본문 전체(회사 소개·복지 포함)를 대조해 "제작자"·"수출" 같은 엉뚱한 기술이 걸린 걸 발견 → 업무·자격·우대 구간만 다시 대조해 13,933개 정리 ③ 2026-11-08 재수집(마감 5,852건, 신규 5,185건) 후 새 공고도 backfill.
- 96.7%는 11/9 점검 때 "진행 중 공고" 기준 jobtech 보유 비율. 98.8%(첫 보정 직후, 12,061건 기준)와 기준이 달라 숫자가 다름 — 슬라이드엔 기준(진행 중 공고, 11/9)을 같이 적는 게 안전.
- 검증: CLAUDE.md·기존 기록 기준 설명, 새로 DB를 세지는 않음.

**수정 내용**
- 없음

## 2026-11-17 19:06 — AI 챗봇 RAG 상세 정리

**질문**
> AI 챗봇의 RAG를 상세하게 정리해줘

**답변 요약**
- `frontend/api/chat.py` 현재 코드 기준으로 정리: Gemini 자동 함수 호출(최대 3회)로 검색 도구 3개 — ① `search_jobs`(제목 키워드 SQL + `match_jobs` 벡터 검색, 가중 RRF k=60·키워드 1:벡터 2, 유사도 0.65 미만 버림) ② `get_job_detail`(원티드 원본 구간별 본문, 화면에 보여준 공고만) + 서버가 "두 번째/그 공고"를 미리 조회해 프롬프트에 넣는 prefetch ③ `analyze_role_requirements`(직무 공고 150건의 기술·자격증 집계). 매 요청 사용자 프로필도 시스템 프롬프트에 넣음.
- 데이터 준비(공고 임베딩 백필, HNSW 인덱스), 안전장치(빈 인자 기본값, 순서 번호를 id로 못 쓰게, 벡터 실패 시 키워드만), 평가 수치(semantic 6/7→7/7, 딱 맞는 공고 74.7→88.0%, job_detail tool_call 1.000)와 한계(문항 적음·1회 실행·Claude 채점) 같이 정리.
- 검증: 코드·기존 기록 확인만, 새 실행·측정 없음.

**수정 내용**
- 없음

## 2026-11-17 19:09 — 챗봇 RAG에 LangChain을 썼는지

**질문**
> 랭체인은?

**답변 요약**
- 안 씀. 저장소 전체 검색 결과 서비스 코드(`frontend/api/`)에 LangChain·LlamaIndex import 없음. 2026-10-28 RAG 설계 때 "프레임워크 없이 이미 있는 것(Supabase pgvector, gemini-embedding-001, Gemini 자동 함수 호출)으로" 결정.
- LangChain이 하는 역할을 각각 직접 구현: 도구 호출 = google-genai SDK 자동 함수 호출, 벡터 저장소·검색 = Supabase pgvector + `match_jobs` RPC, 하이브리드 합치기 = `_rrf_merge`, 프롬프트 조립 = `build_system_prompt`/`prefetched_note`.
- 예외: 평가용 `eval/requirements.txt`에 `langchain-community<0.4`가 있지만 ragas 0.4.3이 내부에서 import하는 의존성일 뿐, 우리 코드(`eval/ragas_chatbot.py`)는 ragas `llm_factory` + OpenAI 호환 클라이언트로 Gemini를 부르고 LangChain을 직접 안 씀.
- 발표 대응: 안 쓴 이유(도구 3개·검색 1종이라 직접 구현이 단순, 동작을 줄 단위로 통제해 버그를 코드로 막음, Vercel 함수 용량)와 트레이드오프(재사용 부품 없음) 정리.
- 검증: grep + 코드 확인만.

**수정 내용**
- 없음

## 2026-11-17 19:21 — 보드 4쪽 단계 크기 원래대로

**질문**
> 음 그냥 원래대로 하자 다른 페이지랑 다르게 크니까 이상하네

**답변 요약**
- 4쪽 단계 01~03 확대 CSS만 지워 3·5쪽과 같은 크기로 되돌림. "개선 결과" 상자는 뺀 상태 유지(크기 문제만 되돌린 것으로 해석) → 왼쪽 아래가 빈 상태. 상자까지 되돌리려면 말해 달라고 안내. 게시.

**수정 내용**
- 전시 보드 `project/deck.css`
- 저장소 파일 수정 없음

## 2026-11-17 19:26 — 보드 3·5쪽 연구 간단 설명

**질문**
> 3 5쪽 연구가 간단하게 뭔지 써줘

**답변 요약**
- RRF·RAGAS(3쪽), Abu-Rasheed·PlanGlow·PathBuilder(5쪽)를 "무슨 연구인지 한 줄 + 우리가 쓴 방식"으로 채팅에 정리. 숫자는 보드 메모·코드 기준(RRF k=60·뜻 검색 2배, RAGAS 33문항, PathBuilder 원 논문 9점 미만 최대 2회 vs 우리 7점 미만 1회). 대본 예상 질문에 넣을지는 물어봄.

**수정 내용**
- 없음

## 2026-11-17 19:28 — 연구 설명을 대본에 추가

**질문**
> 이거 그 대본에 넣어주라

**답변 요약**
- 대본 맨 끝(예상 질문 아래)에 "적용 연구 설명" 섹션 추가: 3쪽(RRF·RAGAS)·5쪽(Abu-Rasheed·PlanGlow·PathBuilder) 표, 칸은 연구·무슨 연구인가·저희가 쓴 방식, 합니다체. "5쪽 세 가지는 추천학습 화면에서 동작" 안내 한 줄 포함.

**수정 내용**
- 없음(claude.ai 대본 문서만)

## 2026-11-17 19:30 — 연구 설명 표를 각 쪽 대본 밑으로 옮김

**질문**
> 아니 각 연구 쓰인 대본 밑에 써주지

**답변 요약**
- 맨 끝 "적용 연구 설명" 섹션을 없애고, 3쪽 표(RRF·RAGAS)는 3쪽 [시연 ①] 아래, 5쪽 표(Abu-Rasheed·PlanGlow·PathBuilder)는 5쪽 [참고] 아래로 옮김. 각 표 위에 "[적용 연구] 물으면 보드 N쪽 상자를 가리키며 답함" 한 줄.

**수정 내용**
- 없음(claude.ai 대본 문서만)

## 2026-11-17 19:34 — 대본 맨 밑에 "AI 동작별 흐름과 적용 연구" 추가

**질문**
> 야 그리고 맨밑에 그 예전에 우리 알고리즘에 어떻게 연구가 적용된지 쓴거 있지? 그거처럼 맨밑에 추가좀

**답변 요약**
- 적용 논문 보고서의 "AI 동작별 알고리즘" 탭 요약(①②④⑦⑨ 동작별 흐름 + 연구) 형식을 대본 맨 끝에 합니다체로 추가. 보드에서 뺀 GenMentor·설명 가능한 추천은 제외 → ⑤ 비교분석은 "논문 없이 우리 설계"로 옮김, ⑦은 네 편 → 세 편(Abu-Rasheed·PlanGlow·PathBuilder) + 자료 검증, 평가 기준도 PlanGlow만.
- 보고서 탭 자체는 안 고침(아직 두 논문 있음).

**수정 내용**
- 없음(claude.ai 대본 문서만)

## 2026-11-17 19:36 — 대본 맨 밑 연구 섹션을 "단계 → 단계" 흐름 형식으로

**질문**
> 아니 예전에 1-> 2-> 이런식으로 썻잔아

**답변 요약**
- "AI 동작별 흐름과 적용 연구" 섹션을 동작마다 한 줄 흐름(질문 → 조건 뽑기 → … → 답변)으로 다시 씀, 연구가 들어간 단계만 굵게 + 괄호에 연구 이름. ① 검색(RRF, 평가 RAGAS·63.3→74.7→88.0%), ② 상세 질문(RAGAS 충실도 0.90), ④ 공부 계획(PlanGlow 입력 칸), ⑦ 추천학습(Abu-Rasheed → PlanGlow → PathBuilder·PlanGlow 다시 쓰기 → PlanGlow 링크, 평가 2.95→4.32), ⑨ 수업 노트(PlanGlow 링크), 논문 없는 동작 ③⑤⑥⑧.

**수정 내용**
- 없음(claude.ai 대본 문서만)

## 2026-11-17 19:41 — 대본 맨 밑을 보고서의 단계별 상세 형식으로

**질문**
> (보고서 "AI 동작별 알고리즘" 탭의 ① 챗봇 공고 검색 단계별 설명 붙여넣음) 이거 기억 안남?

**답변 요약**
- 원한 형식은 보고서 탭의 상세 단계 형식(1. [AI]/[코드] 단계 — 설명(함수) — 우리 설계 / 📄 연구 하위 항목 / 품질 평가)이었음. 대본 맨 밑 섹션을 그 형식으로 교체: 연구가 들어간 ①②④⑦⑨를 보고서 문장 그대로 옮기고, 보드에서 뺀 GenMentor(⑦ 0단계·4단계, 평가 기준)·설명 가능한 추천 언급만 지움(⑦ 0단계는 "우리 설계"로). ③⑤⑥⑧은 "논문 없이 저희가 설계한 동작" 한 줄. ⑨는 일부 단계 설명을 줄임.

**수정 내용**
- 없음(claude.ai 대본 문서만)

## 2026-11-17 19:44 — 보드 3쪽 챗봇 사진 교체

**질문**
> (새 챗봇 화면 캡처 14.png 첨부 — 서울 신입 백엔드 공고 3개 카드 + 두 번째 공고 자격 요건 답변) 3장 사진 바꿔봐

**답변 요약**
- 챗봇 화면이라 보드 3쪽(Chapter 2 AI 챗봇 공고 검색) 사진으로 판단. 새 캡처를 원본 그대로 올려 기존 사진 자리에 교체(배치 그대로). 미리보기 확인 후 게시. 예전 사진 파일은 보드 저장소에 남아 있음(안 씀).

**수정 내용**
- 전시 보드 `project/slides/chatbot.html` — 이미지 주소만
- 저장소 파일 수정 없음

## 2026-11-17 19:51 — 보드 3쪽 챗봇 사진 한 번 더 교체

**질문**
> (확대된 챗봇 화면 캡처 15.png 첨부) 이거 넣어볼래?

**답변 요약**
- 같은 챗봇 화면을 크게 찍은 캡처라 보드 3쪽 사진을 15.png로 다시 교체(배치 그대로). 미리보기상 글자가 약간 커졌지만 여전히 작음 — 두 번째 답변이 아래에서 잘린 캡처라 자격 요건은 두 줄까지만 보임. 게시.

**수정 내용**
- 전시 보드 `project/slides/chatbot.html` — 이미지 주소만
- 저장소 파일 수정 없음

## 2026-11-17 19:55 — 보드 3쪽 사진 처음 것으로 되돌림

**질문**
> 아니 이게 a4용지 사이즈면 글씨가 안보일거같아서;
> 걍 처음 사진으로 바꾸자

**답변 요약**
- A4 가로 출력 시 사진 칸 약 15cm, 캡처가 약 40%로 줄어 챗봇 글씨가 1mm(약 3pt) 안팎이라 읽기 어렵다고 계산해 안내(가운데 채팅만 잘라 넣기 / 확대 캡처 제안). 사용자가 처음 사진으로 되돌리기로 함 → 3쪽 사진을 맨 처음 넣었던 챗봇 캡처(11.png)로 복원, 게시. 글씨 크기 문제는 그대로 남음.

**수정 내용**
- 전시 보드 `project/slides/chatbot.html` — 이미지 주소만
- 저장소 파일 수정 없음

## 2026-11-17 20:01 — 보드 3·4·5쪽에 가운데 화면만 찍은 캡처 넣기

**질문**
> (챗봇·비교분석·공부계획 화면만 찍은 캡처 3장 첨부) 이 3개 넣어보고 글씨보이나 보자

**답변 요약**
- 16.png → 3쪽 챗봇, 17.png → 4쪽 비교분석, 18.png → 5쪽 공부계획으로 교체(배치 그대로), 미리보기 후 게시.
- 글씨 크기 계산(A4 가로 297mm ÷ 1920 ≈ 0.155mm/칸): 캡처가 세로에 맞춰 줄어 사진 폭 약 800칸 → 원본의 약 47~50%. 챗봇 카드 제목·질문은 종이에서 약 1.5mm(4pt 남짓), 비교분석 코멘트·공부계획 설명은 약 1mm로 여전히 읽기 어려움(읽을 만한 기준 2.5mm). 전체 화면 때보다는 커졌지만 부족 → 더 좁게 잘라 2배로 키우는 안 제시.

**수정 내용**
- 전시 보드 `project/slides/chatbot.html`·`compare.html`·`plan.html` — 이미지 주소만
- 저장소 파일 수정 없음

## 2026-11-17 20:02 — 보드 캡처 글씨가 깨져 보이는 문제

**질문**
> 글씨가 근데 좀 꺠지는 느낌인데 고화질 못하나

**답변 요약**
- 원인: 가로 약 1,700칸짜리 캡처를 보드 화면에서 약 800칸으로 줄여 보여 줘서 화면에서 뭉개져 보임. 인쇄(PDF)에서는 원본 칸이 그대로 들어가 A4 12cm 기준 약 360dpi라 화면보다 선명할 가능성이 큼 — 보드에서 PDF로 내려받아 확대해 보는 방법 안내.
- 더 선명하게: 브라우저 200% 확대(또는 Windows 배율 200%) 상태로 같은 범위를 캡처하면 칸 수가 2배. 단 선명도와 글씨 크기는 별개라, 글씨를 크게 하려면 여전히 범위를 좁혀야 함. 보드는 안 고침.

**수정 내용**
- 없음

## 2026-11-17 20:15 — 글씨 깨짐은 로딩 때문이었음

**질문**
> 걍 로딩이였나보네

**답변 요약**
- 사용자가 다시 보니 이미지가 덜 불러와진 상태였던 것으로 확인. 선명도 문제는 해결, 글씨 크기(A4에서 1~1.5mm)는 그대로라는 점만 다시 짚음.

**수정 내용**
- 없음

## 2026-11-21 19:48 — 전시 통과

**질문**
> 휴 통과~

**답변 요약**
- 전시(보드·발표) 통과 소식. 축하 인사와 함께, 남은 정리 거리만 짧게 안내: DEVLOG 커밋 안 된 항목들, 보고서 탭에 남은 GenMentor·설명 가능한 추천, CLAUDE.md 전시 메모 갱신 여부. 작업은 안 함.

**수정 내용**
- 없음

## 2026-11-21 19:49 — 전시 결과를 CLAUDE.md에 정리

**질문**
> 보고서는 신경 안써도 되고 그냥 여기 총 기록 Claude.md에만 정리되어있으면됨

**답변 요약**
- 보고서·번역 문서는 손대지 않기로. CLAUDE.md 8번 끝(9번 앞)에 "전시회 (2026-11-18~19, 통과)" 문단 추가: 보드·대본 링크, 8쪽 구성, 확정 원칙(코드에 실제 들어간 논문만 — GenMentor·설명 가능한 추천 뺀 이유, 개선 수치는 보드에서 뺌, 합격 확률 언급 안 함, 6쪽 결과 숫자), 한국은행 숫자는 대본에만, 5쪽 캡처와 추천학습 차이, A4 글씨 크기 한계.

**수정 내용**
- `CLAUDE.md` — 전시회 문단 추가

## 2026-12-03 22:04 — 졸업작품 최종보고서 "작품 개요" 작성

**질문**
> 이거 졸업작품최종보고서를 써야돼. 사진과 같이 작품 개요를 써야하는데, 좀 써줄 수 있을까? (최종보고서 양식 표지 이미지 첨부 — 작품 제목 "AI기반 취업 역량 분석 및 직무 추천 시스템", 작품 개요 칸이 비어 있음)

**답변 요약**
- 양식의 "작품 개요" 칸에 넣을 글을 CLAUDE.md 기준 최종 구현 상태로 작성: 필요성(기존 서비스는 평균 비교·공고 나열에서 끝남) → 주요 기능(챗봇 하이브리드 검색, 이력서 분석·다중 이력서, 목표기업 비교분석, 과제 중심 학습 계획, 캘린더·오늘 할 일·밀린 학습 자동 미루기, 수업 노트) → 구현(React+Vite, FastAPI on Vercel, Supabase+pgvector, Gemini) → 차별점(근거 없는 합격률 점수 대신 정성 진단).
- 칸 크기에 맞춰 본문(약 800자)과 짧은 버전(약 400자) 두 가지 제공. 블록 다이어그램·기술 상세는 양식 안내대로 첨부 PPT 8장 쪽 몫으로 둠.
- 검증: 없음(문서 작성만). 수치(공고 약 17,000건 등)는 CLAUDE.md 기록 기준.

**수정 내용**
- 없음 (DEVLOG.md 항목만 추가)

## 2026-12-09 19:28 — 2학기 산출물 제출 폴더 점검 (요구 산출물 표와 대조)

**질문**
> C:\Users\minve\Desktop\univ\캡스톤디자인\산출물\Future Drive 2학기 산출물 제출
>
> 이 경로 안에 이번에 2학기 산출물을 제출해야 할 것들이 있을텐데, 내가 첨부한 이미지랑 비교해서 아직 없거나 더 확인해야할 것들이 있을까? 일단 경로의 폴더 안에 있는 것들의 제목들과 파일들 내용을 전부 확인하고 비교해서 알려줘. 오래 걸려도 돼
> (첨부: 단계별 주요활동·산출물 표 이미지 — 개발환경/DB/백엔드/프론트엔드/시스템 통합/테스트/디버깅/CI/CD)

**답변 요약**
- 폴더 8개·파일 27개(PDF 16, PPTX 3, SQL·HTML·PNG)를 전부 텍스트 추출 + 이미지(최종 PPT·프론트 화면·아키텍처·ERD)로 확인. zip은 폴더와 같은 구성·크기. 요구사항 원본(`2학기산출물.pdf`)·운영계획(12/10 최종 보고서 제출)도 같이 읽음.
- 없는 산출물: 시스템 통합 현황(시나리오 수 구현율) 별도 문서, 백엔드 설계 대비 구현/미구현 API 현황표, Swagger/Postman 문서(Notion 바로가기 HTML뿐), 프론트 설계 대비 화면 현황표, API 연동 로그(성능 결과서가 `04_프론트엔드/API_연동_로그.md`를 가리키지만 파일 없음), 협업툴·이슈 트래킹 설명.
- 문서가 가리키는데 폴더에 없는 파일: 원본출력 txt, 버그_전체목록.md, 버그재주입 스크립트·원본. 폴더 이름(07_디버깅·08_CICD)·확장자(.md)가 실제 제출 구조와 다름, 회귀테스트 마지막 경로 글자 깨짐.
- 저장소와 어긋남: 문서에 적힌 11-27 수정(CI Playwright import 건너뛰기, 신입 단위 회귀 테스트 3개, 통합테스트 step_order 정렬)이 GitHub main(4fcc6bb, 11-21)과 이 PC 작업본 어디에도 없음 → CI는 여전히 실패 상태일 가능성.
- 내용 보완: 최종 PPT 8쪽 정민수 "[느낀 점]" 비어 있음, 시스템 테스트 수동 M01~M03 미실시, 버그 건수 96(버그 리포트) vs 113(트러블슈팅), 테스트 환경 Python 3.14 vs 개발환경 가이드 3.10, 아키텍처 "테이블 20여 개" vs ERD 24개.
- 검증: 파일 내용 확인만(코드·문서 수정 없음). Notion API 명세 페이지는 로그인이 필요해 내용 확인 못 함.

**수정 내용**
- 없음 (DEVLOG.md 항목만 추가)

## 2026-12-09 19:53 — 2학기 산출물 추가 작성: API·화면 현황표, API 연동 로그, 시스템 통합 현황

**질문**
> 백엔드: 설계 대비 구현/미구현 API 현황표 / 프론트엔드:설계 대비 구현/미구현 화면 현황표, API연동 결과(요청-응답 로그) / 시스템 통합: 통합 진행 형황(시나리오 구현율) / 일단 이것들을 만들어줄 수 있어?

**답변 요약**
- API 현황표: 1학기 설계 27개를 구현 17 / 대체 구현 7(Supabase Auth·직접 조회) / 제외 3(아이디 폐지·이메일 변경)으로 분류. 반영률 24/27(88.9%), 미구현 0, 설계에 없던 추가 API 9개. 실제 API 경로는 **26개**(직전 답변의 "28개"는 잘못 센 것).
- 화면 현황표: 목업 01~16을 설계대로 9 / 바꿔서 5 / 삭제 2로 분류. 반영률 14/16(87.5%), 스토리보드 메뉴 9/9 반영, 추가 화면 15개, 화면별 API·테이블 대응.
- API 연동 로그: 저장소 밖 pytest 플러그인(임시 폴더)으로 시스템 테스트 중 브라우저 요청을 전부 기록. 시나리오는 요청 시작 시각으로 판정(1차 실행에서 이벤트가 늦게 와서 한 칸씩 밀린 것을 발견하고 고쳐서 재실행). 145건 중 144건 성공, 1건은 S01 의도된 400. 토큰·비밀번호·이메일·UUID·Supabase 주소는 가림. parse-pdf·profile-image 응답 본문은 브라우저 캐시에서 지워져 못 남김 → 다음 요청으로 대신 확인했다고 문서에 적음. 로그에 안 나온 API 9개는 다른 테스트로 확인한 곳을 표기.
- 시스템 통합 현황: 시나리오 40개(보류·미착수 4 포함) 중 구현 36 → 구현율 90.0%. 검증은 시스템 테스트 23 / 통합·E2E·단위로 일부 구간 10 / 수동 3(M01~M03 미실시).
- 검증: 시스템 테스트 실제 실행 2회 모두 22/22 통과(2026-12-09, 실제 Supabase·Gemini). 이 PC엔 py310이 없어 임시 venv(Python 3.14)로 실행. PDF는 Chromium으로 만들고 이메일·Supabase 주소 노출 없음 확인.

**수정 내용**
- `docs/산출물/백엔드_API_구현현황표.md` — 새로 만듦
- `docs/산출물/프론트엔드_화면_구현현황표.md` — 새로 만듦
- `docs/산출물/프론트엔드_API연동결과_요청응답로그.md` — 새로 만듦 (시스템 테스트 요청 기록에서 생성)
- `docs/산출물/시스템통합_진행현황.md` — 새로 만듦
- 저장소 밖: PDF 4개를 `캡스톤디자인\산출물\추가 산출물 (2026-12-09)\`에 저장 (기존 제출 폴더·zip은 안 건드림)
