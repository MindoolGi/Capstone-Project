"""
collect_wanted.py
원티드(wanted.co.kr) 채용공고를 수집해 우리 Supabase 스키마(docs/supabase_schema.sql)의
company / techstack / job / jobtech 테이블에 그대로 upsert한다.

2026-09: 팀원(dev_minsoo)이 만든 최초 버전은 저희 앱이 쓰는 정규화된 job 테이블 구조와 안 맞고
(회사명/기술스택을 통짜 문자열로 저장) 안 쓰는 Gemini 임베딩까지 포함돼 있어서, 저희 스키마에
맞게 다시 짰다. 임베딩은 CLAUDE.md에 적힌 매칭 알고리즘(tech_score는 키워드 정확 매칭)에
애초에 안 쓰여서 뺐다.

핵심
- 모든 직군 대상(목록 API에 직군 필터를 걸지 않음)
- 요청 간 랜덤 딜레이 + 주기적 긴 휴식 + 429/에러 백오프로 차단 방지
- 이미 저장한 공고((source, external_id) 기준)는 건너뛰어 중복/재요청 방지
- 원본 JSON을 raw 컬럼에 백업 → 파싱 로직을 나중에 고쳐도 재크롤링 없이 재처리 가능
- company / techstack는 이름으로 upsert(없으면 생성)한 뒤 job에서 FK로 연결

실행 순서
1) docs/supabase_schema.sql 을 Supabase SQL Editor에서 실행 (8번 항목까지 — company/techstack
   unique 제약, job 신규 컬럼들이 이 스크립트에 필요하다)
2) .env 작성 (.env.example 참고 — SUPABASE_URL, SUPABASE_SERVICE_KEY만 필요, Gemini 키는 불필요)
3) pip install -r requirements.txt
4) 구조 먼저 확인: python collect_wanted.py --debug-list
5) 본 수집: python collect_wanted.py

알려진 한계 (추측하지 않고 확인된 것만 반영)
- 원티드 API는 채용공고 카테고리를 숫자 ID(job_group_id 등)로만 주고 이름은 안 준다.
  category 컬럼엔 우선 그 숫자를 문자열로 저장한다 — 실제 직무명 매핑표가 생기면 그때 채운다.
- 원티드 상세 응답엔 "게시일" 필드가 없다(마감일만 있음). 그래서 job.posted_at은 DB 기본값
  (수집 시각)을 그대로 쓴다 — 실제 채용공고 등록일이 아니다.
- 연봉(salary)은 원티드가 대부분 비공개로 둬서 null인 경우가 대부분이다.
- 비공식(문서화 안 된) 내부 API라 언제든 구조가 바뀌거나 차단될 수 있다.
"""

import json
import os
import random
import sys
import time
from typing import Iterator, Optional

import requests
from dotenv import load_dotenv
from supabase import create_client

# Windows 콘솔 기본 인코딩(cp949)이 한글 출력 중 "—" 같은 문자에서 깨지는 걸 방지.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# ---------------------------------------------------------------------------
# 0. 환경 변수 / 클라이언트
# ---------------------------------------------------------------------------
load_dotenv()

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_KEY"]  # service_role 키 — RLS 우회, 서버 전용

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# ---------------------------------------------------------------------------
# 1. 설정값 — 필요에 맞게 조정
# ---------------------------------------------------------------------------
SOURCE = "wanted"

# ▼ 차단 방지 딜레이 — 값을 키울수록 안전하지만 느려집니다.
MIN_DELAY = 1.5            # 요청 사이 최소 대기(초)
MAX_DELAY = 3.5            # 요청 사이 최대 대기(초)
LONG_PAUSE_EVERY = 40      # N개 요청마다
LONG_PAUSE_SEC = (20, 40)  # 긴 휴식(초) 범위
MAX_RETRY = 4              # 실패 시 재시도 횟수
RATE_LIMIT_SLEEP = 60      # 429(요청 과다) 시 기본 대기(초)

LIST_LIMIT = 100           # 목록 API 한 번에 가져올 개수
MAX_JOBS = None            # 수집 상한 (None=가능한 전부). 테스트 시 100 등 권장.

# ---------------------------------------------------------------------------
# 2. 원티드 엔드포인트
# ---------------------------------------------------------------------------
LIST_URL = "https://www.wanted.co.kr/api/v4/jobs"
DETAIL_URL = "https://www.wanted.co.kr/api/v4/jobs/{job_id}"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Referer": "https://www.wanted.co.kr/",
    "Accept": "application/json",
}

session = requests.Session()
session.headers.update(HEADERS)

_request_count = 0


