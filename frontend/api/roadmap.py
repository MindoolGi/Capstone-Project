"""Future Drive 로드맵 생성 (FastAPI + Gemini) — Vercel Python 함수.

역할: 사용자가 목표 공고를 고르면(job_id), 그 공고가 요구하는 기술(jobtech)과 사용자의
마스터 풀(usertech)을 비교해 부족한 기술을 뽑고, Gemini가 그걸 자연어로 설명해준다.
부족한 기술 목록은 roadmap 테이블에 단계별로 저장돼서(step_order) 나중에 완료 체크를
할 수 있다(완료 처리/조회/삭제는 Spring Boot의 Roadmap API가 맡음 — 이 함수는 "생성"만).

CLAUDE.md 6번 항목 기준: "적합도 점수"는 화면에 노출하지 않기로 했고, 대신 이 자연어
설명 + 로드맵이 사용자에게 보여주는 실제 결과물이다.

acceptedprofile(2026-10 완성): 실제 합격자소서를 스크래핑하는 대신, 공고 description +
company_tags를 Gemini로 분석해 "이 회사/직무가 채용 시 중요하게 보는 가치·역량"을 합성한
결과를 저장한다(docs/supabase_schema.sql 9번 항목에 이미 설계돼 있었고 비어만 있던 걸
채움) — 합격자 개인 저작물 스크래핑에 따른 저작권 리스크 회피. 공고당 한 번만 합성해서
job_id로 캐싱(이미 있으면 재사용, 매번 새로 만들지 않음). embedding(gemini-embedding-001,
1024차원, project 테이블과 동일 모델)도 같이 저장해두지만 이번 버전에서 직접 비교하는
곳은 없음 — 나중에 "회사 성향과 내 자기소개가 얼마나 비슷한지" 같은 기능을 만들 때 바로
쓸 수 있게 미리 채워두는 것.
자격증(certificate) 추천은 roadmap 테이블에 tech_id밖에 없어서(cert_id 컬럼 없음) 이번
버전 범위 밖 — 스키마 확장은 나중에 필요해지면.

배포 (Vercel, Root Directory = frontend):
    frontend/api/ 안에 있어서 Vercel이 자동으로 Python 함수로 배포하고, 같은 도메인의
    /api/roadmap 으로 연결된다. 환경 변수는 chat.py와 동일(Vercel 대시보드에 등록):
        GEMINI_API_KEY, SUPABASE_URL, SUPABASE_SERVICE_KEY (+ 선택: GEMINI_MODEL)

로컬 개발:
    pip install -r frontend/requirements.txt
    프로젝트 루트의 .env 에 위 환경 변수를 채운다 (.env.example 참고)

    python frontend/api/roadmap.py          # http://127.0.0.1:8001
    (vite.config.js가 /api/roadmap 요청을 여기로 프록시 — chat.py(8000)와 포트가 달라서
    두 서버를 동시에 띄워야 한다)
"""

import os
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

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
EMBED_MODEL = "gemini-embedding-001"
EMBED_DIM = 1024  # acceptedprofile/project 테이블의 vector(1024)와 맞춤 — match.py와 동일 모델

SYSTEM_PROMPT = """당신은 Future Drive의 취업 컨설턴트 전문가입니다. 사용자가 목표로 정한
채용공고와 비교해서, 갖춘 기술과 부족한 기술을 자연스럽고 격려하는 어조로 설명해주세요.

- 갖춘 기술과 부족한 기술을 구체적으로 언급하세요.
- 아래 [이 회사/직무가 중시하는 가치]가 주어지면, 단순 기술 나열에 그치지 말고 그 가치에
  비춰 지원자의 강점/보완점을 짚어주세요.
- 부족한 기술이 없으면 이미 준비가 잘 됐다고 격려해주세요.
- "합격 확률", "적합도 점수" 같은 근거 없는 수치는 절대 언급하지 마세요.
- 2~4문장, 마크다운 기호(**, #, 표) 없이 일반 텍스트로, 한국어로 답하세요."""

# acceptedprofile.content 합성용 — 실제 합격자소서 대신 공고 원문 + company_tags에서
# "이 회사/직무가 실제로 중요하게 보는 가치"를 추론한다(docs/supabase_schema.sql 9번 항목).
ACCEPTED_PROFILE_SYSTEM_PROMPT = """채용공고 원문과 회사 특징 태그를 보고, 이 회사/직무가
채용 시 실제로 중요하게 보는 가치와 역량이 무엇인지 분석해서 서술하세요.

- 공고에 명시된 자격요건뿐 아니라, 문체/강조점/회사 특징 태그에서 드러나는 암묵적인
  우선순위도 같이 짚어주세요. 예: "빠른 성장"을 강조하면 능동성·책임감을, "수평적 문화"를
  강조하면 커뮤니케이션·주도적 의견 개진 능력을 중시할 가능성이 높습니다.
- 공고에 없는 내용을 지어내지 말고, 주어진 정보에서 합리적으로 추론 가능한 범위로만 쓰세요.
- 3~5문장, 마크다운 기호 없이 일반 텍스트로, 한국어로 작성하세요."""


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
    return genai.Client(api_key=_require_env("GEMINI_API_KEY"))


