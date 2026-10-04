"""Future Drive AI 챗봇 (FastAPI + Gemini) — Vercel Python 함수.

역할: 취업 컨설턴트 전문가. "네트워크 엔지니어 관련 기업 찾아줘" 같은 질문이 오면
Gemini가 search_jobs 함수를 호출해 Supabase job 테이블에서 실제 공고를 찾아 최대 10개
보여준다. 공고 목록은 반드시 DB 조회 결과로만 만들고, 모델이 지어내지 않게 한다.

채팅 기록(chat_session/chat_message)은 프론트엔드가 Supabase에 직접 저장하고, 이 서버는
매 요청마다 {message, history}를 받아 답변만 만들어 돌려준다 (상태 없음).

배포 (Vercel, Root Directory = frontend):
    이 파일이 frontend/api/ 안에 있어서 Vercel이 자동으로 Python 함수로 배포하고,
    사이트와 같은 도메인의 /api/chat 으로 연결된다. 패키지는 frontend/requirements.txt.
    환경 변수는 Vercel 대시보드(Settings → Environment Variables)에 등록한다:
        GEMINI_API_KEY, SUPABASE_URL, SUPABASE_SERVICE_KEY (+ 선택: GEMINI_MODEL)

로컬 개발:
    pip install -r frontend/requirements.txt
    프로젝트 루트의 .env 에 위 환경 변수를 채운다 (.env.example 참고)

    python frontend/api/chat.py          # http://127.0.0.1:8000 (vite 개발 서버가 /api 를 여기로 프록시)
    python frontend/api/chat.py --cli    # 서버 없이 터미널에서 바로 대화 테스트
"""

import os
import re
import sys
from functools import lru_cache
from pathlib import Path
from typing import Literal, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from google import genai
from google.genai import types
from pydantic import BaseModel
from supabase import create_client

# Windows 콘솔 기본 인코딩(cp949)이 한글 출력 중 깨지는 걸 방지.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# 로컬에선 프로젝트 루트(.env)에서 읽는다. Vercel엔 .env 파일이 없고, 대시보드에 등록한
# 환경 변수가 이미 들어와 있어서 이 줄은 아무것도 안 한다.
ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
MAX_JOBS = 10        # 한 번에 보여줄 공고 수
MAX_HISTORY = 20     # Gemini에 넘길 이전 대화 수 (너무 길면 토큰 낭비)


def _require_env(name: str, fallback: Optional[str] = None) -> str:
    value = os.getenv(name) or (os.getenv(fallback) if fallback else None)
    if not value:
        raise RuntimeError(
            f"환경 변수 {name} 가 없어. 로컬이면 {ROOT / '.env'} 에, "
            "Vercel이면 Settings → Environment Variables 에 등록해줘."
        )
    return value


# 클라이언트는 첫 요청 때 만든다. 파일을 불러오는 시점에 만들면 환경 변수가 빠졌을 때
# 함수 자체가 시작도 못 하고 죽어서(Vercel 500) 화면에선 원인을 알 수 없게 된다.
@lru_cache
def _gemini() -> genai.Client:
    return genai.Client(api_key=_require_env("GEMINI_API_KEY"))


@lru_cache
def _db():
    # URL은 공개값이라 프론트용으로 이미 등록된 VITE_SUPABASE_URL을 그대로 써도 된다.
    # service_role 키는 RLS 우회 키라 반드시 VITE_ 없이 따로 등록 — 공고 조회와 로그인 토큰 검증에만 쓴다.
    return create_client(
        _require_env("SUPABASE_URL", fallback="VITE_SUPABASE_URL"),
        _require_env("SUPABASE_SERVICE_KEY"),
    )

