-- ============================================================
-- Future Drive — Supabase 스키마 재구축 스크립트 (2026-09)
-- Supabase Auth 도입(이메일 로그인) 반영 버전
-- Supabase SQL Editor에서 전체를 한 번에 실행하면 됩니다.
-- ============================================================

-- 0. 확장 기능 활성화 (pgvector)
create extension if not exists vector;

-- 1. 기존 테이블 / 트리거 / 함수 전체 삭제
drop trigger if exists on_auth_user_created on auth.users;
drop trigger if exists on_auth_user_email_updated on auth.users;
drop function if exists public.handle_new_user();
drop function if exists public.handle_user_email_update();

drop table if exists roadmap cascade;
drop table if exists matchresult cascade;
drop table if exists acceptedprofile cascade;
drop table if exists jobtech cascade;
drop table if exists job cascade;
drop table if exists company cascade;
drop table if exists usertech cascade;
drop table if exists techstack cascade;
drop table if exists usercertificate cascade;
drop table if exists certificate cascade;
drop table if exists project cascade;
drop table if exists resume cascade;
drop table if exists "user" cascade;
drop table if exists university cascade;

-- 2. 테이블 생성

create table university (
  id   bigint generated always as identity primary key,
  name text not null
);

create table "user" (
  id            uuid primary key references auth.users(id) on delete cascade,
  email         text not null,
  name          text,
  birth         date,
  address       text,
  major         text,
  experience    text,
  university_id bigint references university(id)
);

create table resume (
  id          bigint generated always as identity primary key,
  user_id     uuid not null references "user"(id) on delete cascade,
  raw_data    jsonb,
  parsed_data jsonb,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);

create table project (
  id          bigint generated always as identity primary key,
  user_id     uuid not null references "user"(id) on delete cascade,
  title       text,
  description text,
  embedding   vector(1024)
);

create table certificate (
  id   bigint generated always as identity primary key,
  name text not null
);

create table usercertificate (
  user_id        uuid not null references "user"(id) on delete cascade,
  certificate_id bigint not null references certificate(id) on delete cascade,
  acquired_date  date,
  primary key (user_id, certificate_id)
);

create table techstack (
  id   bigint generated always as identity primary key,
  name text not null
);

create table usertech (
  user_id      uuid not null references "user"(id) on delete cascade,
  techstack_id bigint not null references techstack(id) on delete cascade,
  primary key (user_id, techstack_id)
);

create table company (
  id   bigint generated always as identity primary key,
  name text not null
);

create table job (
  id          bigint generated always as identity primary key,
  company_id  bigint references company(id) on delete cascade,
  title       text,
  category    text,
  address     text,
  salary      integer,
  description text,
  posted_at   timestamptz not null default now()
);

create table jobtech (
  job_id       bigint not null references job(id) on delete cascade,
  techstack_id bigint not null references techstack(id) on delete cascade,
  primary key (job_id, techstack_id)
);

create table acceptedprofile (
  id        bigint generated always as identity primary key,
  job_id    bigint not null references job(id) on delete cascade,
  content   text,
  embedding vector(1024)
);

create table matchresult (
  id            bigint generated always as identity primary key,
  user_id       uuid not null references "user"(id) on delete cascade,
  job_id        bigint not null references job(id) on delete cascade,
  tech_score    numeric,
  project_score numeric,
  cert_score    numeric,
  edu_score     numeric,
  total_score   numeric,
  reason        text,
  created_at    timestamptz not null default now()
);

create table roadmap (
  id           bigint generated always as identity primary key,
  user_id      uuid not null references "user"(id) on delete cascade,
  job_id       bigint not null references job(id) on delete cascade,
  tech_id      bigint references techstack(id),
  step_order   integer,
  is_completed boolean not null default false
);

-- 3. auth.users ↔ public.user 자동 동기화 트리거

create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = public
as $$
begin
  insert into public."user" (id, email)
  values (new.id, new.email);
  return new;
end;
$$;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_user();

create or replace function public.handle_user_email_update()
returns trigger
language plpgsql
security definer set search_path = public
as $$
begin
  update public."user" set email = new.email where id = new.id;
  return new;
end;
$$;

create trigger on_auth_user_email_updated
  after update of email on auth.users
  for each row execute procedure public.handle_user_email_update();

-- 4. RLS 활성화 (2026-09, SQL Editor에서 실행 완료 — pg_policies로 14개 정책 확인됨)

alter table university enable row level security;
alter table "user" enable row level security;
alter table resume enable row level security;
alter table project enable row level security;
alter table certificate enable row level security;
alter table usercertificate enable row level security;
alter table techstack enable row level security;
alter table usertech enable row level security;
alter table company enable row level security;
alter table job enable row level security;
alter table jobtech enable row level security;
alter table acceptedprofile enable row level security;
alter table matchresult enable row level security;
alter table roadmap enable row level security;

-- 5. RLS 정책
--    본인 데이터 테이블: auth.uid() 기준으로 본인 행만 CRUD
--    공개 참조 테이블: 로그인 유저는 전체 조회만, 쓰기는 크롤링/관리 파이프라인이
--                      서비스 롤 키(RLS 우회)로 수행하므로 정책 불필요
--    acceptedprofile : 프론트엔 정책을 아예 안 열어줌 — AI 매칭 서버가 서비스 롤
--                      키로만 읽음 (합격자소서 원문이라 일반 로그인 유저 노출 최소화)

-- user: insert는 auth.users 트리거(security definer, RLS 우회)가 처리하므로
--       select/update 정책만 있으면 됨. delete는 auth.users 삭제 시 cascade로 처리.
create policy "user_select_own" on "user"
  for select using (auth.uid() = id);