@lru_cache
def _db():
    # service_role 키라 RLS를 우회한다 — 그래서 아래 모든 쿼리에서 user_id를 JWT로 검증된
    # 값으로 직접 지정해 본인 데이터만 다루게 한다(클라이언트가 보낸 값은 절대 안 믿음).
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
# 1. 역량 갭 분석
# ---------------------------------------------------------------------------
def embed(text: str) -> list[float]:
    text = (text or "").strip()
    if not text:
        return []
    response = _gemini().models.embed_content(
        model=EMBED_MODEL,
        contents=text[:8000],
        config=types.EmbedContentConfig(output_dimensionality=EMBED_DIM),
    )
    return response.embeddings[0].values


def _get_or_create_accepted_profile(job_id: int, job: dict) -> str:
    """acceptedprofile에 이미 있으면 재사용하고, 없으면 그때 처음 합성해서 저장한다
    (공고당 한 번만 Gemini를 부르면 되고, 이후 누가 같은 공고를 목표로 잡아도 즉시 재사용됨 —
    12,061건 전체를 미리 다 돌리는 대신, 실제로 목표로 삼는 공고에 대해서만 생기는 lazy 캐싱)."""
    existing = (
        _db().table("acceptedprofile").select("content").eq("job_id", job_id).limit(1).execute().data
    )
    if existing:
        return existing[0].get("content") or ""

    prompt = f"""회사: {(job.get("company") or {}).get("name") or ""}
직무: {job.get("title") or ""}
회사 특징 태그: {', '.join(job.get("company_tags") or []) or "없음"}
공고 내용: {(job.get("description") or "")[:4000]}"""

    try:
        response = _gemini().models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(system_instruction=ACCEPTED_PROFILE_SYSTEM_PROMPT),
        )
        content = (response.text or "").strip()
    except Exception as e:
        print(f"[acceptedprofile 합성 실패] {type(e).__name__}: {e}")
        return ""

    if not content:
        return ""

    try:
        vector = embed(content)
        _db().table("acceptedprofile").insert(
            {"job_id": job_id, "content": content, "embedding": vector or None}
        ).execute()
    except Exception as e:
        # 캐싱 저장만 실패한 거라 이번 응답에는 지장 없다 — 다음 요청 때 다시 합성을 시도할 뿐.
        print(f"[acceptedprofile 저장 실패] {type(e).__name__}: {e}")

    return content


def _gap_analysis(uid: str, job_id: int) -> dict:
    job_res = (
        _db()
        .table("job")
        .select("title, description, company_tags, company(name), jobtech(techstack(id, name))")
        .eq("id", job_id)
        .maybe_single()
        .execute()
    )
    # maybe_single()은 매칭되는 행이 0개면 응답 객체 자체가 None으로 온다(.data가 아니라).
    job = job_res.data if job_res else None
    if not job:
        raise HTTPException(status_code=404, detail="해당 공고를 찾을 수 없어요.")

    required = {
        jt["techstack"]["id"]: jt["techstack"]["name"]
        for jt in (job.get("jobtech") or [])
        if jt.get("techstack")
    }

    possessed_res = (
        _db().table("usertech").select("techstack(id, name)").eq("user_id", uid).execute()
    )
    possessed = {
        row["techstack"]["id"]: row["techstack"]["name"]
        for row in (possessed_res.data or [])
        if row.get("techstack")
    }

    gap = {tid: name for tid, name in required.items() if tid not in possessed}

    return {
        "job": job,  # _get_or_create_accepted_profile에 그대로 넘겨서 중복 조회 안 하려고 들고 있음
        "job_title": job.get("title") or "",
        "company_name": (job.get("company") or {}).get("name") or "",
        "company_tags": job.get("company_tags") or [],
        "required": required,
        "possessed": possessed,
        "gap": gap,
    }


