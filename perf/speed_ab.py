"""AI API 속도 개선 전후 비교 (2026-10-24 개선분) — 개발용 오프라인 스크립트.

Gemini 응답 속도는 시간대마다 크게 달라서(같은 요청이 2초~30초), 다른 시각에 잰 숫자끼리 비교하면
공정하지 않다. 그래서 같은 실행 안에서 "개선 전 방식"과 "개선 후 방식"을 번갈아 돌려 같은 조건으로 잰다.

- 비교분석을 다시 열 때:  개선 전 = 열 때마다 새로 분석(force=True) / 개선 후 = 입력이 같으면 저장된 결과
- 추천학습 생성:          개선 전 = Gemini 2번을 차례로(동시 실행 장치를 순차 실행기로 바꿔 재현) / 개선 후 = 동시에
- 처음 보는 회사 분석:     개선 전엔 회사 가치 분석마다 임베딩 1회가 더 있었음 → 그 호출 시간만 따로 잰다

임시 테스트 계정을 만들어 쓰고 끝나면 지운다. 실행(프로젝트 루트): python perf/speed_ab.py
결과: docs/test-results/speed-improvement.md
"""

import os
import statistics
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "frontend" / "api"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from supabase import create_client  # noqa: E402

import core  # noqa: E402
import roadmap  # noqa: E402

OUT = ROOT / "docs" / "test-results" / "speed-improvement.md"
ROUNDS = 3
PAUSE = 3


class SerialExecutor:
    """ThreadPoolExecutor 대신 끼워서 submit을 그 자리에서 바로 실행 — 개선 전(차례로 호출) 재현용."""

    def __init__(self, *a, **k):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def submit(self, fn, *args, **kwargs):
        result = fn(*args, **kwargs)
        return type("Done", (), {"result": lambda self: result})()


def timed(fn):
    t = time.perf_counter()
    fn()
    return time.perf_counter() - t


def main():
    started = datetime.now().strftime("%Y-%m-%d %H:%M")
    admin = create_client(core._supabase_url(), os.environ["SUPABASE_SERVICE_KEY"])
    uid = admin.auth.admin.create_user(
        {"email": f"ab-{uuid.uuid4().hex[:8]}@example.com", "password": "Ab-pass-12345", "email_confirm": True}
    ).user.id
    data = {"reopen_before": [], "reopen_after": [], "learn_before": [], "learn_after": [], "embed": []}
    try:
        rid = admin.table("resume").insert({"user_id": uid, "title": "ab", "is_default": True}).execute().data[0]["id"]
        ts = admin.table("techstack").select("id").in_("name", ["Java", "Python", "SQL"]).execute().data
        admin.table("usertech").insert([{"user_id": uid, "techstack_id": t["id"]} for t in ts]).execute()
        admin.table("resume_usertech").insert(
            [{"user_id": uid, "resume_id": rid, "techstack_id": t["id"]} for t in ts]
        ).execute()
        job_id = 12230
        roadmap.generate_roadmap(uid, job_id, rid)  # 처음 한 번 분석(저장) — 이후는 "다시 열기"
        profile = admin.table("acceptedprofile").select("content").eq("job_id", job_id).limit(1).execute().data
        profile_text = profile[0]["content"] if profile else "회사 가치 분석"

        original_executor = roadmap.ThreadPoolExecutor
        for r in range(ROUNDS):
            print(f"[{r + 1}/{ROUNDS}]")
            data["reopen_before"].append(timed(lambda: roadmap.generate_roadmap(uid, job_id, rid, force=True)))
            time.sleep(PAUSE)
            data["reopen_after"].append(timed(lambda: roadmap.generate_roadmap(uid, job_id, rid)))
            time.sleep(PAUSE)
            roadmap.ThreadPoolExecutor = SerialExecutor
            try:
                data["learn_before"].append(timed(lambda: roadmap.generate_learning_plan(uid, job_id)))
            finally:
                roadmap.ThreadPoolExecutor = original_executor
            time.sleep(PAUSE)
            data["learn_after"].append(timed(lambda: roadmap.generate_learning_plan(uid, job_id)))
            time.sleep(PAUSE)
            data["embed"].append(timed(lambda: roadmap.embed(profile_text)))
            for k, v in data.items():
                print(f"  {k}: {v[-1]:.2f}s")
    finally:
        admin.auth.admin.delete_user(uid)
        print("임시 계정 삭제")

    def row(name, before, after, note=""):
        b, a = statistics.mean(before), statistics.mean(after)
        return (
            f"| {name} | {b:.2f}초 | {a:.2f}초 | **{(1 - a / b) * 100:.0f}% 단축** "
            f"({b / a:.1f}배) | {', '.join(f'{x:.1f}' for x in before)} → {', '.join(f'{x:.1f}' for x in after)} | {note} |"
        )

    emb = statistics.mean(data["embed"])
    lines = [
        "# AI API 속도 개선 전후 비교",
        "",
        f"- 측정 시각: {started} (로컬, Python {sys.version.split()[0]}) · `perf/speed_ab.py`",
        f"- 방법: 같은 실행 안에서 개선 전/후 방식을 번갈아 {ROUNDS}회씩(호출 사이 {PAUSE}초 대기). 임시 계정, 실제 Supabase·Gemini.",
        "- 공고: job_id 12230, 보유 기술 Java·Python·SQL, 이력서 1개",
        "",
        "| 작업 | 개선 전 평균 | 개선 후 평균 | 차이 | 회차별(초) | 개선 내용 |",
        "|---|---|---|---|---|---|",
        row("비교분석 다시 열기", data["reopen_before"], data["reopen_after"],
            "입력이 같으면 Gemini 없이 저장된 결과"),
        row("추천학습 생성", data["learn_before"], data["learn_after"], "Gemini 2회를 동시에"),
        "",
        f"- 처음 보는 회사의 비교분석: 개선 전엔 회사 가치 분석 뒤 임베딩을 1번 더 만들었다 — 그 호출 평균 **{emb:.2f}초**"
        f"(회차별 {', '.join(f'{x:.2f}' for x in data['embed'])})가 이제 빠진다.",
        "- 대체 모델 전환 기준 25초 → 12초: 기본 모델이 느릴 때만 차이가 나서 이 측정엔 안 드러난다"
        "(전환 장치 자체는 단위테스트 `test_gemini_fallback.py`로 확인).",
    ]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