create policy "user_update_own" on "user"
  for update using (auth.uid() = id) with check (auth.uid() = id);

-- resume / project / usercertificate / usertech / roadmap: 본인 것만 전체 CRUD
create policy "resume_all_own" on resume
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

create policy "project_all_own" on project
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

create policy "usercertificate_all_own" on usercertificate
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

create policy "usertech_all_own" on usertech
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

create policy "roadmap_all_own" on roadmap
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- matchresult: AI 서버(서비스 롤)가 계산해서 넣으므로 프론트는 본인 결과 조회만
create policy "matchresult_select_own" on matchresult
  for select using (auth.uid() = user_id);

-- 공개 참조 테이블: 로그인 유저는 전체 조회만 가능
create policy "university_select_all" on university
  for select using (auth.role() = 'authenticated');

create policy "certificate_select_all" on certificate
  for select using (auth.role() = 'authenticated');

create policy "techstack_select_all" on techstack
  for select using (auth.role() = 'authenticated');

create policy "company_select_all" on company
  for select using (auth.role() = 'authenticated');

create policy "job_select_all" on job
  for select using (auth.role() = 'authenticated');

create policy "jobtech_select_all" on jobtech
  for select using (auth.role() = 'authenticated');

-- 6. 프로필 사진: avatar_url 컬럼 + avatars 스토리지 버킷
--    파일 경로는 "<uid>/avatar" 고정이라 매번 덮어써지고, 본인 uid 폴더에만
--    조회/업로드/수정/삭제 가능. 버킷이 public이라 <img> 등에서 URL로 직접 보는 건
--    이 정책과 무관하게 항상 가능 — 아래 select 정책은 클라이언트가 "이 파일이
--    이미 있는지" 확인하거나 목록 조회할 때(remove 전 존재 확인 등) 필요하다.
--    (이게 없어서 upload(upsert)/remove가 에러 없이 조용히 실패하는 문제를 겪었음 — 2026-09)

alter table "user" add column if not exists avatar_url text;

-- 7. 자기소개(마이페이지/대시보드 프로필 카드에 표시) — 2026-09 추가
alter table "user" add column if not exists bio text;

insert into storage.buckets (id, name, public)
values ('avatars', 'avatars', true)
on conflict (id) do nothing;

create policy "avatars_bucket_select" on storage.buckets
  for select
  using (id = 'avatars');

create policy "avatar_select_own" on storage.objects
  for select to authenticated
  using (bucket_id = 'avatars' and (storage.foldername(name))[1] = auth.uid()::text);

create policy "avatar_insert_own" on storage.objects
  for insert to authenticated
  with check (bucket_id = 'avatars' and (storage.foldername(name))[1] = auth.uid()::text);

create policy "avatar_update_own" on storage.objects
  for update to authenticated
  using (bucket_id = 'avatars' and (storage.foldername(name))[1] = auth.uid()::text);

create policy "avatar_delete_own" on storage.objects
  for delete to authenticated
  using (bucket_id = 'avatars' and (storage.foldername(name))[1] = auth.uid()::text);

-- 8. 채용공고 크롤링 연동 (원티드) — 2026-09 추가
--    company/techstack는 크롤링한 이름으로 upsert해야 해서 unique 제약이 필요하다.
--    job은 (source, external_id)로 중복 방지 — 같은 공고를 여러 번 수집해도 덮어쓰기만 된다.
--    category는 원티드 API가 숫자 ID(job_group_id)만 주고 이름은 안 줘서, 우선 그 숫자를
--    문자열로 저장해둔다 — 실제 직무명 매핑표가 생기면 나중에 채워 넣을 것.

alter table company add constraint company_name_unique unique (name);
alter table company add column if not exists industry text;
alter table techstack add constraint techstack_name_unique unique (name);

alter table job add column if not exists source text not null default 'wanted';
alter table job add column if not exists external_id bigint;
alter table job add column if not exists career text;
alter table job add column if not exists status text;
alter table job add column if not exists is_closed boolean not null default false;
alter table job add column if not exists due_date text;
alter table job add column if not exists url text;
alter table job add column if not exists raw jsonb;

create unique index if not exists job_source_external_id_key on job (source, external_id);

-- 9. 회사 성향 태그 + AI 가치분석(acceptedprofile) — 2026-09 추가
--    원티드 company_tags(예: "빠른 성장", "수평적 문화", "연봉업계평균이상")는 스펙이 아니라
--    회사 성향/문화에 가까운 신호라서 별도 컬럼으로 뽑아둔다. 이미 raw에 원본이 있으니
--    재크롤링 없이 backfill 가능하다.
--    acceptedprofile.content는 실제 합격자소서를 스크래핑하는 대신, 채용공고 요구사항+
--    company_tags를 Gemini로 분석해 "이 회사/직무가 채용 시 중요하게 보는 가치·역량"을
--    합성한 결과를 저장한다 (합격자 개인 저작물 스크래핑에 따른 저작권 리스크 회피 —
--    2026-09 결정, CLAUDE.md 6번 항목 참고). embedding은 SentenceTransformer로 나중에
--    채울 것(지금은 비워둠 — project.embedding과 같은 모델이어야 비교 가능하기 때문에,
--    실제 매칭 파이프라인 만들 때 같이 채우는 게 맞음).

alter table job add column if not exists company_tags text[];

