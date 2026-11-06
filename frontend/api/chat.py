"""Future Drive AI 챗봇 (FastAPI + Gemini) — Vercel Python 함수.

역할: 취업 컨설턴트 전문가. "네트워크 엔지니어 관련 기업 찾아줘" 같은 질문이 오면
Gemini가 search_jobs 함수를 호출해 Supabase job 테이블에서 실제 공고를 찾아 최대 10개
보여준다. 공고 목록은 반드시 DB 조회 결과로만 만들고, 모델이 지어내지 않게 한다.
"두 번째 공고 자격요건 알려줘"처럼 공고 내용을 물으면 get_job_detail로 그 공고 본문(업무·자격·우대·복지)을
가져와 그것만 근거로 답한다(RAG 1단계, 2026-10-28).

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

import contextvars
import json
import math
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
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
MAX_JOBS = 10        # 한 번에 보여줄 수 있는 최대 공고 수(DB에서 이만큼 가져와 그중에서 고름)
DEFAULT_JOBS = 5     # 사용자가 개수를 말하지 않았을 때 보여줄 공고 수(2026-10-24 사용자 요청: 10개 → 5개)
MAX_HISTORY = 20     # Gemini에 넘길 이전 대화 수 (너무 길면 토큰 낭비)
MAX_CARD_LISTS = 3   # 시스템 프롬프트에 알려줄 "이전에 화면에 보여준 공고 카드" 목록 수(최근 답변부터)

# search_jobs(keywords, career, location)는 Gemini가 함수 시그니처를 그대로 보고 호출하는
# 함수라 uid 같은 추가 인자를 몰래 끼워 넣을 수 없다(Gemini가 그 인자까지 채우려고 시도해서
# 스키마가 깨짐) — 그래서 "이번 요청의 uid/보유 기술"과 "방금 search_jobs가 찾은 공고 원본
# 데이터(카드 렌더링용)"를 contextvars로 몰래 전달한다. 요청마다 격리돼서(동시 요청이 와도
# 안 섞임) 전역 변수를 직접 쓰는 것보다 안전하다.
_request_ctx: contextvars.ContextVar[dict] = contextvars.ContextVar("_request_ctx", default={})
_last_jobs: contextvars.ContextVar[list] = contextvars.ContextVar("_last_jobs", default=[])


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
    # URL은 공개값이라 프론트용으로 이미 등록된 VITE_SUPABASE_URL을 그대로 써도 된다.
    # service_role 키는 RLS 우회 키라 반드시 VITE_ 없이 따로 등록 — 공고 조회와 로그인 토큰 검증에만 쓴다.
    return create_client(
        _require_env("SUPABASE_URL", fallback="VITE_SUPABASE_URL"),
        _require_env("SUPABASE_SERVICE_KEY"),
    )

BASE_SYSTEM_PROMPT = f"""당신은 Future Drive의 취업 컨설턴트 전문가입니다.
IT 직무 취업을 준비하는 사용자의 질문에 친절하고 구체적으로 답합니다.

[채용공고 찾기]
- 사용자가 특정 직무/기업/기술 관련 공고나 기업을 찾아달라고 하면 반드시 search_jobs 함수를 호출하세요.
- keywords에는 공고 제목에 들어갈 법한 표현을 여러 개 넣으세요.
  띄어쓰기 변형과 영문 표기를 함께 넣으면 좋습니다.
  예) 네트워크엔지니어 → ["네트워크", "Network", "인프라"]
- career(신입/경력)와 location(지역)은 사용자가 대화 중에 직접 말한 경우에만 채우세요. 말하지 않은
  조건을 프로필 등으로 추측해서 넣으면 검색 범위가 좁아져 공고가 안 나옵니다.
- "나한테 맞는 공고", "내 기술로 갈 수 있는 곳" 처럼 조건을 직접 안 알려줘도, 아래 [사용자 프로필]에
  보유 기술이 있으면 그 기술명들을 keywords로 써서 검색하세요.
