"""공고 검색 개선안 오프라인 비교 — 코드(chat.py)는 그대로 두고, 같은 질의 30개로 검색 방식 4가지를 미리 계산해 본다.

배경: eval/retrieval/README.md "사람 확인 결과" — 현재 챗봇(제목 키워드 최신순 + 벡터, RRF)이 벡터 단독보다 낮았다.
원인 추정: 키워드 쪽이 관련도 순위가 아니라 최신순이라 RRF가 임의 순서를 섞는다.
문서: docs/research/관련연구_및_평가설계.md (BEIR·Bruch et al. 사례 검토 후 결정한 비교 후보).

  A  벡터만        벡터 결과(유사도 ≥ 0.65). 0건이면 예전처럼 키워드 결과(벡터가 실패했을 때의 대비책).
  B  벡터 재정렬    키워드 후보(최대 50개, 최신순) ∪ 벡터 결과를 모아 전부 질의-공고 임베딩 유사도 순으로 정렬.
  C  가중 RRF      지금 RRF에서 벡터 쪽 가중치만 2배(키워드 1/(60+r), 벡터 2/(60+r)).
  D  BM25 + 벡터   키워드 쪽을 "제목 포함 + 최신순" 대신 BM25 순위(제목 + 주요 업무, 한국어는 글자 2개씩 묶어 토큰화)로 바꾸고 RRF.
                  1학기 매칭 공식에 계획했던 BM25를 검색에 적용해 보는 것.

실행 (루트에서):
  python eval/retrieval/variants.py run     # 네 방식 계산 → variants_runs.json, 아직 채점 안 된 공고 → labels/to_label_variants.csv
  python eval/retrieval/variants.py score   # 채점 파일(claude.csv + claude_variants.csv [+ human_*.csv])로 지표 계산 → variants.md
임베딩은 질의당 1번(30번), DB는 읽기만 한다.
"""

import csv
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "frontend" / "api"))
sys.path.insert(0, str(HERE))

K = 5
TOP = 10
KEYWORD_POOL = 50
VARIANTS = ["A", "B", "C", "D"]
NAMES = {
    "keyword": "제목 키워드 (최신순)",
    "vector": "벡터",
    "rrf": "RRF 합침 (변경 전 챗봇)",
    "A": "A 벡터만 (0건이면 키워드)",
    "B": "B 키워드 후보 + 벡터 재정렬",
    "C": "C 가중 RRF (벡터 ×2)",
    "D": "D BM25 + 벡터 RRF",
}


# ---------------------------------------------------------------------------
# BM25 (Robertson & Zaragoza의 표준 식, k1=1.2, b=0.75)
# ---------------------------------------------------------------------------
def tokens(text: str) -> list:
    """영문·숫자는 단어 그대로(소문자), 한글은 글자 2개씩 묶는다 — "개발자를"/"개발자가"처럼 조사가 붙어도 "개발"·"발자"가 겹친다."""
    out = []
    for word in re.findall(r"[a-z0-9+#.]+|[가-힣]+", (text or "").lower()):
        if re.match(r"[가-힣]", word):
            out += [word[i:i + 2] for i in range(len(word) - 1)] if len(word) > 1 else [word]
        else:
            out.append(word.strip("."))
    return [t for t in out if t]


class BM25:
    def __init__(self, docs: dict, k1: float = 1.2, b: float = 0.75):
        self.k1, self.b = k1, b
        self.tf = {doc_id: Counter(tokens(text)) for doc_id, text in docs.items()}
        self.len = {doc_id: sum(tf.values()) for doc_id, tf in self.tf.items()}
        self.avg = sum(self.len.values()) / max(1, len(self.len))
        df = Counter(t for tf in self.tf.values() for t in tf)
        n = len(self.tf)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def score(self, doc_id, query_tokens) -> float:
        tf, length = self.tf[doc_id], self.len[doc_id]
        s = 0.0
        for t in query_tokens:
            if t in tf:
                f = tf[t]
                s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * length / self.avg))
        return s


# ---------------------------------------------------------------------------
def load_corpus(chat) -> list:
    rows, start = [], 0
    while True:
        page = (
            chat._db().table("job")
            .select("id,title,career,address,raw->job->detail->>main_tasks")
            .eq("is_closed", False).order("id").range(start, start + 999).execute().data
        )
        rows += page
        if len(page) < 1000:
            return rows
        start += 1000