-- 10. 이력서 화면(Resume.jsx) 실저장 연동 — 2026-09 추가
--    연락처는 user 테이블에 컬럼이 없었어서 추가. resume/certificate는 upsert(이름/본인
--    기준)를 쓰려면 unique 제약이 필요하다 (company/techstack 때와 같은 이유).
--    이력서 폼의 "학력사항"/"경력사항"은 자유 입력 목록인데 이걸 받을 정규화된 테이블이
--    아직 없어서, 우선 resume.parsed_data(JSONB)에 폼 전체를 통째로 저장해 화면 복원용으로
--    쓴다. project/자격증/기술스택은 매칭 알고리즘이 바로 쓰는 테이블이라 정규화 테이블
--    (project/usercertificate/usertech)에도 동시에 반영한다.

alter table "user" add column if not exists phone text;

alter table resume add constraint resume_user_id_unique unique (user_id);
alter table certificate add constraint certificate_name_unique unique (name);

-- techstack/certificate는 지금까지 select 정책만 있어서(크롤러는 service_role이라
-- RLS 자체를 우회해 문제없었음), 로그인한 일반 유저가 이력서에 새 기술/자격증 이름을
-- 입력하면 insert가 막힌다. 공유 어휘 테이블이라 authenticated면 추가는 허용한다
-- (수정/삭제는 계속 막아둠 — 남이 만든 이름을 함부로 못 바꾸게).
create policy "techstack_insert_authenticated" on techstack
  for insert to authenticated
  with check (true);

create policy "certificate_insert_authenticated" on certificate
  for insert to authenticated
  with check (true);

-- 11. 이력서 여러 개 지원 (부분집합 선택 구조) — 2026-09 추가
--    resume을 유저당 1개로 묶었던 제약을 풀고, 여러 개(이름 붙여서) 가질 수 있게 한다.
--    project/usertech(기술)/usercertificate(자격증)는 계속 유저당 "마스터 풀" 하나로
--    관리하고(매칭 알고리즘이 이 풀 전체를 대상으로 최적 매칭을 계산 — 6번 항목 참고),
--    각 이력서는 그 풀에서 어떤 항목을 포함할지 "부분집합"만 선택한다 — 실제 데이터를
--    이력서마다 복제하지 않는다. project도 techstack/certificate처럼 (user_id, title)
--    기준으로 upsert할 수 있게 unique 제약을 추가한다.

alter table resume drop constraint if exists resume_user_id_unique;
alter table resume add column if not exists title text not null default '기본 이력서';
alter table resume add column if not exists is_default boolean not null default false;

alter table project add constraint project_user_id_title_unique unique (user_id, title);

create table if not exists resume_project (
  resume_id  bigint not null references resume(id) on delete cascade,
  project_id bigint not null references project(id) on delete cascade,
  user_id    uuid not null references "user"(id) on delete cascade,
  primary key (resume_id, project_id)
);

create table if not exists resume_usertech (
  resume_id    bigint not null references resume(id) on delete cascade,
  techstack_id bigint not null references techstack(id) on delete cascade,
  user_id      uuid not null references "user"(id) on delete cascade,
  primary key (resume_id, techstack_id)
);

create table if not exists resume_usercertificate (
  resume_id      bigint not null references resume(id) on delete cascade,
  certificate_id bigint not null references certificate(id) on delete cascade,
  user_id        uuid not null references "user"(id) on delete cascade,
  primary key (resume_id, certificate_id)
);

alter table resume_project enable row level security;
alter table resume_usertech enable row level security;
alter table resume_usercertificate enable row level security;

create policy "resume_project_all_own" on resume_project
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

create policy "resume_usertech_all_own" on resume_usertech
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

create policy "resume_usercertificate_all_own" on resume_usercertificate
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- 12. 자격증/기술/프로젝트 상세 필드 — 이력서 화면과 경력수정 화면의 필드를 통일 (2026-09 추가)
--    이력서(Resume.jsx)의 취득일/발급기관/등급, 시작일/종료일 같은 필드가 지금까지
--    resume.parsed_data(스냅샷)에만 저장되고 마스터 풀(usercertificate/usertech/project)엔
--    이름만 있었다 — 그래서 경력수정 화면엔 이 상세 필드가 아예 안 보였다. 마스터 풀 테이블에
--    직접 컬럼을 추가해서, 이제 이력서 화면과 경력수정 화면이 같은 데이터를 본다(스냅샷 의존 제거).

-- acquired_date가 date 타입인데 Resume.jsx의 "취득일" 입력칸은 자유 텍스트라("2023" 처럼
-- 날짜로 안 읽히는 값도 입력 가능) date로 두면 저장 시 에러가 날 수 있어서 text로 바꾼다.
alter table usercertificate alter column acquired_date type text using acquired_date::text;
alter table usercertificate add column if not exists issuer text;   -- 발급기관
alter table usercertificate add column if not exists grade text;    -- 등급/점수

alter table usertech add column if not exists level text;           -- 수준/설명

alter table project add column if not exists start_date text;       -- 시작일
alter table project add column if not exists end_date text;         -- 종료일

-- 13. AI 챗봇 채팅 기록 — 2026-10 추가
--    chat_session = 대화방 하나(메인 화면 좌측 "채팅 기록"에 한 줄씩 표시),
--    chat_message = 그 안의 질문/답변. 사용자가 직접 지우기 전까지 계속 보관한다.
--    대화방을 지우면 메시지는 cascade로 같이 지워진다.
--    저장은 프론트가 직접 하고(본인 것만 CRUD), 챗봇 API(frontend/api/chat.py)는 답변 생성만 한다.

