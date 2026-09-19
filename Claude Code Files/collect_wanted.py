"""
collect_wanted.py
원티드(wanted.co.kr) 채용공고를 수집 → Gemini 임베딩 → Supabase(pgvector)에 저장.

핵심
- 모든 직군 대상(목록 API에 직군 필터를 걸지 않음)
- 요청 간 랜덤 딜레이 + 주기적 긴 휴식 + 429/에러 백오프로 차단 방지
- 이미 저장한 공고(wanted_id)는 건너뛰어 중복/재비용 방지
- 원본 JSON을 raw 컬럼에 백업 → 파서를 나중에 고쳐도 재크롤링 불필요

임베딩: Gemini gemini-embedding-001
- output_dimensionality=1536 로 스키마(vector(1536))에 맞춤 (품질 손실 없음)
- 1536차원은 API가 자동 정규화하지 않으므로 코드에서 L2 정규화 수행
- 저장(문서)은 task_type=RETRIEVAL_DOCUMENT.
  ※ 나중에 검색 시 사용자 질문은 RETRIEVAL_QUERY 로 임베딩해야 성능이 좋습니다.

실행 순서
1) schema.sql 을 Supabase SQL Editor에서 실행
2) .env 작성 (.env.example 참고)
3) pip install -r requirements.txt
4) 목록 API 구조 확인:  python collect_wanted.py --debug-list
5) 본 수집:            python collect_wanted.py
"""

import os
import sys
import time
import json
import math
import random
from typing import Iterator, Optional

import requests
from dotenv import load_dotenv
from google import genai
from google.genai import types
from supabase import create_client

# ---------------------------------------------------------------------------
# 0. 환경 변수 / 클라이언트
# ---------------------------------------------------------------------------
load_dotenv()

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_KEY"]   # service_role 키
GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

genai_client = genai.Client(api_key=GEMINI_API_KEY)
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# ---------------------------------------------------------------------------
# 1. 설정값 — 필요에 맞게 조정
# ---------------------------------------------------------------------------
EMBEDDING_MODEL = "gemini-embedding-001"   # 최신 안정 임베딩 모델
EMBEDDING_DIM = 1536                        # 스키마 vector(1536) 와 일치
MAX_EMBED_CHARS = 8000                      # Gemini 입력 한도(2048토큰) 대비 컷
                                           # ※ 초과분은 API가 조용히 잘라내므로
                                           #    중요한 섹션을 앞쪽에 배치함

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
            wait = 2 ** attempt + random.uniform(0, 1)   # 지수 백오프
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
# 5. 상세 파싱 (확인된 구조 기준)
# ---------------------------------------------------------------------------
def parse_detail(job_id: int, data: dict) -> Optional[dict]:
    job = data.get("job")
    if not job:
        return None

    detail = job.get("detail") or {}
    company = job.get("company") or {}
    address = job.get("address") or {}

    # 경력 (annual_from / annual_to)
    annual_from = job.get("annual_from")
    annual_to = job.get("annual_to")
    if annual_from == 0 and annual_to in (0, None):
        career = "신입"
    elif annual_to is None or (isinstance(annual_to, int) and annual_to >= 100):
        career = f"{annual_from}년 이상"
    else:
        career = f"{annual_from}~{annual_to}년"

    skills = [t.get("title") or t.get("text") for t in (job.get("skill_tags") or [])]
    company_tags = [t.get("title") for t in (job.get("company_tags") or [])]
    status = job.get("status")

    record = {
        "wanted_id": job_id,
        "company_name": company.get("name"),
        "position": job.get("position"),
        "industry": company.get("industry_name"),
        "location": address.get("full_location") or address.get("location"),
        "career": career,
        "status": status,
        "is_closed": bool(status) and status != "active",
        "skills": [s for s in skills if s],
        "company_tags": [t for t in company_tags if t],
        "intro": detail.get("intro"),
        "main_tasks": detail.get("main_tasks"),          # 주요 업무
        "requirements": detail.get("requirements"),      # 자격 요건
        "preferred": detail.get("preferred_points"),     # 우대 사항
        "benefits": detail.get("benefits"),              # 혜택 및 복지
        "due_date": job.get("due_time") or "상시채용",
        "url": f"https://www.wanted.co.kr/wd/{job_id}",
        "raw": data,   # 원본 백업
    }
    record["description"] = build_description(record)
    return record


def build_description(r: dict) -> str:
    """임베딩할 통합 텍스트 — 의미 검색의 대상.
    주요 업무·자격 요건·우대 사항이 검색 품질의 핵심이라 앞쪽에 배치."""
    parts = [
        r.get("position"),
        r.get("company_name"),
        r.get("industry"),
        " ".join(r.get("skills") or []),
        r.get("intro"),
        f"[주요 업무]\n{r['main_tasks']}" if r.get("main_tasks") else None,
        f"[자격 요건]\n{r['requirements']}" if r.get("requirements") else None,
        f"[우대 사항]\n{r['preferred']}" if r.get("preferred") else None,
    ]
    text = "\n\n".join(p for p in parts if p)
    return text[:MAX_EMBED_CHARS]


# ---------------------------------------------------------------------------
# 6. 임베딩 (Gemini) / 저장
# ---------------------------------------------------------------------------
def _l2_normalize(vec: list) -> list:
    """1536차원 등 3072가 아닌 차원은 수동 L2 정규화가 필요."""
    norm = math.sqrt(sum(x * x for x in vec))
    if norm == 0:
        return vec
    return [x / norm for x in vec]


def embed(text: str, retries: int = 3) -> Optional[list]:
    if not text or not text.strip():
        return None
    for attempt in range(1, retries + 1):
        try:
            result = genai_client.models.embed_content(
                model=EMBEDDING_MODEL,
                contents=text,
                config=types.EmbedContentConfig(
                    task_type="RETRIEVAL_DOCUMENT",       # 저장용(문서)
                    output_dimensionality=EMBEDDING_DIM,  # 1536
                ),
            )
            values = result.embeddings[0].values
            return _l2_normalize(values)
        except Exception as e:
            print(f"  [임베딩 재시도 {attempt}/{retries}] {e}")
            time.sleep(5 * attempt)
    print("  [임베딩 실패] 최종 실패")
    return None


def load_existing_ids() -> set:
    ids: set = set()
    page, size = 0, 1000
    while True:
        rows = (
            supabase.table("job")
            .select("wanted_id")
            .range(page * size, page * size + size - 1)
            .execute()
            .data
        )
        if not rows:
            break
        ids.update(r["wanted_id"] for r in rows)
        if len(rows) < size:
            break
        page += 1
    return ids


def upsert_job(record: dict) -> None:
    supabase.table("job").upsert(record, on_conflict="wanted_id").execute()


# ---------------------------------------------------------------------------
# 7. 메인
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
    existing = load_existing_ids()
    print(f"이미 저장된 공고: {len(existing)}건\n")

    collected, skipped = 0, 0
    for job_id in iter_job_ids():
        if job_id in existing:
            skipped += 1
            continue

        data = polite_get(DETAIL_URL.format(job_id=job_id))
        if not data:
            continue

        record = parse_detail(job_id, data)
        if not record:
            continue

        record["embedding"] = embed(record["description"])
        try:
            upsert_job(record)
            collected += 1
            print(f"[{collected}] 저장: {record.get('company_name')} - {record.get('position')}")
        except Exception as e:
            print(f"  [저장 실패] {job_id}: {e}")

    print(f"\n완료 — 신규 {collected}건 저장, {skipped}건 건너뜀")


if __name__ == "__main__":
    main()