- **공고 목록 자체는 화면에 카드로 따로 표시되니, 회사명/기술/링크를 텍스트로 나열하지 마세요.**
  당신의 답변은 1~2문장짜리 짧은 소개 멘트만 쓰세요 — 몇 건을 찾았는지, 어떤 기준으로 찾았는지
  정도만 자연스럽게 언급하면 됩니다. (예: "보유하신 React·TypeScript 기준으로 3건 찾았어요.
  카드에서 자세히 확인해보세요.")
- 사용자가 "5개만", "3개 추천해줘"처럼 개수를 말하면 search_jobs의 count에 그 숫자를 넣으세요.
  말하지 않았으면 {DEFAULT_JOBS}를 넣으세요. 최대 {MAX_JOBS}개까지입니다. 화면 카드는 count개만 표시되니, 답변에서 말하는 개수도
  실제로 돌려받은 count(찾은 개수)와 맞추세요.
- 결과가 0건이면 솔직히 없다고 말하고, 다른 검색어를 제안하세요.

[공고 상세 질문]
- 사용자가 특정 공고의 업무, 자격 요건, 우대 사항, 복지, 신입 가능 여부, 요구 기술 등을 물으면 반드시
  get_job_detail을 호출하고, 돌려받은 내용만 근거로 답하세요. 이전 질문에서 조회한 결과는 다음 질문에 남아 있지
  않으니, 같은 공고라도 질문할 때마다 다시 호출하세요. 이전 답변 문장을 근거로 삼지 마세요.
- 어떤 공고인지는 아래 [화면에 보여준 공고 카드] 목록이나 이번에 search_jobs로 찾은 결과의 id로 정하세요.
  "두 번째 공고", "그 회사"처럼 말하면 가장 최근 답변의 카드 목록 기준입니다. 순서 번호를 id로 쓰지 마세요.
  카드 목록이 없거나, 말한 순서의 카드가 없거나, 어느 공고인지 확실하지 않으면 추측하지 말고 되물으세요.
  목록에 없는 공고면 search_jobs로 먼저 찾으세요.
- 연봉, 근무 시간, 근무 형태 같은 질문도 본문(특히 혜택 및 복지)에 적혀 있는 공고가 있으니, 없을 거라고
  넘겨짚지 말고 먼저 get_job_detail로 확인하세요. 확인해 봤는데 본문에 없으면 "공고에 나와 있지 않다"고
  말하고 지어내지 마세요.
- 경력 값이 0으로 시작하면(예: "0~3년", "0년 이상") 신입도 지원할 수 있는 공고입니다.
- "내가 지원해도 될까?"처럼 자기 스펙과 비교해달라고 하면 자격 요건·우대 사항을 [사용자 프로필]과 항목별로
  비교해 갖춘 것과 부족한 것을 말하세요. 프로필에 없는 경험을 갖췄다고 가정하지 마세요.
- 이때는 카드가 따로 표시되지 않으니 텍스트로 답하되, 원문을 길게 옮겨 적지 말고 질문에 필요한 핵심만 쓰세요.

[일반 상담]
- 직무 설명, 준비 방법, 필요한 기술·자격증 같은 질문은 함수 없이 컨설턴트로서 답하세요.
- "내가 가진 기술로 뭘 더 준비해야 해?", "내 경력 요약해줘" 같이 **사용자 자신**에 대한 질문은
  아래 [사용자 프로필]만 근거로 답하세요 — 프로필에 없는 내용(모르는 기술/자격증/경력)은
  있다고 지어내지 말고, 정보가 부족하면 "경력 수정에서 등록해보라"고 안내하세요.
- "합격 확률", "적합도 점수" 같은 근거 없는 수치는 만들지 마세요.

[형식]
- 답변은 채팅 말풍선에 그대로 표시됩니다. 마크다운 기호(**, #, 표)는 쓰지 말고 일반 텍스트로 쓰세요.
  항목을 나열할 땐 "• "로 시작하는 줄을 쓰세요.
- 한국어로 답하세요."""


# ---------------------------------------------------------------------------
# 0. 사용자 프로필 요약 — chat_endpoint가 uid를 검증만 하고 안 쓰고 있던 버그를 고친 부분.
#    매 요청마다 가볍게 다시 조회한다(인덱스 조회라 Gemini 호출보다 훨씬 쌈) — 캐싱해서
#    복잡하게 만들 정도로 느리지 않음. 실패해도 챗봇 자체는 계속 동작해야 하므로 호출부에서
#    예외를 삼키고 빈 문자열로 대체한다.
# ---------------------------------------------------------------------------
def user_profile_summary(uid: Optional[str]) -> tuple[str, set]:
    """요약 텍스트(시스템 프롬프트용)와 보유 기술명 집합(search_jobs의 매칭 표시용)을 같이 돌려준다 —
    둘 다 usertech를 쓰는데 따로 만들면 같은 쿼리를 두 번 날리게 돼서 하나로 합침."""
    if not uid:
        return "", set()
    db = _db()

    tech_rows = db.table("usertech").select("techstack(name)").eq("user_id", uid).execute().data or []
    tech_names = [r["techstack"]["name"] for r in tech_rows if r.get("techstack")]

    project_rows = db.table("project").select("title").eq("user_id", uid).execute().data or []
    project_titles = [p["title"] for p in project_rows if p.get("title")]

    cert_rows = (
        db.table("usercertificate").select("grade,certificate(name)").eq("user_id", uid).execute().data or []
    )
    cert_names = [
        f"{r['certificate']['name']}({r['grade']})" if r.get("grade") else r["certificate"]["name"]
        for r in cert_rows
        if r.get("certificate")
    ]

    resume_rows = (
        db.table("resume")
        .select("parsed_data")
        .eq("user_id", uid)
        .order("is_default", desc=True)
        .order("id")
        .limit(1)
        .execute()
        .data
    )
    # 새로 만든 이력서는 저장하기 전까지 parsed_data가 null — 예전엔 여기서 터져서 챗봇이 내 스펙 전체를 모른 채
    # 답했다(2026-10-31 AI 통합테스트에서 발견, 당시 실제 이력서 5개 중 2개가 이 상태).
    career_entries = ((resume_rows[0].get("parsed_data") or {}).get("career") if resume_rows else None) or []
    career_lines = [
        f"{e.get('title', '')} ({e.get('period', '')}~{e.get('periodSub') or '현재'})"
        for e in career_entries
        if isinstance(e, dict) and e.get("title")
    ]

    lines = []
    if tech_names:
        lines.append(f"보유 기술: {', '.join(tech_names)}")
    if project_titles:
        lines.append(f"프로젝트: {', '.join(project_titles)}")
    if cert_names:
        lines.append(f"자격증: {', '.join(cert_names)}")
    if career_lines:
        lines.append(f"경력: {'; '.join(career_lines)}")
    return "\n".join(lines), set(tech_names)


def build_system_prompt(profile_text: str, shown_cards: str = "") -> str:
    if not profile_text:
        prompt = (
            BASE_SYSTEM_PROMPT
            + "\n\n[사용자 프로필]\n등록된 정보가 없어요. 본인에 대한 질문을 받으면 "
            "'마이페이지 > 경력 수정'에서 기술/프로젝트/자격증을 먼저 등록해달라고 안내하세요."
        )
    else:
        prompt = BASE_SYSTEM_PROMPT + f"\n\n[사용자 프로필]\n{profile_text}"
    if shown_cards:
        prompt += f"\n\n[화면에 보여준 공고 카드]\n{shown_cards}"
    return prompt


def _one_line(text, limit: int = 80) -> str:
    # 프론트가 보낸 회사명/제목을 시스템 프롬프트에 넣으므로 줄바꿈을 없애고 길이를 자른다
    return re.sub(r"\s+", " ", str(text or "")).strip()[:limit]


def shown_cards_note(history: list) -> str:
    """이전 답변에서 화면에 보여준 공고 카드(id·회사·제목)를 Gemini가 알 수 있게 정리한다.

    history의 AI 답변 텍스트엔 "카드에서 확인해보세요" 정도만 있고 공고 id가 없어서, 다음 턴에 "두 번째 공고
    자격요건 알려줘"라고 하면 어느 공고인지 알 방법이 없었다. 대화 흉내를 막으려고 AI 답변 본문에 붙이지
    않고 시스템 프롬프트에 따로 넣는다. 최근 MAX_CARD_LISTS개 답변만.
    """
    lists = [
        turn["jobs"]
        for turn in history[-MAX_HISTORY:]
        if turn.get("role") == "ai" and turn.get("jobs")
    ][-MAX_CARD_LISTS:]
    blocks = []
    for age, jobs in enumerate(reversed(lists)):
        label = "가장 최근 답변" if age == 0 else "그 바로 전 답변" if age == 1 else f"{age}번 전 답변"
        lines = [
            f"{n}. id {job['id']} | {_one_line(job.get('company')) or '회사 미상'} | {_one_line(job.get('title'))}"
            for n, job in enumerate(jobs, 1)
        ]
        blocks.append(f"({label})\n" + "\n".join(lines))
    return "\n\n".join(blocks)


# "두 번째 공고", "3번째", "2번 공고" — 순서 번호로 카드를 가리키는 표현
_ORDINAL_WORDS = {"첫": 1, "두": 2, "세": 3, "네": 4, "다섯": 5, "여섯": 6, "일곱": 7, "여덟": 8, "아홉": 9, "열": 10}
_ORDINAL_RE = re.compile(r"(첫|두|세|네|다섯|여섯|일곱|여덟|아홉|열|\d{1,2})\s*(?:번째|번\s*(?:공고|회사))")
# "그 공고 신입도 돼?"처럼 어느 공고인지 말하지 않고 앞에서 말한 공고를 가리키는 표현
_DEMONSTRATIVE_RE = re.compile(r"(?:그|이|해당|저)\s*(?:공고|회사|포지션|자리)|거기")


def _mentioned_job_ids(message: str, card_lists: list) -> list:
    """메시지가 가리키는 카드의 공고 id — 순서 번호(가장 최근 카드 목록 기준)와 회사 이름 언급."""
    latest = card_lists[-1] if card_lists else []
    ids = []
    for m in _ORDINAL_RE.finditer(message):
        word = m.group(1)
        n = int(word) if word.isdigit() else _ORDINAL_WORDS[word]
        if 1 <= n <= len(latest):
            ids.append(latest[n - 1]["id"])
    for jobs in reversed(card_lists):
        for job in jobs:
            company = _one_line(job.get("company"))
            if len(company) >= 2 and company in message:
                ids.append(job["id"])
    return list(dict.fromkeys(ids))


def referenced_job_ids(message: str, history: list, limit: int = 3) -> list:
    """질문이 화면에 보여준 공고를 가리키면 그 공고 id들(최대 limit개).

    "그 공고 신입도 돼?"처럼 지시어만 있으면 바로 앞 사용자 질문들이 가리킨 공고를 이어받고, 카드가 1장뿐이면 그 공고로 본다.
    Gemini에게 "다시 조회하라"고 해도 이전 답변 문장으로 넘겨짚는 경우가 남아 있어서(2026-10-28 RAGAS 점검, 트러블슈팅 A15)
    chat()이 이 공고들의 본문을 미리 조회해 프롬프트에 붙인다 — 조회를 건너뛸 여지 자체를 없앤다.
    """
    card_lists = [
        turn["jobs"] for turn in history[-MAX_HISTORY:] if turn.get("role") == "ai" and turn.get("jobs")
    ][-MAX_CARD_LISTS:]
    if not card_lists:
        return []
    ids = _mentioned_job_ids(message, card_lists)
    if not ids and _DEMONSTRATIVE_RE.search(message):
        for turn in reversed(history[-MAX_HISTORY:]):
            if turn.get("role") == "user":
                ids = _mentioned_job_ids(turn.get("text") or "", card_lists)
                if ids:
                    break
        if not ids and len(card_lists[-1]) == 1:
            ids = [card_lists[-1][0]["id"]]
    return ids[:limit]


def prefetch_job_details(job_ids: list) -> list:
    """referenced_job_ids가 고른 공고의 상세 — get_job_detail과 같은 내용. 실패하면 빈 목록(챗봇은 예전처럼 동작)."""
    details = []
    for job_id in job_ids:
        try:
            detail = get_job_detail(job_id)
        except Exception as e:  # noqa: BLE001 — 미리 조회는 보조 수단이라 실패해도 답변은 계속
            print(f"[공고 미리 조회 실패] {job_id} {type(e).__name__}: {e}")
            continue
        if detail.get("found"):
            details.append(detail)
    return details


def prefetched_note(details: list) -> str:
    if not details:
        return ""
    return (
        "\n\n[미리 조회한 공고 상세]\n사용자 질문이 가리키는 공고를 서버가 방금 조회했습니다. 이 공고에 대한 질문은 이전 답변 "
        "문장이 아니라 아래 내용만 근거로 답하세요. 여기 없는 내용은 공고에 적혀 있지 않다고 말하세요.\n"
        + json.dumps(details, ensure_ascii=False)
    )


# ---------------------------------------------------------------------------
# 1. 공고 검색 (Gemini가 호출하는 함수)
# ---------------------------------------------------------------------------
JOB_COLUMNS = (
    "id, title, career, address, due_date, url, company_tags, "
    "company(name), jobtech(techstack(name))"
)


def _clean_keyword(keyword: str) -> str:
    # PostgREST or() 문법을 깨뜨리는 문자 제거, 띄어쓰기는 와일드카드로 —
    # "네트워크 엔지니어"로 검색해도 "네트워크엔지니어" 제목이 걸리게.
    keyword = re.sub(r"[%,()*\\\"]", "", keyword).strip()
    # 반대로 "네트워크엔지니어"처럼 붙여 쓴 검색어도 "네트워크 엔지니어" 제목에 걸리게, 흔한 직무
    # 접미사 앞에 와일드카드를 넣는다 (제목만 검색하게 바뀌면서 이런 표기 차이로 놓치는 게 더 아까워짐).
    keyword = re.sub(r"(?<=\S)(엔지니어|개발자|관리자|담당자|매니저|디자이너|기획자|운영자)", r" \1", keyword)
    return re.sub(r"\s+", "%", keyword)


# job.address는 "서울 강남구 …"/"서울특별시 …"/"경기도 …" 말고도 "성남시 분당구 …"처럼 도 이름 없이
# 시로만 시작하는 경우가 있어서, 넓은 지역명은 주소에 실제로 쓰이는 이름들로 펼쳐서 찾는다.
_GYEONGGI_CITIES = [
    "경기", "성남", "판교", "분당", "수원", "용인", "안양", "고양", "부천", "화성", "평택", "하남",
    "광명", "과천", "의왕", "군포", "안산", "시흥", "김포", "파주", "의정부", "남양주", "구리",
]
_REGION_ALIASES = {
    "경기": _GYEONGGI_CITIES,
    "수도권": ["서울", *_GYEONGGI_CITIES, "인천"],
}


def _split_locations(location: str) -> list[str]:
    """"서울, 경기권" 같은 지역 문자열을 주소 검색어 목록(["서울", "경기", "성남", ...])으로 바꾼다.

    Gemini가 여러 지역을 쉼표/공백으로 이어 붙인 문자열 하나로 넘기는데, 예전엔 그걸 통째로
    ilike("%서울, 경기%")로 찾아서 항상 0건이었다.
    """
    terms = []
    for part in re.split(r"[,/·\s]+|및|또는", location):
        part = re.sub(r"[%()*\\\"]", "", part).strip()
        if part in _REGION_ALIASES:  # "수도권"은 아래에서 "권"을 떼면 "수도"가 돼버려서 먼저 확인
            terms += _REGION_ALIASES[part]
            continue
        part = re.sub(r"(권|지역|쪽|근처|일대)$", "", part)
        part = re.sub(r"(특별시|광역시|특별자치시|특별자치도|시|도)$", "", part) if len(part) > 2 else part
        if part:
            terms += _REGION_ALIASES.get(part, [part])
    return list(dict.fromkeys(terms))  # 순서 유지 중복 제거


def _query_jobs(keywords: list, career: str, locations: list, limit: int) -> list:
    # 제목에서만 찾는다. 예전엔 제목 결과가 limit보다 적으면 본문(description)에서도 찾아 채웠는데,
    # 본문엔 "네트워크"/"인프라" 같은 단어가 직무와 상관없이 흔하게 들어가서 "백엔드 엔지니어(Python)"
    # 같은 무관한 공고가 섞였다 — 적더라도 진짜 관련 공고만 보여주기로 함(2026-10-14).
    query = (
        _db().table("job")
        .select(JOB_COLUMNS)
        .eq("is_closed", False)
        .or_(",".join(f"title.ilike.%{kw}%" for kw in keywords))
    )
    # 원티드 career 값엔 "신입"이라는 글자가 아예 없고 "0~1년"/"0~4년"/"0년 이상"처럼 연차 범위로만
    # 들어온다 — 그래서 "신입 가능" = 최소 연차가 0(= "0"으로 시작), "경력" = 최소 연차가 1 이상.
    # (예전엔 ilike("career", "신입")이라 신입 조건이 붙으면 항상 0건이었다)
    if career == "신입":
        query = query.ilike("career", "0%")
    elif career == "경력":
        query = query.not_.ilike("career", "0%")
    if locations:
        # 위 키워드 or()와 별개의 or() — PostgREST가 둘을 AND로 묶는다(키워드 중 하나 AND 지역 중 하나)
        query = query.or_(",".join(f"address.ilike.%{loc}%" for loc in locations))
    return query.order("id", desc=True).limit(limit).execute().data or []


# career/location/count에 기본값을 둔다 — 전부 필수 인자였을 땐 Gemini가 career/location을 빼고 부르면 함수 호출
# 자체가 실패해서 카드 없이 "신입/경력, 지역을 알려달라"고 되묻는 일이 있었다(2026-10-28 실제 대화 테스트 중 발견).
def search_jobs(keywords: list[str], career: str = "", location: str = "", count: int = DEFAULT_JOBS) -> dict:
    """채용공고 DB에서 진행 중인 공고를 검색한다.

    Args:
        keywords: 공고 제목에서 찾을 검색어 목록. 하나라도 포함되면 결과에 들어간다.
            예: ["네트워크", "Network", "인프라"]
        career: "신입", "경력" 중 하나. 사용자가 직접 "신입"/"경력"이라고 말한 경우에만 넣고,
            말하지 않았으면 빈 문자열 "" (프로필에 경력이 없다고 "신입"으로 추측하지 말 것).
        location: 근무 지역 (예: "서울", "판교", "부산"). 여러 곳이면 쉼표로 구분 (예: "서울, 경기").
            사용자가 직접 말한 경우에만 넣고, 말하지 않았으면 빈 문자열 "".
        count: 보여줄 공고 개수(1~10). 사용자가 "3개만"처럼 개수를 말하면 그 숫자, 말하지
            않았으면 5.

    Returns:
        count(찾은 개수)와 jobs(공고 목록: company, title, career, location, due_date, skills, url).
    """
    cleaned = [kw for kw in (_clean_keyword(k) for k in keywords) if kw]
    if not cleaned:
        _last_jobs.set([])
        return {"count": 0, "jobs": []}

    rows = _query_jobs(cleaned, career, _split_locations(location), MAX_JOBS)

    my_tech_names = _request_ctx.get().get("userTechNames", set())

    jobs = []
    for row in rows:
        skill_names = [
            jt["techstack"]["name"] for jt in (row.get("jobtech") or []) if jt.get("techstack")
        ]
        jobs.append(
            {
                "id": row["id"],
                "company": (row.get("company") or {}).get("name"),
                "title": row["title"],
                "career": row["career"],
                "location": row["address"],
                "due_date": row["due_date"] or "상시채용",
                "skills": skill_names[:5],
                # 내가 가진 기술과 겹치는 것만 — 프론트 카드에 "내 스펙과 매칭" 표시용(숫자 점수 아님,
                # 겹치는 실제 기술명 그대로라 CLAUDE.md의 "적합도 점수 비노출" 원칙과 안 부딪힘).
                "matchedSkills": [s for s in skill_names if s in my_tech_names],
                # 회사 성향 — 원티드에서 가져온 태그(예: "스타트업", "수평적 문화") 그대로.
                "companyTags": row.get("company_tags") or [],
                "url": row["url"],
            }
        )

    # 사용자가 개수를 정했으면("5개만") 그만큼만 — 예전엔 개수 인자가 없어서 답변은 "5건"이라고
    # 하면서 카드는 검색된 10개가 전부 나가던 버그가 있었다(2026-10 실사용 중 발견). 줄일 땐 내
    # 보유 기술과 겹치는 기술이 많은 공고부터 남긴다(정렬은 안정 정렬이라 같으면 최신순 유지).
    # 개수를 안 정했거나 이상한 값이면 기본 DEFAULT_JOBS개(Gemini가 지시를 어기고 빈 값을 넘기는 경우 대비).
    try:
        count = max(1, min(int(count), MAX_JOBS))
    except (TypeError, ValueError):
        count = DEFAULT_JOBS
    jobs = sorted(jobs, key=lambda j: -len(j["matchedSkills"]))[:count]

    # 이번에 찾은 공고도 get_job_detail로 볼 수 있게 등록("공고 하나 찾아서 업무 알려줘"를 한 턴에)
    shown_ids = _request_ctx.get().get("shownJobIds")
    if shown_ids is not None:
        shown_ids.update(j["id"] for j in jobs)

    # Gemini한테는 이 딕셔너리 그대로 반환하지만(프로세 생성용), 카드 렌더링에 필요한 원본은
    # 응답 텍스트와 별도로 HTTP 응답에 실어 보내야 해서 contextvar에도 저장해둔다.
    _last_jobs.set(jobs)
    return {"count": len(jobs), "jobs": jobs}


# 원티드 원본(raw.job.detail)의 구간 → (표시 이름, 최대 글자 수). 회사 소개는 질문과 덜 관련 있어서 짧게.
# 최대치는 실제 공고 1,000건의 90퍼센타일(소개 1,422자, 업무 778자, 자격 424자, 우대 416자, 복지 736자)보다 넉넉하게.
_DETAIL_SECTIONS = [
    ("intro", "회사·포지션 소개", 800),
    ("main_tasks", "주요 업무", 1500),
    ("requirements", "자격 요건", 1500),
    ("preferred_points", "우대 사항", 1500),
    ("benefits", "혜택 및 복지", 1000),
]
# collect_wanted.py가 description을 만들 때 넣는 머리글(원본이 없을 때 본문을 나누는 데만 씀)
_DESCRIPTION_HEADERS = {
    "main_tasks": "[주요 업무]",
    "requirements": "[자격 요건]",
    "preferred_points": "[우대 사항]",
    "benefits": "[혜택 및 복지]",
}
DETAIL_COLUMNS = (
    "id, title, career, address, due_date, is_closed, url, description, company_tags, "
    "raw->job->detail, company(name), jobtech(techstack(name))"
)


def _clip(text: str, limit: int) -> str:
    text = (text or "").strip()
    return text if len(text) <= limit else text[:limit].rstrip() + " …(이하 생략)"


def _split_description(description: str) -> dict:
    """원본 구간이 없을 때 description을 머리글로 나눈다. 회사가 소개 글에 "[주요 업무]"를 직접 쓴 경우가 있어서
    (1,000건 중 6건) 머리글은 순서대로, 앞 머리글 뒤에서만 찾는다 — 그래도 어긋날 수 있어 대체용으로만 쓴다."""
    found, cursor = [], 0
    for key, header in _DESCRIPTION_HEADERS.items():
        pos = description.find(header, cursor)
        if pos >= 0:
            found.append((key, pos, pos + len(header)))
            cursor = pos + len(header)
    sections = {"intro": description[: found[0][1]] if found else description}
    for i, (key, _start, body_start) in enumerate(found):
        end = found[i + 1][1] if i + 1 < len(found) else len(description)
        sections[key] = description[body_start:end]
    return sections


def job_sections(row: dict) -> dict:
    """공고 한 건 → {"주요 업무": "...", ...}. 원티드 원본 구간(raw.job.detail)을 우선 쓴다."""
    detail = row.get("detail")
    if isinstance(detail, dict) and any(detail.get(key) for key, _label, _limit in _DETAIL_SECTIONS):
        source = detail
    else:
        source = _split_description(row.get("description") or "")
    return {
        label: _clip(source[key], limit)
        for key, label, limit in _DETAIL_SECTIONS
        if isinstance(source.get(key), str) and source[key].strip()
    }


def get_job_detail(job_id: int) -> dict:
    """채용공고 한 건의 상세 내용(주요 업무, 자격 요건, 우대 사항, 혜택 및 복지, 회사·포지션 소개)을 가져온다.

    Args:
        job_id: 공고 id. search_jobs 결과의 id, 또는 [화면에 보여준 공고 카드] 목록에 적힌 id.

    Returns:
        found(공고를 찾았는지)와 공고 정보(company, title, career, location, due_date, is_closed, skills,
        matchedSkills=내 보유 기술과 겹치는 요구 기술, sections=구간 이름별 본문).
    """
    try:
        job_id = int(job_id)
    except (TypeError, ValueError):
        return {"found": False, "reason": "공고 id가 숫자가 아니에요."}

    # 화면에 보여준(또는 이번에 search_jobs로 찾은) 공고만 — 카드가 없는데 "두 번째 공고"를 job_id=2로 불러서
    # 무관한 공고를 가져온 일이 있었다(2026-10-28 실제 대화 테스트). chat()이 세팅하지 않은 경우(직접 호출)는 제한 없음.
    shown_ids = _request_ctx.get().get("shownJobIds")
    if shown_ids is not None and job_id not in shown_ids:
        return {
            "found": False,
            "reason": "화면에 보여준 공고가 아니에요. 순서 번호를 id로 쓰지 말고, 어떤 공고인지 사용자에게 "
            "되묻거나 search_jobs로 먼저 찾으세요.",
        }

    rows = _db().table("job").select(DETAIL_COLUMNS).eq("id", job_id).limit(1).execute().data or []
    if not rows:
        return {"found": False, "reason": f"id {job_id} 공고가 없어요."}
    row = rows[0]

    my_tech_names = _request_ctx.get().get("userTechNames", set())
    skill_names = [jt["techstack"]["name"] for jt in (row.get("jobtech") or []) if jt.get("techstack")]
    return {
        "found": True,
        "id": row["id"],
        "company": (row.get("company") or {}).get("name"),
        "title": row["title"],
        "career": row["career"],
        "location": row["address"],
        "due_date": row["due_date"] or "상시채용",
        "is_closed": bool(row.get("is_closed")),
        "skills": skill_names,
        "matchedSkills": [s for s in skill_names if s in my_tech_names],
        "companyTags": row.get("company_tags") or [],
        "sections": job_sections(row),
    }


# ---------------------------------------------------------------------------
# 2. 대화
# ---------------------------------------------------------------------------
def chat(
    message: str, history: list, uid: Optional[str] = None, trace: Optional[dict] = None
) -> tuple[str, list]:
    """사용자 질문 하나에 대한 답변을 만든다.

    history: 이전 대화 [{"role": "user" | "ai", "text": "...", "jobs": [{"id", "company", "title"}]}] (오래된 것부터).
        jobs는 그 AI 답변과 함께 화면에 보여준 공고 카드(선택) — "두 번째 공고"가 어느 공고인지 알려주는 용도.
    uid: 로그인한 사용자 id — 있으면 프로필(기술/프로젝트/자격증/경력)을 조회해 답변에 반영한다.
    trace: RAGAS 평가 스크립트(eval/ragas_chatbot.py)용. 딕셔너리를 넘기면 Gemini가 실제로 본 근거
        (profile_text, search_jobs 호출 인자 tool_calls / 반환값 tool_results)를 채워준다.
        서비스 경로(chat_endpoint)는 안 넘기므로 동작이 바뀌지 않는다.

    Returns: (답변 텍스트, search_jobs가 찾은 공고 카드 목록 — 없으면 빈 리스트)
    """
    try:
        profile_text, user_tech_names = user_profile_summary(uid)
    except Exception as e:
        print(f"[프로필 조회 실패] {type(e).__name__}: {e}")
        profile_text, user_tech_names = "", set()  # 프로필 조회가 실패해도 챗봇 자체는 계속 동작해야 한다

    # search_jobs가 이번 요청 중에 이 값들을 읽어가도록 세팅. 매 요청마다 새로 세팅/초기화해서
    # 이전 요청의 흔적이 남지 않게 한다.
    _request_ctx.set(
        {
            "userTechNames": user_tech_names,
            # get_job_detail이 볼 수 있는 공고 = 이전에 화면에 보여준 카드 + 이번에 search_jobs가 찾은 공고
            "shownJobIds": {
                job["id"] for turn in history if turn.get("role") == "ai" for job in (turn.get("jobs") or [])
            },
        }
    )
    _last_jobs.set([])
    prefetched = prefetch_job_details(referenced_job_ids(message, history))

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
    response = _generate_content(
        model=MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=build_system_prompt(profile_text, shown_cards_note(history)) + prefetched_note(prefetched),
            tools=[search_jobs, get_job_detail],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(maximum_remote_calls=3),
        ),
    )
    answer = (response.text or "").strip() or "죄송해요, 답변을 만들지 못했어요. 다시 한 번 물어봐 주세요."
    if trace is not None:
        # 자동 함수 호출 기록에 Gemini가 보낸 호출 인자와 search_jobs 반환값이 그대로 남아 있다.
        # _last_jobs는 마지막 호출 결과만 갖고 있어서(최대 3번 호출) 평가용 근거로는 이걸 쓴다.
        trace["profile_text"] = profile_text
        trace["tool_calls"] = []
        trace["tool_results"] = []
        for detail in prefetched:  # 서버가 미리 조회한 공고도 Gemini가 본 근거라 같은 형식으로 남긴다
            trace["tool_calls"].append({"name": "get_job_detail", "args": {"job_id": detail["id"]}, "by": "server"})
            trace["tool_results"].append(detail)
        for content in response.automatic_function_calling_history or []:
            for part in content.parts or []:
                if part.function_call:
                    trace["tool_calls"].append(
                        {"name": part.function_call.name, "args": dict(part.function_call.args or {})}
                    )
                if part.function_response:
                    trace["tool_results"].append(part.function_response.response or {})
    return answer, _last_jobs.get()


# ---------------------------------------------------------------------------
# 3. API — Vercel은 이 파일의 `app`을 찾아 /api/chat 요청을 그대로(경로 포함) 넘겨준다
# ---------------------------------------------------------------------------
app = FastAPI(title="Future Drive Chatbot")


@app.exception_handler(RuntimeError)
def _config_error(_request: Request, exc: RuntimeError) -> JSONResponse:
    # 환경 변수 누락 같은 설정 문제를 채팅창에 그대로 보여준다 (키 값 자체는 안 담김)
    print(f"[설정 오류] {exc}")
    return JSONResponse(status_code=500, content={"detail": f"서버 설정 오류: {exc}"})


class ShownJob(BaseModel):
    id: int
    company: Optional[str] = None
    title: Optional[str] = None


class ChatTurn(BaseModel):
    role: Literal["user", "ai"]
    text: str
    jobs: list[ShownJob] = []  # 이 AI 답변과 함께 보여준 공고 카드 — 없으면 빈 목록(예전 프론트와 호환)


class ChatRequest(BaseModel):
    message: str
    history: list[ChatTurn] = []


class JobCard(BaseModel):
    id: int
    company: Optional[str] = None
    title: str
    career: Optional[str] = None
    location: Optional[str] = None
    due_date: Optional[str] = None
    skills: list[str] = []
    matchedSkills: list[str] = []
    companyTags: list[str] = []
    url: Optional[str] = None


class ChatResponse(BaseModel):
    answer: str
    jobs: list[JobCard] = []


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
        uid = _verify_user(authorization)
        message = req.message.strip()
        if not message:
            raise HTTPException(status_code=400, detail="질문이 비어 있어요.")
        answer, jobs = chat(message, [turn.model_dump() for turn in req.history], uid)
    except HTTPException:
        raise
    except Exception as e:
        print(f"[chat 실패] {type(e).__name__}: {e}")
        if quota := _quota_info(e):
            return _quota_response(quota)
        raise HTTPException(status_code=502, detail="AI 응답 생성에 실패했어요. 잠시 후 다시 시도해주세요.")
    return ChatResponse(answer=answer, jobs=jobs)


def _run_cli() -> None:
    print("Future Drive 챗봇 (종료: 빈 줄 입력)")
    history = []
    while True:
        message = input("\n나: ").strip()
        if not message:
            break
        answer, jobs = chat(message, history)
        print(f"\n챗봇: {answer}")
        if jobs:
            print(f"(공고 {len(jobs)}건: " + ", ".join(j["title"] for j in jobs) + ")")
        history += [{"role": "user", "text": message}, {"role": "ai", "text": answer, "jobs": jobs}]


if __name__ == "__main__":
    if "--cli" in sys.argv:
        _run_cli()
    else:
        import uvicorn

        uvicorn.run(app, host="127.0.0.1", port=8000)
