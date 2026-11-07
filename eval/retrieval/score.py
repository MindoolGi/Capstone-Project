"""공고 검색 정확도 평가 2단계 — 채점 시트(labels/*.csv)로 방식별 P@5·NDCG@5와 채점자 일치도를 계산한다.

문서: docs/research/관련연구_및_평가설계.md 2-1절. 외부 라이브러리 없이 계산한다(공식은 아래 함수 주석).

실행 (루트에서): python eval/retrieval/score.py [--labels eval/retrieval/labels/A.csv eval/retrieval/labels/B.csv]
채점자가 한 명뿐이면 그 파일만 넘긴다(일치도는 생략). 결과는 화면과 eval/retrieval/score.md에 저장.
"""

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
METHODS = ["keyword", "vector", "rrf"]
METHOD_NAMES = {"keyword": "제목 키워드", "vector": "벡터(의미)", "rrf": "RRF 합침(변경 전 챗봇, 1:1)"}


def _read_rows(path: Path) -> list:
    # 엑셀(한국어 윈도우)에서 "CSV"로 다시 저장하면 UTF-8이 아니라 CP949로 저장된다(2026-11-06 실제 채점 파일에서 확인)
    for encoding in ("utf-8-sig", "cp949"):
        try:
            with open(path, encoding=encoding) as f:
                return list(csv.DictReader(f))
        except UnicodeDecodeError:
            continue
    raise SystemExit(f"{path.name}: 인코딩을 읽을 수 없어요(UTF-8/CP949 아님)")


def read_labels(path: Path) -> dict:
    labels = {}
    if True:
        for row in _read_rows(path):
            value = (row.get("label") or "").strip()
            if value == "":
                continue
            if value not in ("0", "1", "2"):
                raise SystemExit(f"{path.name}: {row['qid']} / job {row['job_id']} label이 0/1/2가 아님: {value!r}")
            labels[(row["qid"], int(row["job_id"]))] = int(value)
    return labels


def precision_at_k(gains: list, k: int) -> float:
    # P@k = 상위 k개 중 관련(평균 점수 1 이상) 개수 / k. 결과가 k개보다 적으면 빈자리는 무관으로 센다(표준 정의).
    return sum(1 for g in gains[:k] if g >= 1) / k


def ndcg_at_k(gains: list, pool_gains: list, k: int) -> float:
    # DCG = Σ gain_i / log2(i+1) — Järvelin & Kekäläinen 2002 DCG의 흔히 쓰이는 변형(원래 식은 순위 1은 할인 없음, 이후 gain/log2(i)).
    # 원래 식으로 다시 계산해도 세 방식 순위는 같았다(docs/research/관련연구_및_평가설계.md 5절). gain은 0~2 단계 점수 그대로.
    # 이상적 순위(IDCG)는 그 질의에서 채점된 공고 전부를 점수 높은 순으로 놓았을 때 — 세 방식을 같은 잣대로 비교.
    dcg = sum(g / math.log2(i + 2) for i, g in enumerate(gains[:k]))
    ideal = sorted(pool_gains, reverse=True)[:k]
    idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal))
    return dcg / idcg if idcg > 0 else 0.0


