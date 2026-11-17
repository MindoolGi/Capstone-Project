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

# 공고 벡터 검색(RAG 2단계, 2026-11-03) — job.embedding은 Claude Code Files/backfill_job_embedding.py가 같은 모델·차원으로
# 채운다(공고 쪽은 RETRIEVAL_DOCUMENT, 질문 쪽은 RETRIEVAL_QUERY). 이 값보다 덜 비슷한 공고는 버린다 — 벡터 검색은
# 무관한 공고라도 "가장 가까운 순"으로 항상 뭔가를 돌려줘서, 기준이 없으면 "적더라도 진짜 관련 공고만"(2026-10-14
# 사용자 결정)이 깨진다.
EMBED_MODEL = "gemini-embedding-001"
EMBED_DIM = 1024
# 2026-11-04 전체 백필 후 실제 질문으로 보정: 관련 공고가 있는 질문 6개는 상위 30위까지 0.653~0.735(거의 다 맞는 공고),
# "부산 신입 백엔드"에서 따라 나온 무관한 공고(사업기획·CS 접수)는 0.568~0.588. 점수만으로 완벽히 갈리진 않는다 —
# "소 키우는 일"에 "자산관리 팀장"이 0.684로 1위였다(맞는 공고가 거의 없는 질문). 그런 건 키워드 결과와 합칠 때 순위로 밀린다.
VECTOR_MIN_SIMILARITY = 0.65
RRF_K = 60  # 키워드·벡터 두 순위를 합칠 때(Reciprocal Rank Fusion) 쓰는 표준 상수
# 합칠 때 벡터 쪽 가중치(2026-11-06 평가 후 1 → 2). 키워드 결과는 관련도순이 아니라 최신순이라, 같은 비중으로 합치면 제목에
# 단어만 걸린 무관한 공고("게임 클라이언트" → "게임 마케터")가 위로 섞였다. 질의 30개 사람·AI 채점으로 딱 맞는 공고 비율(상위 5개)
# 74.7% → 88.0%(질의별 13승 2패, 부호검정 p=0.007). 벡터 단독·키워드 후보 재정렬과 결과가 같아서 구조를 덜 바꾸는 이 방식을 골랐다.
# 근거·한계: eval/retrieval/README.md, docs/research/관련연구_및_평가설계.md (Bruch et al. 2023: 합칠 때 비중 조절이 중요)
KEYWORD_WEIGHT = 1.0
VECTOR_WEIGHT = 2.0

# search_jobs(keywords, career, location)는 Gemini가 함수 시그니처를 그대로 보고 호출하는
# 함수라 uid 같은 추가 인자를 몰래 끼워 넣을 수 없다(Gemini가 그 인자까지 채우려고 시도해서
# 스키마가 깨짐) — 그래서 "이번 요청의 uid/보유 기술"과 "방금 search_jobs가 찾은 공고 원본
# 데이터(카드 렌더링용)"를 contextvars로 몰래 전달한다. 요청마다 격리돼서(동시 요청이 와도
# 안 섞임) 전역 변수를 직접 쓰는 것보다 안전하다.
_request_ctx: contextvars.ContextVar[dict] = contextvars.ContextVar("_request_ctx", default={})
_last_jobs: contextvars.ContextVar[list] = contextvars.ContextVar("_last_jobs", default=[])
# analyze_role_requirements가 만든 "직무 준비 항목 선택" 버튼 데이터 — 답변 아래에 버튼으로 그린다(없으면 None)
_last_widget: contextvars.ContextVar[Optional[dict]] = contextvars.ContextVar("_last_widget", default=None)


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
- query에는 사용자가 원하는 일을 한 문장으로 풀어 쓰세요. 제목에 직무명이 없는 공고도 업무 내용으로 찾습니다.
  예) "데이터로 서비스 개선하는 일 하고 싶어" → query="데이터를 분석해서 서비스 개선 방향을 제안하는 일"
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

[직무 준비 상담]
- 사용자가 "OO가 되고 싶어", "OO 직무로 취업하려면 뭘 해야 해?", "OO에 필요한 스펙·자격증 알려줘"처럼 목표 직무를 말하며
  무엇을 준비할지 물으면 analyze_role_requirements를 호출하세요. keywords는 search_jobs와 같은 규칙으로, query에는 그 직무가
  하는 일을 한 문장으로 쓰세요. 공고 자체를 찾아달라는 요청이면 search_jobs를 쓰세요.
- 돌려받은 집계만 근거로 2~3문장으로 답하세요: 그 직무 공고 몇 건(sampleSize)을 살펴봤는지, 가장 많이 적혀 있던 것 2~3개,
  owned에 있는 이미 갖춘 항목은 뺐다는 것. 집계에 없는 기술·자격증을 필요하다고 덧붙이지 마세요.
- 항목 전체는 화면에 고를 수 있는 버튼으로 따로 보여주니 텍스트로 나열하지 마세요. 마지막은 "아래에서 준비하고 싶은 항목을
  골라 '선택 완료'를 누르면 공부 계획을 같이 짜 드릴게요."처럼 안내하세요.
- sampleSize가 0이거나 techs·certificates가 모두 비었으면 공고에서 공통 항목을 찾지 못했다고 말하고 다른 직무 이름을 물어보세요.

[일반 상담]
- 직무가 하는 일, 포트폴리오·면접 준비 방법, 특정 자격증이 도움이 되는지 같은 일반 질문은 함수 없이 컨설턴트로서 답하세요.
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


# 직무 접미사만 있는 검색어 — Gemini가 ["기술지원", "고객지원", "엔지니어"]처럼 끼워 넣으면 "엔지니어"가 들어간
# 모든 제목(머신러닝 엔지니어, 백엔드 엔지니어…)이 걸려서, 다른 검색어가 있을 땐 뺀다 (2026-11-04 RAGAS에서 발견).
_GENERIC_TITLE_WORDS = {
    "엔지니어", "개발자", "관리자", "담당자", "매니저", "디자이너", "기획자", "운영자", "채용", "공고", "직무",
    "engineer", "developer", "manager", "designer",
}


def _drop_generic_keywords(cleaned: list[str]) -> list[str]:
    specific = [kw for kw in cleaned if kw.replace("%", " ").strip().lower() not in _GENERIC_TITLE_WORDS]
    return specific or cleaned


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


def _embed_query(text: str) -> list[float]:
    response = _gemini(MAIN_TIMEOUT_MS).models.embed_content(
        model=EMBED_MODEL,
        contents=text[:2000],
        config=types.EmbedContentConfig(output_dimensionality=EMBED_DIM, task_type="RETRIEVAL_QUERY"),
    )
    return response.embeddings[0].values


def _vector_job_ids(query: str, career: str, locations: list, limit: int) -> list:
    """질문과 뜻이 가까운 공고 id(가까운 순). 제목에 검색어가 없어도 업무·자격 요건 내용이 비슷하면 찾는다.

    job.embedding 컬럼/match_jobs 함수가 아직 없거나(docs/supabase_schema.sql 25번 미적용), 임베딩이 한도(429) 등으로
    실패하면 []를 돌려준다 — 그러면 예전처럼 키워드 검색 결과만으로 답한다.
    """
    try:
        rows = (
            _db()
            .rpc(
                "match_jobs",
                {
                    "query_embedding": _embed_query(query),
                    "match_count": limit,
                    "career_filter": career if career in ("신입", "경력") else "",
                    "location_terms": locations,
                },
            )
            .execute()
            .data
            or []
        )
    except Exception as e:
        print(f"[벡터 검색 실패 — 키워드 검색 결과만 사용] {type(e).__name__}: {e}")
        return []
    return [row["id"] for row in rows if row["similarity"] >= VECTOR_MIN_SIMILARITY]


