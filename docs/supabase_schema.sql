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