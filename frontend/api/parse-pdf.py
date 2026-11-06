"""Future Drive 이력서 PDF 파싱 (FastAPI + PyMuPDF + Gemini) — Vercel Python 함수.

역할: 사용자가 올린 이력서 PDF에서 텍스트를 뽑아(PyMuPDF) Gemini에게 구조화를 맡긴다.
DB에 저장하지 않고 구조화된 JSON만 돌려준다 — 실제 저장은 프론트가 Resume.jsx의 편집
화면에 미리 채워 넣고, 사용자가 확인/수정한 뒤 기존 저장 버튼(PUT /resume/{id})으로
한다. "파싱 결과를 사용자 확인 없이 그대로 DB에 써버리면 안 된다"는 원칙 때문.

CLAUDE.md 2번 항목 "이력서 파싱: PyMuPDF + PaddleOCR" 중 PaddleOCR(스캔본 OCR)은 이번
버전에 안 넣었다 — PaddleOCR은 모델 파일이 커서(수백 MB) Vercel 서버리스 함수 용량
제한에 안 맞고, 실제 이력서 PDF는 거의 다 텍스트 레이어가 있는 파일(한글/워드 export)이라
PyMuPDF만으로 충분하다고 판단함. 텍스트 레이어가 없는 스캔본(사진을 PDF로 만든 경우)은
텍스트 추출이 거의 안 되므로 422로 명확히 안내한다(조용히 빈 값으로 실패하지 않음).

배포 (Vercel, Root Directory = frontend):
    frontend/api/ 안에 있어서 Vercel이 자동으로 Python 함수로 배포하고, 같은 도메인의
    /api/parse-pdf 로 연결된다. 환경 변수는 chat.py/roadmap.py와 동일:
        GEMINI_API_KEY, SUPABASE_URL, SUPABASE_SERVICE_KEY (+ 선택: GEMINI_MODEL)

로컬 개발:
    pip install -r frontend/requirements.txt
    python frontend/api/parse-pdf.py          # http://127.0.0.1:8002
    (vite.config.js가 /api/parse-pdf 요청을 여기로 프록시)
"""

import math
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Optional

import pymupdf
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
MIN_TEXT_LENGTH = 50  # 이보다 짧으면 텍스트 레이어가 없는 스캔본으로 간주

# Resume.jsx의 SECTIONS와 같은 의미의 period/periodSub/title/note 자리 설명 — 그대로
# Gemini에게 알려줘서 프론트가 기대하는 모양 그대로 채워 넣게 한다.
SYSTEM_PROMPT = """당신은 이력서 PDF 텍스트에서 정보를 추출하는 도구입니다. 아래 형식으로
JSON을 만드세요. 이력서에 없는 항목은 빈 문자열("") 또는 빈 배열([])로 두세요. 절대 내용을
지어내지 마세요 — 텍스트에 실제로 있는 내용만 추출하세요.

- personal: name(이름), birth(생년월일, YYYY-MM-DD 형식 — 모르면 빈 문자열), phone(연락처),
  address(주소).
- education(학력): 각 항목은 period(입학년도), periodSub(졸업년도 — 재학/졸업예정이면 빈 문자열),
  title("학교명 / 전공" 형식으로 합쳐서 하나로), note(평균 학점 — 없으면 빈 문자열).
- career(경력): period(입사년월), periodSub(퇴사년월 — 재직 중이면 빈 문자열),
  title("회사명 / 직무" 형식으로 합쳐서 하나로), note(담당 업무 요약).
- project(프로젝트): period(시작일), periodSub(종료일 — 진행 중이면 빈 문자열), title(프로젝트명),
  note(주요 역할 / 사용 기술).
- license(자격증): period(취득일), periodSub(발급기관), title(자격증명),
  note(등급/점수 — 없으면 빈 문자열).
- skills(보유 기술): 각 항목은 period에 기술명 하나만, title에 숙련도나 짧은 설명(없으면 빈
  문자열). periodSub와 note는 항상 빈 문자열로 둡니다."""


