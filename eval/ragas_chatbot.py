"""AI 챗봇(frontend/api/chat.py) RAGAS 평가 — 개발용 오프라인 스크립트.

Vercel에 배포되는 코드가 아니다. ragas는 무거워서 frontend/requirements.txt(Vercel 함수 번들)에
넣지 않고 이 폴더의 requirements.txt로 따로 설치한다. 점수는 내부 품질 지표일 뿐 사용자 화면엔
안 나간다(CLAUDE.md 6번 "점수 비노출" 원칙과 무관).

평가 흐름:
    chatbot_testset.json의 질문마다 실제 chat()을 호출(테스트 계정 uid 기준) → Gemini가 실제로
    본 근거(사용자 프로필 + search_jobs가 돌려준 공고)와 search_jobs 호출 인자를 trace로 받아 →
    아래 지표로 채점 → eval/results/에 질문별 결과(JSON/CSV)를 저장하고 유형별 평균을 출력.

지표 (질문 유형마다 의미 있는 것만 적용):
    faithfulness       답변이 근거(프로필/공고/공고 본문)에 없는 내용을 지어냈는지  job_search, profile, job_detail
    answer_relevancy   답변이 질문에 맞는 내용인지                           전체
    context_relevance  search_jobs가 찾아온 공고가 질문과 관련 있는지        job_search(결과 1건 이상)
    tool_call_accuracy search_jobs를 불러야 할 때만 불렀는지 + career/location  전체 (LLM 안 씀)
                       인자를 사용자가 말한 대로 넣었는지. keywords는 표현이 매번
                       달라 정답 비교에서 뺀다. get_job_detail은 어느 공고(job_id)를
                       봤는지 비교한다(reference_detail, 2026-10-28 RAG 1단계).
    job_detail 문항의 history에 적힌 공고 id는 실제 DB 공고라, 재크롤링으로 공고가 바뀌면 다시 골라야 한다.
    일반 상담(general)은 근거 없이 상식으로 답하는 게 정상이라 faithfulness를 안 본다.

준비:
    pip install -r eval/requirements.txt
    프로젝트 루트 .env 에 GEMINI_API_KEY, SUPABASE_URL, SUPABASE_SERVICE_KEY (chat.py와 동일) +
        EVAL_USER_ID       프로필이 채워진 테스트 계정의 user id(uuid) — profile 질문 채점에 필요
        EVAL_JUDGE_MODEL   (선택) 채점용 모델. 기본값은 챗봇과 같은 모델인데, 같은 모델이 자기 답을
                           채점하면 후하게 줄 수 있어서 가능하면 다른 모델을 권장.

실행:
    python eval/ragas_chatbot.py                          # 전체
    python eval/ragas_chatbot.py --limit 3                # 앞에서 3문항만 (무료 티어 한도 확인용)
    python eval/ragas_chatbot.py --category job_search
    python eval/ragas_chatbot.py --metrics tool_call_accuracy   # LLM 채점 없이 (챗봇 호출만 함)
    python eval/ragas_chatbot.py --sleep 5                # 문항 사이 대기(초) — 429가 나면 늘린다
    python eval/ragas_chatbot.py --id-prefix semantic --no-vector   # RAG 2단계 전후 비교: 벡터 검색 끄고
    python eval/ragas_chatbot.py --id-prefix semantic               #                     켜고
"""

import argparse
import asyncio
import csv
import json
import os
import sys
import time
import warnings
from datetime import datetime
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "frontend" / "api"))

import chat as chatbot  # noqa: E402 — 위 경로 추가 뒤에 불러와야 한다 (.env 로딩도 여기서 됨)

ALL_METRICS = ["faithfulness", "answer_relevancy", "context_relevance", "tool_call_accuracy"]
METRICS_BY_CATEGORY = {
    "job_search": {"faithfulness", "answer_relevancy", "context_relevance", "tool_call_accuracy"},
    "profile": {"faithfulness", "answer_relevancy", "tool_call_accuracy"},
    "general": {"answer_relevancy", "tool_call_accuracy"},
    "job_detail": {"faithfulness", "answer_relevancy", "tool_call_accuracy"},
}
GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