def passes(row: dict, career: str, locations: list) -> bool:
    # chat._query_jobs와 같은 규칙: 신입 = 경력이 "0"으로 시작, 경력 = 그 반대, 지역 = 주소에 하나라도 포함
    c = row.get("career") or ""
    if career == "신입" and not c.startswith("0"):
        return False
    if career == "경력" and c.startswith("0"):
        return False
    if locations and not any(loc in (row.get("address") or "") for loc in locations):
        return False
    return True


def parse_vec(value):
    return [float(x) for x in value.strip("[]").split(",")] if isinstance(value, str) else value


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def weighted_rrf(rankings_with_weights) -> list:
    scores = {}
    for ids, w in rankings_with_weights:
        for rank, job_id in enumerate(ids):
            scores[job_id] = scores.get(job_id, 0.0) + w / (60 + rank + 1)
    return sorted(scores, key=lambda j: -scores[j])


def run() -> None:
    import chat

    queries = json.loads((HERE / "queries.json").read_text(encoding="utf-8"))
    base = json.loads((HERE / "runs.json").read_text(encoding="utf-8"))["runs"]
    print("공고 불러오는 중…")
    corpus = load_corpus(chat)
    by_id = {r["id"]: r for r in corpus}
    bm25 = BM25({r["id"]: f"{r['title']} {r['title']} {r.get('main_tasks') or ''}" for r in corpus})  # 제목은 두 번(가중)
    print(f"공고 {len(corpus)}건, BM25 색인 완료")

    out = {}
    for q in queries:
        cleaned = chat._drop_generic_keywords([kw for kw in (chat._clean_keyword(k) for k in q["keywords"]) if kw])
        locations = chat._split_locations(q["location"])
        q_emb = chat._embed_query(q["query"])
        vec_rows = chat._db().rpc("match_jobs", {
            "query_embedding": q_emb, "match_count": TOP,
            "career_filter": q["career"] if q["career"] in ("신입", "경력") else "", "location_terms": locations,
        }).execute().data or []
        vector = [r["id"] for r in vec_rows if r["similarity"] >= chat.VECTOR_MIN_SIMILARITY]
        kw_pool = [r["id"] for r in chat._query_jobs(cleaned, q["career"], locations, KEYWORD_POOL)] if cleaned else []
        kw10 = kw_pool[:TOP]

        # A
        a = vector[:TOP] or kw10
        # B: 키워드 후보 임베딩을 받아 유사도 계산(벡터 결과는 RPC 유사도 그대로)
        sim = {r["id"]: r["similarity"] for r in vec_rows}
        need = [j for j in kw_pool if j not in sim]
        if need:
            for r in chat._db().table("job").select("id,embedding").in_("id", need).execute().data or []:
                if r.get("embedding"):
                    sim[r["id"]] = cosine(q_emb, parse_vec(r["embedding"]))
        b = sorted(set(kw_pool) | set(vector), key=lambda j: -sim.get(j, -1))[:TOP]
        # C
        c = weighted_rrf([(kw10, 1.0), (vector, 2.0)])[:TOP]
        # D: 전체 공고 중 조건(신입/지역)에 맞는 것을 BM25로 순위 → 벡터와 RRF
        q_tokens = tokens(" ".join(q["keywords"]) + " " + q["query"])
        cand = [r["id"] for r in corpus if passes(r, q["career"], locations)]
        bm = sorted(cand, key=lambda j: -bm25.score(j, q_tokens))
        bm = [j for j in bm[:TOP] if bm25.score(j, q_tokens) > 0]
        d = weighted_rrf([(bm, 1.0), (vector, 1.0)])[:TOP]

        out[q["id"]] = {"A": a, "B": b, "C": c, "D": d, "bm25": bm,
                        "_check_vector_same": vector[:K] == base[q["id"]]["vector"][:K]}
        print(f"{q['id']}: A {len(a)} · B {len(b)} · C {len(c)} · D {len(d)} (BM25 {len(bm)})")

    (HERE / "variants_runs.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    same = sum(v["_check_vector_same"] for v in out.values())
    print(f"\n벡터 결과가 처음 스냅샷과 같은 질의: {same}/30 (다르면 DB·임베딩이 그새 바뀐 것)")

    # 아직 채점 안 된 (질의, 공고)만 시트로
    import score
    labeled = set(score.read_labels(HERE / "labels" / "claude.csv"))
    extra = HERE / "labels" / "claude_variants.csv"
    if extra.exists():
        labeled |= set(score.read_labels(extra))
    qmap = {q["id"]: q for q in queries}
    todo = []
    for qid, v in out.items():
        for m in VARIANTS:
            for j in v[m][:K]:
                if (qid, j) not in labeled and (qid, j) not in {(t["qid"], t["job_id"]) for t in todo}:
                    todo.append({"qid": qid, "job_id": j})
    if todo:
        rows = {r["id"]: r for r in chat._db().table("job").select(chat.DETAIL_COLUMNS).in_("id", list({t["job_id"] for t in todo})).execute().data}
        sheet = []
        for t in todo:
            r = rows.get(t["job_id"], {})
            sec = chat.job_sections(r) if r else {}
            q = qmap[t["qid"]]
            sheet.append({
                "qid": t["qid"], "질문": q["question"], "조건": " / ".join(x for x in (q["career"], q["location"]) if x) or "-",
                "job_id": t["job_id"], "회사": (r.get("company") or {}).get("name", ""), "제목": r.get("title", ""),
                "주요 업무": chat._clip(sec.get("주요 업무", ""), 300), "자격 요건": chat._clip(sec.get("자격 요건", ""), 200),
                "url": r.get("url", ""), "label": "", "메모": "",
            })
        with open(HERE / "labels" / "to_label_variants.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(sheet[0].keys()))
            w.writeheader()
            w.writerows(sheet)
    print(f"새로 채점할 공고 {len(todo)}개 → labels/to_label_variants.csv")


def score_variants() -> None:
    import score
    from math import comb

    base = json.loads((HERE / "runs.json").read_text(encoding="utf-8"))["runs"]
    var = json.loads((HERE / "variants_runs.json").read_text(encoding="utf-8"))
    claude = {**score.read_labels(HERE / "labels" / "claude.csv"), **score.read_labels(HERE / "labels" / "claude_variants.csv")}
    humans = {}
    for p in (HERE / "labels").glob("human_*.csv"):
        if p.name != "human_sample.csv":
            humans.update(score.read_labels(p))
    versions = {"Claude 채점": claude, "사람 50줄 반영": {**claude, **humans}}

    def ranking(qid, m):
        return (base[qid][m] if m in ("keyword", "vector", "rrf") else var[qid][m])[:K]

    methods = ["keyword", "vector", "rrf", *VARIANTS]
    lines = ["# 공고 검색 개선안 오프라인 비교 (질의 30개, 상위 5개)", "",
             "현재 방식(keyword·vector·rrf)은 runs.json 스냅샷, 개선안(A~D)은 variants_runs.json. 채점은 claude.csv + claude_variants.csv.", ""]
    for vname, lab in versions.items():
        missing = {(q, j) for q in base for m in methods for j in ranking(q, m) if (q, j) not in lab}
        lines += [f"## {vname}" + (f" (채점 없는 공고 {len(missing)}개는 0점 처리)" if missing else ""), "",
                  "| 방식 | P@5 엄격 (2점만) | P@5 (1점 이상) | NDCG@5 | 결과 0건 질의 |", "|---|---|---|---|---|"]
        per = {}
        for m in methods:
            strict, lenient, nd, empty = [], [], [], 0
            for q in base:
                top = ranking(q, m)
                g = [lab.get((q, j), 0) for j in top]
                pool = [x for (qq, _), x in lab.items() if qq == q]
                strict.append(sum(1 for x in g if x >= 2) / K)
                lenient.append(sum(1 for x in g if x >= 1) / K)
                nd.append(score.ndcg_at_k(g, pool, K))
                empty += not top
            per[m] = strict
            lines.append(f"| {NAMES[m]} | {sum(strict)/30:.3f} | {sum(lenient)/30:.3f} | {sum(nd)/30:.3f} | {empty} |")
        lines += ["", "질의별 엄격 P@5 부호검정 (vs 현재 RRF / vs 벡터):", ""]
        for m in VARIANTS:
            for other in ("rrf", "vector"):
                w = sum(a > b for a, b in zip(per[m], per[other]))
                l_ = sum(a < b for a, b in zip(per[m], per[other]))
                n = w + l_
                p = min(1, 2 * sum(comb(n, i) for i in range(min(w, l_) + 1)) / 2 ** n) if n else 1.0
                lines.append(f"- {NAMES[m]} vs {NAMES[other]}: {w}승 {l_}패 {30 - n}무, p={p:.3f}")
        lines.append("")
    text = "\n".join(lines)
    print(text)
    (HERE / "variants.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    {"run": run, "score": score_variants}[sys.argv[1] if len(sys.argv) > 1 else "run"]()