def _rrf_merge(*rankings: list, weights: Optional[tuple] = None) -> list:
    """여러 순위 목록을 Reciprocal Rank Fusion으로 합친다 — 양쪽에 다 나온 공고가 위로 오고, 점수가 같으면 먼저
    나온 목록(키워드 결과) 순서를 따른다. 키워드 결과(최신순)와 벡터 결과(유사도)는 점수 척도가 달라서 순위만 쓴다.
    weights를 주면 목록마다 weight/(k+순위)로 비중을 다르게 준다(가중 RRF)."""
    weights = weights or (1.0,) * len(rankings)
    scores: dict = {}
    for ids, weight in zip(rankings, weights):
        for rank, job_id in enumerate(ids):
            scores[job_id] = scores.get(job_id, 0.0) + weight / (RRF_K + rank + 1)
    return sorted(scores, key=lambda job_id: -scores[job_id])


def _fetch_jobs(ids: list) -> list:
    return _db().table("job").select(JOB_COLUMNS).in_("id", ids).execute().data or []


# career/location/count에 기본값을 둔다 — 전부 필수 인자였을 땐 Gemini가 career/location을 빼고 부르면 함수 호출
# 자체가 실패해서 카드 없이 "신입/경력, 지역을 알려달라"고 되묻는 일이 있었다(2026-10-28 실제 대화 테스트 중 발견).
# query는 맨 뒤에 둔다 — 기존 호출(테스트 등)이 앞의 인자들을 순서대로 넘기고 있어서.
def search_jobs(
    keywords: list[str], career: str = "", location: str = "", count: int = DEFAULT_JOBS, query: str = ""
) -> dict:
    """채용공고 DB에서 진행 중인 공고를 검색한다. 제목 키워드 검색과 내용(업무·자격 요건) 의미 검색을 함께 한다.

    Args:
        keywords: 공고 제목에서 찾을 검색어 목록. 하나라도 포함되면 결과에 들어간다.
            예: ["네트워크", "Network", "인프라"]
        career: "신입", "경력" 중 하나. 사용자가 직접 "신입"/"경력"이라고 말한 경우에만 넣고,
            말하지 않았으면 빈 문자열 "" (프로필에 경력이 없다고 "신입"으로 추측하지 말 것).
        location: 근무 지역 (예: "서울", "판교", "부산"). 여러 곳이면 쉼표로 구분 (예: "서울, 경기").
            사용자가 직접 말한 경우에만 넣고, 말하지 않았으면 빈 문자열 "".
        count: 보여줄 공고 개수(1~10). 사용자가 "3개만"처럼 개수를 말하면 그 숫자, 말하지
            않았으면 5.
        query: 사용자가 원하는 일을 설명하는 한국어 문장 한 개. 공고의 업무·자격 요건 내용과 비교하는 데 쓴다.
            지역·신입/경력·개수는 빼고 일의 내용만. 예: "데이터를 분석해서 서비스 개선 방향을 제안하는 일"

    Returns:
        count(찾은 개수)와 jobs(공고 목록: company, title, career, location, due_date, skills, url).
    """
    cleaned = _drop_generic_keywords([kw for kw in (_clean_keyword(k) for k in keywords) if kw])
    # query를 안 넘겼으면 검색어로 대신한다(와일드카드는 공백으로)
    query = (query or "").strip() or " ".join(kw.replace("%", " ") for kw in cleaned).strip()
    if not cleaned and not query:
        _last_jobs.set([])
        return {"count": 0, "jobs": []}

    locations = _split_locations(location)
    keyword_rows = _query_jobs(cleaned, career, locations, MAX_JOBS) if cleaned else []
    vector_ids = _vector_job_ids(query, career, locations, MAX_JOBS)
    by_id = {row["id"]: row for row in keyword_rows}
    missing = [job_id for job_id in vector_ids if job_id not in by_id]
    if missing:
        by_id.update({row["id"]: row for row in _fetch_jobs(missing)})
    order = _rrf_merge(
        [row["id"] for row in keyword_rows], vector_ids, weights=(KEYWORD_WEIGHT, VECTOR_WEIGHT)
    )[:MAX_JOBS]
    rows = [by_id[job_id] for job_id in order if job_id in by_id]

    my_tech_names = _request_ctx.get().get("userTechNames", set())
    # 이름을 글자 그대로 비교하면 "aws"/"AWS", "NodeJS"/"Node.js"가 안 겹쳐서 비교분석(보유)과 카드(미일치)가
    # 어긋났다(2026-11-17) — 비교분석과 같은 _tech_key로 비교하고, 카드엔 공고 쪽 표기를 그대로 보여준다
    my_tech_keys = {_tech_key(n) for n in my_tech_names}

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
                "matchedSkills": [s for s in skill_names if _tech_key(s) in my_tech_keys],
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
        "matchedSkills": [s for s in skill_names if _tech_key(s) in {_tech_key(n) for n in my_tech_names}],
        "companyTags": row.get("company_tags") or [],
        "sections": job_sections(row),
    }


# ---------------------------------------------------------------------------
# 1-2. 직무 준비 (2026-11-04) — "백엔드 개발자가 되고 싶은데 뭘 해야 해?"에, 그 직무 공고들이 공통으로 요구하는 기술·자격증을
#      실제 공고에서 세어서 돌려준다. 이미 가진 것은 빼고, 화면엔 골라서 공부 계획을 만들 수 있는 버튼으로 보여준다.
#      "N건 중 M건에 적혀 있다"는 공고를 센 사실이라 CLAUDE.md 6번(근거 없는 점수 비노출)과 부딪히지 않는다.
# ---------------------------------------------------------------------------
ROLE_SAMPLE_KEYWORD = 100   # 제목 키워드로 가져올 공고 수(최신순)
ROLE_SAMPLE_VECTOR = 50     # 업무 내용(벡터 검색)으로 더 가져올 공고 수 — match_jobs 최대치
ROLE_MAX_TECHS = 8
ROLE_MAX_CERTS = 6
ROLE_MIN_TECH_SHARE = 0.10  # 살펴본 공고의 10% 이상에 적힌 기술만 "공통"으로 본다
# 자격증은 공고에 적히는 일 자체가 드물어서(회계 100건 중 전산회계 11건) 기술보다 낮게 — 예전엔 비율 없이 2건이면 떠서
# 뜻 검색으로 섞여 들어온 다른 직무 공고 2건만으로도 엉뚱한 자격증이 뜰 수 있었다(2026-11-17)
ROLE_MIN_CERT_SHARE = 0.05
ROLE_COLUMNS = "id, title, description, raw->job->detail, jobtech(techstack(name))"