# ---------------------------------------------------------------------------
# 1. 채점기 — ragas 0.4의 metrics.collections 방식
# ---------------------------------------------------------------------------
def build_metrics(names: set) -> dict:
    from ragas.metrics.collections import ToolCallAccuracy

    metrics = {}
    if "tool_call_accuracy" in names:
        metrics["tool_call_accuracy"] = ToolCallAccuracy()

    llm_names = names - {"tool_call_accuracy"}
    if not llm_names:
        return metrics

    from google import genai
    from openai import AsyncOpenAI
    from ragas.embeddings import GoogleEmbeddings
    from ragas.llms import llm_factory
    from ragas.metrics.collections import AnswerRelevancy, ContextRelevance, Faithfulness

    api_key = chatbot._require_env("GEMINI_API_KEY")
    # Gemini의 OpenAI 호환 엔드포인트로 붙인다. ragas의 google 전용 경로(instructor.from_genai)는
    # 동기 클라이언트라 비동기 채점(ascore)을 못 하고, ragas 소스에도 이 우회 방법이 권장돼 있다.
    judge = llm_factory(
        os.getenv("EVAL_JUDGE_MODEL", chatbot.MODEL),
        client=AsyncOpenAI(api_key=api_key, base_url=GEMINI_OPENAI_BASE_URL),
    )
    if "faithfulness" in llm_names:
        metrics["faithfulness"] = Faithfulness(llm=judge)
    if "answer_relevancy" in llm_names:
        # roadmap.py/match.py와 같은 임베딩 모델
        embeddings = GoogleEmbeddings(client=genai.Client(api_key=api_key), model="gemini-embedding-001")
        metrics["answer_relevancy"] = AnswerRelevancy(llm=judge, embeddings=embeddings)
    if "context_relevance" in llm_names:
        metrics["context_relevance"] = ContextRelevance(llm=judge)
    return metrics


# ---------------------------------------------------------------------------
# 2. 챗봇 실행 → 채점 입력 만들기
# ---------------------------------------------------------------------------
def _job_context(job: dict, tasks: str = "") -> str:
    return (
        f"[공고] {job.get('title')} | 회사: {job.get('company')} | 경력: {job.get('career')} | "
        f"지역: {job.get('location')} | 마감: {job.get('due_date')} | "
        f"기술: {', '.join(job.get('skills') or []) or '없음'} | "
        f"내 스펙과 일치: {', '.join(job.get('matchedSkills') or []) or '없음'} | "
        f"회사 태그: {', '.join(job.get('companyTags') or []) or '없음'}"
        + (f"\n[주요 업무] {tasks}" if tasks else "")
    )


TASKS_CHARS = 300


def _job_tasks(job_ids: list) -> dict:
    """공고 id → 주요 업무 앞부분. context_relevance 판정용(2026-11-03 RAG 2단계).

    예전엔 판정 모델이 제목·회사·기술 태그만 봤는데, 벡터 검색은 "제목엔 없지만 업무 내용이 맞는" 공고를 찾는
    거라 제목만 보면 관련 없다고 채점될 수 있다. 그래서 2026-11-03 이전 결과의 context_relevance와는 직접 비교하지
    말 것(전후 비교는 --no-vector로 같은 스크립트를 두 번 돌려서 한다).
    """
    if not job_ids:
        return {}
    rows = chatbot._db().table("job").select("id, title, description, detail:raw->job->detail").in_("id", job_ids).execute().data
    tasks = {}
    for row in rows or []:
        text = chatbot.job_sections(row).get("주요 업무", "")
        tasks[row["id"]] = " ".join(text.split())[:TASKS_CHARS]
    return tasks