def _require_env(name: str, fallback: Optional[str] = None) -> str:
    value = os.getenv(name) or (os.getenv(fallback) if fallback else None)
    if not value:
        raise RuntimeError(
            f"환경 변수 {name} 가 없어. 로컬이면 {ROOT / '.env'} 에, "
            "Vercel이면 Settings → Environment Variables 에 등록해줘."
        )
    return value


@lru_cache
def _gemini(timeout_ms: Optional[int] = None) -> genai.Client:
    # Gemini가 503(서버 과부하, "high demand")/429(분당 한도)를 내면 바로 실패시키지 않고
    # 1초→2초 간격으로 최대 2번 더 자동 재시도한다(그래도 503이면 아래 대체 모델로 넘어감) — 2026-10 로컬 테스트 중 추천학습
    # 생성이 503으로 연달아 실패해서 추가(일시적 과부하라 잠깐 뒤 다시 부르면 대부분 성공).
    return genai.Client(
        api_key=_require_env("GEMINI_API_KEY"),
        http_options=types.HttpOptions(
            timeout=timeout_ms,
            retry_options=types.HttpRetryOptions(
                attempts=3,
                initial_delay=1,
                max_delay=4,
                http_status_codes=[429, 500, 502, 503],
            )
        ),
    )


# 기본 모델(gemini-3.1-flash-lite, preview)이 Google 쪽 과부하로 503을 길게 내는 경우가 있어서
# (2026-10 발표 전 로컬 테스트 중 재시도를 넣어도 계속 실패) 그때는 대체 모델로 부른다 — 같은
# 시점에 대체 모델은 정상 응답하는 것을 확인함. 결과 형식은 같은 계열 모델이라 동일.
# - 한 번 503이 나면 1분 동안은 기본 모델을 건너뛰고 바로 대체 모델을 쓴다(매 호출마다 막힌
#   모델을 재시도하느라 응답이 57초까지 늘어났던 문제).
# - 에러 없이 그냥 아주 느리게 응답하는 경우도 있어서(비교분석 1번에 279초 걸린 적 있음) 기본
#   모델은 MAIN_TIMEOUT_MS(12초) 안에 답이 없으면 끊고 대체 모델로 넘어간다(이것도 1분 동안 유지).
# - 대체 모델은 답하기 전 "생각" 단계가 있는 모델이라 느려서 thinking_level을 low로 낮춘다.
MAIN_TIMEOUT_MS = 12_000  # 2026-10-24: 25초 → 12초(Gemini 최소 허용 10초). 평소 응답은 2~5초
FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3-flash-preview")
_main_model_down_until = 0.0
# 대체 모델도 막힐 수 있다 — 무료 티어에선 gemini-3-flash가 하루 20회 한도라 금방 소진된다(2026-10-24
# 테스트 중 실제로 소진). 대체 모델이 한도 초과/과부하로 실패하면 그 시각까지는 대체 모델을 쓰지 않고
# 기본 모델을 시간 제한 없이 끝까지 기다린다(느려도 실패보다는 낫다).
FALLBACK_COOLDOWN_SECONDS = 600
_fallback_down_until = 0.0


def _fallback_usable() -> bool:
    return time.time() >= _fallback_down_until


def _is_unavailable(e: Exception) -> bool:
    """잠깐 기다리면 풀리는 실패 — 과부하(503), 시간 초과(504), 사용량 한도(429)."""
    text = str(e)
    return any(code in text for code in ("503", "UNAVAILABLE", "DEADLINE_EXCEEDED", "429", "RESOURCE_EXHAUSTED"))