# ---------------------------------------------------------------------------
# 3. 네트워크 — 딜레이 / 재시도 / 백오프
# ---------------------------------------------------------------------------
def _sleep_between_requests() -> None:
    global _request_count
    _request_count += 1
    time.sleep(random.uniform(MIN_DELAY, MAX_DELAY))
    if _request_count % LONG_PAUSE_EVERY == 0:
        pause = random.uniform(*LONG_PAUSE_SEC)
        print(f"  …누적 {_request_count}건 요청, {pause:.0f}초 휴식")
        time.sleep(pause)


def polite_get(url: str, params: Optional[dict] = None) -> Optional[dict]:
    """딜레이 + 재시도 + 429 백오프가 적용된 GET."""
    for attempt in range(1, MAX_RETRY + 1):
        try:
            resp = session.get(url, params=params, timeout=15)
            if resp.status_code == 429:
                wait = RATE_LIMIT_SLEEP * attempt
                print(f"  [429] 요청 과다 — {wait}초 대기 후 재시도")
                time.sleep(wait)
                continue
            resp.raise_for_status()
            _sleep_between_requests()
            return resp.json()
        except requests.RequestException as e:
            wait = 2 ** attempt + random.uniform(0, 1)  # 지수 백오프
            print(f"  [경고] 요청 실패({attempt}/{MAX_RETRY}): {e} — {wait:.1f}초 후 재시도")
            time.sleep(wait)
    print(f"  [에러] 최종 실패: {url}")
    return None


# ---------------------------------------------------------------------------
# 4. 목록 → 공고 ID 순회 (전 직군, 최신순)
# ---------------------------------------------------------------------------
def iter_job_ids() -> Iterator[int]:
    offset = 0
    seen = 0
    while True:
        params = {
            "country": "kr",
            "job_sort": "job.latest_order",
            "locations": "all",
            "years": -1,
            "limit": LIST_LIMIT,
            "offset": offset,
            # job_group_id 미지정 = 전 직군. 특정 직군만: "job_group_id": 518 (개발) 등
        }
        data = polite_get(LIST_URL, params)
        if not data:
            break
        jobs = data.get("data") or []
        if not jobs:
            break
        for j in jobs:
            jid = j.get("id")
            if jid is not None:
                yield int(jid)
                seen += 1
                if MAX_JOBS and seen >= MAX_JOBS:
                    return
        offset += LIST_LIMIT
        # 참고: 목록 API는 offset 상한이 있을 수 있습니다(대략 수천 건).
        # 전 직군을 더 완전히 모으려면 job_group_id 별로 나눠 반복 수집하세요.


# ---------------------------------------------------------------------------
# 5. 상세 파싱 (확인된 구조 기준 — 2026-09, job id 388724 응답으로 직접 검증함)
# ---------------------------------------------------------------------------
def parse_detail(job_id: int, data: dict) -> Optional[dict]:
    job = data.get("job")
    if not job:
        return None

    detail = job.get("detail") or {}
    company = job.get("company") or {}
    address = job.get("address") or {}

    # 경력 (annual_from / annual_to)
    # 원티드가 최소 경력을 비워 보내는 공고(사실상 경력 무관)가 있다 — 그대로 쓰면 "None년 이상"이 저장돼서
    # 신입 필터(career like '0%')에서 빠졌다(2026-10-24 점검에서 196건, 기존 데이터는 cleanup_db_2026_10_24.py로 수정).
    annual_from = job.get("annual_from") if job.get("annual_from") is not None else 0
    annual_to = job.get("annual_to")
    if annual_from == 0 and annual_to in (0, None):
        # "신입"만 쓰면 신입 검색 규칙(career like '0%' — chat.py·AdminJobs.jsx·match_jobs RPC)에서 빠진다(2026-11-08).
        # 기존 데이터엔 이 값이 0건이었지만 재크롤링 전에 맞춰 둠. match.py는 "신입" 글자로 (0, 0)년으로 읽는다.
        career = "0년(신입)"
    elif annual_to is None or (isinstance(annual_to, int) and annual_to >= 100):
        career = f"{annual_from}년 이상"
    else:
        career = f"{annual_from}~{annual_to}년"

    skills = [t.get("title") for t in (job.get("skill_tags") or []) if t.get("title")]

    # 회사 성향/문화 태그(예: "빠른 성장", "수평적 문화"). kind_title이 NEW_INDUSTRY인 건
    # company.industry_name이랑 중복이라 뺀다.
    company_tags = [
        t.get("title")
        for t in (job.get("company_tags") or [])
        if t.get("title") and t.get("kind_title") != "NEW_INDUSTRY"
    ]

    # 카테고리: 원티드가 이름을 안 줘서 첫 번째 category_tags의 parent_id를 임시로 저장.
    category_tags = job.get("category_tags") or []
    category = str(category_tags[0]["parent_id"]) if category_tags else None

    status = job.get("status")

    description_parts = [
        detail.get("intro"),
        f"[주요 업무]\n{detail['main_tasks']}" if detail.get("main_tasks") else None,
        f"[자격 요건]\n{detail['requirements']}" if detail.get("requirements") else None,
        f"[우대 사항]\n{detail['preferred_points']}" if detail.get("preferred_points") else None,
        f"[혜택 및 복지]\n{detail['benefits']}" if detail.get("benefits") else None,
    ]
    description = "\n\n".join(p for p in description_parts if p)

    return {
        "company_name": company.get("name"),
        "company_industry": company.get("industry_name"),
        "skills": skills,
        "job": {
            "source": SOURCE,
            "external_id": job_id,
            "title": job.get("position"),
            "category": category,
            "address": address.get("full_location") or address.get("location"),
            "salary": None,  # 원티드는 연봉을 대부분 비공개로 둔다
            "description": description,
            "career": career,
            "status": status,
            "is_closed": bool(status) and status != "active",
            "due_date": job.get("due_time"),
            "company_tags": company_tags or None,
            "url": f"https://www.wanted.co.kr/wd/{job_id}",
            "raw": data,
        },
    }