def _retrieved_jobs(trace: dict) -> list[dict]:
    # 자동 함수 호출 기록의 반환값은 {"result": search_jobs의 반환값} 형태로 감싸져 온다
    jobs, seen = [], set()
    for result in trace.get("tool_results", []):
        payload = result.get("result", result) if isinstance(result, dict) else {}
        for job in payload.get("jobs", []) if isinstance(payload, dict) else []:
            if job.get("id") not in seen:
                seen.add(job.get("id"))
                jobs.append(job)
    return jobs


def _detail_contexts(trace: dict) -> list[str]:
    # get_job_detail이 돌려준 공고 본문(구간별) — search_jobs 결과와 달리 "jobs" 대신 "sections"가 있다
    contexts, seen = [], set()
    for result in trace.get("tool_results", []):
        payload = result.get("result", result) if isinstance(result, dict) else {}
        if not isinstance(payload, dict) or not payload.get("found") or payload.get("id") in seen:
            continue
        seen.add(payload.get("id"))
        body = "\n".join(f"[{name}]\n{text}" for name, text in (payload.get("sections") or {}).items())
        contexts.append(
            f"[공고 상세] {payload.get('title')} | 회사: {payload.get('company')} | 경력: {payload.get('career')} | "
            f"지역: {payload.get('location')} | 마감: {payload.get('due_date')} | "
            f"기술: {', '.join(payload.get('skills') or []) or '없음'}\n{body}"
        )
    return contexts


def _detail_calls(job_ids) -> list:
    from ragas.messages import ToolCall

    ids = set()
    for job_id in job_ids:
        try:
            ids.add(int(job_id))  # 함수 호출 인자는 JSON이라 42.0으로 올 수 있다
        except (TypeError, ValueError):
            ids.add(-1)  # 숫자가 아닌 id(틀린 호출)도 예측에 남겨서 감점되게
    # 여러 공고를 볼 땐 부르는 순서가 매번 달라서 id 순으로 비교
    return [ToolCall(name="get_job_detail", args={"job_id": i}) for i in sorted(ids)]


def _normalize_location(location: str) -> str:
    # "서울,경기" / "서울, 경기권" 처럼 표기만 다른 걸 같은 값으로 — search_jobs가 실제로 쓰는 분해 결과로 비교
    return ", ".join(sorted(chatbot._split_locations(location or "")))


def _tool_call_inputs(case: dict, answer: str, trace: dict):
    from ragas.messages import AIMessage, HumanMessage, ToolCall

    search_calls = [c for c in trace.get("tool_calls", []) if c["name"] == "search_jobs"]
    # 0건이면 Gemini가 검색어를 바꿔 다시 부를 수 있어서(최대 3번) 첫 호출만 본다 — career/location은
    # 재검색에서도 그대로여야 하는 값이라 첫 호출로 충분하다.
    predicted = [
        ToolCall(
            name="search_jobs",
            args={
                "career": (search_calls[0]["args"].get("career") or "").strip(),
                "location": _normalize_location(search_calls[0]["args"].get("location")),
            },
        )
    ] if search_calls else []
    predicted += _detail_calls(
        c["args"].get("job_id") for c in trace.get("tool_calls", []) if c["name"] == "get_job_detail"
    )

    ref = case.get("reference_search")
    reference = [
        ToolCall(
            name="search_jobs",
            args={"career": ref.get("career", ""), "location": _normalize_location(ref.get("location", ""))},
        )
    ] if ref is not None else []  # 공고 검색 질문이 아니면 "부르지 않는 것"이 정답
    reference += _detail_calls(case.get("reference_detail", []))  # 공고 상세 질문이 아니면 안 부르는 게 정답

    messages = [HumanMessage(content=case["question"]), AIMessage(content=answer, tool_calls=predicted)]
    return messages, reference