# Gemini 사용량 한도(429)를 다 쓰면 화면이 "언제 다시 쓸 수 있는지" 팝업을 띄운다(2026-11-03). 그 시각을 여기서
# 계산해 응답에 quota={"kind", "retryAt"}로 실어 보낸다. 하루 한도(오류의 quotaId에 "PerDay")는 미국 태평양 시간
# 자정에 초기화되고, 분당 한도는 Gemini가 알려주는 retryDelay(예: "37s")만큼 기다리면 된다.
QUOTA_MESSAGES = {
    "daily": "오늘 AI 사용량을 다 썼어요.",
    "minute": "AI 요청이 몰려서 잠깐 쉬어야 해요.",
}


def _pacific_offset_hours(utc_now: datetime) -> int:
    # Windows엔 시간대 DB(tzdata)가 없어 zoneinfo를 못 써서 미국 서머타임 규칙을 직접 계산한다:
    # 3월 둘째 일요일 02:00 PST(=10:00 UTC) ~ 11월 첫째 일요일 02:00 PDT(=09:00 UTC)는 UTC-7, 나머지는 UTC-8.
    def sunday(month: int, nth: int) -> datetime:
        first = datetime(utc_now.year, month, 1, tzinfo=timezone.utc)
        return first + timedelta(days=(6 - first.weekday()) % 7 + 7 * (nth - 1))

    dst_start = sunday(3, 2) + timedelta(hours=10)
    dst_end = sunday(11, 1) + timedelta(hours=9)
    return -7 if dst_start <= utc_now < dst_end else -8


def _next_pacific_midnight(utc_now: datetime) -> datetime:
    wall = utc_now + timedelta(hours=_pacific_offset_hours(utc_now))
    midnight = wall.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    guess = midnight - timedelta(hours=_pacific_offset_hours(utc_now))
    # 오늘 새벽 2시에 서머타임이 바뀌는 날이면 자정의 오프셋이 지금과 달라서, 자정 시점의 오프셋으로 다시 계산
    return midnight - timedelta(hours=_pacific_offset_hours(guess))


def _quota_info(e: Exception, utc_now: Optional[datetime] = None) -> Optional[dict]:
    """사용량 한도 오류면 {"kind": "daily"|"minute", "retryAt": ISO 시각}, 아니면 None."""
    text = str(e)
    if getattr(e, "code", None) != 429 and "RESOURCE_EXHAUSTED" not in text:
        return None
    utc_now = utc_now or datetime.now(timezone.utc)
    if "PerDay" in text:
        return {"kind": "daily", "retryAt": _next_pacific_midnight(utc_now).isoformat()}
    m = re.search(r"retryDelay\W+(\d+(?:\.\d+)?)s", text)
    wait = math.ceil(float(m.group(1))) if m else 60
    return {"kind": "minute", "retryAt": (utc_now + timedelta(seconds=wait)).isoformat()}


def _quota_response(quota: dict) -> JSONResponse:
    return JSONResponse(status_code=429, content={"detail": QUOTA_MESSAGES[quota["kind"]], "quota": quota})


def _fallback_failed(e: Exception) -> None:
    global _fallback_down_until, _main_model_down_until
    _fallback_down_until = time.time() + FALLBACK_COOLDOWN_SECONDS
    _main_model_down_until = 0.0
    print(f"[대체 모델 {FALLBACK_MODEL} 사용 불가({type(e).__name__}) — 10분 동안 기본 모델만 사용, 시간 제한 없이 기다림]")


def _fallback_config(kwargs: dict):
    config = kwargs.get("config") or types.GenerateContentConfig()
    if config.thinking_config is None:
        config = config.model_copy(update={"thinking_config": types.ThinkingConfig(thinking_level="low")})
    return config


