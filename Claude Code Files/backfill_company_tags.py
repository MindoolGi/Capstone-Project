"""
backfill_company_tags.py
이미 수집해둔 job.raw(원본 JSON 백업)에서 company_tags(회사 성향/문화 태그)를 뽑아
job.company_tags 컬럼에 채워 넣는다. 원티드 API를 다시 호출하지 않는다 — raw에 이미
원본이 있으니 DB 안에서만 처리한다.

collect_wanted.py를 이 변경 이후에 새로 돌리면 company_tags가 처음부터 채워지니, 이
스크립트는 그 전에 이미 모아둔 데이터를 한 번만 보정하는 용도다.

실행 순서
1) docs/supabase_schema.sql 9번 항목(job.company_tags 컬럼)을 Supabase SQL Editor에서 먼저 실행
2) python backfill_company_tags.py
"""

import os
import sys
import time

from dotenv import load_dotenv
from supabase import create_client

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

load_dotenv()

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_KEY"]
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

PAGE_SIZE = 500


def extract_company_tags(raw: dict) -> list:
    job = (raw or {}).get("job") or {}
    return [
        t.get("title")
        for t in (job.get("company_tags") or [])
        if t.get("title") and t.get("kind_title") != "NEW_INDUSTRY"
    ]


def update_with_retry(row_id: int, tags: list, retries: int = 5) -> None:
    """장시간 돌리다 보면 HTTP/2 커넥션이 끊기는 경우가 있어서(RemoteProtocolError 등)
    재시도를 넣는다."""
    for attempt in range(1, retries + 1):
        try:
            supabase.table("job").update({"company_tags": tags}).eq("id", row_id).execute()
            return
        except Exception as e:
            if attempt == retries:
                raise
            wait = 2 * attempt
            print(f"  [재시도 {attempt}/{retries}] id={row_id}: {e} — {wait}초 후 재시도")
            time.sleep(wait)


def main() -> None:
    page = 0
    updated, skipped = 0, 0

    while True:
        rows = (
            supabase.table("job")
            .select("id, raw")
            .eq("source", "wanted")
            .is_("company_tags", "null")  # 이미 채워진 행은 다시 안 건드림 (재실행 안전)
            .range(0, PAGE_SIZE - 1)  # 매번 처음부터 — 채워지는 만큼 남은 행이 앞으로 당겨짐
            .execute()
            .data
        )
        if not rows:
            break

        # job.id가 identity(자동증가) 컬럼이라 upsert로 id를 같이 못 보낸다
        # ("cannot insert a non-DEFAULT value into column id") — 행마다 update로 처리.
        # 태그가 없는 행도 반드시 빈 배열([])로 채운다 — null로 남겨두면 다음 루프의
        # "is company_tags null" 필터에 계속 걸려서 무한루프가 된다.
        for row in rows:
            tags = extract_company_tags(row.get("raw"))
            update_with_retry(row["id"], tags)
            if tags:
                updated += 1
            else:
                skipped += 1

        page += 1
        print(f"[{page}] 누적 {updated}건 채움, {skipped}건 태그 없음")

    print(f"\n완료 — 총 {updated}건 company_tags 채움")


if __name__ == "__main__":
    main()