# 공고 본문에서 자격증 이름 찾기 — 이름이 정해진 것(영문 약어 등)은 목록으로, "OO기사"·"OO관리사"처럼 이름 규칙이 있는 건
# 끝말로 찾는다. 자격 요건·우대 사항 구간만 본다(회사 소개·복지 문구가 걸려서 22%가 오매칭된 jobtech 보정의 교훈).
_KNOWN_CERTS = [
    ("SQLD", r"SQLD|SQL\s*개발자"),
    ("SQLP", r"SQLP|SQL\s*전문가"),
    ("ADsP", r"ADsP|데이터\s*분석\s*준전문가"),
    ("ADP", r"(?<![A-Za-z])ADP(?![A-Za-z])|데이터\s*분석\s*전문가"),
    ("CCNA", r"CCNA"),
    ("CCNP", r"CCNP"),
    ("CCIE", r"CCIE"),
    ("AWS 자격증", r"AWS\s*(?:Certified|자격|SAA|SAP|DVA|SOA|솔루션즈?\s*아키텍트)"),
    ("CKA", r"(?<![A-Za-z])CKA(?![A-Za-z])"),
    ("CKAD", r"(?<![A-Za-z])CKAD(?![A-Za-z])"),
    ("RHCSA", r"RHCSA"),
    ("RHCE", r"(?<![A-Za-z])RHCE(?![A-Za-z])"),
    ("LPIC", r"LPIC"),
    ("리눅스마스터", r"리눅스\s*마스터"),
    ("CISSP", r"CISSP"),
    ("CISA", r"(?<![A-Za-z])CISA(?![A-Za-z])"),
    ("PMP", r"(?<![A-Za-z])PMP(?![A-Za-z])"),
    ("컴퓨터활용능력", r"컴퓨터\s*활용\s*능력|컴활"),
    ("전산회계", r"전산\s*회계"),
    ("전산세무", r"전산\s*세무"),
    ("한국사능력검정시험", r"한국사\s*능력\s*검정|한국사\s*자격"),
    ("GTQ", r"(?<![A-Za-z])GTQ(?![A-Za-z])"),
    ("MOS", r"(?<![A-Za-z])MOS(?![A-Za-z])"),
    ("TOEIC", r"TOEIC|토익"),
    ("OPIc", r"OPIc|오픽"),
    ("TOEFL", r"TOEFL|토플"),
    ("JLPT", r"JLPT"),
    ("HSK", r"(?<![A-Za-z])HSK(?![A-Za-z])"),
    # 회계사·세무사·노무사는 이름 앞 "공인"이 아래 _CERT_PREFIX_NOISE에 지워지고 남는 글자가 없어서 끝말 규칙으로는
    # 못 잡았다(2026-11-17) — 정해진 이름으로 찾는다. "회계사무소"·"세무사무실"은 뒤 글자로 거른다.
    # 영문 "CPA"는 안 본다 — 마케팅 공고의 성과 지표 CPA(전환당 비용)가 회계사로 잡혔다(실제 마케팅 공고 3건)
    ("공인회계사", r"(?<![가-힣A-Za-z])(?:한국\s*)?(?:공인\s*)?회계사(?![무원])"),
    ("세무사", r"(?<![가-힣])세무사(?![무원])"),
    ("공인노무사", r"(?<![가-힣])(?:공인\s*)?노무사(?![무원])"),
]
_KNOWN_CERT_PATTERNS = [(name, re.compile(pattern, re.IGNORECASE)) for name, pattern in _KNOWN_CERTS]
# 끝말 뒤에 이런 글자가 오면 자격증이 아니다: 관리사원, 기사님, 회계사무소, 분석사업 …
# 이름과 끝말은 붙어 있어야 한다 — 예전엔 띄어쓰기 하나를 허용해서 "홍보 기사 작성 경험"이 "홍보기사"로 잡혔다(2026-11-17).
_CERT_SUFFIX = re.compile(
    r"([가-힣A-Za-z0-9]{2,15}?)(기술사|산업기사|기능장|기능사|기사|관리사|분석사)(?![원님단들업무])"
)
_CERT_PREFIX_NOISE = re.compile(r"^(?:우대|관련|자격증|자격|소지|보유|및|또는|등|필수|국가|공인)+")
# 끝말 앞이 이런 일반 단어뿐이면 자격증이 아니다 — 실제 회계 공고에서 "경험회계사"가 잡힌 일(2026-11-17)
_GENERIC_CERT_PREFIXES = {
    "경험", "경력", "업무", "담당", "해당", "전문", "우수", "현직", "신입", "홍보", "작성", "기획", "취재", "인터넷", "온라인",
    "산업",  # "정보통신기사/산업기사"의 단독 "산업기사"가 "산업"+"기사"로 잡혔다(실제 네트워크 공고)
}
_NOT_CERTS = {
    "운전기사", "배송기사", "택배기사", "설치기사", "수리기사", "방문기사", "현장기사", "서비스기사", "출동기사",
    "관련기사", "보도기사", "신문기사", "뉴스기사",
}


def extract_certificates(text: str) -> set[str]:
    """공고 글에서 자격증 이름을 찾는다(공백 없는 표준 이름). 공고에 실제로 적힌 것만 — 모델이 지어낸 이름이 끼어들 수 없다."""
    text = (text or "").replace("(산업)기사", "기사")
    found = {name for name, pattern in _KNOWN_CERT_PATTERNS if pattern.search(text)}
    for match in _CERT_SUFFIX.finditer(text):
        prefix = _CERT_PREFIX_NOISE.sub("", match.group(1))
        name = prefix + match.group(2)
        if len(prefix) >= 2 and prefix not in _GENERIC_CERT_PREFIXES and name not in _NOT_CERTS:
            found.add(name)
    return found


def _tech_key(name: str) -> str:
    # "Node.js"/"nodejs", "Spring Boot"/"springboot"를 같게 본다(roadmap.py의 기술명 비교와 같은 규칙)
    return re.sub(r"[\s.\-_]", "", (name or "").lower())


def _cert_key(name: str) -> str:
    return re.sub(r"\s+", "", name or "").lower()


def aggregate_role_requirements(rows: list, owned_techs: set, owned_certs: set) -> dict:
    """공고 행들 → 공통 요구 기술·자격증(공고 수 많은 순)과 이미 가진 것.

    owned_techs/owned_certs: _tech_key/_cert_key로 바꾼 내 보유 기술·자격증.
    한 공고에 같은 이름이 여러 번 나와도 한 번으로 센다(공고 수를 세는 것).
    """
    tech_counts: dict = {}
    cert_counts: dict = {}
    for row in rows:
        names = {jt["techstack"]["name"] for jt in (row.get("jobtech") or []) if jt.get("techstack")}
        for name in names:
            tech_counts[name] = tech_counts.get(name, 0) + 1
        sections = job_sections(row)
        text = "\n".join(sections.get(label, "") for label in ("자격 요건", "우대 사항"))
        for name in extract_certificates(text):
            cert_counts[name] = cert_counts.get(name, 0) + 1

    sample = len(rows)
    min_tech = max(2, round(sample * ROLE_MIN_TECH_SHARE)) if sample >= 10 else 1
    min_cert = max(2, round(sample * ROLE_MIN_CERT_SHARE)) if sample >= 10 else 1
    owned = []

    def pick(counts: dict, minimum: int, limit: int, key, owned_keys: set) -> list:
        items = []
        for name, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
            if count < minimum:
                break
            if key(name) in owned_keys:
                owned.append(name)
                continue
            if len(items) < limit:
                items.append({"name": name, "count": count})
        return items

    techs = pick(tech_counts, min_tech, ROLE_MAX_TECHS, _tech_key, owned_techs)
    certs = pick(cert_counts, min_cert, ROLE_MAX_CERTS, _cert_key, owned_certs)
    return {"sampleSize": sample, "techs": techs, "certificates": certs, "owned": owned}


def _owned_cert_keys(uid: Optional[str]) -> set:
    if not uid:
        return set()
    rows = _db().table("usercertificate").select("certificate(name)").eq("user_id", uid).execute().data or []
    names = [r["certificate"]["name"] for r in rows if r.get("certificate")]
    # "SQL 개발자"로 등록했어도 공고 쪽 표준 이름 "SQLD"와 같게 보도록 같은 규칙으로 한 번 더 읽는다
    keys = {_cert_key(n) for n in names}
    for name in names:
        keys |= {_cert_key(c) for c in extract_certificates(name)}
    return keys