SYSTEM_PROMPT = f"""당신은 Future Drive의 취업 컨설턴트 전문가입니다.
IT 직무 취업을 준비하는 사용자의 질문에 친절하고 구체적으로 답합니다.

[채용공고 찾기]
- 사용자가 특정 직무/기업/기술 관련 공고나 기업을 찾아달라고 하면 반드시 search_jobs 함수를 호출하세요.
- keywords에는 공고 제목에 들어갈 법한 표현을 여러 개 넣으세요.
  띄어쓰기 변형과 영문 표기를 함께 넣으면 좋습니다.
  예) 네트워크엔지니어 → ["네트워크", "Network", "인프라"]
- 결과는 search_jobs가 돌려준 공고만 보여주세요. 목록에 없는 회사나 공고, 링크를 절대 지어내지 마세요.
- 최대 {MAX_JOBS}개까지, 아래 형식으로 번호를 붙여 나열하세요.
    1. 회사명 — 공고명
       경력: ... | 지역: ... | 마감: ...
       주요 기술: ... (없으면 이 줄 생략)
       링크: (url 그대로)
- 결과가 0건이면 솔직히 없다고 말하고, 다른 검색어를 제안하세요.

[일반 상담]
- 직무 설명, 준비 방법, 필요한 기술·자격증 같은 질문은 함수 없이 컨설턴트로서 답하세요.
- "합격 확률", "적합도 점수" 같은 근거 없는 수치는 만들지 마세요.

[형식]
- 답변은 채팅 말풍선에 그대로 표시됩니다. 마크다운 기호(**, #, 표)는 쓰지 말고 일반 텍스트로 쓰세요.
- 한국어로 답하세요."""


# ---------------------------------------------------------------------------
# 1. 공고 검색 (Gemini가 호출하는 함수)
# ---------------------------------------------------------------------------
JOB_COLUMNS = "id, title, career, address, due_date, url, company(name), jobtech(techstack(name))"


def _clean_keyword(keyword: str) -> str:
    # PostgREST or() 문법을 깨뜨리는 문자 제거, 띄어쓰기는 와일드카드로 —
    # "네트워크 엔지니어"로 검색해도 "네트워크엔지니어" 제목이 걸리게.
    keyword = re.sub(r"[%,()*\\\"]", "", keyword).strip()
    return re.sub(r"\s+", "%", keyword)


def _query_jobs(column: str, keywords: list, career: str, location: str,
                exclude_ids: list, limit: int) -> list:
    query = (
        _db().table("job")
        .select(JOB_COLUMNS)
        .eq("is_closed", False)
        .or_(",".join(f"{column}.ilike.%{kw}%" for kw in keywords))
    )
    if career == "신입":
        query = query.ilike("career", "신입")
    elif career == "경력":
        query = query.not_.ilike("career", "신입")
    if location:
        query = query.ilike("address", f"%{location}%")
    if exclude_ids:
        query = query.not_.in_("id", exclude_ids)
    return query.order("id", desc=True).limit(limit).execute().data or []


def search_jobs(keywords: list[str], career: str, location: str) -> dict:
    """채용공고 DB에서 진행 중인 공고를 검색한다.

    Args:
        keywords: 공고 제목에서 찾을 검색어 목록. 하나라도 포함되면 결과에 들어간다.
            예: ["네트워크", "Network", "인프라"]
        career: "신입", "경력" 중 하나. 사용자가 경력 조건을 말하지 않았으면 빈 문자열 "".
        location: 근무 지역 (예: "서울", "판교", "부산"). 말하지 않았으면 빈 문자열 "".

    Returns:
        count(찾은 개수)와 jobs(공고 목록: company, title, career, location, due_date, skills, url).
    """
    cleaned = [kw for kw in (_clean_keyword(k) for k in keywords) if kw]
    if not cleaned:
        return {"count": 0, "jobs": []}

    rows = _query_jobs("title", cleaned, career, location, [], MAX_JOBS)
    # 제목만으로 부족하면 본문(주요 업무/자격 요건 등)에서도 찾아 채운다
    if len(rows) < MAX_JOBS:
        rows += _query_jobs("description", cleaned, career, location,
                            [r["id"] for r in rows], MAX_JOBS - len(rows))

    jobs = [
        {
            "company": (row.get("company") or {}).get("name"),
            "title": row["title"],
            "career": row["career"],
            "location": row["address"],
            "due_date": row["due_date"] or "상시채용",
            "skills": [
                jt["techstack"]["name"] for jt in (row.get("jobtech") or []) if jt.get("techstack")
            ][:5],
            "url": row["url"],
        }
        for row in rows
    ]
    return {"count": len(jobs), "jobs": jobs}