async def evaluate_case(case: dict, uid: Optional[str], metrics: dict) -> dict:
    trace: dict = {}
    started = time.time()
    answer, _cards = chatbot.chat(case["question"], case.get("history", []), uid, trace=trace)
    elapsed = round(time.time() - started, 1)

    jobs = _retrieved_jobs(trace)
    profile_context = "[사용자 프로필]\n" + (trace.get("profile_text") or "등록된 정보 없음")
    tasks = _job_tasks([j["id"] for j in jobs if j.get("id") is not None])
    job_contexts = [_job_context(j, tasks.get(j.get("id"), "")) for j in jobs]
    detail_contexts = _detail_contexts(trace)
    # 사용자 화면엔 답변 말풍선 + 공고 카드가 같이 보인다. 답변 텍스트는 "카드에서 확인해보세요"
    # 수준으로 짧게 쓰라고 시켜놨으니, 질문 관련성은 카드 제목까지 붙인 "보이는 응답" 기준으로 본다.
    # (faithfulness는 모델이 직접 쓴 답변 텍스트만 본다 — 카드는 DB 원본이라 지어낼 수 없음)
    visible_response = answer
    if jobs:
        visible_response += "\n\n[함께 표시된 공고 카드]\n" + "\n".join(
            f"- {j.get('company')} / {j.get('title')}" for j in jobs
        )

    row = {
        "id": case["id"],
        "category": case["category"],
        "question": case["question"],
        "answer": answer,
        "tool_calls": trace.get("tool_calls", []),
        "job_count": len(jobs),
        "detail_count": len(detail_contexts),
        "job_titles": [j.get("title") for j in jobs],
        "profile_text": trace.get("profile_text", ""),
        "chat_seconds": elapsed,
        "scores": {},
        "errors": {},
    }

    applicable = METRICS_BY_CATEGORY.get(case["category"], set())
    for name, metric in metrics.items():
        if name not in applicable:
            continue
        try:
            if name == "faithfulness":
                if case["category"] == "job_detail" and not detail_contexts:
                    continue  # 공고를 안 본 경우(예: 어느 공고인지 되물음) — 채점할 근거가 없다
                result = await metric.ascore(
                    user_input=case["question"],
                    response=answer,
                    retrieved_contexts=[profile_context, *job_contexts, *detail_contexts],
                )
            elif name == "answer_relevancy":
                result = await metric.ascore(user_input=case["question"], response=visible_response)
            elif name == "context_relevance":
                if not job_contexts:
                    continue  # 찾은 공고가 0건이면 채점할 근거 자체가 없다 (job_count로 따로 보임)
                result = await metric.ascore(user_input=case["question"], retrieved_contexts=job_contexts)
            else:  # tool_call_accuracy
                messages, reference = _tool_call_inputs(case, answer, trace)
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")  # 호출 0건/개수 불일치 경고 — 점수에 이미 반영됨
                    result = await metric.ascore(user_input=messages, reference_tool_calls=reference)
            row["scores"][name] = None if result.value is None else round(float(result.value), 3)
        except Exception as e:  # 한 지표가 실패(429 등)해도 나머지는 계속
            row["scores"][name] = None
            row["errors"][name] = f"{type(e).__name__}: {e}"
    return row


# ---------------------------------------------------------------------------
# 3. 실행 / 저장 / 요약
# ---------------------------------------------------------------------------
def summarize(rows: list[dict], metric_names: list[str]) -> list[str]:
    lines = []
    for category in [*METRICS_BY_CATEGORY, "전체"]:
        group = rows if category == "전체" else [r for r in rows if r["category"] == category]
        if not group:
            continue
        parts = []
        for name in metric_names:
            values = [r["scores"][name] for r in group if r["scores"].get(name) is not None]
            if values:
                parts.append(f"{name}={sum(values) / len(values):.3f}(n={len(values)})")
        lines.append(f"[{category}] {len(group)}문항  " + ("  ".join(parts) or "채점된 지표 없음"))
    return lines


