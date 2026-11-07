"""공고 검색 정확도 평가 1단계 — 세 검색 방식의 결과를 모아 채점 시트를 만든다.

문서: docs/research/관련연구_및_평가설계.md 2-1절.

- 질의는 queries.json에 검색 조건(keywords/career/location/query)까지 고정해 둔다. Gemini가 검색어를 뽑는 단계는
  빼고 "검색 방식"만 비교하려는 것이다(검색어 뽑기는 RAGAS tool_call_accuracy가 따로 잰다).
- 방식: keyword = 제목 키워드(최신순), vector = 임베딩 유사도(match_jobs), rrf = 둘을 합친 지금 챗봇 방식.
- 각 방식의 상위 DEPTH개를 합쳐(pooling) 질의마다 섞어서 시트에 넣는다. 어느 방식에서 나왔는지는 시트에 없다(블라인드 채점).
- 결과: runs.json(방식별 순위 스냅샷 — 공고가 마감돼도 채점은 이걸로), labels/template.csv(채점 시트).

실행 (루트에서): python eval/retrieval/pool.py [--depth 5]
Gemini 임베딩을 질의당 1번(총 30번) 부른다. DB는 읽기만 한다.
"""

import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "frontend" / "api"))

import chat  # noqa: E402 — 경로 추가 뒤에 불러와야 한다(.env 로딩도 여기서 됨)

TOP_K = 10  # 방식별로 저장하는 순위 길이(챗봇 MAX_JOBS와 같음)


def run_query(q: dict) -> dict:
    keywords = chat._drop_generic_keywords([kw for kw in (chat._clean_keyword(k) for k in q["keywords"]) if kw])
    locations = chat._split_locations(q["location"])
    keyword_ids = [row["id"] for row in chat._query_jobs(keywords, q["career"], locations, TOP_K)] if keywords else []
    vector_ids = chat._vector_job_ids(q["query"], q["career"], locations, TOP_K)
    return {
        "keyword": keyword_ids,
        "vector": vector_ids,
        "rrf": chat._rrf_merge(keyword_ids, vector_ids)[:TOP_K],
    }


def job_rows(ids: list) -> dict:
    rows = chat._db().table("job").select(chat.DETAIL_COLUMNS).in_("id", ids).execute().data or []
    return {row["id"]: row for row in rows}


def shuffled(qid: str, ids: list) -> list:
    # 방식 순서가 드러나지 않게, 그러나 다시 돌려도 같은 순서가 나오게(해시 정렬)
    return sorted(ids, key=lambda job_id: hashlib.sha256(f"{qid}:{job_id}".encode()).hexdigest())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--depth", type=int, default=5, help="방식별 상위 몇 개를 채점 시트에 넣을지 (기본 5 = P@5·NDCG@5)")
    args = parser.parse_args()

    queries = json.loads((HERE / "queries.json").read_text(encoding="utf-8"))
    runs, sheet_rows = {}, []
    for q in queries:
        result = run_query(q)
        runs[q["id"]] = result
        if not result["vector"]:
            # 둘 중 하나: 유사도가 기준(chat.VECTOR_MIN_SIMILARITY)을 넘는 공고가 없음(정상 결과) / 임베딩 실패(위에 "[벡터 검색 실패" 로그)
            print(f"  ! {q['id']} 벡터 결과 0건 — 위에 '[벡터 검색 실패' 로그가 없으면 기준 유사도({chat.VECTOR_MIN_SIMILARITY})를 넘는 공고가 없는 것")
        pool = list(dict.fromkeys(result["keyword"][: args.depth] + result["vector"][: args.depth] + result["rrf"][: args.depth]))
        rows = job_rows(pool) if pool else {}
        condition = " / ".join(x for x in (q["career"], q["location"]) if x) or "-"
        for job_id in shuffled(q["id"], pool):
            row = rows.get(job_id, {})
            sections = chat.job_sections(row) if row else {}
            sheet_rows.append(
                {
                    "qid": q["id"],
                    "질문": q["question"],
                    "조건": condition,
                    "job_id": job_id,
                    "회사": (row.get("company") or {}).get("name", ""),
                    "제목": row.get("title", ""),
                    "주요 업무": chat._clip(sections.get("주요 업무", ""), 300),
                    "자격 요건": chat._clip(sections.get("자격 요건", ""), 200),
                    "url": row.get("url", ""),
                    "label": "",
                    "메모": "",
                }
            )
        print(f"{q['id']}: keyword {len(result['keyword'])} · vector {len(result['vector'])} · rrf {len(result['rrf'])} → 채점 {len(pool)}개")

    (HERE / "runs.json").write_text(
        json.dumps({"created": datetime.now().isoformat(timespec="minutes"), "depth": args.depth, "runs": runs}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    labels_dir = HERE / "labels"
    labels_dir.mkdir(exist_ok=True)
    with open(labels_dir / "template.csv", "w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig: 엑셀에서 한글 안 깨지게
        writer = csv.DictWriter(f, fieldnames=list(sheet_rows[0].keys()))
        writer.writeheader()
        writer.writerows(sheet_rows)
    print(f"\n채점할 공고 {len(sheet_rows)}개 → {labels_dir / 'template.csv'}")
    print("채점자마다 복사해서(A.csv, B.csv) label 칸에 0/1/2를 서로 안 보고 채우세요. 기준은 README.md.")


if __name__ == "__main__":
    main()