def _role_job_rows(keywords: list, query: str) -> list:
    ids = []
    if keywords:
        ids = [
            row["id"]
            for row in _db().table("job").select("id").eq("is_closed", False)
            .or_(",".join(f"title.ilike.%{kw}%" for kw in keywords))
            .order("id", desc=True).limit(ROLE_SAMPLE_KEYWORD).execute().data or []
        ]
    if query:
        ids += [job_id for job_id in _vector_job_ids(query, "", [], ROLE_SAMPLE_VECTOR) if job_id not in ids]
    if not ids:
        return []
    return _db().table("job").select(ROLE_COLUMNS).in_("id", ids).execute().data or []


def analyze_role_requirements(role: str, keywords: list[str], query: str = "") -> dict:
    """사용자가 되고 싶은 직무의 채용공고들을 모아, 공통으로 요구하는 기술과 자격증을 공고 수로 집계한다.
    사용자가 이미 가진 기술·자격증은 빼고 owned에 따로 담는다.

    Args:
        role: 목표 직무 이름 (예: "백엔드 개발자", "데이터 분석가")
        keywords: 그 직무 공고 제목에서 찾을 검색어 목록. search_jobs와 같은 규칙. 예: ["백엔드", "Backend", "서버 개발"]
        query: 그 직무가 하는 일을 설명하는 한국어 문장 한 개. 예: "서버와 API를 개발하고 운영하는 일"

    Returns:
        sampleSize(살펴본 공고 수), techs/certificates([{name, count}] — count는 그 항목이 적힌 공고 수, 많은 순),
        owned(사용자가 이미 가져서 뺀 항목 이름).
    """
    ctx = _request_ctx.get()
    cleaned = _drop_generic_keywords([kw for kw in (_clean_keyword(k) for k in keywords or []) if kw])
    query = (query or "").strip() or " ".join(kw.replace("%", " ") for kw in cleaned).strip()
    role = _one_line(role, 40) or _one_line(query, 40)
    rows = _role_job_rows(cleaned, query) if (cleaned or query) else []

    owned_techs = {_tech_key(n) for n in ctx.get("userTechNames", set())}
    try:
        owned_certs = _owned_cert_keys(ctx.get("uid"))
    except Exception as e:
        print(f"[보유 자격증 조회 실패 — 빼지 않고 진행] {type(e).__name__}: {e}")
        owned_certs = set()
    result = aggregate_role_requirements(rows, owned_techs, owned_certs)

    items = [{"kind": "tech", **t} for t in result["techs"]] + [{"kind": "cert", **c} for c in result["certificates"]]
    _last_widget.set(
        {"type": "role_options", "goal": role, "sampleSize": result["sampleSize"], "items": items, "owned": result["owned"]}
        if items
        else None
    )
    return {"role": role, **result}


# ---------------------------------------------------------------------------
# 1-3. 공부 계획 — 버튼으로 고른 항목 → (공부 시간·자격증 시험 일정 묻기) → 할 일 생성·저장.
#      자격증 시험 접수일·시험일은 사용자가 시행 기관 공지를 보고 직접 입력한다(2026-11-04 사용자 결정) — 챗봇이 날짜를 지어내지 않게.
#      날짜 배치·캘린더 저장은 공휴일 데이터가 있는 프론트(src/studySchedule.js)가 한다 — 추천학습의 "캘린더에 넣기"와 같은 구조.
# ---------------------------------------------------------------------------
MAX_STUDY_ITEMS = 8

# 목표 깊이(2026-11-07, 사용자 결정) — 사람 채점에서 "Java를 저렇게 빨리 다 공부할 수 있나? 실전으로 딥하게 가면 빡세지 않나"는 지적.
# 계획이 어디까지 가는지(입문·과제·실무)를 밝히지 않아 '다 배운다'처럼 보였다. 사용자가 깊이를 고르고, 계획마다 "마치면 할 수 있는 것"과
# "실무 수준까지 더 필요한 것"을 같이 보여준다.
LEARNING_DEPTHS = {
    "basic": ("맛보기", "핵심 개념과 작은 실습까지만 — 면접에서 개념을 설명하고 간단한 예제를 직접 돌려 볼 수 있는 수준. 과제(미니 프로젝트) 단계는 할 일 1개로 짧게."),
    "project": ("과제 완성", "공고를 본뜬 작은 과제 하나를 직접 완성해 보는 수준(입문 + 실제 적용)."),
    "job": ("실무 대비", "과제를 완성한 뒤 실무에서 쓰는 깊이까지 — 하위 주제마다 테스트 코드, 예외·오류 처리, 성능·보안 고려, 배포·모니터링,"
            " 코드 정리 같은 심화 할 일을 더하세요."),
}


def depth_key(depth) -> str:
    return depth if depth in LEARNING_DEPTHS else "project"


def depth_line(depth) -> str:
    label, rule = LEARNING_DEPTHS[depth_key(depth)]
    return f"[목표 깊이] {label} — {rule}"