def _generate_content(**kwargs):
    global _main_model_down_until
    if time.time() >= _main_model_down_until or not _fallback_usable():
        # 대체 모델을 못 쓰는 동안엔 시간 제한을 걸어봐야 갈아탈 곳이 없어서, 제한 없이 기다린다.
        client = _gemini(MAIN_TIMEOUT_MS) if _fallback_usable() else _gemini()
        try:
            return client.models.generate_content(**kwargs)
        except Exception as e:
            # 시간 제한을 넘기면 Gemini가 504 DEADLINE_EXCEEDED로 끊는다(직접 확인함).
            timed_out = "DEADLINE_EXCEEDED" in str(e) or "timeout" in type(e).__name__.lower()
            overloaded = "503" in str(e) or "UNAVAILABLE" in str(e)
            if kwargs.get("model") == FALLBACK_MODEL or not (timed_out or overloaded) or not _fallback_usable():
                raise
            _main_model_down_until = time.time() + 60
            reason = "응답 지연" if timed_out else "과부하(503)"
            print(f"[{kwargs.get('model')} {reason} — 1분 동안 대체 모델 {FALLBACK_MODEL} 사용]")

    try:
        return _gemini().models.generate_content(
            **{**kwargs, "model": FALLBACK_MODEL, "config": _fallback_config(kwargs)}
        )
    except Exception as e:
        if not _is_unavailable(e):
            raise
        _fallback_failed(e)
        return _gemini().models.generate_content(**kwargs)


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
# 1. PDF → 텍스트
# ---------------------------------------------------------------------------
def extract_text(pdf_bytes: bytes) -> str:
    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"PDF 파일을 열 수 없어요: {e}")
    try:
        return "\n".join(page.get_text() for page in doc)
    finally:
        doc.close()


# ---------------------------------------------------------------------------
# 2. 텍스트 → 구조화된 JSON (Gemini)
# ---------------------------------------------------------------------------
class Entry(BaseModel):
    period: str = ""
    periodSub: str = ""
    title: str = ""
    note: str = ""


class Personal(BaseModel):
    name: str = ""
    birth: str = ""
    phone: str = ""
    address: str = ""


class ParsedResume(BaseModel):
    personal: Personal = Personal()
    education: list[Entry] = []
    career: list[Entry] = []
    project: list[Entry] = []
    license: list[Entry] = []
    skills: list[Entry] = []


def parse_resume_text(text: str) -> ParsedResume:
    response = _generate_content(
        model=MODEL,
        contents=text,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=ParsedResume,
        ),
    )
    return ParsedResume.model_validate_json(response.text)


# ---------------------------------------------------------------------------
# 3. API
# ---------------------------------------------------------------------------
app = FastAPI(title="Future Drive Resume Parser")


@app.exception_handler(RuntimeError)
def _config_error(_request: Request, exc: RuntimeError) -> JSONResponse:
    print(f"[설정 오류] {exc}")
    return JSONResponse(status_code=500, content={"detail": f"서버 설정 오류: {exc}"})


@app.post("/api/parse-pdf", response_model=ParsedResume)
async def parse_pdf_endpoint(request: Request, authorization: Optional[str] = Header(None)) -> ParsedResume:
    _verify_user(authorization)

    # extract_text/parse_resume_text 안에서 안 잡힌 예외가 하나라도 새면 FastAPI가 바디 없는
    # 맨 "Internal Server Error" 500을 그대로 내보내서, 프론트가 원인을 전혀 못 보여준다 —
    # 그래서 이 핸들러 전체를 감싸서 항상 detail이 있는 JSON 에러로 바꿔준다.
    try:
        file_bytes = await request.body()
        if not file_bytes:
            raise HTTPException(status_code=400, detail="파일이 비어있어요.")

        text = extract_text(file_bytes)
        if len(text.strip()) < MIN_TEXT_LENGTH:
            raise HTTPException(
                status_code=422,
                detail="PDF에서 텍스트를 거의 못 찾았어요. 스캔한 이미지 PDF는 아직 지원하지 않아요 "
                "— 워드/한글에서 PDF로 내보낸 파일로 시도해주세요.",
            )

        return parse_resume_text(text)
    except HTTPException:
        raise
    except Exception as e:
        print(f"[PDF 파싱 실패] {type(e).__name__}: {e}")
        if quota := _quota_info(e):
            return _quota_response(quota)
        raise HTTPException(status_code=502, detail="이력서 분석에 실패했어요. 잠시 후 다시 시도해주세요.")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8002)