# ---------------------------------------------------------------------------
# 2. 대화
# ---------------------------------------------------------------------------
def chat(message: str, history: list) -> str:
    """사용자 질문 하나에 대한 답변을 만든다.

    history: 이전 대화 [{"role": "user" | "ai", "text": "..."}] (오래된 것부터)
    """
    contents = [
        types.Content(
            role="user" if turn["role"] == "user" else "model",
            parts=[types.Part.from_text(text=turn["text"])],
        )
        for turn in history[-MAX_HISTORY:]
    ]
    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=message)]))

    # 파이썬 함수를 tools에 넘기면 SDK가 Gemini의 함수 호출 요청을 받아 직접 실행하고,
    # 그 결과를 다시 Gemini에게 넘겨 최종 답변까지 받아온다 (자동 함수 호출).
    response = _gemini().models.generate_content(
        model=MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[search_jobs],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(maximum_remote_calls=3),
        ),
    )
    return (response.text or "").strip() or "죄송해요, 답변을 만들지 못했어요. 다시 한 번 물어봐 주세요."


# ---------------------------------------------------------------------------
# 3. API — Vercel은 이 파일의 `app`을 찾아 /api/chat 요청을 그대로(경로 포함) 넘겨준다
# ---------------------------------------------------------------------------
app = FastAPI(title="Future Drive Chatbot")


@app.exception_handler(RuntimeError)
def _config_error(_request: Request, exc: RuntimeError) -> JSONResponse:
    # 환경 변수 누락 같은 설정 문제를 채팅창에 그대로 보여준다 (키 값 자체는 안 담김)
    print(f"[설정 오류] {exc}")
    return JSONResponse(status_code=500, content={"detail": f"서버 설정 오류: {exc}"})


class ChatTurn(BaseModel):
    role: Literal["user", "ai"]
    text: str


class ChatRequest(BaseModel):
    message: str
    history: list[ChatTurn] = []


class ChatResponse(BaseModel):
    answer: str


def _verify_user(authorization: Optional[str]) -> str:
    """프론트가 보낸 Supabase 로그인 토큰을 검증하고 user id를 돌려준다.

    로그인 안 한 사람이 API를 직접 호출해서 Gemini 사용량을 써버리는 걸 막는 용도.
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="로그인이 필요해요.")
    client = _db()  # 환경 변수 누락(RuntimeError)은 아래에서 삼키지 않고 위 핸들러로 보낸다
    try:
        result = client.auth.get_user(authorization.removeprefix("Bearer "))
    except Exception:
        result = None
    if not result or not result.user:
        raise HTTPException(status_code=401, detail="로그인이 만료됐어요. 다시 로그인해주세요.")
    return result.user.id


@app.post("/api/chat", response_model=ChatResponse)
def chat_endpoint(req: ChatRequest, authorization: Optional[str] = Header(None)) -> ChatResponse:
    # _verify_user를 포함해 핸들러 전체를 감싼다 — 안 그러면 여기서 안 잡힌 예외가 샐 때
    # FastAPI가 바디 없는 맨 "Internal Server Error" 500을 내보내서 프론트가 원인을 전혀
    # 못 보여준다(roadmap.py/parse-pdf.py에서 같은 패턴의 버그를 먼저 발견해서 고쳤음).
    try:
        _verify_user(authorization)
        message = req.message.strip()
        if not message:
            raise HTTPException(status_code=400, detail="질문이 비어 있어요.")
        answer = chat(message, [turn.model_dump() for turn in req.history])
    except HTTPException:
        raise
    except Exception as e:
        print(f"[chat 실패] {type(e).__name__}: {e}")
        raise HTTPException(status_code=502, detail="AI 응답 생성에 실패했어요. 잠시 후 다시 시도해주세요.")
    return ChatResponse(answer=answer)


def _run_cli() -> None:
    print("Future Drive 챗봇 (종료: 빈 줄 입력)")
    history = []
    while True:
        message = input("\n나: ").strip()
        if not message:
            break
        answer = chat(message, history)
        print(f"\n챗봇: {answer}")
        history += [{"role": "user", "text": message}, {"role": "ai", "text": answer}]


if __name__ == "__main__":
    if "--cli" in sys.argv:
        _run_cli()
    else:
        import uvicorn

        uvicorn.run(app, host="127.0.0.1", port=8000)