STUDY_PLAN_SYSTEM_PROMPT = """당신은 Future Drive의 취업 컨설턴트 전문가입니다. 목표 직무를 준비하는 사용자가 고른 항목(기술·자격증)마다
공부 계획을 강의 계획서처럼 단계별로 세우세요.

- 기간을 먼저 정하지 말고, 내용부터 세우세요. 이 항목을 [목표 직무]·[목표 공고]에 쓸 수준으로 익히는 데 필요한 것을
  빠짐없이 단계별 할 일로 쓰고, 할 일마다 실제로 드는 시간을 hours(시간 단위 숫자)로 추정하세요. 기간(며칠)은 그 시간과
  [공부 시간]으로 프로그램이 계산합니다 — todo 문장에 "(3일)" 같은 기간 표시는 쓰지 마세요.
- 기술은 "학습"(핵심 개념) → "실습"(직접 연습) → "미니 프로젝트"(작은 결과물) 순서로 2~3단계.
- 자격증은 "개념 정리"(출제 범위 공부) → "기출 풀이"(기출문제 풀고 오답 정리) → "마무리"(모의고사·약점 복습) 순서로 3단계.
  실기 시험이 따로 있는 자격증이면 "실기 대비" 단계를 하나 더 써도 됩니다.
- 할 일 하나는 한두 번 앉아서 끝낼 수 있는 크기로 쪼개세요(hours가 하루 공부 시간의 2배를 넘으면 나누세요). 할 일 개수에 제한은
  없습니다 — 필요한 만큼 쓰세요. 예: "EC2 서버 구축" 하나 대신 "EC2 인스턴스 만들고 SSH로 접속하기"(2시간), "보안 그룹에서
  필요한 포트만 열기"(1시간), "서버에 FastAPI 설치하고 hello API 띄우기"(3시간)처럼. 미니 프로젝트도 "구조 설계와 폴더 만들기" →
  "핵심 기능 1 만들기" → "기능 2 붙이기" → "배포" → "결과 정리"처럼 나누세요.
- 내용을 빠뜨리지 않게, 먼저 이 항목에서 [목표 공고](없으면 [목표 직무]) 업무에 실제로 쓰이는 하위 주제를 빠짐없이 떠올리고
  (기술이면 보통 6~12개 — 예: AWS면 IAM·VPC·EC2·S3·RDS·Lambda·API Gateway·모니터링·비용 관리 중 업무에 필요한 것),
  하위 주제마다 "이해하기" 할 일과 "직접 해 보기" 할 일을 쓰세요. 자격증이면 출제 과목·영역마다 개념 정리와 문제 풀이를 쓰세요.
- hours는 [지원자 수준]에서 처음 해 보는 사람이 실제로 걸리는 시간으로 넉넉히 잡으세요(검색·오류 해결 시간 포함).
  기준: 개념 하나 이해하고 정리 2~3시간, 설정·실습 하나 3~4시간, 프로젝트 기능 하나 4~8시간(나눠서), 기출 1회분 풀고 오답 정리 3~4시간.
- 할 일 문장은 그날 할 구체적인 동작과 남는 결과물로 쓰세요. "개념 정리", "아키텍처 학습"처럼 뭉뚱그리지 말고
  "EC2·S3·RDS·Lambda 차이를 표 1장으로 정리하기"처럼 쓰세요. "핵심 개념", "주요 서비스", "기본 구조", "전반"처럼 무엇인지
  안 보이는 말 대신 실제 이름(서비스·문법·명령·시험 과목)을 넣고, "파악", "숙지", "알아보기"로 끝내지 마세요.
  나쁜 예: "AWS 핵심 클라우드 개념 및 주요 서비스 구성 파악" → 좋은 예: "리전·가용 영역·IAM 사용자를 콘솔에서 확인하고 그림 1장으로 정리하기".
- 기술의 "미니 프로젝트" 단계는 프로젝트 하나를 정해 project에 이름(title)과 무엇을 만드는지 한 줄(summary)을 쓰고, 그 단계의 할 일은
  모두 그 프로젝트를 만드는 순서로 쓰세요(공고 업무를 본뜬 작은 결과물, 예: "S3 정적 웹사이트 + Lambda 방명록 API").
  자격증이면 project는 null.
- [공부할 수 있는 날]이 적힌 항목은 시험 전에 끝나야 합니다. hours 합이 (공부할 수 있는 날 × 하루 공부 시간)을 넘으면
  덜 중요한 할 일을 빼세요(시간을 줄여 적지 마세요).
- 시험 과목명·출제 범위는 확실할 때만 쓰고, 확실하지 않으면 "출제 기준 확인 후 과목별 개념 정리"처럼 일반적으로 쓰세요.
  특정 교재·강의 이름은 지어내지 마세요. 시험 날짜는 쓰지 마세요(날짜는 따로 넣습니다).
- 각 할 일(todo)은 20~45자 정도의 짧은 한 문장으로, 끝나면 무언가 만들어지거나 확인할 수 있는 작업으로 쓰세요.
- 할 일마다 detail에 50~120자로 자세한 설명을 쓰세요: 무엇을 어떤 순서로 하는지, 끝나면 무엇이 남거나 어떻게 확인하는지.
- [목표 깊이]에 맞추세요. 맛보기면 미니 프로젝트를 짧게, 실무 대비면 하위 주제마다 테스트·예외 처리·성능·배포 같은 심화 할 일을 더하세요.
- 항목마다 overview에 2~3문장으로 계획 설명을 쓰세요: 이 항목이 목표에 왜 필요한지, 계획이 어떤 흐름으로 가는지.
- 항목마다 outcome에 [목표 깊이]까지 이 계획을 마치면 실제로 할 수 있게 되는 것을 1~2문장으로 쓰세요(과장하지 말고, 입문이면 입문이라고).
  beyond에 [목표 직무]·[목표 공고]가 요구하는 실무 수준까지 이 계획 뒤에 더 필요한 것을 1~2문장으로 쓰세요.
  [목표 공고]가 주어지면 그 공고의 업무·자격 요건과 연결해서 쓰되, 공고에 없는 내용을 지어내지 마세요.
- name에는 [고른 항목]의 이름을 글자 그대로, 항목 하나당 계획 하나씩 쓰세요.
- 반드시 아래 JSON 형식으로만 답하세요 — 다른 설명이나 마크다운 코드 블록 표시 없이 JSON만 출력하세요.

[{"name": "항목 이름", "overview": "계획 설명", "outcome": "마치면 할 수 있는 것", "beyond": "실무 수준까지 더 필요한 것", "project": {"title": "프로젝트 이름", "summary": "무엇을 만드는지 한 줄"}, "stages":[{"stage": "학습", "todos": [{"todo": "할 일1", "hours": 2, "detail": "자세한 설명"}, ...]}, ...]}, ...]"""

# 모델이 어떤 항목을 빠뜨렸을 때 넣는 기본 할 일 — 고른 항목이 계획에서 조용히 사라지지 않게.
# 하루 분량(최대 2일)으로(2026-11-07 — 할 일 하나가 5~10일이라 캘린더에 같은 제목이 날마다 반복돼 막막했다)
_FALLBACK_TODOS = {
    "tech": [
        ("학습", "(1일) {name} 공식 문서의 시작 가이드 따라 하기"),
        ("학습", "(1일) {name} 핵심 개념 5가지를 노트 1장으로 정리하기"),
        ("실습", "(2일) {name}로 작은 예제 하나 직접 만들어 보기"),
    ],
    "cert": [
        ("개념 정리", "(1일) {name} 출제 기준 확인하고 과목별 목차 만들기"),
        ("개념 정리", "(2일) {name} 1과목 핵심 개념 정리하기"),
        ("개념 정리", "(2일) {name} 나머지 과목 핵심 개념 정리하기"),
        ("기출 풀이", "(2일) {name} 최근 기출 1회분 풀고 오답 노트 만들기"),
        ("기출 풀이", "(2일) {name} 기출 1회분 더 풀고 틀린 유형 정리하기"),
        ("마무리", "(1일) {name} 모의고사로 약점 과목 복습하기"),
    ],
}

# 할 일 하나의 최대 기간 — 넘으면 하루치로 나눠 다시 쓰게 한다(roadmap.py MAX_TODO_DAYS와 같은 값)
MAX_TODO_DAYS = 2
_DURATION_RE = re.compile(r"^\s*\((\d+)\s*(?:[~\-]\s*(\d+))?\s*(일|주)\)")


def todo_days(text: str) -> int:
    """할 일 앞 기간 "(2일)"/"(2~3일)"/"(1주)" → 일수(범위면 큰 쪽, 주는 7일, 없으면 1일) — 프론트 learningSchedule.js parseDuration과 같은 규칙."""
    m = _DURATION_RE.match(text or "")
    if not m:
        return 1
    n = int(m.group(2) or m.group(1))
    return n * 7 if m.group(3) == "주" else n


DEFAULT_DAILY_HOURS = 2.0  # 끝 시간을 안 정했을 때 하루 공부 시간으로 볼 값


def daily_study_hours(start_time: str, end_time: Optional[str]) -> float:
    """하루 공부 시간(시간) — "20:00"~"22:00" → 2.0. 끝 시간이 없거나 이상하면 DEFAULT_DAILY_HOURS."""
    try:
        sh, sm = (int(x) for x in start_time.split(":")[:2])
        eh, em = (int(x) for x in (end_time or "").split(":")[:2])
    except (ValueError, AttributeError):
        return DEFAULT_DAILY_HOURS
    minutes = (eh * 60 + em) - (sh * 60 + sm)
    return round(minutes / 60, 2) if minutes > 0 else DEFAULT_DAILY_HOURS


# 할 일 하나의 최소 시간(처음 배우는 학생 기준) — 모델이 "Java 기본 문법과 JVM 정리 4시간"처럼 낙관적으로 잡아서(2026-11-07
# eval/learning 평가) 단계별 바닥을 둔다. 우리가 정한 경험값(논문 근거 아님), roadmap.py MIN_TODO_HOURS["입문"]과 같은 값.
STUDY_MIN_HOURS = {"학습": 3, "실습": 4, "미니 프로젝트": 4, "과제": 4, "개념 정리": 3, "기출 풀이": 3, "실기 대비": 3, "마무리": 2}


def _study_min_hours(stage) -> float:
    return next((h for key, h in STUDY_MIN_HOURS.items() if key in str(stage or "")), 0)