def cohen_kappa(a: list, b: list, weighted: bool) -> float:
    # 두 채점자 일치도. 우연히 맞을 확률을 뺀 일치 정도(1 = 완전 일치, 0 = 우연 수준).
    # weighted=True면 이차 가중(0↔2 불일치를 0↔1보다 무겁게) — 순서가 있는 점수라 함께 보고한다.
    cats = [0, 1, 2]
    n = len(a)
    pa, pb = Counter(a), Counter(b)
    joint = Counter(zip(a, b))

    def w(i, j):
        return ((i - j) ** 2) / 4 if weighted else (0 if i == j else 1)

    observed = sum(w(i, j) * joint[(i, j)] / n for i in cats for j in cats)
    expected = sum(w(i, j) * (pa[i] / n) * (pb[j] / n) for i in cats for j in cats)
    return 1 - observed / expected if expected > 0 else 1.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--labels", nargs="+", type=Path, help="점수 계산에 쓸 전체 채점 파일(여러 개면 평균)")
    parser.add_argument("--check", nargs="+", type=Path, default=[],
                        help="일부만 채점한 사람 파일 — 점수 계산엔 안 쓰고 첫 --labels 파일과의 일치도만 본다(LLM 채점 검증용)")
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()
    if not args.labels:
        labels_dir = HERE / "labels"
        args.labels = [p for p in (labels_dir / "A.csv", labels_dir / "B.csv") if p.exists()]
        if not args.labels and (labels_dir / "claude.csv").exists():
            # 사람 전체 채점이 없으면 Claude 채점 + 사람 표본 일치도 (README "AI 채점 + 사람 표본" 참고)
            args.labels = [labels_dir / "claude.csv"]
            args.check = args.check or [p for p in labels_dir.glob("human_*.csv") if p.name != "human_sample.csv"]
    if not args.labels:
        raise SystemExit("채점 파일이 없어요. labels/template.csv를 A.csv(·B.csv)로 복사해 채운 뒤 다시 실행하세요.")

    snapshot = json.loads((HERE / "runs.json").read_text(encoding="utf-8"))
    runs, k = snapshot["runs"], args.k
    annotators = [read_labels(p) for p in args.labels]

    keys = set.intersection(*(set(a) for a in annotators))
    gain = {key: sum(a[key] for a in annotators) / len(annotators) for key in keys}  # 채점자 평균

    lines = [f"# 공고 검색 정확도 (질의 {len(runs)}개, 상위 {k}개, 채점자 {len(annotators)}명)", "",
             f"순위 스냅샷: runs.json ({snapshot['created']}) · 채점: {', '.join(p.name for p in args.labels)}", ""]
    missing = []
    table = {m: {"p": [], "strict": [], "ndcg": [], "empty": 0, "returned": []} for m in METHODS}
    for qid, result in runs.items():
        pool_gains = [g for (q, _), g in gain.items() if q == qid]
        for m in METHODS:
            top = result[m][:k]
            for job_id in top:
                if (qid, job_id) not in gain:
                    missing.append((qid, job_id))
            gains = [gain.get((qid, job_id), 0) for job_id in top]
            table[m]["p"].append(precision_at_k(gains, k))
            # 엄격 기준: "딱 맞음"(평균 2점)만 관련으로 — 1점(부분 관련)까지 세면 차이가 묻혀서 같이 본다
            table[m]["strict"].append(sum(1 for g in gains[:k] if g >= 2) / k)
            table[m]["ndcg"].append(ndcg_at_k(gains, pool_gains, k))
            table[m]["returned"].append(len(top))
            table[m]["empty"] += not top
    if missing:
        print(f"! 채점 안 된 공고 {len(set(missing))}개는 0점(무관)으로 계산함 — 예: {sorted(set(missing))[:5]}")

    def mean(xs):
        return sum(xs) / len(xs) if xs else 0.0

    lines += [f"| 방식 | P@{k} (1점 이상) | P@{k} 엄격 (2점만) | NDCG@{k} | 결과 0건 질의 | 평균 결과 수(최대 {k}) |",
              "|---|---|---|---|---|---|"]
    for m in METHODS:
        t = table[m]
        lines.append(f"| {METHOD_NAMES[m]} | {mean(t['p']):.3f} | {mean(t['strict']):.3f} | {mean(t['ndcg']):.3f} | "
                     f"{t['empty']} | {mean(t['returned']):.1f} |")

    def agreement(name: str, a: dict, b: dict) -> str:
        common = sorted(set(a) & set(b))
        if not common:
            return f"{name}: 공통으로 채점한 공고가 없음"
        la, lb = [a[x] for x in common], [b[x] for x in common]
        agree = sum(x == y for x, y in zip(la, lb)) / len(common)
        rel = sum((x >= 1) == (y >= 1) for x, y in zip(la, lb)) / len(common)
        return (f"{name} (공통 {len(common)}개): 단순 일치 {agree:.1%}, 관련/무관 일치 {rel:.1%}, "
                f"Cohen's kappa {cohen_kappa(la, lb, False):.3f}, 이차 가중 kappa {cohen_kappa(la, lb, True):.3f}")

    if len(annotators) >= 2:
        lines += ["", agreement("채점자 일치도", annotators[0], annotators[1])]
    for path in args.check:
        lines += ["", agreement(f"{args.labels[0].name} ↔ {path.name} 일치도", annotators[0], read_labels(path))]

    lines += ["", "## 질의별 P@5 (keyword / vector / rrf)", ""]
    for i, qid in enumerate(runs):
        lines.append(f"- {qid}: " + " / ".join(f"{table[m]['p'][i]:.1f}" for m in METHODS))

    text = "\n".join(lines) + "\n"
    print(text)
    (HERE / "score.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
