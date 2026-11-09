"""
refresh_wanted.py — 채용공고 최신화의 "마감 정리" 단계 (2026-11-08)

collect_wanted.py는 새 공고만 추가하고 이미 저장한 공고는 건너뛰어서, 9월에 모은 12,061건이 원티드에서 마감돼도
계속 is_closed=false로 남아 있었다(마감일이 지난 것만 1,260건). 이 스크립트는 원티드 "진행 중" 목록 전체를 한 번 훑어서
우리 DB에 있는데 목록에 없는 공고를 마감 처리한다. 공고 행은 지우지 않는다 — 사용자 목표기업·추천학습·채팅 카드가
그 공고를 가리키고 있어서(목표기업 화면은 마감 공고도 그대로 보여 주고, 검색·추천만 is_closed=false로 거른다).

안전장치
- 목록을 끝(빈 페이지)까지 다 받았을 때만 진행(중간에 요청이 실패하면 아무것도 안 바꿈)
- 마감 후보 중 무작위 20건을 상세 API로 직접 확인 — 2건 넘게 "아직 진행 중"이면 목록이 불완전한 것으로 보고 중단
- --apply 없이 실행하면 숫자만 보여 줌

사용 (프로젝트 루트 .env 필요: SUPABASE_URL, SUPABASE_SERVICE_KEY):
    python "Claude Code Files/refresh_wanted.py"            # 점검만(목록 약 115번 요청 + 확인 20번, 5~8분)
    python "Claude Code Files/refresh_wanted.py" --apply    # 마감 처리까지
그다음 새 공고: python "Claude Code Files/collect_wanted.py" → backfill_jobtech.py → backfill_job_embedding.py
"""

import os
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.chdir(Path(__file__).resolve().parents[1])  # .env는 프로젝트 루트

import collect_wanted as cw  # noqa: E402  (딜레이·재시도가 적용된 polite_get, 기존 id 조회를 그대로 씀)

SAMPLE = 20
MAX_STILL_ACTIVE = 2


def active_ids() -> set | None:
    ids, offset = set(), 0
    while True:
        data = cw.polite_get(cw.LIST_URL, {
            "country": "kr", "job_sort": "job.latest_order", "locations": "all", "years": -1,
            "limit": cw.LIST_LIMIT, "offset": offset,
        })
        if data is None:
            return None  # 요청 실패 — 목록이 불완전하니 진행하지 않음
        jobs = data.get("data") or []
        if not jobs:
            return ids
        ids.update(int(j["id"]) for j in jobs if j.get("id") is not None)
        offset += cw.LIST_LIMIT
        if offset % 2000 == 0:
            print(f"  목록 {offset}건째…")


def still_active(external_id: int) -> bool:
    data = cw.polite_get(cw.DETAIL_URL.format(job_id=external_id))
    status = ((data or {}).get("job") or {}).get("status")
    return status == "active"


def main() -> None:
    apply = "--apply" in sys.argv
    print("원티드 진행 중 목록 받는 중…")
    active = active_ids()
    if active is None:
        print("목록 요청이 실패해서 중단(아무것도 안 바꿈).")
        return
    existing = cw.load_existing_external_ids()
    closed = sorted(existing - active)
    new = active - existing
    print(f"\n원티드 진행 중 {len(active)}건 · 우리 DB {len(existing)}건")
    print(f"  새 공고(아직 없음): {len(new)}건  → collect_wanted.py가 추가")
    print(f"  마감 후보(목록에 없음): {len(closed)}건")

    sample = random.sample(closed, min(SAMPLE, len(closed)))
    print(f"\n마감 후보 {len(sample)}건을 상세 API로 확인 중…")
    alive = [x for x in sample if still_active(x)]
    print(f"  아직 진행 중으로 나온 것: {len(alive)}건 {alive}")
    if len(alive) > MAX_STILL_ACTIVE:
        print("목록이 불완전해 보여서 중단(아무것도 안 바꿈).")
        return
    if not apply:
        print("\n--apply 없이 실행해서 숫자만 확인했어요.")
        return

    # 되돌리기용 — 이번에 마감 처리한 external_id 목록(is_closed=false로 다시 바꾸면 원래대로)
    from datetime import date
    backup = Path(__file__).resolve().parent / f"closed_{date.today().isoformat()}.json"
    backup.write_text(__import__("json").dumps(closed), encoding="utf-8")
    print(f"되돌리기용 목록 저장: {backup.name}")

    done = 0
    for i in range(0, len(closed), 200):
        chunk = closed[i:i + 200]
        cw.supabase.table("job").update({"is_closed": True, "status": "close"}) \
            .eq("source", cw.SOURCE).in_("external_id", chunk).execute()
        done += len(chunk)
        print(f"  마감 처리 {done}/{len(closed)}")
    print(f"\n완료 — {len(closed)}건 마감 처리(행은 그대로 둠).")


if __name__ == "__main__":
    main()
