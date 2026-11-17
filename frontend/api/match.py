"""Future Drive 적합도 계산 (FastAPI + Gemini 임베딩) — Vercel Python 함수.

CLAUDE.md 6번 항목의 가중합 공식은 project_score/cert_score가 전부 acceptedprofile
(합격자소서)과 비교하는 전제였는데, 2026-10 기준 acceptedprofile이 0건이라 그 공식
그대로는 계산이 불가능하다. 그래서 "실제로 있는 데이터만으로" 처음부터 다시 설계했다
(사용자 요청으로 재설계, 과거 대화에서 결정됨).

새 공식(점수는 화면에 노출 안 함 — CLAUDE.md 6번 "적합도 점수 비노출" 결정 그대로 유지,
공고 정렬 순서를 정하는 내부 지표로만 쓴다):

    total_score = tech_score×0.50 + relevance_score×0.35 + career_score×0.15

- tech_score: jobtech(공고 요구 기술) vs usertech(내 보유 기술) 키워드 정확 매칭
  — 원안 그대로, 둘 다 구조화된 데이터라 가장 신뢰도 높음.
- relevance_score: 내 프로젝트 설명(마스터 풀) vs **이 공고의 description** 임베딩
  코사인 유사도(여러 프로젝트 중 최댓값) — 원안은 "합격자소서와의 유사도"였는데 그
  데이터가 없어서 "공고 자체와의 관련성"으로 재정의했다. "합격 가능성"이 아니라 "이
  프로젝트가 이 공고와 관련 있는가"로 의미가 바뀐 것이라 정직하게 다르게 이름 붙임.
- career_score: 공고 요구 경력("신입"/"N~M년"/"N년 이상" 텍스트) vs 내 이력서
  경력사항 합산 연차 — 둘 다 자유 텍스트라 단순 규칙 기반 파싱.
- cert_score는 뺐다 — 마땅한 대체 신호가 없어서 억지로 끼워 넣으면 의미 없는 숫자만
  추가되는 꼴이라 판단함.

acceptedprofile 데이터가 생기면 원래 설계로 되돌리거나 보강할 수 있다 — 이 파일은
그 전까지 쓰는 과도기 버전.

배포 (Vercel, Root Directory = frontend): frontend/api/ 안에 있어서 /api/match,
/api/match/top 으로 연결된다. 환경 변수는 chat.py/roadmap.py와 동일.

로컬 개발:
    python frontend/api/match.py          # http://127.0.0.1:8003
"""

import os
import re
import sys
from functools import lru_cache
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from google import genai
from google.genai import types
from pydantic import BaseModel
from supabase import create_client

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
EMBED_MODEL = "gemini-embedding-001"
EMBED_DIM = 1024  # project/acceptedprofile 테이블의 vector(1024)와 맞춤(지금은 저장은 안 하지만 나중에 캐싱할 때 호환되게)

TECH_WEIGHT = 0.50
RELEVANCE_WEIGHT = 0.35
CAREER_WEIGHT = 0.15

MAX_CANDIDATES = 30  # 공고 1건당 임베딩 1번씩 호출해야 해서 너무 크면 느리고 비용도 듦


def _require_env(name: str, fallback: Optional[str] = None) -> str:
    value = os.getenv(name) or (os.getenv(fallback) if fallback else None)
    if not value:
        raise RuntimeError(
            f"환경 변수 {name} 가 없어. 로컬이면 {ROOT / '.env'} 에, "
            "Vercel이면 Settings → Environment Variables 에 등록해줘."
        )
    return value


@lru_cache
def _gemini() -> genai.Client:
    # Gemini가 503(서버 과부하, "high demand")/429(분당 한도)를 내면 바로 실패시키지 않고
    # 2초→4초→8초 간격으로 최대 3번 더 자동 재시도한다 — 2026-10 로컬 테스트 중 추천학습
    # 생성이 503으로 연달아 실패해서 추가(일시적 과부하라 잠깐 뒤 다시 부르면 대부분 성공).
    return genai.Client(
        api_key=_require_env("GEMINI_API_KEY"),
        http_options=types.HttpOptions(
            retry_options=types.HttpRetryOptions(
                attempts=4,
                initial_delay=2,
                max_delay=10,
                http_status_codes=[429, 500, 502, 503, 504],
            )
        ),
    )


