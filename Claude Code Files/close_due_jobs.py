"""마감일이 곧 오는 공고를 미리 마감 처리한다(2026-11-09, 11/18 전시회 대비 — 사용자 요청 "얼마 안 남은 채용공고는 쳐내고 싶다").

진행 중(is_closed=false)이고 마감일(due_date)이 --before 날짜보다 앞인 공고를 is_closed=true로만 바꾼다. 지우지 않는다 —
목표기업·채팅 카드가 가리키고 있을 수 있어서(refresh_wanted.py와 같은 이유). status는 건드리지 않아서 원티드에서 실제로
내려간 공고(status='close')와 구분된다. 마감일이 없는 상시 채용은 대상이 아니다.

되돌리기용으로 바꾼 공고 id를 close_due_<before>.json에 남긴다(같은 폴더). 되돌릴 땐 --restore 파일.json.

    python "Claude Code Files/close_due_jobs.py" --before 2026-11-19            # 몇 건인지만 보기
    python "Claude Code Files/close_due_jobs.py" --before 2026-11-19 --apply    # 반영
    python "Claude Code Files/close_due_jobs.py" --restore "Claude Code Files/close_due_2026-11-19.json"
"""

import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
load_dotenv(HERE / ".env")
load_dotenv(HERE.parent / ".env")
URL = os.environ["SUPABASE_URL"] + "/rest/v1/job"
KEY = os.environ["SUPABASE_SERVICE_KEY"]
HEADERS = {"apikey": KEY, "Authorization": f"Bearer {KEY}", "Content-Type": "application/json"}
CHUNK = 200


def _arg(name):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else None


def _set_closed(ids, closed):
    for i in range(0, len(ids), CHUNK):
        part = ids[i : i + CHUNK]
        r = requests.patch(
            URL, params={"id": f"in.({','.join(map(str, part))})"}, headers=HEADERS, json={"is_closed": closed}
        )
        r.raise_for_status()
        print(f"  {min(i + CHUNK, len(ids))}/{len(ids)}")


def main():
    restore = _arg("--restore")
    if restore:
        ids = json.loads(Path(restore).read_text(encoding="utf-8"))["ids"]
        print(f"{len(ids)}건을 다시 진행 중으로 되돌림")
        _set_closed(ids, False)
        return

    before = _arg("--before")
    if not before:
        raise SystemExit("--before YYYY-MM-DD 가 필요해 (그 날짜보다 마감일이 앞인 공고가 대상)")
    rows, last = [], 0
    while True:
        r = requests.get(
            URL,
            params={"select": "id,due_date", "is_closed": "eq.false", "due_date": f"lt.{before}",
                    "id": f"gt.{last}", "order": "id", "limit": 1000},
            headers=HEADERS,
        )
        r.raise_for_status()
        batch = r.json()
        rows += batch
        if len(batch) < 1000:
            break
        last = batch[-1]["id"]
    ids = [row["id"] for row in rows]
    past = sum(1 for row in rows if row["due_date"] < "2026-11-09")
    print(f"마감일 {before} 전인 진행 중 공고: {len(ids)}건 (그중 마감일이 이미 지난 것 {past}건)")
    if "--apply" not in sys.argv:
        print("--apply 없이 실행해서 바꾸지 않음.")
        return

    backup = HERE / f"close_due_{before}.json"
    backup.write_text(json.dumps({"before": before, "ids": ids}, ensure_ascii=False), encoding="utf-8")
    print(f"되돌리기 목록: {backup}")
    _set_closed(ids, True)
    print("완료.")


if __name__ == "__main__":
    main()