# ---------------------------------------------------------------------------
# 6. company / techstack upsert (이름 기준, 캐시로 중복 조회 방지)
# ---------------------------------------------------------------------------
_company_cache: dict[str, int] = {}
_techstack_cache: dict[str, int] = {}


def get_or_create_company(name: str, industry: Optional[str]) -> Optional[int]:
    if not name:
        return None
    if name in _company_cache:
        return _company_cache[name]

    row = (
        supabase.table("company")
        .upsert({"name": name, "industry": industry}, on_conflict="name")
        .execute()
        .data
    )
    company_id = row[0]["id"] if row else None
    _company_cache[name] = company_id
    return company_id


def get_or_create_techstack(name: str) -> Optional[int]:
    if not name:
        return None
    if name in _techstack_cache:
        return _techstack_cache[name]

    row = (
        supabase.table("techstack")
        .upsert({"name": name}, on_conflict="name")
        .execute()
        .data
    )
    techstack_id = row[0]["id"] if row else None
    _techstack_cache[name] = techstack_id
    return techstack_id


# ---------------------------------------------------------------------------
# 7. job / jobtech 저장
# ---------------------------------------------------------------------------
def load_existing_external_ids() -> set:
    ids: set = set()
    page, size = 0, 1000
    while True:
        rows = (
            supabase.table("job")
            .select("external_id")
            .eq("source", SOURCE)
            .range(page * size, page * size + size - 1)
            .execute()
            .data
        )
        if not rows:
            break
        ids.update(r["external_id"] for r in rows if r["external_id"] is not None)
        if len(rows) < size:
            break
        page += 1
    return ids


def upsert_job(parsed: dict) -> None:
    company_id = get_or_create_company(parsed["company_name"], parsed["company_industry"])

    job_record = {**parsed["job"], "company_id": company_id}
    job_row = (
        supabase.table("job")
        .upsert(job_record, on_conflict="source,external_id")
        .execute()
        .data
    )
    if not job_row:
        raise RuntimeError("job upsert가 행을 반환하지 않음")
    job_id = job_row[0]["id"]

    techstack_ids = [tid for tid in (get_or_create_techstack(s) for s in parsed["skills"]) if tid]
    if techstack_ids:
        links = [{"job_id": job_id, "techstack_id": tid} for tid in techstack_ids]
        supabase.table("jobtech").upsert(links, on_conflict="job_id,techstack_id").execute()


# ---------------------------------------------------------------------------
# 8. 메인
# ---------------------------------------------------------------------------
def main() -> None:
    if "--debug-list" in sys.argv:
        sample = polite_get(LIST_URL, {
            "country": "kr", "job_sort": "job.latest_order",
            "locations": "all", "years": -1, "limit": 5, "offset": 0,
        })
        print(json.dumps(sample, ensure_ascii=False, indent=2)[:3000])
        print("\n--- 위에서 각 공고의 id 위치(data[].id)를 확인하세요 ---")
        return

    print("기존 수집분 확인 중…")
    existing = load_existing_external_ids()
    print(f"이미 저장된 공고: {len(existing)}건\n")

    collected, skipped = 0, 0
    for job_id in iter_job_ids():
        if job_id in existing:
            skipped += 1
            continue

        data = polite_get(DETAIL_URL.format(job_id=job_id))
        if not data:
            continue

        parsed = parse_detail(job_id, data)
        if not parsed:
            continue

        try:
            upsert_job(parsed)
            collected += 1
            print(f"[{collected}] 저장: {parsed['company_name']} - {parsed['job']['title']}")
        except Exception as e:
            print(f"  [저장 실패] {job_id}: {e}")

    print(f"\n완료 — 신규 {collected}건 저장, {skipped}건 건너뜀")


if __name__ == "__main__":
    main()