@lru_cache
def _db():
    return create_client(
        _require_env("SUPABASE_URL", fallback="VITE_SUPABASE_URL"),
        _require_env("SUPABASE_SERVICE_KEY"),
    )


def _verify_user(authorization: Optional[str]) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="로그인이 필요해요.")
    client = _db()
    try:
        result = client.auth.get_user(authorization.removeprefix("Bearer "))
    except Exception:
        result = None
    if not result or not result.user:
        raise HTTPException(status_code=401, detail="로그인이 만료됐어요. 다시 로그인해주세요.")
    return result.user.id


# ---------------------------------------------------------------------------
# 1. tech_score — jobtech vs usertech 기술명 매칭
# ---------------------------------------------------------------------------
def tech_key(name: str) -> str:
    """기술명 비교용 키 — roadmap.py의 _tech_key와 같은 규칙(대소문자/공백/점/하이픈/밑줄 무시, +/#은 남김).
    예전엔 이름이 글자까지 같아야 겹친다고 봐서 "aws"/"AWS", "NodeJS"/"Node.js"가 비교분석에선 보유인데
    추천 공고에선 미일치로 나왔다(2026-11-17)."""
    return "".join(ch for ch in (name or "").casefold() if ch not in " .-_\t")


def matched_tech_names(job_tech_names: set, user_tech_names: set) -> list[str]:
    """공고 요구 기술 중 내가 가진 것 — 화면엔 공고 쪽 표기 그대로 보여준다."""
    owned = {tech_key(n) for n in user_tech_names}
    return sorted(n for n in job_tech_names if tech_key(n) in owned)


def tech_score(job_tech_names: set, user_tech_names: set) -> float:
    if not job_tech_names:
        return 0.5  # 공고에 요구 기술 정보 자체가 없으면 중립값(불리/유리 둘 다 아님)
    matched = matched_tech_names(job_tech_names, user_tech_names)
    return len(matched) / len(job_tech_names)


# ---------------------------------------------------------------------------
# 2. relevance_score — 내 프로젝트 vs 공고 description 임베딩 코사인 유사도
# ---------------------------------------------------------------------------
def embed(text: str) -> list[float]:
    text = (text or "").strip()
    if not text:
        return []
    response = _gemini().models.embed_content(
        model=EMBED_MODEL,
        contents=text[:8000],  # 너무 긴 본문은 앞부분만(임베딩 모델 입력 한도 여유있게 자름)
        config=types.EmbedContentConfig(output_dimensionality=EMBED_DIM),
    )
    return response.embeddings[0].values


def embed_many(texts: list[str], max_chars: int = 1000) -> list[list[float]]:
    """여러 텍스트를 한 번의 API 호출로 임베딩 — 공고 30건을 1건씩 부르면 너무 느려서.
    빈 텍스트는 API에 안 보내고 그 자리에 []를 채운다(relevance_score가 중립값 처리).

    공고 본문 전체를 한꺼번에 보내면 Gemini 무료 티어의 분당 토큰 한도(429)에 걸려서
    (2026-10 실제 테스트에서 발생) 앞부분 max_chars자만 쓴다 — 공고 앞부분에 직무 소개/
    주요 업무가 오는 경우가 대부분이라 관련성 판단엔 충분. 그래도 한도에 걸리면 에러로
    죽이지 않고 전부 []로 돌려준다 — relevance_score가 중립값이 되고 기술/경력 점수만으로
    정렬된다(발표/데모 중에 한도에 걸려도 화면이 안 깨지게)."""
    cleaned = [(t or "").strip()[:max_chars] for t in texts]
    targets = [i for i, t in enumerate(cleaned) if t]
    results: list[list[float]] = [[] for _ in cleaned]
    try:
        for start in range(0, len(targets), 100):  # embed_content 한 번에 최대 100건
            chunk = targets[start : start + 100]
            response = _gemini().models.embed_content(
                model=EMBED_MODEL,
                contents=[cleaned[i] for i in chunk],
                config=types.EmbedContentConfig(output_dimensionality=EMBED_DIM),
            )
            for i, emb in zip(chunk, response.embeddings):
                results[i] = emb.values
    except Exception as e:
        print(f"[임베딩 실패 — 관련성 점수는 중립값으로 계산] {type(e).__name__}: {e}")
        return [[] for _ in cleaned]
    return results


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = sum(x * x for x in a) ** 0.5
    norm_b = sum(y * y for y in b) ** 0.5
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return max(0.0, min(1.0, dot / (norm_a * norm_b)))  # 음수 유사도는 0으로 clamp