def apply_study_hours(plans: list, daily_hours: float) -> list:
    """내용 먼저, 기간은 그다음(2026-11-07 사용자 결정 "기간을 정해두고 분배하지 말고, 학습 계획을 만들고 그에 따른 기간을").
    모델이 할 일마다 추정한 hours를 하루 공부 시간으로 나눠 일수를 정하고, 할 일 앞에 "(N일)"을 붙인다(캘린더 배치가 이걸 읽음).
    hours가 없는 예전 형식(문장에 "(2일)"이 이미 있음)은 그대로 둔다. 원래 plans는 안 바꾸고 새 목록을 돌려준다."""
    out = []
    for plan in plans:
        if not isinstance(plan, dict):
            out.append(plan)
            continue
        stages = []
        for stage in plan.get("stages") or []:
            if not isinstance(stage, dict):
                continue
            todos = []
            for todo in stage.get("todos") or []:
                if isinstance(todo, dict) and todo.get("hours") is not None:
                    try:
                        hours = float(todo["hours"])
                    except (TypeError, ValueError):
                        hours = 0
                    if hours > 0:
                        hours = max(hours, _study_min_hours(stage.get("stage")))
                        text = _DURATION_RE.sub("", str(todo.get("todo") or "")).strip()
                        days = max(1, math.ceil(round(hours / daily_hours, 2)))
                        todo = {**todo, "todo": f"({days}일) {text}", "hours": hours}
                todos.append(todo)
            stages.append({**stage, "todos": todos})
        out.append({**plan, "stages": stages})
    return out


def study_total_days(plans: list) -> int:
    return sum(todo_days(t) for t in long_study_todos(plans, limit=0))


def long_study_todos(plans: list, limit: int = MAX_TODO_DAYS) -> list[str]:
    """모델 계획에서 limit일을 넘는 할 일 문장들(문자열·{"todo"} 둘 다). limit=0이면 모든 할 일."""
    found = []
    for plan in plans:
        for stage in (plan or {}).get("stages") or [] if isinstance(plan, dict) else []:
            for todo in (stage or {}).get("todos") or [] if isinstance(stage, dict) else []:
                text = todo.get("todo") if isinstance(todo, dict) else todo
                if isinstance(text, str) and todo_days(text) > limit:
                    found.append(text)
    return found


def clean_study_items(items: list) -> list[dict]:
    """프론트가 보낸 항목 정리 — 이름 공백·길이, 중복(같은 종류·같은 이름) 제거, 최대 MAX_STUDY_ITEMS개."""
    cleaned, seen = [], set()
    for item in items:
        data = item if isinstance(item, dict) else item.model_dump()
        name = _one_line(data.get("name"), 40)
        kind = data.get("kind")
        key = (kind, _cert_key(name))
        if not name or kind not in ("tech", "cert") or key in seen:
            continue
        seen.add(key)
        cleaned.append({**data, "kind": kind, "name": name})
    return cleaned[:MAX_STUDY_ITEMS]


def study_setup_answer(goal: str, items: list[dict]) -> str:
    """항목을 고른 뒤 챗봇이 하는 말 — 공부 시간을 묻고, 자격증이 있으면 시험 일정을 입력해 달라고 한다."""
    names = ", ".join(i["name"] for i in items)
    lines = [f"좋아요! {goal} 준비로 {names}을(를) 공부 계획에 넣을게요."]
    certs = [i["name"] for i in items if i["kind"] == "cert"]
    if certs:
        lines.append(
            f"• {', '.join(certs)}: 시행 기관 공지에서 원서접수일과 시험일을 확인해 아래에 입력해 주세요. "
            "캘린더에 넣고, 시험 전에 공부가 끝나게 맞출게요. 아직 일정이 안 나왔으면 비워 두셔도 돼요."
        )
    lines.append("공부할 수 있는 요일과 시간대를 알려주세요.")
    return "\n".join(lines)


def _study_plan_prompt(
    goal: str, items: list[dict], start_time: str, end_time: Optional[str], job_context: str = "", depth: str = "project"
) -> str:
    lines = []
    for item in items:
        kind = "자격증" if item["kind"] == "cert" else "기술"
        days = item.get("availableDays")
        limit = f" — 공부할 수 있는 날 {days}일" if item.get("deadline") and days else " — 기한 없음"
        lines.append(f"- [{kind}] {item['name']}{limit}")
    hours = f"{start_time}~{end_time}" if end_time else f"{start_time}부터"
    prompt = (
        f"[목표 직무] {goal}\n[공부 시간] 하루 {hours} (약 {daily_study_hours(start_time, end_time):g}시간)\n"
        f"[지원자 수준] 처음 배우는 학생(신입 준비)\n{depth_line(depth)}\n\n[고른 항목]\n" + "\n".join(lines)
    )
    return f"{prompt}\n\n[목표 공고]\n{job_context}" if job_context else prompt


def job_plan_context(job_id: int) -> Optional[dict]:
    """비교분석에서 세우는 공부 계획(2026-11-04)용 공고 정보 — 계획 이름(회사 · 공고)과, 계획 설명이 공고 업무와 이어지게
    프롬프트에 넣을 주요 업무·자격 요건·우대 사항 발췌. 공고가 없으면 None."""
    rows = _db().table("job").select(DETAIL_COLUMNS).eq("id", job_id).limit(1).execute().data or []
    if not rows:
        return None
    row = rows[0]
    label = " · ".join(p for p in [(row.get("company") or {}).get("name"), row.get("title")] if p)
    sections = job_sections(row)
    parts = [f"{name}: {_clip(sections[name], 600)}" for name in ("주요 업무", "자격 요건", "우대 사항") if sections.get(name)]
    return {"id": job_id, "label": _one_line(label, 60) or "목표 공고", "context": "\n".join([label, *parts])}


def _parse_json_array(text: str) -> list:
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()
    value = json.loads(text)
    return value if isinstance(value, list) else []


def _plans_by_name(plans: list) -> dict:
    by_key: dict = {}
    for plan in plans:
        if isinstance(plan, dict):
            by_key.setdefault(_cert_key(plan.get("name")), plan)
    return by_key


def study_overviews(items: list[dict], plans: list, depth: str = "project") -> dict:
    """항목 이름 → 계획 설명. 모델이 쓴 overview 뒤에 목표 깊이·"마치면 할 수 있는 것"·"실무 수준까지 더 필요한 것"을 줄로 붙인다
    (2026-11-07 — 계획이 어디까지 가는지 밝히지 않아 '다 배운다'처럼 보였다). 다 비면 빠진다."""
    by_key = _plans_by_name(plans)
    result = {}
    for item in items:
        plan = by_key.get(_cert_key(item["name"])) or {}
        overview = _one_line(plan.get("overview"), 400)
        outcome, beyond = _one_line(plan.get("outcome"), 200), _one_line(plan.get("beyond"), 200)
        # 미니 프로젝트(2026-11-16) — 단계 할 일이 한 프로젝트를 만드는 순서라, 무엇을 만드는지 계획 설명에 밝힌다(자격증엔 없음)
        project = plan.get("project") if item.get("kind") != "cert" and isinstance(plan.get("project"), dict) else {}
        project_title, project_summary = _one_line(project.get("title"), 60), _one_line(project.get("summary"), 160)
        if not (overview or outcome or beyond):
            continue
        lines = [overview] if overview else []
        if project_title:
            lines.append(f"미니 프로젝트: {project_title}" + (f" — {project_summary}" if project_summary else ""))
        if outcome or beyond:  # 모델이 깊이 설명을 안 줬으면 예전처럼 설명만
            lines.append(f"목표 깊이: {LEARNING_DEPTHS[depth_key(depth)][0]}")
        if outcome:
            lines.append(f"이 계획을 마치면: {outcome}")
        if beyond:
            lines.append(f"실무 수준까지 더 필요한 것: {beyond}")
        result[item["name"]] = "\n".join(lines)
    return result


