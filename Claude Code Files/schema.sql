-- ============================================================
--  Future Drive - 채용공고 테이블 (Supabase SQL Editor에서 실행)
--  수집 스크립트(collect_wanted.py) 실행 전에 먼저 1회 실행하세요.
--
--  ※ 이전 버전 테이블을 이미 만드셨다면, 아래 create 전에
--     drop table if exists public.job cascade;  를 한 번 실행하거나
--     ALTER TABLE 로 컬럼을 맞춰주세요. (구조가 바뀌었습니다)
-- ============================================================

create extension if not exists vector;

create table if not exists public.job (
    id             bigint generated always as identity primary key,
    wanted_id      bigint unique not null,      -- 원티드 공고 고유 ID (중복 방지 기준)
    company_name   text,
    position       text,                        -- 채용 포지션(직무명)
    industry       text,                        -- 산업 (company.industry_name)
    location       text,                        -- 근무지
    career         text,                        -- 경력 (신입 / N~M년 / N년 이상)
    status         text,                        -- active 등 원본 상태
    is_closed      boolean default false,       -- status != active 이면 true
    salary_min     int,                         -- 연봉 하한 (원티드는 대개 null)
    skills         text[],                      -- 기술 스택 (skill_tags)
    company_tags   text[],                      -- 회사 태그 (company_tags)
    intro          text,                        -- 회사 소개
    main_tasks     text,                        -- 주요 업무
    requirements   text,                        -- 자격 요건
    preferred      text,                        -- 우대 사항 (preferred_points)
    benefits       text,                        -- 혜택 및 복지
    description    text,                         -- 임베딩 대상 통합 텍스트
    due_date       text,                        -- 마감일 (없으면 상시채용)
    url            text,
    embedding      vector(1536),                -- text-embedding-3-small
    raw            jsonb,                       -- 원본 JSON 백업
    created_at     timestamptz default now(),
    updated_at     timestamptz default now()
);

-- 벡터 검색 인덱스 (HNSW, 코사인)
create index if not exists job_embedding_idx
    on public.job using hnsw (embedding vector_cosine_ops);

-- 정형 필터용 인덱스
create index if not exists job_salary_idx on public.job (salary_min);
create index if not exists job_closed_idx on public.job (is_closed);