def _explain(analysis: dict, accepted_profile: str = "") -> str:
    required_names = list(analysis["required"].values())
    possessed_names = list(analysis["possessed"].values())
    gap_names = list(analysis["gap"].values())

    prompt = f"""목표 공고: {analysis['company_name']} - {analysis['job_title']}
공고가 요구하는 기술: {', '.join(required_names) or '명시된 기술 없음'}
지원자가 이미 갖춘 기술: {', '.join(possessed_names) or '없음'}
부족한 기술: {', '.join(gap_names) or '없음 (요구 기술을 이미 모두 갖췄어요)'}
회사 특징 태그: {', '.join(analysis['company_tags']) or '정보 없음'}
이 회사/직무가 중시하는 가치: {accepted_profile or '분석 정보 없음'}"""

    response = _gemini().models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
    )
    return (response.text or "").strip() or "분석 결과를 불러오지 못했어요. 다시 시도해주세요."


def generate_roadmap(uid: str, job_id: int) -> dict:
    analysis = _gap_analysis(uid, job_id)
    has_requirements = bool(analysis["required"])

    # 크롤링 과정에서 요구 기술(jobtech)이 아예 안 뽑힌 공고가 꽤 있다(제목에 "Java/Spring"이
    # 있어도 jobtech가 0건인 경우도 흔함) — 이 경우 gap도 항상 비어서, Gemini를 불러
    # "다 갖추셨어요!"라고 잘못 설명하게 두면 안 된다(실제로는 "비교할 데이터가 없다"가 맞는
    # 상황). Gemini 호출 자체를 건너뛰고 솔직한 안내만 돌려준다 — 토큰도 아낌.
    if not has_requirements:
        explanation = "이 공고는 요구 기술 정보가 등록돼 있지 않아서 비교 분석을 할 수 없어요. 다른 공고를 선택해보세요."
    else:
        accepted_profile = _get_or_create_accepted_profile(job_id, analysis["job"])
        explanation = _explain(analysis, accepted_profile)

    # 다시 생성하면 이전 로드맵은 교체한다(Spring Boot의 DELETE /roadmap/{jobId}와 같은 정책).
    _db().table("roadmap").delete().eq("user_id", uid).eq("job_id", job_id).execute()

    gap_items = list(analysis["gap"].items())  # [(tech_id, name), ...]
    steps = []
    if gap_items:
        rows = [
            {
                "user_id": uid,
                "job_id": job_id,
                "tech_id": tech_id,
                "step_order": i + 1,
                "is_completed": False,
            }
            for i, (tech_id, _name) in enumerate(gap_items)
        ]
        inserted = _db().table("roadmap").insert(rows).execute().data or []
        name_by_tech_id = dict(gap_items)
        steps = [
            {
                "id": row["id"],
                "techId": row["tech_id"],
                "techName": name_by_tech_id.get(row["tech_id"], ""),
                "stepOrder": row["step_order"],
                "isCompleted": row["is_completed"],
            }
            for row in inserted
        ]
        steps.sort(key=lambda s: s["stepOrder"])

    return {"explanation": explanation, "steps": steps, "hasRequirements": has_requirements}


# ---------------------------------------------------------------------------
# 2. API
# ---------------------------------------------------------------------------
app = FastAPI(title="Future Drive Roadmap")


@app.exception_handler(RuntimeError)
def _config_error(_request: Request, exc: RuntimeError) -> JSONResponse:
    print(f"[설정 오류] {exc}")
    return JSONResponse(status_code=500, content={"detail": f"서버 설정 오류: {exc}"})


class RoadmapRequest(BaseModel):
    job_id: int


class RoadmapStep(BaseModel):
    id: int
    techId: int
    techName: str
    stepOrder: int
    isCompleted: bool


class RoadmapResponse(BaseModel):
    explanation: str
    steps: list[RoadmapStep]
    hasRequirements: bool


@app.post("/api/roadmap", response_model=RoadmapResponse)
def roadmap_endpoint(req: RoadmapRequest, authorization: Optional[str] = Header(None)) -> RoadmapResponse:
    # _verify_user를 포함해 핸들러 전체를 감싼다 — 여기서 하나라도 안 잡힌 예외가 새면
    # FastAPI가 바디 없는 맨 "Internal Server Error" 500을 그대로 내보내서 프론트가 원인을
    # 전혀 못 보여준다(parse-pdf.py에서 같은 패턴의 버그를 먼저 발견해서 고쳤음).
    try:
        uid = _verify_user(authorization)
        result = generate_roadmap(uid, req.job_id)
    except HTTPException:
        raise
    except Exception as e:
        print(f"[roadmap 생성 실패] {type(e).__name__}: {e}")
        raise HTTPException(status_code=502, detail="로드맵 생성에 실패했어요. 잠시 후 다시 시도해주세요.")
    return RoadmapResponse(**result)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8001)