def build_study_todos(items: list[dict], plans: list) -> list[dict]:
    """모델 계획 → 저장할 할 일 목록 [{itemName, kind, stage, content, (detail)}] (항목 순서대로). 이름은 공백·대소문자 무시로
    맞추고, 목록에 없는 이름은 버리고, 계획이 빠진 항목은 기본 할 일로 채운다. 할 일은 문자열이나 {"todo", "detail"} 둘 다 받는다
    (detail은 2026-11-04에 추가 — 예전 형식 답도 그대로 읽게)."""
    by_key = _plans_by_name(plans)
    todos = []
    for item in items:
        plan = by_key.get(_cert_key(item["name"]))
        rows = []
        for stage in (plan or {}).get("stages") or []:
            if not isinstance(stage, dict):
                continue
            for todo in stage.get("todos") or []:
                text, detail = (todo.get("todo"), todo.get("detail")) if isinstance(todo, dict) else (todo, None)
                content = _one_line(text, 120)
                if content:
                    row = {"stage": _one_line(stage.get("stage"), 20) or None, "content": content}
                    if _one_line(detail, 300):
                        row["detail"] = _one_line(detail, 300)
                    rows.append(row)
        if not rows:
            rows = [
                {"stage": stage, "content": text.format(name=item["name"])}
                for stage, text in _FALLBACK_TODOS[item["kind"]]
            ]
        todos += [{"itemName": item["name"], "kind": item["kind"], **row} for row in rows]
    return todos


def _split_long_todos(plans: list, goal, items, start_time, end_time, job, depth: str = "project") -> list:
    """MAX_TODO_DAYS를 넘는 할 일이 있으면 그 할 일만 더 작게 나누게 한 번 다시 쓰게 한다(2026-11-07 — "(7일) EC2 서버 구축"
    하나가 캘린더에 7일 내내 같은 제목으로 떠서 그날 뭘 할지 안 보였다). 나눌 때 시간(hours)을 줄이지 말라고 하고, 다시 쓴 계획의
    총 일수가 처음보다 크게 줄면(80% 미만) 버린다 — 나누라고 하면 내용·기간을 같이 줄여 버린 일이 있었다(34일 → 11일)."""
    long_todos = long_study_todos(plans)
    if not long_todos:
        return plans
    feedback = [f"아래 할 일은 하루 공부 시간 기준 {MAX_TODO_DAYS}일보다 깁니다. 이 할 일들만 더 작은 할 일 여러 개로 나누고,"
                " 나눈 할 일들의 hours 합이 원래 할 일의 hours와 같게 하세요. 나머지 할 일과 전체 내용은 그대로 두세요:"]
    feedback += [f"- {t}" for t in long_todos[:15]]
    contents = (
        _study_plan_prompt(goal, items, start_time, end_time, (job or {}).get("context", ""), depth)
        + f"\n\n[처음 계획]\n{json.dumps(plans, ensure_ascii=False)[:8000]}"
        + "\n\n[검토 피드백 — 이 점을 고쳐서 전체 계획을 다시 쓰세요]\n" + "\n".join(feedback)
    )
    try:
        response = _generate_content(
            model=MODEL, contents=contents, config=types.GenerateContentConfig(system_instruction=STUDY_PLAN_SYSTEM_PROMPT)
        )
        rewritten = _parse_json_array(response.text)
    except Exception as e:
        print(f"[공부 계획 나누기 실패 — 처음 계획 사용] {type(e).__name__}: {e}")
        return plans
    if not rewritten:
        return plans
    rewritten = apply_study_hours(rewritten, daily_study_hours(start_time, end_time))
    before_days, after_days = study_total_days(plans), study_total_days(rewritten)
    if len(long_study_todos(rewritten)) >= len(long_todos) or after_days < before_days * 0.8:
        print(f"[공부 계획 나누기 취소] 긴 할 일 {len(long_todos)} → {len(long_study_todos(rewritten))}, 총 {before_days}일 → {after_days}일")
        return plans
    print(f"[공부 계획 나누기] 긴 할 일 {len(long_todos)}개 → {len(long_study_todos(rewritten))}개, 총 {before_days}일 → {after_days}일")
    return rewritten


def _insert_learning_todos(db, rows: list[dict]) -> list:
    """할 일 저장 — detail 칸(29번)이 없는 DB면 설명만 빼고 다시 넣는다(챗봇 직무 준비 계획은 29번 없이도 동작해야 해서)."""
    try:
        return db.table("learning_todo").insert(rows).execute().data or []
    except Exception as e:
        if "detail" not in str(e) or not any("detail" in r for r in rows):
            raise
        return db.table("learning_todo").insert([{k: v for k, v in r.items() if k != "detail"} for r in rows]).execute().data or []


def create_study_plan(
    uid: str,
    goal: str,
    items: list[dict],
    weekdays: list[int],
    skip_holidays: bool,
    start_time: str,
    end_time: Optional[str],
    job: Optional[dict] = None,
    depth: str = "project",
) -> dict:
    """job(job_plan_context 결과)을 주면 비교분석의 "공부 계획 세우기"(2026-11-04) — 그 공고의 기술 하나에 대한 계획이라
    study_plan에 job_id·item_name·overview(29번)를 같이 저장하고, 같은 공고·같은 기술의 예전 계획은 새 계획이 저장된 뒤 지운다
    (다시 세우면 교체, 예전 할 일·캘린더 일정은 cascade). learning_todo.job_id는 비워 둔다 — 채우면 추천학습 재생성·목표기업
    삭제가 그 공고의 할 일을 통째로 지우는 기존 코드에 같이 휘말린다(목표기업 삭제 시엔 core.py가 계획을 따로 지움)."""
    response = _generate_content(
        model=MODEL,
        contents=_study_plan_prompt(goal, items, start_time, end_time, (job or {}).get("context", ""), depth),
        config=types.GenerateContentConfig(system_instruction=STUDY_PLAN_SYSTEM_PROMPT),
    )
    try:
        plans = _parse_json_array(response.text)
    except ValueError:
        print(f"[공부 계획 JSON 파싱 실패 — 기본 할 일로 채움] {(response.text or '')[:200]}")
        plans = []
    daily = daily_study_hours(start_time, end_time)
    plans = apply_study_hours(plans, daily)
    plans = _split_long_todos(plans, goal, items, start_time, end_time, job, depth)
    print(f"[공부 계획] 하루 {daily:g}시간 기준, 할 일 {len(long_study_todos(plans, limit=0))}개, 총 {study_total_days(plans)}일")
    todos = build_study_todos(items, plans)
    overviews = study_overviews(items, plans, depth)

    db = _db()
    plan_payload = {"user_id": uid, "goal": goal, "weekdays": weekdays, "skip_holidays": skip_holidays}
    if job:
        plan_payload.update(
            job_id=job["id"], item_name=items[0]["name"], overview=overviews.get(items[0]["name"]) or None
        )
    plan_row = db.table("study_plan").insert(plan_payload).execute().data[0]
    plan_id = plan_row["id"]
    try:
        tech_names = sorted({t["itemName"] for t in todos if t["kind"] == "tech"})
        tech_ids = {
            row["name"]: row["id"]
            for row in (db.table("techstack").select("id, name").in_("name", tech_names).execute().data or [])
        } if tech_names else {}
        rows = [
            {
                "user_id": uid,
                "study_plan_id": plan_id,
                "tech_id": tech_ids.get(t["itemName"]) if t["kind"] == "tech" else None,
                "category": "tech" if t["kind"] == "tech" else "certificate",
                "stage": t["stage"],
                "content": t["content"],
                "step_order": n,
                **({"detail": t["detail"]} if t.get("detail") else {}),
            }
            for n, t in enumerate(todos, 1)
        ]
        inserted = _insert_learning_todos(db, rows)
    except Exception:
        db.table("study_plan").delete().eq("id", plan_id).execute()  # 할 일 없이 빈 계획이 남지 않게
        raise
    if job:
        (
            db.table("study_plan")
            .delete()
            .eq("user_id", uid)
            .eq("job_id", job["id"])
            .eq("item_name", items[0]["name"])
            .neq("id", plan_id)
            .execute()
        )
    # PostgREST는 넣은 순서대로 돌려준다 — step_order로 다시 맞춰서 항목 이름을 붙인다
    by_order = {row["step_order"]: row for row in inserted}
    return {
        "planId": plan_id,
        "overviews": overviews,
        "todos": [
            {**t, "id": by_order[n]["id"], "stepOrder": n} for n, t in enumerate(todos, 1) if n in by_order
        ],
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
        analyze_role_requirements가 만든 항목 선택 버튼은 반환값이 아니라 _last_widget에 남는다(chat_endpoint가 읽음) —
        반환 형식을 바꾸면 평가 스크립트·테스트의 기존 호출이 깨져서.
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
            "uid": uid,  # analyze_role_requirements가 보유 자격증을 빼려고 쓴다
            "userTechNames": user_tech_names,
            # get_job_detail이 볼 수 있는 공고 = 이전에 화면에 보여준 카드 + 이번에 search_jobs가 찾은 공고
            "shownJobIds": {
                job["id"] for turn in history if turn.get("role") == "ai" for job in (turn.get("jobs") or [])
            },
        }
    )
    _last_jobs.set([])
    _last_widget.set(None)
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
            tools=[search_jobs, get_job_detail, analyze_role_requirements],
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
    widget: Optional[dict] = None  # 직무 준비 항목 선택 버튼(type "role_options") — 없으면 null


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
        widget = _last_widget.get()
    except HTTPException:
        raise
    except Exception as e:
        print(f"[chat 실패] {type(e).__name__}: {e}")
        if quota := _quota_info(e):
            return _quota_response(quota)
        raise HTTPException(status_code=502, detail="AI 응답 생성에 실패했어요. 잠시 후 다시 시도해주세요.")
    return ChatResponse(answer=answer, jobs=jobs, widget=widget)