def relevance_score(project_embeddings: list[list[float]], job_embedding: list[float]) -> float:
    if not project_embeddings or not job_embedding:
        return 0.5  # 프로젝트가 아예 없으면 중립값 — 없다고 0점 주면 불공평
    return max(cosine_similarity(p, job_embedding) for p in project_embeddings)


# ---------------------------------------------------------------------------
# 3. career_score — 공고 요구 경력 vs 내 경력 합산 연차
# ---------------------------------------------------------------------------
def parse_required_career(text: str) -> tuple:
    """"신입" / "3~5년" / "10년 이상" 같은 텍스트를 (최소, 최대) 연차로. 최대가 없으면 None."""
    text = (text or "").strip()
    if not text or "신입" in text:
        return (0, 1)
    m = re.search(r"(\d+)\s*~\s*(\d+)\s*년", text)
    if m:
        return (int(m.group(1)), int(m.group(2)))
    m = re.search(r"(\d+)\s*년\s*이상", text)
    if m:
        return (int(m.group(1)), None)
    m = re.search(r"(\d+)\s*년", text)
    if m:
        return (int(m.group(1)), int(m.group(1)))
    return (0, None)  # 파싱 실패 — 조건 없는 것으로 간주(불리하게 안 만듦)


def parse_year(text: str) -> Optional[int]:
    m = re.search(r"(19|20)\d{2}", text or "")
    return int(m.group(0)) if m else None


def user_career_years(career_entries: list) -> float:
    total_months = 0.0
    for entry in career_entries or []:
        if not isinstance(entry, dict):
            continue
        start = parse_year(entry.get("period", ""))
        end = parse_year(entry.get("periodSub", "")) or 2026  # 퇴사일 없으면 현재 재직 중으로 간주
        if start:
            total_months += max(0, (end - start)) * 12
    return total_months / 12


def career_score(required: tuple, user_years: float) -> float:
    min_req, max_req = required
    if max_req is None:
        if user_years >= min_req:
            return 1.0
        return max(0.0, 1 - (min_req - user_years) / max(min_req, 1))
    if min_req <= user_years <= max_req:
        return 1.0
    distance = (min_req - user_years) if user_years < min_req else (user_years - max_req)
    span = max(max_req - min_req, 1)
    return max(0.0, 1 - distance / span)


# ---------------------------------------------------------------------------
# 4. 종합 계산
# ---------------------------------------------------------------------------
def candidate_job_ids(db, user_tech_ids: list, size: int) -> list[int]:
    """내 보유 기술이 하나라도 들어간 공고를, 겹치는 기술 수가 많은 순(같으면 최신순)으로 뽑는다.

    처음엔 필터가 없으면 그냥 "가장 최근 공고 30개"만 점수를 매겼는데, 그러면 내 스펙과
    전혀 상관없는 공고만 후보가 돼서 추천이 의미가 없었다(2026-10, 화면 연결하면서 발견).
    12,000여 건 전체를 임베딩할 순 없으니, jobtech로 먼저 후보를 좁힌 뒤에만 점수를 매긴다.
    """
    overlap: dict[int, int] = {}
    page_size = 1000  # Supabase(PostgREST) 기본 최대 행 수
    for page in range(20):  # 안전장치 — 최대 2만 행까지만 훑는다
        rows = (
            db.table("jobtech")
            .select("job_id")
            .in_("techstack_id", user_tech_ids)
            .range(page * page_size, (page + 1) * page_size - 1)
            .execute()
            .data
            or []
        )
        for r in rows:
            overlap[r["job_id"]] = overlap.get(r["job_id"], 0) + 1
        if len(rows) < page_size:
            break
    ranked = sorted(overlap, key=lambda job_id: (-overlap[job_id], -job_id))
    return ranked[:size]


