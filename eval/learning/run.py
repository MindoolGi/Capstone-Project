"""추천학습 학습 계획 성능 평가 1단계 — 예전 방식 vs 새 방식(과제 중심 단계형, 2026-11-07)을 같은 공고·같은 가정 프로필로 생성.

문서: docs/research/관련연구_및_평가설계.md 6-4(기준표 7개), 6-5(새 알고리즘).
- 예전 방식 = 커밋 106d8e2(2026-11-07 변경 전)의 frontend/api/roadmap.py를 그대로 불러 같은 프롬프트로 생성
- 새 방식 = 지금 roadmap.py(공통 과제 → 출발 수준 → 할 일 + 시간 → 검사·판정·다시 쓰기 → 자료 링크)
- 프로필은 둘 다 같은 가정 학생(새 방식만 프로필을 쓰는 게 차이 그 자체다)
- 결과: runs.json(생성물 스냅샷 — 재생성하면 채점이 무효), sheet.md(채점 시트, 공고마다 X/Y 순서를 섞음), key.json(X/Y 정답)

실행 (루트에서): python eval/learning/run.py   — Gemini 약 40회(공고 8개 × 예전 1 + 새 3~5). DB는 읽기만.
"""

import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "frontend" / "api"))

import roadmap as new  # noqa: E402
from google.genai import types  # noqa: E402

BEFORE_COMMIT = "106d8e2"
JOB_IDS = [12218, 12227, 11940, 11604, 10079, 12097, 12014, 12215]  # 백엔드·프론트·데이터분석·클라우드PM·ML·QA·디자이너·마케터
PROFILE = {
    "owned": [
        {"name": "JavaScript", "level": "중급, 웹 토이 프로젝트 2개"},
        {"name": "Python", "level": "기초"},
        {"name": "SQL", "level": ""},
    ],
    "projects": "- 캠퍼스 중고거래 웹: JavaScript와 Express로 게시판·채팅 구현\n- 공공데이터 분석: Python pandas로 서울시 교통 데이터 시각화",
    "career": "신입(경력 없음)",
}


def load_before():
    path = ROOT / "eval" / "results" / "roadmap_before.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    src = subprocess.run(["git", "show", f"{BEFORE_COMMIT}:frontend/api/roadmap.py"], cwd=ROOT, capture_output=True, check=True).stdout
    path.write_bytes(src)
    spec = importlib.util.spec_from_file_location("roadmap_before", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def gap_for(job_id):
    rows = new._db().table("jobtech").select("techstack_id, techstack(name)").eq("job_id", job_id).execute().data or []
    owned = {new._tech_key(o["name"]) for o in PROFILE["owned"]}
    return {r["techstack"]["name"]: r["techstack_id"] for r in rows if r.get("techstack") and new._tech_key(r["techstack"]["name"]) not in owned}


def flatten(items, with_detail):
    out = []
    for item in items:
        for stage in item.get("stages") or []:
            for todo in stage.get("todos") or []:
                parts = new._todo_parts(todo)
                out.append({"tech": item.get("techName"), "stage": stage.get("stage"), "todo": parts["todo"],
                            **({"detail": new._todo_detail(parts, new.LEARNING_RESOURCES.get(item.get("techName"), ""))} if with_detail else {})})
    return out


def main():
    # --only-new: 예전 방식 결과(runs.json의 "old")는 그대로 두고 새 방식만 다시 생성(새 방식을 고친 뒤 재평가할 때, 2026-11-07 v2)
    only_new = "--only-new" in sys.argv
    previous = json.loads((HERE / "runs.json").read_text(encoding="utf-8")) if only_new else {}
    before = None if only_new else load_before()
    new._learner_profile = lambda uid: PROFILE
    runs = {}
    for job_id in JOB_IDS:
        job = new._db().table("job").select("title, description, career, company_tags, company_id, company(name)").eq("id", job_id).single().execute().data
        gap = gap_for(job_id)
        print(f"\n[{job_id}] {(job.get('company') or {}).get('name')} · {job['title']} — 부족한 기술 {list(gap)}")

        if not only_new:
            r = before._generate_content(model=before.MODEL, contents=before._learning_prompt(job, gap),
                                         config=types.GenerateContentConfig(system_instruction=before.LEARNING_PLAN_SYSTEM_PROMPT))
            old_items = [it for it in before._parse_learning_json(r.text or "") if before._match_plan_tech((it or {}).get("techName"), gap)]

        ctx = new._plan_context("eval", job, gap)
        r = new._generate_content(model=new.MODEL, contents=ctx["prompt"],
                                  config=types.GenerateContentConfig(system_instruction=new.LEARNING_PLAN_SYSTEM_PROMPT))
        items = []
        for it in new._parse_learning_json(r.text or ""):
            new._accept_plan_item(it, gap, items, ctx["levels"])
        final, review = new._review_plan(ctx["prompt"], job, items, ctx["gap_names"], ctx["levels"], ctx["anchor"], gap)
        final = new._sort_plan(final, ctx["gap_names"])

        runs[str(job_id)] = {
            "job": f"{(job.get('company') or {}).get('name')} · {job['title']}",
            "job_context": new._job_context(job, 700),
            "gap": list(gap),
            "levels": ctx["levels"],
            "old": previous[str(job_id)]["old"] if only_new else flatten(old_items, False),
            "new": flatten(final, True),
            "anchor": ctx["anchor"],
            "review": review,
        }
    (HERE / "runs.json").write_text(json.dumps(runs, ensure_ascii=False, indent=1), encoding="utf-8")
    write_sheet(runs)


def render(plan, anchor=None):
    lines = []
    if anchor:
        lines.append(f"공통 과제: {anchor['title']} — {anchor['goal']}")
        lines += [f"  · {c['name']}: {c['description']}" for c in anchor["components"]]
    tech = None
    for t in plan:
        if t["tech"] != tech:
            tech = t["tech"]
            lines.append(f"[{tech}]")
        lines.append(f"  - ({t['stage']}) {t['todo']}")
        for d in (t.get("detail") or "").splitlines():
            lines.append(f"      {d}")
    return "\n".join(lines)


def write_sheet(runs):
    rng = random.Random(20261107)  # 같은 시드 — 다시 만들어도 공고마다 X/Y 순서가 같다
    key, parts = {}, ["# 학습 계획 채점 시트 (공고마다 계획 X·Y — 어느 쪽이 새 방식인지는 key.json)\n",
                      "기준(1~5점): ①목표 분명 ②일정·기간 현실적 ③활동·자료 구체적·실재 ④진도 확인(산출물·완료 기준) ⑤단계·순서 타당 ⑥공고 업무와 연결 ⑦지원자 수준(JS 중급·Python 기초·SQL, 신입)에 맞음\n"]
    for job_id, run in runs.items():
        order = ["old", "new"]
        rng.shuffle(order)
        key[job_id] = {"X": order[0], "Y": order[1]}
        parts.append(f"\n## {job_id} {run['job']}\n\n부족한 기술: {', '.join(run['gap'])}\n\n공고 발췌:\n```\n{run['job_context']}\n```\n")
        for label, which in (("X", order[0]), ("Y", order[1])):
            body = render(run[which], run["anchor"] if which == "new" else None)
            parts.append(f"\n### 계획 {label}\n```\n{body}\n```\n")
    (HERE / "sheet.md").write_text("".join(parts), encoding="utf-8")
    (HERE / "key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    print("\nsheet.md / key.json 저장")


if __name__ == "__main__":
    main()
