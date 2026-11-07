"""추천학습 학습 계획 성능 평가 2단계 — 자동 지표 + 기준표 점수(labels/*.json) 집계 → score.md.

자동 지표(코드로 셈, 채점자 편향 없음):
  할 일 수, 총 기간(일, 하루 2시간 기준 표시), 2일 이하 할 일 비율, 산출물·완료 기준이 있는 할 일 비율, 부족한 기술 커버율,
  공고 단어 포함 비율(참고용 — 할 일 문장에 공고 발췌의 단어가 하나라도 있는지, 거친 근사), 공식 문서 링크 수
기준표(1~5점, 6-4): ①목표 ②일정 ③활동·자료 ④진도 확인 ⑤순서 ⑥공고 연결 ⑦수준 적합 — labels/<채점자>.json {job_id: {"X": [7개], "Y": [7개]}}

실행 (루트에서): python eval/learning/score.py
"""

import json
import re
import sys
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "frontend" / "api"))
import roadmap  # noqa: E402

CRITERIA = ["목표", "일정", "활동·자료", "진도 확인", "순서", "공고 연결", "수준 적합"]
STOP = {"및", "등", "위한", "통한", "있는", "대한", "관련", "경험", "업무", "주요", "자격", "요건", "우대", "사항", "이상", "능력", "있으신", "분"}


def words(text):
    return {w for w in re.findall(r"[가-힣]{2,}|[A-Za-z][A-Za-z0-9+#.]{1,}", text or "") if w not in STOP}


def auto(run, which):
    todos = run[which]
    gap_keys = {roadmap._tech_key(g) for g in run["gap"]}
    job_words = {w for w in words(run["job_context"]) if roadmap._tech_key(w) not in gap_keys}
    days = [roadmap._todo_days(t["todo"]) for t in todos]
    n = len(todos) or 1
    has_check = sum(1 for t in todos if "산출물:" in (t.get("detail") or "") and "완료 기준:" in (t.get("detail") or ""))
    linked = sum(1 for t in todos if words(t["todo"]) & job_words)
    covered = {t["tech"] for t in todos} & set(run["gap"])
    links = sum(1 for t in todos if "자료: https://" in (t.get("detail") or ""))
    return {
        "할 일 수": len(todos),
        "총 기간(일)": sum(days),
        "2일 이하 비율": sum(1 for d in days if d <= 2) / n,
        "산출물·완료 기준 비율": has_check / n,
        "부족한 기술 커버율": len(covered) / (len(run["gap"]) or 1),
        "공고 단어 포함 비율(참고)": linked / n,
        "공식 문서 링크": links,
    }


def sign_test(a, b):
    w = sum(x > y for x, y in zip(a, b))
    l = sum(x < y for x, y in zip(a, b))
    n = w + l
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(w, l) + 1)) / 2 ** n) if n else 1.0
    return w, l, len(a) - n, p


def main():
    runs = json.loads((HERE / "runs.json").read_text(encoding="utf-8"))
    key = json.loads((HERE / "key.json").read_text(encoding="utf-8"))
    lines = [f"# 추천학습 학습 계획 평가 (공고 {len(runs)}개, 예전 = 커밋 106d8e2 / 새 = 과제 중심 단계형)", ""]

    lines += ["## 자동 지표 (공고 평균)", "", "| 지표 | 예전 | 새 방식 |", "|---|---|---|"]
    metrics = {w: [auto(r, w) for r in runs.values()] for w in ("old", "new")}
    for name in metrics["old"][0]:
        avg = {w: sum(m[name] for m in metrics[w]) / len(runs) for w in metrics}
        fmt = (lambda v: f"{v:.0%}") if "비율" in name or "커버율" in name else (lambda v: f"{v:.1f}")
        lines.append(f"| {name} | {fmt(avg['old'])} | {fmt(avg['new'])} |")
    lines.append("")
    lines += ["공고별 총 기간(일): " + ", ".join(f"{jid} {o['총 기간(일)']}→{n['총 기간(일)']}" for jid, o, n in
                                             zip(runs, metrics["old"], metrics["new"])), ""]

    label_files = sorted((HERE / "labels").glob("*.json")) if (HERE / "labels").exists() else []
    for path in label_files:
        labels = json.loads(path.read_text(encoding="utf-8"))
        scores = {"old": {c: [] for c in CRITERIA}, "new": {c: [] for c in CRITERIA}}
        for jid, by_label in labels.items():
            for label, vals in by_label.items():
                which = key[jid][label]
                for c, v in zip(CRITERIA, vals):
                    scores[which][c].append(v)
        n_jobs = len(labels)
        lines += [f"## 기준표 점수 — {path.stem} (공고 {n_jobs}개, 1~5점, 블라인드 X/Y)", "",
                  "| 기준 | 예전 | 새 방식 | 공고별 새>예전 / 새<예전 / 같음 | 부호검정 p |", "|---|---|---|---|---|"]
        tot = {"old": [], "new": []}
        for c in CRITERIA:
            o, nw = scores["old"][c], scores["new"][c]
            w, l, t, p = sign_test(nw, o)
            lines.append(f"| {c} | {sum(o)/len(o):.2f} | {sum(nw)/len(nw):.2f} | {w} / {l} / {t} | {p:.3f} |")
        for which in tot:
            tot[which] = [sum(scores[which][c][i] for c in CRITERIA) / len(CRITERIA) for i in range(n_jobs)]
        w, l, t, p = sign_test(tot["new"], tot["old"])
        lines += [f"| **평균** | **{sum(tot['old'])/n_jobs:.2f}** | **{sum(tot['new'])/n_jobs:.2f}** | {w} / {l} / {t} | {p:.3f} |", ""]

    text = "\n".join(lines) + "\n"
    print(text)
    (HERE / "score.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