def compute_matches(uid: str, token: str, filters: dict, limit: int) -> list[dict]:
    db = _db()

    user_tech_rows = (
        db.table("usertech").select("techstack_id,techstack(name)").eq("user_id", uid).execute().data
        or []
    )
    user_tech_names = {r["techstack"]["name"] for r in user_tech_rows if r.get("techstack")}
    user_tech_ids = [r["techstack_id"] for r in user_tech_rows]

    project_rows = (
        db.table("project").select("title,description").eq("user_id", uid).execute().data or []
    )
    project_embeddings = embed_many(
        [
            f"{p.get('title', '')}\n{p.get('description', '')}"
            for p in project_rows
            if (p.get("title") or p.get("description"))
        ]
    )

    resume_row = (
        db.table("resume")
        .select("parsed_data")
        .eq("user_id", uid)
        .order("is_default", desc=True)
        .order("id")
        .limit(1)
        .execute()
        .data
    )
    # 새로 만든 이력서는 저장하기 전까지 parsed_data가 null — 예전엔 여기서 터져서 추천 공고 계산 전체가
    # 실패했다(2026-10-31 AI 통합테스트에서 발견).
    career_entries = ((resume_row[0].get("parsed_data") or {}).get("career") if resume_row else None) or []
    my_years = user_career_years(career_entries)

    query = (
        db.table("job")
        .select("id,title,career,url,description,company(name),jobtech(techstack(name))")
        .eq("is_closed", False)
        .order("id", desc=True)
    )
    has_filters = any(filters.get(k) for k in ("category", "address", "keyword"))
    if filters.get("category"):
        query = query.eq("category", filters["category"])
    if filters.get("address"):
        query = query.ilike("address", f"%{filters['address']}%")
    if filters.get("keyword"):
        kw = filters["keyword"]
        query = query.ilike("title", f"%{kw}%")
    if not has_filters and user_tech_ids:
        # 조건 없이 "나한테 맞는 공고"를 찾는 경우 — 내 기술이 들어간 공고로 후보를 좁힌다.
        # 마감된 공고가 섞여 있을 수 있어서 넉넉히 뽑아두고 위 is_closed 조건으로 거른 뒤,
        # 겹치는 기술이 많은 순서를 유지한 채 limit개만 남긴다(임베딩 비용은 limit개분만).
        ids = candidate_job_ids(db, user_tech_ids, limit * 2)
        if not ids:
            return []
        rank = {job_id: i for i, job_id in enumerate(ids)}
        jobs = query.in_("id", ids).limit(len(ids)).execute().data or []
        jobs = sorted(jobs, key=lambda j: rank[j["id"]])[:limit]
    else:
        jobs = query.limit(limit).execute().data or []

    job_embeddings = embed_many([job.get("description") or "" for job in jobs])

    results = []
    for job, job_embedding in zip(jobs, job_embeddings):
        job_tech_names = {
            jt["techstack"]["name"] for jt in (job.get("jobtech") or []) if jt.get("techstack")
        }

        t = tech_score(job_tech_names, user_tech_names)
        r = relevance_score(project_embeddings, job_embedding)
        c = career_score(parse_required_career(job.get("career", "")), my_years)
        total = t * TECH_WEIGHT + r * RELEVANCE_WEIGHT + c * CAREER_WEIGHT

        results.append(
            {
                "job_id": job["id"],
                "title": job["title"],
                "companyName": (job.get("company") or {}).get("name"),
                "url": job.get("url"),
                "techNames": sorted(job_tech_names),
                "matchedTechNames": matched_tech_names(job_tech_names, user_tech_names),
                "techScore": round(t, 4),
                "relevanceScore": round(r, 4),
                "careerScore": round(c, 4),
                "totalScore": round(total, 4),
            }
        )

    results.sort(key=lambda r: -r["totalScore"])

    # 이전 계산 결과는 교체한다 — matchresult.project_score/edu_score 컬럼을 relevance_score/
    # career_score 용도로 재사용(cert_score는 안 씀, reason은 이번 버전엔 생성 안 함).
    db.table("matchresult").delete().eq("user_id", uid).execute()
    if results:
        rows = [
            {
                "user_id": uid,
                "job_id": r["job_id"],
                "tech_score": r["techScore"],
                "project_score": r["relevanceScore"],
                "edu_score": r["careerScore"],
                "total_score": r["totalScore"],
            }
            for r in results
        ]
        db.table("matchresult").insert(rows).execute()

    return results