def save(rows: list[dict], metric_names: list[str], vector_search: bool = True) -> Path:
    out_dir = ROOT / "eval" / "results"
    out_dir.mkdir(exist_ok=True)
    stem = out_dir / f"chatbot_{datetime.now():%Y%m%d_%H%M%S}"

    meta = {
        "chat_model": chatbot.MODEL,
        "judge_model": os.getenv("EVAL_JUDGE_MODEL", chatbot.MODEL),
        "metrics": metric_names,
        "vector_search": vector_search,
        "vector_min_similarity": chatbot.VECTOR_MIN_SIMILARITY,
    }
    # 판정이 맞는지 사람이 직접 확인할 수 있게 답변/근거까지 전부 남긴다 (특히 한국어 판정 정확도)
    stem.with_suffix(".json").write_text(
        json.dumps({"meta": meta, "rows": rows}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with stem.with_suffix(".csv").open("w", newline="", encoding="utf-8-sig") as f:  # 엑셀에서 한글 안 깨지게
        writer = csv.writer(f)
        writer.writerow(["id", "category", "question", *metric_names, "job_count", "answer", "errors"])
        for r in rows:
            writer.writerow([
                r["id"], r["category"], r["question"],
                *["" if r["scores"].get(m) is None else r["scores"][m] for m in metric_names],
                r["job_count"], r["answer"], json.dumps(r["errors"], ensure_ascii=False) if r["errors"] else "",
            ])
    return stem


async def main() -> None:
    parser = argparse.ArgumentParser(description="챗봇 RAGAS 평가")
    parser.add_argument("--testset", default=str(ROOT / "eval" / "chatbot_testset.json"))
    parser.add_argument("--category", choices=list(METRICS_BY_CATEGORY))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--metrics", default=",".join(ALL_METRICS), help="쉼표로 구분: " + ", ".join(ALL_METRICS))
    parser.add_argument("--sleep", type=float, default=0, help="문항 사이 대기(초)")
    parser.add_argument("--id-prefix", help="id가 이걸로 시작하는 문항만 (예: semantic)")
    parser.add_argument("--no-vector", action="store_true",
                        help="벡터 검색을 끄고 제목 키워드 검색만으로 (RAG 2단계 전후 비교용)")
    args = parser.parse_args()

    if args.no_vector:
        chatbot._vector_job_ids = lambda *a, **k: []

    metric_names = [m.strip() for m in args.metrics.split(",") if m.strip()]
    unknown = set(metric_names) - set(ALL_METRICS)
    if unknown:
        parser.error(f"모르는 지표: {', '.join(unknown)}")

    cases = json.loads(Path(args.testset).read_text(encoding="utf-8"))
    if args.category:
        cases = [c for c in cases if c["category"] == args.category]
    if args.id_prefix:
        cases = [c for c in cases if c["id"].startswith(args.id_prefix)]
    if args.limit:
        cases = cases[: args.limit]

    uid = os.getenv("EVAL_USER_ID") or None
    if not uid and any(c["category"] == "profile" for c in cases):
        print("⚠ EVAL_USER_ID가 없어 프로필 없이 실행해요 — profile 문항은 '등록된 정보 없음' 기준으로 채점됩니다.")

    metrics = build_metrics(set(metric_names))
    rows = []
    for i, case in enumerate(cases, 1):
        row = await evaluate_case(case, uid, metrics)
        rows.append(row)
        shown = "  ".join(f"{k}={v}" for k, v in row["scores"].items())
        print(f"[{i}/{len(cases)}] {case['id']} 공고 {row['job_count']}건  {shown}"
              + (f"  ⚠ 오류: {', '.join(row['errors'])}" if row["errors"] else ""))
        if args.sleep and i < len(cases):
            await asyncio.sleep(args.sleep)

    stem = save(rows, metric_names, vector_search=not args.no_vector)
    print("\n" + "\n".join(summarize(rows, metric_names)))
    print(f"\n저장: {stem.with_suffix('.json')}\n      {stem.with_suffix('.csv')}")


if __name__ == "__main__":
    asyncio.run(main())