create table if not exists chat_session (
  id         bigint generated always as identity primary key,
  user_id    uuid not null references "user"(id) on delete cascade,
  title      text not null default '새 채팅',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists chat_message (
  id         bigint generated always as identity primary key,
  session_id bigint not null references chat_session(id) on delete cascade,
  user_id    uuid not null references "user"(id) on delete cascade,
  role       text not null check (role in ('user', 'ai')),
  content    text not null,
  created_at timestamptz not null default now()
);

create index if not exists chat_session_user_updated_idx on chat_session (user_id, updated_at desc);
create index if not exists chat_message_session_idx on chat_message (session_id, id);

alter table chat_session enable row level security;
alter table chat_message enable row level security;

create policy "chat_session_all_own" on chat_session
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- 남의 대화방 id에 내 메시지를 끼워 넣지 못하게, 대화방 소유자도 같이 확인한다.
create policy "chat_message_all_own" on chat_message
  for all using (auth.uid() = user_id)
  with check (
    auth.uid() = user_id
    and exists (select 1 from chat_session s where s.id = session_id and s.user_id = auth.uid())
  );

-- 14. 로드맵 설명(자연어) 영속화 — 2026-10 추가
--    예전엔 Gemini가 만든 설명(explanation)을 생성 요청 응답에만 담아 돌려주고 DB엔 저장하지
--    않았다 — roadmap 테이블이 기술 1건당 1행인 체크리스트라 공고당 한 번뿐인 설명 텍스트를
--    넣을 자리가 애매했고, 이미 요구 기술을 다 갖춰서 steps가 0건일 땐 애초에 저장할 행 자체가
--    없었기 때문(당시엔 "의도된 동작"으로 문서화해뒀었다). 그 결과 로드맵을 다시 열 때마다
--    설명이 사라져서, 그냥 보기만 할 때도 매번 Gemini를 다시 불러야 했다 — 사용자 피드백으로
--    발견("분석을 맨날 다시해야 하는데")해서 고침. (user_id, job_id) 기준 1행만 갖는 별도
--    테이블로 분리해서 steps 개수와 무관하게 항상 저장/복원 가능하게 함.
--    쓰기는 frontend/api/roadmap.py가 서비스 롤로 하고(upsert), 읽기는 Roadmap.jsx가
--    roadmap 테이블처럼 Supabase를 직접 호출하므로 select 정책만 열어준다.

create table if not exists roadmap_summary (
  user_id          uuid not null references "user"(id) on delete cascade,
  job_id           bigint not null references job(id) on delete cascade,
  explanation      text,
  has_requirements boolean not null default true,
  updated_at       timestamptz not null default now(),
  primary key (user_id, job_id)
);

alter table roadmap_summary enable row level security;

create policy "roadmap_summary_select_own" on roadmap_summary
  for select using (auth.uid() = user_id);

-- 15. 챗봇 공고 추천 카드 영속화 — 2026-10 추가
--    chat.py가 search_jobs로 찾은 공고를 카드(jobs 배열)로 응답에 같이 돌려주는데, 그동안
--    chat_message엔 텍스트(content)만 저장해서 채팅 기록을 다시 열면 카드가 사라지고 텍스트
--    답변만 남았다(로드맵 설명 영속화와 같은 종류의 문제, 사용자 피드백으로 발견). chat_message는
--    메시지 1개당 1행이라 roadmap처럼 별도 테이블을 만들 필요 없이 컬럼 하나만 추가하면 된다.
alter table chat_message add column if not exists jobs jsonb;

-- 16. 추천학습 — 기술별 구체적 학습 할 일(To-Do) — 2026-10 추가
--    비교분석(roadmap 테이블)이 "어떤 기술이 부족한지"를 보여준다면, 여기는 그 각 기술을
--    "어떻게" 공부하면 좋을지 Gemini가 만들어주는 구체적인 실행 항목이다(roadmap과 같은
--    "체크 가능" UX). 쓰기는 frontend/api/roadmap.py(POST /api/roadmap/learning)가 서비스
--    롤로 생성/교체하고, 조회/완료토글은 roadmap 테이블과 같은 패턴으로 프론트가 본인
--    것만(RLS) 직접 한다. 캘린더(Calendar.jsx) 연동은 이번 버전 범위 밖 — 나중에.
create table if not exists learning_todo (
  id           bigint generated always as identity primary key,
  user_id      uuid not null references "user"(id) on delete cascade,
  job_id       bigint not null references job(id) on delete cascade,
  tech_id      bigint references techstack(id),
  content      text not null,
  step_order   integer,
  is_completed boolean not null default false
);

alter table learning_todo enable row level security;

create policy "learning_todo_all_own" on learning_todo
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- 17. 목표기업(roadmap_summary)에 이력서 연결 — 2026-10 추가
--    11번 항목에서 설계해둔 "마스터 풀 + 이력서별 부분집합" 구조의 마지막 조각. 그동안
--    비교분석(_gap_analysis)은 유저 전체 마스터 풀(usertech)만 보고 갭을 계산했는데,
--    실제로는 "이 이력서를 냈을 때" 기준으로 봐야 의미가 있다(11번 항목에 이미 적힌 이유).
--    매칭 파이프라인이 이제 있어서(roadmap.py) 드디어 가능해짐 — 목표기업(roadmap_summary)
--    에 어떤 이력서를 기준으로 분석했는지 저장해두고, 있으면 그 이력서의 부분집합
--    (resume_usertech)만, 없으면 기존처럼 전체 마스터 풀(usertech)을 본다.
alter table roadmap_summary add column if not exists resume_id bigint references resume(id) on delete set null;

-- 18. 추천학습에 자격증/프로젝트 아이디어 추천 추가 — 2026-10 추가
--    기존 learning_todo는 전부 "부족한 기술 공부하는 법"(category='tech')만 담았는데, 사용자가
--    "결국 이력서를 회사가 합격할만하게 만들어줘야" 한다며 자격증/프로젝트 경험 추천을 요청.
--    jobtech처럼 공고↔자격증을 구조적으로 비교할 데이터가 없어서(job 테이블 참고) "자격증
--    N개 필요함" 같은 개수 기반 추천은 하지 않기로 함(CLAUDE.md 6번 항목의 "근거 없는 수치
--    노출 금지" 원칙과 같은 이유) — 대신 acceptedprofile(이 회사/직무가 중시하는 가치)과
--    공고 설명을 Gemini에 보여주고 "이런 게 도움될 수 있어요" 수준의 질적 제안만 한다.
--    tech_id가 이미 nullable이라 스키마 확장은 category 컬럼 하나로 충분 — 'tech'(기존,
--    기본값)/'certificate'/'project' 셋 중 하나, tech_id는 'tech'일 때만 채워진다.
alter table learning_todo add column if not exists category text not null default 'tech';

-- 19. 추천학습을 강의 계획서처럼 단계(학습/실습/미니 프로젝트)로 구분 — 2026-10 추가
--    사용자가 "강의 계획서처럼 나와서 학습, 실습 이런식으로 나오는걸 생각했는데"라고 요청 —
--    기존엔 기술당 할 일이 전부 같은 레벨로 나열돼서 몇 개든 "계획서" 느낌이 안 났다.
--    nullable로 둬서 기존 행(stage 없음)은 그대로 평평한 체크리스트로 보여주고(하위 호환),
--    새로 생성되는 'tech' 카테고리 행만 stage가 채워진다 — 'certificate'/'project'는 기술
--    묶음 개념이 없어서 계속 NULL.
alter table learning_todo add column if not exists stage text;

-- 20. 캘린더 일정 — 2026-10 추가
--    그동안 Calendar.jsx는 일정을 코드에 고정값(EVENTS 상수)으로만 들고 있었다(저장 테이블이
--    없어서 추천학습↔캘린더 연동도 미뤄둔 상태, 16번 항목). 날짜를 누르면 그날 24시간 타임라인
--    모달이 뜨고 거기서 일정 추가(시간 + 제목 + 간단한 요약)/삭제를 할 수 있게 하면서 테이블을 만듦.
--    저장/조회/삭제는 프론트가 본인 것만(RLS) 직접 한다 — learning_todo와 같은 패턴.
--    end_time은 선택(비우면 시작 시각만 표시).
create table if not exists calendar_event (
  id          bigint generated always as identity primary key,
  user_id     uuid not null references "user"(id) on delete cascade,
  event_date  date not null,
  start_time  time not null,
  end_time    time,
  title       text not null,
  summary     text,
  created_at  timestamptz not null default now(),
  check (end_time is null or end_time > start_time)
);

create index if not exists calendar_event_user_date_idx on calendar_event (user_id, event_date);

alter table calendar_event enable row level security;

create policy "calendar_event_all_own" on calendar_event
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- =============================================================
-- 21. 비교분석 결과 재사용용 입력 지문 — 2026-10-24 추가 (속도 개선)
-- =============================================================
-- 비교분석 설명을 만들 때 Gemini에 넘긴 입력(공고 요구 기술, 내 기술, 이력서, 자기소개·프로젝트,
-- 회사 가치 분석, 프롬프트)의 sha256 지문. 목표기업을 다시 열었을 때 지문이 같으면
-- frontend/api/roadmap.py가 Gemini를 부르지 않고 저장된 설명을 그대로 돌려준다.
-- 이 컬럼이 없어도 앱은 동작한다(그동안은 열 때마다 새로 분석).
alter table roadmap_summary add column if not exists input_hash text;

-- =============================================================
-- 22. 추천학습 ↔ 캘린더 연동 — 2026-10-24 추가
-- =============================================================
-- 추천학습 화면의 "캘린더에 학습 일정 넣기"가 할 일(learning_todo)마다 기간만큼 calendar_event를 만든다.
-- 어떤 할 일에서 온 일정인지 연결해서 ① 캘린더에서 체크하면 추천학습 완료도 같이 바뀌고 ② 일정을 다시 넣을 때
-- 이전 것을 교체하고 ③ 학습 계획을 다시 생성하면(할 일 삭제) 그 일정도 같이 지워지게(cascade) 한다.
-- 사용자가 직접 추가한 일정은 이 값이 null이라 영향 없음.
alter table calendar_event
  add column if not exists learning_todo_id bigint references learning_todo(id) on delete cascade;

create index if not exists calendar_event_learning_todo_idx on calendar_event (learning_todo_id);

-- =============================================================
-- 23. 현재 목표기업 — 2026-10-24 추가
-- =============================================================
-- 목표기업(공고)마다 학습 일정/To-Do가 달라서, 사이드바 "🎯 목표 기업"에서 고른 "지금 준비 중인 기업"을 저장한다.
-- 사이드바 "오늘 할 학습", 체크리스트, 캘린더의 학습 일정이 이 기업 것만 보인다. 비어 있거나 그 기업을 목표기업에서
-- 지웠으면 가장 최근에 추가한 목표기업을 쓴다(프론트). 다른 기기에서 로그인해도 같은 기업이 유지되게 DB에 둔다.
-- user 테이블은 이미 본인 행 update가 허용돼 있어(자기소개 저장과 같은 경로) 정책 추가는 필요 없다.
alter table "user" add column if not exists active_job_id bigint references job(id) on delete set null;

-- =============================================================
-- 24. 이력서 연결 테이블 권한 강화 — 2026-10-25 추가
-- =============================================================
-- 통합테스트(tests/integration)에서 발견: 11번의 정책이 "행 주인 = 나"(auth.uid() = user_id)만 확인해서, 다른 사람의
-- 이력서 id를 넣어도 내 행으로 저장됐다(그 사람 화면엔 안 보이지만 DB에는 남의 이력서를 가리키는 행이 생김).
-- 넣거나 고칠 때 "그 이력서도 내 것"(+ 프로젝트 연결이면 "그 프로젝트도 내 것")인지까지 확인하도록 정책을 다시 만든다.
-- 읽기/삭제 조건(using)은 그대로.
drop policy if exists "resume_project_all_own" on resume_project;
create policy "resume_project_all_own" on resume_project
  for all using (auth.uid() = user_id)
  with check (
    auth.uid() = user_id
    and exists (select 1 from resume r where r.id = resume_id and r.user_id = auth.uid())
    and exists (select 1 from project p where p.id = project_id and p.user_id = auth.uid())
  );

drop policy if exists "resume_usertech_all_own" on resume_usertech;
create policy "resume_usertech_all_own" on resume_usertech
  for all using (auth.uid() = user_id)
  with check (auth.uid() = user_id and exists (select 1 from resume r where r.id = resume_id and r.user_id = auth.uid()));

drop policy if exists "resume_usercertificate_all_own" on resume_usercertificate;
create policy "resume_usercertificate_all_own" on resume_usercertificate
  for all using (auth.uid() = user_id)
  with check (auth.uid() = user_id and exists (select 1 from resume r where r.id = resume_id and r.user_id = auth.uid()));

-- =============================================================
-- 시스템 테스트(tests/system)에서 발견: 목표기업을 삭제해도(core.py DELETE /api/core/roadmap/{job_id}) 체크리스트·할 일·
-- 캘린더 일정은 지워지는데 분석 코멘트(roadmap_summary)는 남았다. 14번에 select 정책만 있어서 사용자 토큰으론 지울 수 없었다.
-- 쓰기(upsert)는 여전히 roadmap.py(service_role)만 한다 — 여기선 본인 행 삭제만 연다.
drop policy if exists "roadmap_summary_delete_own" on roadmap_summary;
create policy "roadmap_summary_delete_own" on roadmap_summary
  for delete using (auth.uid() = user_id);
=======
-- 25. 챗봇 RAG 2단계 — 공고 벡터 검색 — 2026-11-03 추가
-- =============================================================
-- 챗봇의 search_jobs가 제목 키워드(ilike)로만 찾아서, "데이터로 서비스 개선하는 일"처럼 제목에 없는 표현으로
-- 물으면 못 찾았다. 공고마다 "제목 + 주요 업무 + 자격 요건 + 우대 사항"을 gemini-embedding-001(1024차원)로
-- 임베딩해 두고(Claude Code Files/backfill_job_embedding.py), 질문 임베딩과 가까운 공고를 찾는다.
-- 회사 소개·복지는 넣지 않는다 — jobtech 보정 때 그 구간 문구 때문에 22%가 오매칭됐다(docs/db-audit.md).
-- 이 컬럼/함수가 없어도 챗봇은 예전처럼 키워드 검색만으로 동작한다.
alter table job add column if not exists embedding vector(1024);

-- 질문 벡터와 가까운 공고 id를 돌려준다. 신입/경력·지역 조건은 chat.py의 키워드 검색과 같은 규칙.
-- 인덱스(HNSW)는 일부러 안 만든다: HNSW는 가까운 후보 몇십 개를 먼저 뽑고 나서 where 조건을 걸어서, "부산"처럼
-- 조건이 좁으면 결과가 0건이 될 수 있다. 공고 1.2만 건이면 전부 비교하는 정확한 검색도 충분히 빠르다
-- (공고가 수십만 건으로 늘면 그때 인덱스 + pgvector iterative scan을 검토).
create or replace function match_jobs(
  query_embedding vector(1024),
  match_count int default 10,
  career_filter text default '',
  location_terms text[] default '{}'
)
returns table (id bigint, similarity float)
language sql stable
as $$
  select j.id, 1 - (j.embedding <=> query_embedding) as similarity
  from job j
  where j.embedding is not null
    and not j.is_closed
    and (
      career_filter = ''
      or (career_filter = '신입' and j.career like '0%')
      or (career_filter = '경력' and j.career not like '0%')
    )
    and (
      cardinality(location_terms) = 0
      or exists (select 1 from unnest(location_terms) t where j.address ilike '%' || t || '%')
    )
  order by j.embedding <=> query_embedding
  limit least(greatest(match_count, 1), 50);
$$;

-- 챗봇 서버(service_role)만 부른다 — 로그인 안 한 사람이 PostgREST로 직접 부르지 못하게.
revoke execute on function match_jobs(vector, int, text, text[]) from public, anon, authenticated;
grant execute on function match_jobs(vector, int, text, text[]) to service_role;

-- =============================================================
-- 26. 공고 벡터 검색 인덱스 — 2026-11-04 추가 (25번 보완)
-- =============================================================
-- 25번에서 "1.2만 건이면 인덱스 없이 전부 비교해도 빠르다"고 봤는데 틀렸다: 백필 후 실제로 재 보니 캐시가 비어 있을 때
-- 4.8초, 한 번은 statement timeout으로 실패(데워진 뒤엔 0.2~0.7초). 챗봇은 가끔 쓰여서 매번 "처음"에 가깝다 — 매번
-- 벡터 1.2만 개(약 50MB)를 디스크에서 다 읽는 게 원인.
-- 25번에서 HNSW를 뺀 이유(가까운 후보를 먼저 뽑고 조건을 거르니 "부산"처럼 좁으면 0건)는 pgvector 0.8의 iterative scan
-- (조건에 맞는 결과가 limit만큼 모일 때까지 인덱스를 더 탐색)으로 해결한다. relaxed_order는 순서가 살짝 어긋날 수 있어서
-- 바깥에서 다시 정렬한다. 인덱스는 무료 플랜 용량(500MB)을 아끼려고 halfvec(절반 정밀도)으로 — 검색 결과 차이는 거의 없다.
--
-- ① 먼저 버전 확인: 0.8.0 이상이어야 아래 함수의 hnsw.iterative_scan 설정이 동작한다.
select extversion from pg_extension where extname = 'vector';

-- ② 인덱스 (1.2만 건 기준 1분 안팎 걸릴 수 있음)
set maintenance_work_mem = '128MB';
create index if not exists job_embedding_hnsw_idx
  on job using hnsw ((embedding::halfvec(1024)) halfvec_cosine_ops);

-- ③ 함수를 인덱스를 타는 형태로 다시 만든다(인자·반환·권한은 25번과 같음). 인덱스 식과 똑같이 halfvec로 바꿔 비교해야 인덱스를 쓴다.
create or replace function match_jobs(
  query_embedding vector(1024),
  match_count int default 10,
  career_filter text default '',
  location_terms text[] default '{}'
)
returns table (id bigint, similarity float)
language sql stable
set hnsw.iterative_scan = 'relaxed_order'
set hnsw.ef_search = '100'
as $$
  select id, similarity from (
    select j.id, 1 - (j.embedding::halfvec(1024) <=> query_embedding::halfvec(1024)) as similarity
    from job j
    where j.embedding is not null
      and not j.is_closed
      and (
        career_filter = ''
        or (career_filter = '신입' and j.career like '0%')
        or (career_filter = '경력' and j.career not like '0%')
      )
      and (
        cardinality(location_terms) = 0
        or exists (select 1 from unnest(location_terms) t where j.address ilike '%' || t || '%')
      )
    order by j.embedding::halfvec(1024) <=> query_embedding::halfvec(1024)
    limit least(greatest(match_count, 1), 50)
  ) found
  order by similarity desc;
$$;

revoke execute on function match_jobs(vector, int, text, text[]) from public, anon, authenticated;
grant execute on function match_jobs(vector, int, text, text[]) to service_role;

-- =============================================================
-- 27. 챗봇 "직무 준비" 공부 계획 + 자격증 시험 일정 — 2026-11-04 추가
-- =============================================================
-- 챗봇에 "백엔드 개발자가 되고 싶은데 뭘 해야 해?"라고 물으면 그 직무 공고들이 공통으로 요구하는 기술·자격증을 집계해
-- 버튼으로 보여주고, 고른 항목으로 공부 계획(learning_todo)을 만들어 캘린더에 넣는다. 자격증은 사용자가 입력한 시험 접수·시험일도 캘린더에 넣고
-- 그 전에 공부가 끝나게 배치한다(frontend/api/chat.py, frontend/src/studySchedule.js).
-- 목표기업(공고) 없이 만드는 계획이라 learning_todo.job_id를 비울 수 있게 하고, 계획 단위(study_plan)로 묶는다.

-- ① 공부 계획 — 공부할 요일·공휴일 제외 여부는 밀린 학습 자동 미루기(learningCatchUp.js)가 같은 규칙으로 다시 배치하려고 저장한다.
create table if not exists study_plan (
  id            bigint generated always as identity primary key,
  user_id       uuid not null references "user"(id) on delete cascade,
  goal          text not null,                              -- 목표 직무 (예: "백엔드 개발자")
  weekdays      smallint[] not null default '{1,2,3,4,5}',  -- 공부하는 요일, 0 = 일요일 ~ 6 = 토요일
  skip_holidays boolean not null default true,
  created_at    timestamptz not null default now()
);

alter table study_plan enable row level security;

drop policy if exists "study_plan_all_own" on study_plan;
create policy "study_plan_all_own" on study_plan
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- ② 할 일은 목표기업(job_id) 또는 공부 계획(study_plan_id) 중 하나에 속한다. 계획을 지우면 할 일·캘린더 일정이 같이 지워진다.
alter table learning_todo alter column job_id drop not null;
alter table learning_todo add column if not exists study_plan_id bigint references study_plan(id) on delete cascade;
do $$ begin
  alter table learning_todo add constraint learning_todo_has_owner check (job_id is not null or study_plan_id is not null);
exception when duplicate_object then null; end $$;
create index if not exists learning_todo_study_plan_idx on learning_todo (study_plan_id);

-- ③ 시험 접수·시험일 일정은 할 일이 아니라서(learning_todo_id 없음) 계획에 직접 연결한다 — 계획을 지우면 같이 지워진다.
alter table calendar_event add column if not exists study_plan_id bigint references study_plan(id) on delete cascade;
create index if not exists calendar_event_study_plan_idx on calendar_event (study_plan_id);

-- ④ 연결 칸이 남의 계획·할 일을 가리키지 못하게(24번에서 이력서 연결 테이블로 겪은 것과 같은 구멍) 쓰기 조건을 강화한다.
drop policy if exists "learning_todo_all_own" on learning_todo;
create policy "learning_todo_all_own" on learning_todo
  for all using (auth.uid() = user_id)
  with check (
    auth.uid() = user_id
    and (study_plan_id is null or exists (select 1 from study_plan p where p.id = study_plan_id and p.user_id = auth.uid()))
  );

drop policy if exists "calendar_event_all_own" on calendar_event;
create policy "calendar_event_all_own" on calendar_event
  for all using (auth.uid() = user_id)
  with check (
    auth.uid() = user_id
    and (study_plan_id is null or exists (select 1 from study_plan p where p.id = study_plan_id and p.user_id = auth.uid()))
    and (learning_todo_id is null or exists (select 1 from learning_todo t where t.id = learning_todo_id and t.user_id = auth.uid()))
  );

-- 자격증 시험 접수일·시험일은 별도 테이블 없이 사용자가 입력 칸에 직접 넣고(시행 기관 공지 확인), 그 날짜가 ③의 시험 일정이 된다
-- (2026-11-04 사용자 결정 — 공식 일정 DB·Q-Net API 연동은 나중에 필요하면).

-- ⑤ 챗봇 답변에 붙는 버튼/입력 칸(직무 준비 항목 선택, 공부 시간 입력, 만든 계획 요약) — 채팅 기록을 다시 열어도 보이게 저장.
alter table chat_message add column if not exists widget jsonb;

-- =============================================================
-- 28. 캘린더 할 일(체크리스트) — 2026-11-04 추가
-- =============================================================
-- 구글 캘린더의 Tasks처럼, 시간이 정해진 "일정"(calendar_event)과 별개로 날짜에 붙는 "할 일"을 체크로 완료한다.
-- 시간은 선택(비우면 그날 하루 할 일), 메모(details)도 선택. 추천학습 할 일(learning_todo)과 달리 사용자가 직접 만든 것만 담는다.
-- 캘린더(Calendar.jsx)와 체크리스트(TodayChecklist.jsx)가 본인 것만(RLS) 직접 조회/추가/체크/삭제한다. 이 테이블이 없어도 캘린더의 다른 기능은 동작.
create table if not exists calendar_task (
  id           bigint generated always as identity primary key,
  user_id      uuid not null references "user"(id) on delete cascade,
  task_date    date not null,
  due_time     time,
  title        text not null,
  details      text,
  is_completed boolean not null default false,
  completed_at timestamptz,
  created_at   timestamptz not null default now()
);

create index if not exists calendar_task_user_date_idx on calendar_task (user_id, task_date);

alter table calendar_task enable row level security;

drop policy if exists "calendar_task_all_own" on calendar_task;
create policy "calendar_task_all_own" on calendar_task
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- =============================================================
-- 29. 비교분석 "공부 계획 세우기" — 2026-11-04 추가
-- =============================================================
-- 비교분석의 "이러한 학습을 추천해요" 목록에서 부족한 기술을 누르면, 체크 대신 그 기술의 공부 계획을 세운다(챗봇 직무 준비와 같은
-- 계획 생성기 — frontend/api/chat.py create_study_plan). 계획은 그 공고·그 기술 단위라 study_plan에 공고(job_id)와 기술 이름(item_name)을
-- 남기고, "공부계획" 화면에 보여줄 계획 설명(overview)과 할 일별 자세한 설명(learning_todo.detail)을 저장한다.
-- learning_todo.job_id는 비워 둔다(채우면 추천학습 재생성이 그 공고 할 일을 통째로 지울 때 같이 지워짐). 목표기업을 삭제하면
-- core.py가 이 공고의 계획을 지우고, 할 일·캘린더 일정은 27번 cascade로 따라 지워진다. 공고 자체가 지워져도 cascade.
alter table study_plan add column if not exists job_id bigint references job(id) on delete cascade;
alter table study_plan add column if not exists item_name text;
alter table study_plan add column if not exists overview text;
create index if not exists study_plan_user_job_idx on study_plan (user_id, job_id);

alter table learning_todo add column if not exists detail text;

-- =============================================================
-- 30. 비교분석 코멘트(roadmap_summary) 본인 삭제 허용 — 2026-11-02 추가 (작성 당시 25번 — 조원의 25~29번과 합치며 30번으로)
-- =============================================================
-- 시스템 테스트(tests/system)에서 발견: 목표기업을 삭제해도(core.py DELETE /api/core/roadmap/{job_id}) 체크리스트·할 일·
-- 캘린더 일정은 지워지는데 분석 코멘트(roadmap_summary)는 남았다. 14번에 select 정책만 있어서 사용자 토큰으론 지울 수 없었다.
-- 쓰기(upsert)는 여전히 roadmap.py(service_role)만 한다 — 여기선 본인 행 삭제만 연다.
-- (2026-11-16: 조원 브랜치와 합칠 때 이 본문이 잘려 제목 줄만 남아 있던 것을 2485b57 버전에서 복구)
drop policy if exists "roadmap_summary_delete_own" on roadmap_summary;
create policy "roadmap_summary_delete_own" on roadmap_summary
  for delete using (auth.uid() = user_id);

-- =============================================================
-- 31. 학습 상세보기 "수업 노트" — 2026-11-16 추가
-- =============================================================
-- 공부 계획·추천학습의 할 일 제목("AWS 핵심 클라우드 개념 및 주요 서비스 구성 파악")만으로는 그날 무엇을 어떻게 할지 막연했다
-- (사용자 피드백 "선생님·교수님처럼 상세하게"). 할 일을 "학습 상세보기"에서 처음 열 때 roadmap.py(POST /api/roadmap/lesson)가
-- 수업 노트(학습 목표·진행 순서·핵심 개념·스스로 점검·막히는 점·프로젝트 설계 등)를 만들어 여기에 저장하고, 다음부턴 다시 만들지 않는다.
-- 쓰기는 service_role(roadmap.py)만 — 사용자는 16번의 learning_todo 정책으로 본인 행만 읽는다. 이 칸이 없는 DB에서도 수업 노트는
-- 매번 새로 만들어서 보여준다(저장만 안 됨).
alter table learning_todo add column if not exists guide jsonb;