# ---------------------------------------------------------------------------
# 5. API
# ---------------------------------------------------------------------------
app = FastAPI(title="Future Drive Match")


@app.exception_handler(RuntimeError)
def _config_error(_request: Request, exc: RuntimeError) -> JSONResponse:
    print(f"[설정 오류] {exc}")
    return JSONResponse(status_code=500, content={"detail": f"서버 설정 오류: {exc}"})


class MatchRequest(BaseModel):
    category: Optional[str] = None
    address: Optional[str] = None
    keyword: Optional[str] = None
    limit: int = MAX_CANDIDATES


class MatchItem(BaseModel):
    job_id: int
    title: str
    companyName: Optional[str] = None
    url: Optional[str] = None
    techNames: list[str] = []
    matchedTechNames: list[str] = []  # 내 보유 기술과 겹치는 실제 기술명 — 화면엔 점수 대신 이걸 보여준다
    techScore: float
    relevanceScore: float
    careerScore: float
    totalScore: float


@app.post("/api/match", response_model=list[MatchItem])
def match_endpoint(req: MatchRequest, authorization: Optional[str] = Header(None)) -> list[MatchItem]:
    try:
        uid = _verify_user(authorization)
        limit = max(1, min(req.limit, MAX_CANDIDATES))
        results = compute_matches(
            uid,
            authorization.removeprefix("Bearer "),
            {"category": req.category, "address": req.address, "keyword": req.keyword},
            limit,
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"[match 계산 실패] {type(e).__name__}: {e}")
        raise HTTPException(status_code=502, detail="적합도 계산에 실패했어요. 잠시 후 다시 시도해주세요.")
    return [MatchItem(**r) for r in results]


@app.get("/api/match/top", response_model=list[MatchItem])
def match_top_endpoint(size: int = 10, authorization: Optional[str] = Header(None)) -> list[MatchItem]:
    try:
        uid = _verify_user(authorization)
        size = max(1, min(size, 50))
        my_tech_names = {
            r["techstack"]["name"]
            for r in (
                _db().table("usertech").select("techstack(name)").eq("user_id", uid).execute().data or []
            )
            if r.get("techstack")
        }
        rows = (
            _db()
            .table("matchresult")
            .select(
                "job_id,tech_score,project_score,edu_score,total_score,"
                "job(title,url,company(name),jobtech(techstack(name)))"
            )
            .eq("user_id", uid)
            .order("total_score", desc=True)
            .limit(size)
            .execute()
            .data
            or []
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"[match 조회 실패] {type(e).__name__}: {e}")
        raise HTTPException(status_code=502, detail="적합도 조회에 실패했어요. 잠시 후 다시 시도해주세요.")

    items = []
    for r in rows:
        job = r.get("job") or {}
        job_tech_names = {
            jt["techstack"]["name"] for jt in (job.get("jobtech") or []) if jt.get("techstack")
        }
        items.append(
            MatchItem(
                job_id=r["job_id"],
                title=job.get("title") or "",
                companyName=(job.get("company") or {}).get("name"),
                url=job.get("url"),
                techNames=sorted(job_tech_names),
                matchedTechNames=matched_tech_names(job_tech_names, my_tech_names),
                techScore=r["tech_score"] or 0,
                relevanceScore=r["project_score"] or 0,
                careerScore=r["edu_score"] or 0,
                totalScore=r["total_score"] or 0,
            )
        )
    return items


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8003)