class StudyItem(BaseModel):
    kind: Literal["tech", "cert"]
    name: str


class StudySetupRequest(BaseModel):
    goal: str
    items: list[StudyItem]


class StudyAnswer(BaseModel):
    answer: str
    widget: dict


class StudyPlanItem(StudyItem):
    deadline: Optional[str] = None       # 이 날짜(시험일) 전에 공부를 끝내야 함, 'YYYY-MM-DD'
    availableDays: Optional[int] = None  # 오늘부터 deadline 전날까지 공부하는 날 수(프론트가 공휴일까지 보고 셈)


class StudyPlanRequest(BaseModel):
    goal: str
    items: list[StudyPlanItem]
    weekdays: list[int]
    skipHolidays: bool = True
    startTime: str
    endTime: Optional[str] = None
    jobId: Optional[int] = None  # 비교분석에서 그 공고의 기술 하나로 세우는 계획(2026-11-04) — 이때는 항목이 하나여야 함
    depth: Optional[str] = None  # 목표 깊이 "basic"(맛보기) / "project"(과제 완성, 기본) / "job"(실무 대비) — 2026-11-07


_TIME = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _missing_table(e: Exception) -> bool:
    text = str(e)
    return "study_plan" in text and (
        "does not exist" in text or "Could not find" in text or "PGRST" in text or "42P01" in text
    )


def _missing_job_plan_columns(e: Exception) -> bool:
    """29번(study_plan.job_id·item_name·overview)이 없는 DB — 비교분석의 공부 계획만 못 만든다."""
    text = str(e)
    return any(col in text for col in ("job_id", "item_name", "overview")) and (
        "does not exist" in text or "Could not find" in text or "PGRST" in text or "42703" in text
    )


@app.post("/api/chat/study/setup", response_model=StudyAnswer)
def study_setup_endpoint(req: StudySetupRequest, authorization: Optional[str] = Header(None)) -> StudyAnswer:
    """버튼으로 고른 항목을 받아, 공부 시간·자격증 시험 일정을 묻는 답변 + 입력 칸 데이터를 돌려준다(Gemini 안 씀)."""
    try:
        _verify_user(authorization)
        goal = _one_line(req.goal, 40) or "목표 직무"
        items = clean_study_items(req.items)
        if not items:
            raise HTTPException(status_code=400, detail="공부할 항목을 하나 이상 골라주세요.")
    except HTTPException:
        raise
    except Exception as e:
        print(f"[study setup 실패] {type(e).__name__}: {e}")
        raise HTTPException(status_code=502, detail="공부 계획 준비에 실패했어요. 잠시 후 다시 시도해주세요.")
    return StudyAnswer(
        answer=study_setup_answer(goal, items),
        widget={"type": "study_setup", "goal": goal, "items": items},
    )


@app.post("/api/chat/study/plan")
def study_plan_endpoint(req: StudyPlanRequest, authorization: Optional[str] = Header(None)) -> dict:
    """공부 시간·시험일까지 받아 항목마다 할 일을 만들어 저장(study_plan + learning_todo)한다. 날짜 배치는 프론트가 한다."""
    try:
        uid = _verify_user(authorization)
        goal = _one_line(req.goal, 40) or "목표 직무"
        items = clean_study_items(req.items)
        weekdays = sorted({d for d in req.weekdays if isinstance(d, int) and 0 <= d <= 6})
        if not items:
            raise HTTPException(status_code=400, detail="공부할 항목을 하나 이상 골라주세요.")
        if not weekdays:
            raise HTTPException(status_code=400, detail="공부할 요일을 하나 이상 골라주세요.")
        if not _TIME.match(req.startTime or "") or (req.endTime and not _TIME.match(req.endTime)):
            raise HTTPException(status_code=400, detail="공부 시간 형식이 올바르지 않아요.")
        if req.endTime and req.endTime <= req.startTime:
            raise HTTPException(status_code=400, detail="끝나는 시간은 시작 시간보다 뒤여야 해요.")
        for item in items:
            if item.get("deadline") and not _DATE.match(str(item["deadline"])):
                item["deadline"] = None
        job = None
        if req.jobId is not None:
            if len(items) != 1:
                raise HTTPException(status_code=400, detail="비교분석의 공부 계획은 기술 하나씩 세워요.")
            job = job_plan_context(req.jobId)
            if not job:
                raise HTTPException(status_code=404, detail="공고를 찾을 수 없어요.")
            goal = job["label"]
        result = create_study_plan(
            uid, goal, items, weekdays, req.skipHolidays, req.startTime, req.endTime, job, depth_key(req.depth)
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"[study plan 실패] {type(e).__name__}: {e}")
        if req.jobId is not None and _missing_job_plan_columns(e):
            raise HTTPException(
                status_code=503,
                detail="공고별 공부 계획을 저장할 칸이 아직 DB에 없어요. docs/supabase_schema.sql 29번을 먼저 적용해주세요.",
            )
        if _missing_table(e):
            raise HTTPException(
                status_code=503,
                detail="공부 계획을 저장할 칸이 아직 DB에 없어요. docs/supabase_schema.sql 27번을 먼저 적용해주세요.",
            )
        raise HTTPException(status_code=502, detail="공부 계획 생성에 실패했어요. 잠시 후 다시 시도해주세요.")
    return {"goal": goal, **result}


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
