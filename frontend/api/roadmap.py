"""Future Drive 로드맵 생성 (FastAPI + Gemini) — Vercel Python 함수.

역할: 사용자가 목표 공고를 고르면(job_id), 그 공고가 요구하는 기술(jobtech)과 사용자의
마스터 풀(usertech)을 비교해 부족한 기술을 뽑고, Gemini가 그걸 자연어로 설명해준다.
부족한 기술 목록은 roadmap 테이블에 단계별로 저장돼서(step_order) 나중에 완료 체크를
할 수 있다(완료 처리/조회/삭제는 Spring Boot의 Roadmap API가 맡음 — 이 함수는 "생성"만).

CLAUDE.md 6번 항목 기준: "적합도 점수"는 화면에 노출하지 않기로 했고, 대신 이 자연어
설명 + 로드맵이 사용자에게 보여주는 실제 결과물이다.

acceptedprofile(2026-10 완성, 회사 단위로 확장): 실제 합격자소서를 스크래핑하는 대신, 공고
description + company_tags를 Gemini로 분석해 "이 회사/직무가 채용 시 중요하게 보는
가치·역량"을 합성한 결과를 저장한다(docs/supabase_schema.sql 9번 항목에 이미 설계돼 있었고
비어만 있던 걸 채움) — 합격자 개인 저작물 스크래핑에 따른 저작권 리스크 회피. 캐싱을 공고
단위에서 회사 단위로 확장했다 — 평균 공고/회사가 4건이 넘어서(크롤링 기준), 같은 회사의
다른 공고에 이미 분석이 있으면 Gemini를 다시 안 부르고 그대로 재사용하고, 회사 자체가
처음이면 그 회사의 다른 공고 설명까지 몇 건 같이 모아서 더 안정적으로 합성한다
(_get_or_create_accepted_profile 참고). embedding(gemini-embedding-001, 1024차원, project
테이블과 동일 모델)도 같이 저장해두지만 이번 버전에서 직접 비교하는 곳은 없음.

자기소개/프로젝트 서술 코칭(2026-10 추가): acceptedprofile로 뽑은 "회사가 중시하는 가치"를
지원자의 자기소개(user.bio)/프로젝트 설명과 같이 Gemini에 넘겨서, 그 가치를 더 잘 드러내려면
자기소개·프로젝트 설명을 어떻게 보완하면 좋을지 구체적인 문장 제안까지 하게 했다
(_user_narrative/_explain 참고) — "기술 몇 개 겹치는지" 비교를 넘어서는 두 번째 확장.
자격증(certificate) 추천은 roadmap 테이블에 tech_id밖에 없어서(cert_id 컬럼 없음) 이번
버전 범위 밖 — 스키마 확장은 나중에 필요해지면.

설명(explanation) 영속화(2026-10 추가): 예전엔 Gemini가 만든 설명을 응답에만 담아 돌려주고
DB엔 저장 안 해서, 로드맵을 다시 열 때마다(목표기업 다시 선택 등) 설명이 사라져 보기만
할 때도 매번 다시 생성해야 했다(사용자 피드백으로 발견). roadmap 테이블은 기술 1건당 1행이라
설명 텍스트 넣을 자리가 마땅찮고 steps가 0건이면 저장할 행 자체가 없어서, 별도
roadmap_summary 테이블((user_id, job_id) 기준 1행)에 매 생성마다 upsert — Roadmap.jsx가
목표기업을 다시 열 때 여기서 복원한다(docs/supabase_schema.sql 14번 항목).

추천학습(2026-10 추가): POST /api/roadmap/learning — roadmap(비교분석)이 "무엇이 부족한지"를
보여준다면, 이건 그 각 기술을 "어떻게" 공부하면 좋을지 Gemini가 만들어주는 구체적인 실행
항목이다. 기술마다 "학습/실습/미니 프로젝트" 2~3단계(learning_todo.stage)로 나뉜 강의
계획서 형태로 준다(2026-10 추가 — 사용자가 "강의 계획서처럼 학습, 실습 이런식으로"라고
요청, docs/supabase_schema.sql 19번 항목). roadmap을 다시 분석하지 않고, 이미 저장된
부족한 기술 목록을 그대로 읽어서 learning_todo 테이블에 저장한다(docs/supabase_schema.sql
16번 항목) — 그래서 비교분석을 먼저 한 번 돌려야 의미가 있다. 캘린더(조원이 추가한
Calendar.jsx) 연동은 이번 버전 범위 밖.

이력서 연결(2026-10 추가): POST /api/roadmap에 resume_id를 같이 보내면, 갭 분석이 유저 전체
마스터 풀(usertech)이 아니라 그 이력서가 포함한 부분집합(resume_usertech)만 기준으로
possessed/gap을 계산한다(_gap_analysis) — "이 이력서를 냈을 때" 기준으로 보기 위함
(docs/supabase_schema.sql 11번 항목에서 설계만 해두고 미뤄뒀던 부분, 17번 항목에서 완성).
resume_id가 없으면 기존처럼 전체 마스터 풀을 본다(하위 호환). roadmap_summary에 같이
저장해서 다시 열 때도 어떤 이력서였는지 복원된다. _resolve_resume_id가 요청의 resume_id가
진짜 그 유저 소유인지 서버에서도 확인한다(service_role은 RLS를 안 타서).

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

import hashlib
import json
import math
import os
import queue
import re
import threading
from concurrent.futures import ThreadPoolExecutor
import sys
import time
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Iterator, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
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
채용공고와 지원자의 스펙을 비교해서, 지원자가 바로 실행할 수 있는 구체적인 진단을 써주세요.
격려하는 어조는 유지하되, 두루뭉술한 응원 문장보다 이 공고·이 회사에 맞춘 구체적인 내용을 쓰세요.

아래 항목을 이 순서대로, 각 항목 제목을 대괄호로 감싼 한 줄로 쓰고 그 아래에 내용을 쓰세요.
내용은 "• "로 시작하는 짧은 문장(한 줄에 하나, 40~90자)으로 쓰세요.

[한 줄 요약]
• 이 공고 기준으로 지원자의 현재 위치를 한 문장으로.
• [공고 요구 경력]이 [지원자 경력]보다 높으면 그 차이를 솔직하게 한 줄 더(예: "이 공고는 3년 이상 경력을
  요구해서 신입은 서류에서 불리할 수 있어요 — 같은 직무의 신입·주니어 공고도 함께 보세요"). 차이가 없으면 생략.
[이미 갖춘 강점]
• 갖춘 기술 중 이 공고에 중요한 것을 1~3개, [이 회사/직무가 중시하는 가치]와 연결해서.
  갖춘 기술이 없으면 "아직 공고 요구 기술과 겹치는 기술은 없어요"처럼 솔직하게 한 줄.
[우선 보완할 기술]
• 부족한 기술 중 이 회사/직무에 가장 중요한 것부터 2~3개, 기술마다 왜 이 회사에 중요한지 한 줄씩.
  부족한 기술이 없으면 "요구 기술을 이미 모두 갖췄어요"라고 쓰고 다음 항목으로.
[이력서·자기소개 보완]
• [보유하고 있지만 이번 이력서에 안 넣은 기술]이 있으면 이력서에 추가하라고 안내(새로 배울 필요 없음).
• [지원자의 자기소개]/[지원자의 프로젝트]가 있으면, 이 회사가 중시하는 가치를 더 잘 드러낼 구체적인
  문장 보완을 1~2개(예: "프로젝트 설명에 '혼자 주도적으로 ~를 결정했다'는 문장을 추가해보세요").
• 둘 다 해당 없으면 이 항목은 통째로 생략하세요 — 억지로 만들어내지 마세요.
[추천 자격증]
• 이 직무·회사 가치와 관련 있는 자격증 1~2개와 도움이 되는 이유. 실제로 존재하는 이름만 쓰고,
  확실하지 않으면 "OO 관련 자격증"처럼 일반적으로 쓰세요. 도움이 될 게 없으면 이 항목은 생략하세요.
  지원자 경력으로 바로 준비할 수 있는 것만 고르세요 — 실무 경력이 응시·취득 조건이거나 전문가 수준인
  자격증(CCIE, CISSP, PMP, 기술사 등)은 지원자가 그 경력을 갖췄을 때만.
[추천 프로젝트 경험]
• 부족한 기술과 회사가 중시하는 가치를 함께 보여줄 수 있는 구체적인 프로젝트 아이디어 1~2개
  ("OO를 활용해 OO를 만들어보는 프로젝트"처럼, 왜 이 회사에 어필되는지 함께).

규칙:
- "합격 확률", "적합도 점수", "자격증 N개 필요" 같은 근거 없는 수치는 절대 쓰지 마세요.
  자격증/프로젝트는 "도움이 될 수 있다" 정도로 제안하고 단정하지 마세요.
- 회사·직무에 대한 사실은 [공고 내용 발췌]·[이 회사/직무가 중시하는 가치]에 있는 것만 쓰세요. 공고 요구 기술 중
  [공고 내용 발췌]의 업무와 연결이 안 보이는 것(예: 네트워크 장비 직무에 C#)은 왜 필요한지 지어내지 말고,
  "공고에 적혀 있지만 실제 업무와의 연관은 공고에서 확인되지 않는다"고 짧게 쓰고 우선순위를 낮추세요.
- [우선 보완할 기술]에는 [부족한 기술]에 있는 이름만 쓰세요. 목록에 없는 역량을 새로 만들어 넣지 마세요.
- 지원자의 경험은 자기소개·프로젝트에 실제로 적힌 것만 근거로 삼으세요. 적혀 있지 않은 경험(다국어, 리더십 등)을
  가진 것처럼 쓰거나 "그 경험을 추가하라"고 하지 말고, 적힌 내용을 더 구체적으로 다듬는 제안만 하세요.
  공고 자격 요건(외국어, 국적, 자격증 등)도 지원자가 갖췄다고 가정하지 마세요 — 갖췄는지 모르면 "해당한다면
  ~를 강조하세요"처럼 조건을 붙이세요.
- 마크다운 기호(**, #, 표, 번호 목록)는 쓰지 말고 위 형식(대괄호 제목 줄 + "• " 문장)만 쓰세요.
- 한국어로 쓰세요."""

# 추천학습(learning_todo) 생성용 — 비교분석(roadmap)이 "무엇이 부족한지"를 보여준다면,
# 여기는 "어떻게 공부하면 좋을지" 기술마다 구체적인 실행 항목을 만든다.
LEARNING_PLAN_SYSTEM_PROMPT = """당신은 Future Drive의 취업 컨설턴트 전문가입니다. 지원자에게
부족한 기술 목록이 주어지면, 기술마다 강의 계획서처럼 단계가 뚜렷하게 나뉜 학습 계획을
세우세요.

- 기술마다 "학습"(핵심 개념 익히기) → "실습"(손으로 직접 연습하기) → "미니 프로젝트"(작은
  결과물 만들기) 순서로 2~3단계를 쓰세요. 아주 간단한 기술이면 "미니 프로젝트" 단계는
  생략해도 됩니다.
- 각 단계 안에는 1~3개의 할 일을 쓰세요. "학습" 단계 안에서도 "변수와 타입 이해하기",
  "조건문/반복문 연습하기"처럼 작은 단위로 쪼개서 쓰세요 — 하나로 뭉뚱그리지 마세요.
- 각 할 일 맨 앞에 대략적인 소요 기간을 "(1~2일)"처럼 괄호로 붙이세요.
- 프로그래밍 언어/툴처럼 유명한 무료 학습 자료가 있는 기술은 생활코딩/인프런 무료 강의/
  공식 문서처럼 실제로 존재하는 리소스를 구체적으로 짚어주세요. 확실하지 않은 특정 강의명은
  지어내지 말고 "공식 문서", "유튜브 입문 강의" 정도로 일반적으로 쓰세요.
- "팔로우하기", "찾아보기", "살펴보기"처럼 결과물이 안 남는 수동적인 할 일 대신, 끝나면
  실제로 뭔가 하나 만들어지거나 명확히 이해됐다고 확인할 수 있는 작업으로 쓰세요.
- 각 할 일은 20~45자 정도의 짧은 한 문장으로 쓰세요.
- techName에는 [부족한 기술 목록]의 이름을 글자 그대로, 기술 하나당 계획 하나씩 쓰세요. "Linux/UNIX",
  "AWS/GCP/Azure"처럼 여러 기술을 하나로 합치지 마세요(합치면 저장할 때 연결이 안 됩니다).
- 기술 이름이 여러 뜻으로 읽히면 [공고 내용 발췌]의 문맥대로 해석하세요. 예: 가상화·서버 인프라 공고의
  "HCI"는 UX(Human-Computer Interaction)가 아니라 하이퍼컨버지드 인프라(Hyper-Converged Infrastructure)입니다.
- 실습과 미니 프로젝트는 [공고 내용 발췌]의 실제 업무와 이어지는 주제로 고르세요. 업무와 연결이 안 보이는
  기술은 기초 2~3개로 짧게만 쓰세요.
- 기술이 6개 이상이면 기술당 할 일을 3~4개로 줄여 전체 분량이 너무 길어지지 않게 하세요.
"""
LEARNING_PLAN_RULES = LEARNING_PLAN_SYSTEM_PROMPT

# 한 번에 받는 버전(POST /api/roadmap/learning): 전체를 JSON 배열 하나로.
LEARNING_PLAN_SYSTEM_PROMPT = LEARNING_PLAN_RULES + """- 반드시 아래 JSON 형식으로만 답하세요 — 다른 설명이나 마크다운 코드 블록 표시 없이 JSON만
  출력하세요.

[{"techName": "기술명", "stages": [
  {"stage": "학습", "todos": ["할 일1", "할 일2"]},
  {"stage": "실습", "todos": ["할 일1"]},
  {"stage": "미니 프로젝트", "todos": ["할 일1"]}
]}, ...]"""

# 스트리밍 버전(POST /api/roadmap/learning/stream): 기술 하나가 끝날 때마다 화면에 바로 보여줄 수
# 있게, 배열로 감싸지 않고 기술 하나당 JSON 객체 한 줄(NDJSON)로 쓰게 한다.
LEARNING_PLAN_STREAM_PROMPT = LEARNING_PLAN_RULES + """- 기술 하나당 JSON 객체 하나를 한 줄에 쓰고 줄바꿈으로 구분하세요. 배열([ ])로 감싸지 말고,
  객체 안에서 줄을 바꾸지 말고, 다른 설명이나 마크다운 코드 블록 표시 없이 그 줄들만 출력하세요.

{"techName": "기술명", "stages": [{"stage": "학습", "todos": ["할 일1", "할 일2"]}, {"stage": "실습", "todos": ["할 일1"]}]}
{"techName": "다른 기술명", "stages": [...]}"""

# 추천학습 — 자격증/프로젝트 아이디어 추천용(2026-10 추가). jobtech처럼 공고↔자격증을 구조적
# 으로 비교할 데이터가 없어서 "개수"는 절대 말하지 않고, accepted_profile(회사가 중시하는
# 가치)에 근거한 질적 제안만 한다 — CLAUDE.md 6번 항목의 "근거 없는 수치 노출 금지" 원칙과
# 같은 이유.
CERT_PROJECT_SYSTEM_PROMPT = """당신은 Future Drive의 취업 컨설턴트 전문가입니다. 이 회사/직무가
중시하는 가치와 공고 내용을 보고, 지원자에게 도움이 될 만한 자격증과 프로젝트 아이디어를
각각 1~3개씩 제안하세요.

- 회사가 중시하는 가치를 뒷받침할 수 있는 것 위주로 고르세요.
- 자격증은 실제로 존재하는 이름만 쓰세요. 확실하지 않으면 "OO 관련 자격증" 정도로
  일반적으로 쓰고, 이름을 지어내지 마세요.
- 지원자 경력으로 바로 준비할 수 있는 자격증만 고르세요 — 실무 경력이 응시·취득 조건이거나 전문가 수준인
  자격증(CCIE, CISSP, PMP, 기술사 등)은 [지원자 경력]이 그만큼 될 때만 제안하세요.
- 프로젝트는 "OO를 활용해 OO를 만들어보는 프로젝트"처럼 구체적인 아이디어로 쓰세요.
- 왜 도움이 되는지 이유를 한 문장 안에 같이 녹여서 쓰세요.
- "합격에 꼭 필요하다"처럼 단정하지 말고 "도움이 될 수 있다" 정도의 제안으로 쓰세요.
  개수나 점수 같은 수치를 근거처럼 제시하지 마세요.
- 각 항목은 25~50자 정도의 한 문장으로 쓰세요.
- 도움이 될 만한 게 정말 없으면 해당 배열을 비워두세요.
- 반드시 아래 JSON 형식으로만 답하세요 — 다른 설명이나 마크다운 코드 블록 표시 없이 JSON만
  출력하세요.

{"certificates": ["제안1", "제안2"], "projects": ["제안1", "제안2"]}"""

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


def _drain(chunks: "queue.Queue") -> Iterator[str]:
    """백그라운드 스레드가 큐에 넣는 스트리밍 조각을 끝날 때까지 꺼낸다."""
    while True:
        kind, item = chunks.get()
        if kind == "end":
            return
        if kind == "error":
            raise item
        if item.text:
            yield item.text


def _stream_content(**kwargs) -> Iterator[str]:
    """generate_content의 스트리밍 버전 — 글이 생기는 대로 조각(text)을 내보낸다(2026-10-24).

    평소엔 첫 조각이 0.6초 안팎에 오지만, 가끔 Gemini가 요청을 20~30초씩 붙잡고 있다가 보낸다
    (직접 측정). 그래서 첫 조각이 MAIN_TIMEOUT_MS 안에 안 오면 대체 모델로 갈아탄다 — 단,
    대체 모델 전환은 **첫 조각이 오기 전까지만** 한다(글이 나가기 시작한 뒤에 바꾸면 두 모델의
    글이 섞임). 스트리밍은 전체 생성이 길어서 서버 쪽 시간 제한(_gemini(MAIN_TIMEOUT_MS))을
    걸면 긴 답이 잘리므로, 제한 없이 부르고 "첫 조각 대기"만 별도 스레드 + 큐로 지켜본다.
    대체 모델마저 한도/과부하로 막히면 버리지 않고 남겨둔 기본 모델 요청을 끝까지 기다린다."""
    global _main_model_down_until
    main_chunks = None
    if time.time() >= _main_model_down_until or not _fallback_usable():
        main_chunks = queue.Queue()

        def produce():
            try:
                for chunk in _gemini().models.generate_content_stream(**kwargs):
                    main_chunks.put(("chunk", chunk))
                main_chunks.put(("end", None))
            except Exception as e:  # noqa: BLE001 — 받는 쪽에서 종류를 보고 처리
                main_chunks.put(("error", e))

        threading.Thread(target=produce, daemon=True).start()
        try:
            first = main_chunks.get(timeout=MAIN_TIMEOUT_MS / 1000 if _fallback_usable() else None)
        except queue.Empty:
            first = ("timeout", None)

        kind, item = first
        if kind == "end":
            return
        if kind == "chunk":
            if item.text:
                yield item.text
            yield from _drain(main_chunks)
            return
        if kind == "error":
            if kwargs.get("model") == FALLBACK_MODEL or not _is_unavailable(item) or not _fallback_usable():
                raise item
            main_chunks = None  # 실패한 요청이라 기다릴 게 없음
        _main_model_down_until = time.time() + 60
        reason = "응답 지연" if kind == "timeout" else "과부하(503)"
        print(f"[{kwargs.get('model')} {reason} — 1분 동안 대체 모델 {FALLBACK_MODEL} 사용(스트리밍)]")

    try:
        fallback = iter(
            _gemini().models.generate_content_stream(
                **{**kwargs, "model": FALLBACK_MODEL, "config": _fallback_config(kwargs)}
            )
        )
        first_chunk = next(fallback, None)
    except Exception as e:
        if not _is_unavailable(e):
            raise
        _fallback_failed(e)
        if main_chunks is not None:
            yield from _drain(main_chunks)  # 아직 진행 중인 기본 모델 요청을 끝까지 기다림
        else:
            for chunk in _gemini().models.generate_content_stream(**kwargs):
                if chunk.text:
                    yield chunk.text
        return
    if first_chunk is not None and first_chunk.text:
        yield first_chunk.text
    for chunk in fallback:
        if chunk.text:
            yield chunk.text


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


MAX_SIBLING_JOBS = 3  # 같은 회사의 다른 공고를 합성 프롬프트에 같이 넣을 때 최대 몇 건까지 볼지


def _company_sibling_job_ids(company_id: Optional[int], job_id: int) -> list[int]:
    if not company_id:
        return []
    rows = (
        _db()
        .table("job")
        .select("id")
        .eq("company_id", company_id)
        .neq("id", job_id)
        .limit(20)
        .execute()
        .data
        or []
    )
    return [r["id"] for r in rows]


def _get_or_create_accepted_profile(job_id: int, job: dict) -> str:
    """acceptedprofile에 이미 있으면 재사용하고, 없으면 그때 처음 합성해서 저장한다 — 공고당
    한 번만 Gemini를 부르면 되고, 12,061건 전체를 미리 다 돌리는 대신 실제로 목표로 삼는
    공고에 대해서만 생기는 lazy 캐싱이다.

    2026-10 확장: 평균적으로 회사 하나당 공고가 4건 넘게 있어서(크롤링 기준), 공고 단위로만
    캐싱하면 같은 회사인데도 공고마다 따로 Gemini를 불러야 했다 — 그래서 두 단계로 캐싱 범위를
    회사 단위까지 넓혔다.
    1) 이 공고(job_id) 자체에 이미 분석이 있으면 그대로 재사용(기존 로직, 가장 빠름).
    2) 없으면 같은 회사의 다른 공고 중 이미 분석된 게 있는지 본다 — 있으면 그 내용을 그대로
       이 job_id에도 복사해서 저장(Gemini 재호출 없이 공고 간 설명이 일관되게 유지됨).
    3) 이 회사 자체가 처음이면, 이 공고 하나만 보고 합성하지 않고 같은 회사의 다른 공고
       설명도 최대 3건 같이 모아서 합성한다 — 공고 하나의 문구에만 의존하지 않아서 더
       안정적인 "회사가 중시하는 가치" 분석이 나온다.
    """
    existing = (
        _db().table("acceptedprofile").select("content").eq("job_id", job_id).limit(1).execute().data
    )
    if existing:
        return existing[0].get("content") or ""

    company_id = job.get("company_id")
    sibling_ids = _company_sibling_job_ids(company_id, job_id)

    if sibling_ids:
        company_existing = (
            _db()
            .table("acceptedprofile")
            .select("content, embedding")
            .in_("job_id", sibling_ids)
            .limit(1)
            .execute()
            .data
        )
        if company_existing:
            content = company_existing[0].get("content") or ""
            if content:
                try:
                    _db().table("acceptedprofile").insert(
                        {
                            "job_id": job_id,
                            "content": content,
                            "embedding": company_existing[0].get("embedding"),
                        }
                    ).execute()
                except Exception as e:
                    print(f"[acceptedprofile 복사 저장 실패] {type(e).__name__}: {e}")
                return content

    # 이 회사에 대한 분석이 전혀 없는 첫 케이스 — 이 공고 설명 + 같은 회사의 다른 공고 설명
    # 몇 건을 같이 모아서(최대 MAX_SIBLING_JOBS건) 합성 프롬프트를 만든다.
    sibling_descriptions = []
    if sibling_ids:
        sibling_rows = (
            _db()
            .table("job")
            .select("title, description")
            .in_("id", sibling_ids[:MAX_SIBLING_JOBS])
            .execute()
            .data
            or []
        )
        sibling_descriptions = [
            f"[{r.get('title') or ''}] {(r.get('description') or '')[:1500]}" for r in sibling_rows
        ]

    other_postings = (
        "\n\n".join(sibling_descriptions) if sibling_descriptions else "다른 공고 정보 없음"
    )
    prompt = f"""회사: {(job.get("company") or {}).get("name") or ""}
직무: {job.get("title") or ""}
회사 특징 태그: {', '.join(job.get("company_tags") or []) or "없음"}
공고 내용: {(job.get("description") or "")[:4000]}

같은 회사의 다른 공고(참고용):
{other_postings}"""

    try:
        response = _generate_content(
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
        # embedding 컬럼은 지금 어디서도 읽지 않아서(2026-10-24 확인) 저장할 때 임베딩을 만들지
        # 않는다 — 처음 보는 회사의 비교분석이 Gemini 임베딩 호출(약 0.8초)만큼 빨라진다. 나중에
        # 회사 가치와 이력서를 유사도로 비교할 일이 생기면 그때 embedding이 빈 행만 채우면 된다.
        _db().table("acceptedprofile").insert(
            {"job_id": job_id, "content": content, "embedding": None}
        ).execute()
    except Exception as e:
        # 캐싱 저장만 실패한 거라 이번 응답에는 지장 없다 — 다음 요청 때 다시 합성을 시도할 뿐.
        print(f"[acceptedprofile 저장 실패] {type(e).__name__}: {e}")

    return content


def _resolve_resume_id(uid: str, resume_id: Optional[int]) -> Optional[int]:
    """resume_id가 넘어오면 진짜 그 유저 소유인지 확인한다 — service_role은 RLS를 건너뛰어서
    여기서 직접 막아야 다른 사람 이력서 id를 넣어 그쪽 스펙을 훔쳐보는 걸 막을 수 있다.
    소유가 아니면 조용히 무시(None, 즉 전체 마스터 풀)한다 — 프론트가 보통 자기 이력서
    목록에서만 고르게 해서 정상 흐름에선 거의 안 일어날 케이스라 에러로 막을 필요는 없다."""
    if resume_id is None:
        return None
    owned = (
        _db().table("resume").select("id").eq("id", resume_id).eq("user_id", uid).maybe_single().execute()
    )
    return resume_id if (owned and owned.data) else None


def _gap_analysis(uid: str, job_id: int, resume_id: Optional[int] = None) -> dict:
    job_res = (
        _db()
        .table("job")
        .select("title, description, career, company_tags, company_id, company(name), jobtech(techstack(id, name))")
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

    def techs(rows) -> dict:
        return {row["techstack"]["id"]: row["techstack"]["name"] for row in (rows or []) if row.get("techstack")}

    # 마스터 풀(usertech)은 항상 같이 본다 — "학습을 추천해요"(gap)는 마스터 풀에도 없는,
    # 진짜로 안 가진 기술만이어야 한다. 예전엔 이력서를 고르면 그 이력서 부분집합만 보고
    # gap을 뽑아서, 내 스펙엔 있는데 그 이력서에 안 넣은 기술까지 "학습 추천"으로 떠버렸다
    # (사용자 보고, 2026-10-14). 그런 기술은 배울 게 아니라 이력서에 넣으면 되는 거라
    # missing_in_resume로 따로 뺀다.
    pool = techs(_db().table("usertech").select("techstack(id, name)").eq("user_id", uid).execute().data)

    # resume_id가 있으면 "이 이력서를 냈을 때" 기준으로 보기 위해 그 이력서가 포함한
    # 부분집합(resume_usertech)을 "갖춘 기술"로 본다 — 없으면 유저 전체 마스터 풀.
    # (docs/supabase_schema.sql 11번 항목 "마스터 풀 + 부분집합" 설계의 연장.)
    if resume_id is not None:
        possessed = techs(
            _db()
            .table("resume_usertech")
            .select("techstack(id, name)")
            .eq("user_id", uid)
            .eq("resume_id", resume_id)
            .execute()
            .data
        )
    else:
        possessed = pool

    # techstack은 이름이 글자 하나라도 다르면 별개 행이라("aws"/"AWS", "NodeJS"/"Node.js"),
    # id가 달라도 이름 키가 같으면 같은 기술로 본다.
    def has(tid: int, name: str, owned: dict) -> bool:
        return tid in owned or _tech_key(name) in {_tech_key(n) for n in owned.values()}

    gap = {tid: name for tid, name in required.items() if not has(tid, name, pool)}
    missing_in_resume = {
        tid: name
        for tid, name in required.items()
        if tid not in gap and not has(tid, name, possessed)
    }

    return {
        "job": job,  # _get_or_create_accepted_profile에 그대로 넘겨서 중복 조회 안 하려고 들고 있음
        "job_title": job.get("title") or "",
        "company_name": (job.get("company") or {}).get("name") or "",
        "company_tags": job.get("company_tags") or [],
        "required": required,
        "possessed": possessed,
        "gap": gap,
        "missing_in_resume": missing_in_resume,
        "resume_id": resume_id,
        # 공고 요구 경력 vs 지원자 경력 — 예전엔 프롬프트에 없어서 "3년 이상" 공고에도 신입에게 차이를 한 번도
        # 말하지 않았다(2026-10-25 생성물 점검).
        "job_career": job.get("career") or "",
        "user_career_years": _career_years(uid, resume_id),
        "job_context": _job_context(job),
        "unlisted_gap": _unlisted_in_job(list(gap.values()), job),
    }


def _tech_key(name: str) -> str:
    """기술명 비교용 키 — 대소문자/공백/점/하이픈/밑줄 차이를 무시한다("Node.js" == "NodeJS",
    "Spring Boot" == "springboot"). +/#은 남겨서 C/C++/C#은 구분된다."""
    return "".join(ch for ch in (name or "").casefold() if ch not in " .-_\t")


def _career_years(uid: str, resume_id: Optional[int] = None) -> Optional[float]:
    """이력서 경력사항(parsed_data.career)의 합산 연차 — match.py의 user_career_years와 같은 규칙(시작~종료 연도,
    종료가 없으면 재직 중). resume_id가 없으면 기본 이력서. 이력서가 아예 없으면 None(모름)."""
    try:
        q = _db().table("resume").select("parsed_data").eq("user_id", uid)
        q = q.eq("id", resume_id) if resume_id is not None else q.order("is_default", desc=True).order("id")
        rows = q.limit(1).execute().data or []
    except Exception as e:
        print(f"[경력 조회 실패] {type(e).__name__}: {e}")
        return None
    if not rows:
        return None
    total = 0
    for entry in ((rows[0].get("parsed_data") or {}).get("career") or []):
        if not isinstance(entry, dict):
            continue
        start = re.search(r"(19|20)\d{2}", entry.get("period") or "")
        end = re.search(r"(19|20)\d{2}", entry.get("periodSub") or "")
        if start:
            total += max(0, (int(end.group(0)) if end else time.localtime().tm_year) - int(start.group(0)))
    return float(total)


def _career_text(years: Optional[float]) -> str:
    if years is None:
        return "알 수 없음(이력서 없음)"
    return "신입(경력 없음)" if years < 1 else f"약 {years:g}년"


def _job_context(job: dict, limit: int = 1200) -> str:
    """공고 본문 중 업무·자격 부분 발췌 — 회사 소개·복지는 빼고 "[주요 업무]"부터. 모델이 요구 기술을 공고 문맥대로
    해석하고(HCI = 가상화 인프라), 업무와 무관한 원티드 기술 태그를 정당화하지 않게 하려고 넘긴다."""
    desc = (job or {}).get("description") or ""
    start = desc.find("[주요 업무]")
    return desc[start if start >= 0 else 0:][:limit].strip()


def _job_duty_text(job: dict) -> str:
    """공고 본문 중 업무·자격·우대 구간 전체 — "[주요 업무]"부터 "[혜택 및 복지]" 앞까지. 머리글이 없으면 ""(판단 안 함)."""
    desc = (job or {}).get("description") or ""
    start = desc.find("[주요 업무]")
    if start < 0:
        return ""
    end = desc.find("[혜택 및 복지]", start)
    return desc[start : end if end >= 0 else len(desc)]


def _unlisted_in_job(names: list, job: dict) -> list:
    """요구 기술 중 공고 업무·자격·우대 본문에 이름이 한 번도 안 나오는 것 — 원티드 기술 태그에만 붙어 있는 기술.

    프롬프트로 "업무와 연결이 안 보이면 지어내지 말라"고 해도 "네트워크 엔지니어에 C#은 윈도우 모니터링 툴 때문에 필수"처럼
    필요 이유를 지어내는 경우가 남아서(2026-10-25 생성물 점검, 트러블슈팅 A8) 코드가 먼저 골라낸다. C·R·Go처럼 짧은 이름은
    다른 단어 안에 우연히 들어가지 않게 앞뒤 경계를 본다("C"는 "C++"·"CCNA"에 안 걸림). 본문 구간을 못 찾으면 고르지 않는다."""
    body = _job_duty_text(job)
    if not body.strip():
        return []
    return [name for name in names if _tech_key(name) and not _mentions(name, body)]


def _mentions(name: str, text: str) -> bool:
    """text에 기술 이름이 나오는지. 대소문자·공백·점 차이는 무시하고, 두 글자 이하 이름(C, R, Go, C#)은 다른 단어 안에
    우연히 들어가지 않게 앞뒤가 영문자·숫자가 아닐 때만 인정한다("C"는 "C++"·"CCNA"·"Cisco"에 안 걸림)."""
    key = _tech_key(name)
    if len(key) <= 2:
        return re.search(rf"(?<![0-9a-z]){re.escape(name.casefold())}(?![0-9a-z+#])", text.casefold()) is not None
    return key in _tech_key(text)


UNLISTED_LINE = "공고 기술 목록에는 있지만 업무·자격 설명에는 나오지 않아, 실제 업무와의 연관은 공고에서 확인되지 않습니다. 우선순위는 낮게 두세요."


def _replace_unlisted_gap_lines(text: str, gap_names: list, unlisted: list) -> str:
    """[우선 보완할 기술]에서 본문에 없는 기술(unlisted)만 다루는 줄은 모델이 쓴 "필요 이유"를 지우고, 그 기술들을 모아
    정해진 문장 한 줄로 바꾼다(첫 줄 자리에). 본문에 있는 기술이 같이 들어간 줄은 그대로 둔다(그 기술의 설명이 섞여 있어서)."""
    unlisted_set = set(unlisted)
    if not unlisted_set or GAP_SECTION_TITLE not in text:
        return text
    out, in_section, collected, slot = [], False, [], None
    for line in text.split("\n"):
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            in_section = stripped == GAP_SECTION_TITLE
        elif in_section and stripped.startswith("•"):
            mentioned = [n for n in gap_names if _mentions(n, stripped)]
            if mentioned and set(mentioned) <= unlisted_set:
                collected += [n for n in mentioned if n not in collected]
                if slot is None:
                    slot = len(out)
                    out.append("")  # 모은 기술로 아래에서 채운다
                continue
        out.append(line)
    if slot is None:
        return text
    out[slot] = f"• {', '.join(n for n in gap_names if n in collected)}: {UNLISTED_LINE}"
    return "\n".join(out)


_PLAN_NAME_SPLIT = re.compile(r"\s*(?:/|,|·|&|\s및\s)\s*")


def _match_plan_tech(name: str, tech_by_name: dict) -> Optional[str]:
    """학습 계획의 techName → 부족한 기술 목록의 이름. 모델이 "Linux/UNIX", "AWS/GCP/Azure"처럼 합쳐 쓰면 예전엔
    이름이 안 맞아 그 계획이 통째로 조용히 버려졌다(2026-10-25 점검: 한화 공고 12개 중 9개 기술의 할 일이 사라짐).
    정확히 같은 이름 → 비교 키(대소문자·공백 무시)가 같은 이름 → 합친 이름을 나눠서 첫 번째로 맞는 이름 순."""
    name = (name or "").strip()
    if name in tech_by_name:
        return name
    by_key = {_tech_key(n): n for n in tech_by_name}
    for part in [name, *_PLAN_NAME_SPLIT.split(name)]:
        if _tech_key(part) in by_key:
            return by_key[_tech_key(part)]
    return None


def _user_narrative(uid: str) -> dict:
    """자기소개(bio)/프로젝트 설명 — 회사가 중시하는 가치에 비춰 "이 서술을 이렇게 보완하면
    좋겠다"는 코칭을 해주려면 지원자가 실제로 쓴 글이 있어야 한다. 둘 다 선택 입력이라 비어있을
    수 있고, 그 경우 _explain()이 자연스럽게 그 부분을 생략하도록 빈 문자열을 넘긴다."""
    bio = ""
    try:
        # maybe_single()은 0건이면 응답 객체 자체가 None으로 온다(.data가 아니라) — 먼저 걸러낸다.
        user_res = _db().table("user").select("bio").eq("id", uid).maybe_single().execute()
        user_row = user_res.data if user_res else None
        bio = (user_row or {}).get("bio") or ""
    except Exception as e:
        print(f"[자기소개 조회 실패] {type(e).__name__}: {e}")

    projects_text = ""
    try:
        project_rows = (
            _db().table("project").select("title, description").eq("user_id", uid).limit(5).execute().data
            or []
        )
        projects_text = "\n".join(
            f"- {p.get('title') or ''}: {p.get('description') or ''}"
            for p in project_rows
            if p.get("title") or p.get("description")
        )
    except Exception as e:
        print(f"[프로젝트 조회 실패] {type(e).__name__}: {e}")

    return {"bio": bio.strip(), "projects_text": projects_text.strip()}


EXPLAIN_FAILED_MESSAGE = "분석 결과를 불러오지 못했어요. 다시 시도해주세요."
NO_REQUIREMENTS_MESSAGE = "이 공고는 요구 기술 정보가 등록돼 있지 않아서 비교 분석을 할 수 없어요. 다른 공고를 선택해보세요."


def _explain_prompt(analysis: dict, accepted_profile: str = "", narrative: Optional[dict] = None) -> str:
    required_names = list(analysis["required"].values())
    possessed_names = list(analysis["possessed"].values())
    gap_names = list(analysis["gap"].values())
    missing_in_resume_names = list(analysis["missing_in_resume"].values())
    narrative = narrative or {}

    return f"""목표 공고: {analysis['company_name']} - {analysis['job_title']}
공고가 요구하는 기술: {', '.join(required_names) or '명시된 기술 없음'}
지원자가 이미 갖춘 기술: {', '.join(possessed_names) or '없음'}
부족한 기술: {', '.join(gap_names) or '없음 (요구 기술을 이미 모두 갖췄어요)'}
보유하고 있지만 이번 이력서에 안 넣은 기술(새로 배울 필요 없음, 이력서에 추가하라고만 안내): {', '.join(missing_in_resume_names) or '없음'}
공고 요구 경력: {analysis.get('job_career') or '명시 안 됨'}
지원자 경력: {_career_text(analysis.get('user_career_years'))}
회사 특징 태그: {', '.join(analysis['company_tags']) or '정보 없음'}
공고 내용 발췌(주요 업무·자격 요건):
{analysis.get('job_context') or '없음'}{_unlisted_note(analysis.get('unlisted_gap') or [])}
이 회사/직무가 중시하는 가치: {accepted_profile or '분석 정보 없음'}
지원자의 자기소개: {narrative.get('bio') or '작성하지 않음'}
지원자의 프로젝트:
{narrative.get('projects_text') or '없음'}{_resume_section_note(missing_in_resume_names, narrative)}

(참고: 지원자에 대해 알려진 정보는 위가 전부입니다. 외국어·국적·자격 요건 충족 여부나 위에 없는 경험·문제 해결
사례를 추측해서 "있다"고 쓰지 마세요. 확실하지 않으면 "해당한다면 ~"처럼 조건을 붙이세요.)"""


def _unlisted_note(unlisted: list) -> str:
    if not unlisted:
        return ""
    return (
        f"\n(참고: 부족한 기술 중 {', '.join(unlisted)}은 원티드 기술 태그에만 있고 공고의 업무·자격·우대 설명에는 이름이 나오지 않습니다. "
        "이 기술이 왜 필요한지 만들어내지 마세요.)"
    )


def _resume_section_note(missing_in_resume_names: list, narrative: dict) -> str:
    """[이력서·자기소개 보완]에 쓸 재료(이력서에 빠진 보유 기술, 자기소개, 프로젝트)가 하나도 없으면
    그 항목을 쓰지 말라고 명시한다 — 프롬프트 규칙만으로는 모델이 자기소개를 지어내서 "자기소개에
    ~한 경험을 쓰라"고 조언하는 경우가 실제로 있었다(2026-10-24, 자기소개·프로젝트 없는 계정)."""
    if missing_in_resume_names or narrative.get("bio") or narrative.get("projects_text"):
        return ""
    return "\n\n(참고: 이력서에 빠진 보유 기술도, 자기소개·프로젝트 설명도 없으니 [이력서·자기소개 보완] 항목은 통째로 쓰지 마세요.)"


GAP_SECTION_TITLE = "[우선 보완할 기술]"


def _drop_invented_gap_lines(text: str, gap_names: list) -> str:
    """[우선 보완할 기술]의 "• " 줄 중 부족한 기술 이름이 하나도 안 들어간 줄을 뺀다. 프롬프트로 "목록에 있는 이름만"이라고
    해도 모델이 "프로젝트 리딩 역량"처럼 요구 기술에 없는 역량을 지어내 넣는 경우가 남아 있어서(2026-10-25 생성물 점검)
    코드로 한 번 더 거른다. 부족한 기술이 없거나, 거르면 그 항목이 비어버리면 손대지 않는다(형식이 예상과 다를 때 안전하게)."""
    names = [n for n in gap_names if _tech_key(n)]
    if not names or GAP_SECTION_TITLE not in text:
        return text
    lines = text.split("\n")
    in_section, kept, dropped, section_bullets = False, [], 0, 0
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            in_section = stripped == GAP_SECTION_TITLE
        elif in_section and stripped.startswith("•"):
            section_bullets += 1
            # 짧은 이름은 경계를 봐야 한다 — 예전엔 부족한 기술 "C"가 "CISCO" 줄에 걸려 지어낸 줄이 안 빠졌다(2026-11-04)
            if not any(_mentions(n, stripped) for n in names):
                dropped += 1
                continue
        kept.append(line)
    return text if dropped == 0 or dropped == section_bullets else "\n".join(kept)


def _explain(analysis: dict, accepted_profile: str = "", narrative: Optional[dict] = None) -> str:
    response = _generate_content(
        model=MODEL,
        contents=_explain_prompt(analysis, accepted_profile, narrative),
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
    )
    return (response.text or "").strip() or EXPLAIN_FAILED_MESSAGE


def _explain_stream(analysis: dict, accepted_profile: str = "", narrative: Optional[dict] = None) -> Iterator[str]:
    yield from _stream_content(
        model=MODEL,
        contents=_explain_prompt(analysis, accepted_profile, narrative),
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
    )


def _input_hash(analysis: dict, accepted_profile: str, narrative: dict) -> str:
    """비교분석 설명을 만들 때 Gemini에 넘기는 입력 전체의 지문. 이 값이 지난번과 같으면 설명도
    같은 재료로 만든 것이라 Gemini를 다시 부를 필요가 없다. 프롬프트(SYSTEM_PROMPT)를 고치면
    지문이 바뀌어서 예전 설명이 자동으로 다시 만들어진다."""
    payload = {
        "resume_id": analysis.get("resume_id"),
        "required": sorted(analysis["required"]),
        "possessed": sorted(analysis["possessed"]),
        "gap": sorted(analysis["gap"]),
        "missing_in_resume": sorted(analysis["missing_in_resume"]),
        "accepted_profile": accepted_profile or "",
        "bio": narrative.get("bio") or "",
        "projects": narrative.get("projects_text") or "",
        "job_career": analysis.get("job_career") or "",
        "user_career_years": analysis.get("user_career_years"),
        "unlisted_gap": sorted(analysis.get("unlisted_gap") or []),
        "prompt": SYSTEM_PROMPT,
    }
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def _load_saved_roadmap(uid: str, job_id: int) -> tuple:
    """저장된 설명(roadmap_summary)과 체크리스트(roadmap 행)를 읽는다. roadmap_summary.input_hash
    컬럼이 아직 없는 DB(docs/supabase_schema.sql 21번 미실행)면 (None, [])을 돌려줘서 그냥
    예전처럼 새로 분석하게 한다."""
    try:
        res = (
            _db()
            .table("roadmap_summary")
            .select("explanation, input_hash")
            .eq("user_id", uid)
            .eq("job_id", job_id)
            .maybe_single()
            .execute()
        )
    except Exception as e:
        print(f"[저장된 비교분석 조회 실패 — 새로 분석] {type(e).__name__}: {e}")
        return None, []
    summary = res.data if res else None
    if not summary:
        return None, []
    rows = (
        _db()
        .table("roadmap")
        .select("id, tech_id, step_order, is_completed")
        .eq("user_id", uid)
        .eq("job_id", job_id)
        .execute()
        .data
        or []
    )
    return summary, rows


def _reuse_saved_roadmap(uid: str, job_id: int, analysis: dict, input_hash: str) -> Optional[dict]:
    """입력 지문이 같고 체크리스트(부족한 기술 목록)도 그대로면 저장된 결과를 그대로 돌려준다.
    목표기업을 열 때마다 Gemini로 다시 분석하던 것(매번 2~16초)을 입력이 바뀌었을 때만 하도록
    바꾼 것(2026-10-24, 속도 개선). 완료 체크도 저장된 행 그대로라 유지된다."""
    summary, rows = _load_saved_roadmap(uid, job_id)
    if not summary or summary.get("input_hash") != input_hash or not summary.get("explanation"):
        return None
    if {row["tech_id"] for row in rows} != set(analysis["gap"]):
        return None
    steps = sorted(
        (
            {
                "id": row["id"],
                "techId": row["tech_id"],
                "techName": analysis["gap"].get(row["tech_id"], ""),
                "stepOrder": row["step_order"],
                "isCompleted": bool(row["is_completed"]),
            }
            for row in rows
        ),
        key=lambda step: step["stepOrder"],
    )
    return {
        "explanation": summary["explanation"],
        "steps": steps,
        "hasRequirements": True,
        "resumeId": analysis.get("resume_id"),
        "missingInResume": list(analysis["missing_in_resume"].values()),
    }


def _save_roadmap_steps(uid: str, job_id: int, analysis: dict) -> list[dict]:
    """부족한 기술(gap)을 체크리스트(roadmap 행)로 교체 저장하고 화면용 steps를 돌려준다.

    다시 생성하면 이전 로드맵은 교체하되(DELETE /roadmap/{jobId}와 같은 정책), 완료 체크
    (is_completed)는 같은 기술이면 그대로 이어간다 — 안 그러면 다시 분석할 때마다 체크 표시가
    초기화된다."""
    old_completed_tech_ids = {
        row["tech_id"]
        for row in (
            _db()
            .table("roadmap")
            .select("tech_id, is_completed")
            .eq("user_id", uid)
            .eq("job_id", job_id)
            .execute()
            .data
            or []
        )
        if row.get("is_completed")
    }
    _db().table("roadmap").delete().eq("user_id", uid).eq("job_id", job_id).execute()

    gap_items = list(analysis["gap"].items())  # [(tech_id, name), ...]
    _drop_stale_learning_todos(uid, job_id, [tech_id for tech_id, _name in gap_items])
    if not gap_items:
        return []
    rows = [
        {
            "user_id": uid,
            "job_id": job_id,
            "tech_id": tech_id,
            "step_order": i + 1,
            "is_completed": tech_id in old_completed_tech_ids,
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
    return steps


def _drop_stale_learning_todos(uid: str, job_id: int, gap_tech_ids: list) -> None:
    """부족한 기술 목록이 바뀌면, 더 이상 부족하지 않은 기술의 추천학습 할 일(category='tech')을 지운다.
    예전엔 "다시 생성하기"를 누르기 전까지 옛 기술의 학습 블록이 남아서, 이미 갖춘 기술을 공부하라고
    보이는 경우가 있었다(2026-10-24 점검에서 92개 발견). 자격증/프로젝트 제안은 회사 기준이라 그대로 둔다."""
    query = (
        _db().table("learning_todo").delete().eq("user_id", uid).eq("job_id", job_id).eq("category", "tech")
    )
    if gap_tech_ids:
        query = query.not_.in_("tech_id", gap_tech_ids)
    query.execute()


def _save_roadmap_summary(
    uid: str, job_id: int, explanation: str, has_requirements: bool, resume_id: Optional[int], input_hash: Optional[str]
) -> None:
    """설명은 체크리스트와 별도로 (user_id, job_id) 1행인 roadmap_summary에 항상 upsert한다 —
    steps가 0건이어도(이미 다 갖췄거나 요구 기술 정보가 없음) 설명은 남아야 해서. 이게 없던
    때는 다시 열 때마다 설명이 사라져 매번 Gemini를 불러야 했다(사용자 피드백으로 발견)."""
    summary_row = {
        "user_id": uid,
        "job_id": job_id,
        "explanation": explanation,
        "has_requirements": has_requirements,
        "resume_id": resume_id,
        "input_hash": input_hash,
    }
    try:
        try:
            _db().table("roadmap_summary").upsert(summary_row, on_conflict="user_id,job_id").execute()
        except Exception as e:
            if "input_hash" not in str(e):
                raise
            # input_hash 컬럼이 아직 없는 DB — 지문 없이 저장(다음에도 재사용 없이 새로 분석될 뿐).
            summary_row.pop("input_hash")
            _db().table("roadmap_summary").upsert(summary_row, on_conflict="user_id,job_id").execute()
    except Exception as e:
        # 저장 실패해도 방금 만든 결과는 이번 응답엔 그대로 나간다 — 다음에 다시 열 때 새로 분석될 뿐.
        print(f"[roadmap_summary 저장 실패] {type(e).__name__}: {e}")


def _roadmap_events(
    uid: str, job_id: int, resume_id: Optional[int] = None, force: bool = False, stream: bool = False
) -> Iterator[dict]:
    """비교분석을 단계별 이벤트로 만든다 — 스트리밍 API는 이걸 한 줄씩 그대로 보내고, 한 번에
    받는 API(generate_roadmap)는 모아서 하나로 돌려준다.

        {"type": "steps", "steps": [...], "hasRequirements", "resumeId", "missingInResume"}
            → 부족한 기술 체크리스트. Gemini 없이 DB만으로 나와서 거의 바로(0.3초 안팎) 보낸다.
        {"type": "text", "delta": "..."}   → (stream=True일 때만) 설명 글이 생기는 대로 조각
        {"type": "done", "explanation": "..."}  → 완성된 설명(저장까지 끝난 뒤)

    force=False(목표기업을 열 때)면 입력 지문이 지난번과 같을 때 저장된 결과를 그대로 쓰고,
    force=True("다시 분석하기")면 항상 새로 만든다."""
    resume_id = _resolve_resume_id(uid, resume_id)
    analysis = _gap_analysis(uid, job_id, resume_id)
    has_requirements = bool(analysis["required"])
    meta = {
        "hasRequirements": has_requirements,
        "resumeId": resume_id,
        "missingInResume": list(analysis["missing_in_resume"].values()),
        # 공고 요구 기술 중 이미 가진 것(마스터 풀 기준) — 체크리스트에서 숨기지 않고 "보유"로 체크된 채 보여준다(2026-10-25 사용자 요청)
        "ownedTechs": [name for tid, name in analysis["required"].items() if tid not in analysis["gap"]],
    }

    # 크롤링 과정에서 요구 기술(jobtech)이 아예 안 뽑힌 공고가 꽤 있다 — 이 경우 gap도 항상 비어서
    # Gemini가 "다 갖추셨어요!"라고 잘못 설명하게 두면 안 된다(실제로는 "비교할 데이터가 없다").
    # Gemini 호출 자체를 건너뛰고 솔직한 안내만 돌려준다 — 토큰도 아낌.
    if not has_requirements:
        yield {"type": "steps", "steps": _save_roadmap_steps(uid, job_id, analysis), **meta}
        _save_roadmap_summary(uid, job_id, NO_REQUIREMENTS_MESSAGE, False, resume_id, None)
        yield {"type": "done", "explanation": NO_REQUIREMENTS_MESSAGE}
        return

    accepted_profile = _get_or_create_accepted_profile(job_id, analysis["job"])
    narrative = _user_narrative(uid)
    input_hash = _input_hash(analysis, accepted_profile, narrative)
    if not force:
        saved = _reuse_saved_roadmap(uid, job_id, analysis, input_hash)
        if saved:
            yield {"type": "steps", "steps": saved["steps"], **meta}
            yield {"type": "done", "explanation": saved["explanation"]}
            return

    yield {"type": "steps", "steps": _save_roadmap_steps(uid, job_id, analysis), **meta}
    if stream:
        parts = []
        for delta in _explain_stream(analysis, accepted_profile, narrative):
            parts.append(delta)
            yield {"type": "text", "delta": delta}
        explanation = "".join(parts).strip() or EXPLAIN_FAILED_MESSAGE
    else:
        explanation = _explain(analysis, accepted_profile, narrative)
    explanation = _drop_invented_gap_lines(explanation, list(analysis["gap"].values()))
    explanation = _replace_unlisted_gap_lines(explanation, list(analysis["gap"].values()), analysis.get("unlisted_gap") or [])
    _save_roadmap_summary(uid, job_id, explanation, True, resume_id, input_hash)
    yield {"type": "done", "explanation": explanation}


def generate_roadmap(uid: str, job_id: int, resume_id: Optional[int] = None, force: bool = False) -> dict:
    """한 번에 받는 버전(POST /api/roadmap) — _roadmap_events를 모아서 하나로 돌려준다."""
    result: dict = {}
    for event in _roadmap_events(uid, job_id, resume_id, force):
        if event["type"] == "steps":
            result.update({k: v for k, v in event.items() if k != "type"})
        elif event["type"] == "done":
            result["explanation"] = event["explanation"]
    return result


def _parse_learning_json(text: str) -> list[dict]:
    text = (text or "").strip()
    # Gemini가 가끔 ```json ... ``` 코드블록으로 감싸서 줄 때가 있어 방어적으로 벗겨낸다.
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()
    return json.loads(text)


def _generate_cert_project_suggestions(job: dict, accepted_profile: str) -> dict:
    """회사가 중시하는 가치(accepted_profile) + 공고 내용을 보고 자격증/프로젝트 아이디어를
    질적으로 제안한다. "개수가 몇 개 필요하다" 같은 근거 없는 수치는 절대 말하지 않는다
    (CERT_PROJECT_SYSTEM_PROMPT 참고) — accepted_profile 자체가 없으면(공고가 아직 분석된
    적 없고 이번에도 실패하는 등) 근거가 없어서 Gemini를 부르지 않고 빈 제안을 돌려준다."""
    if not accepted_profile:
        return {"certificates": [], "projects": []}

    prompt = f"""직무: {job.get("title") or ""}
공고 요구 경력: {job.get("career") or "명시 안 됨"}
지원자 경력: {job.get("applicant_career") or "알 수 없음"}
공고 내용: {(job.get("description") or "")[:3000]}
이 회사/직무가 중시하는 가치: {accepted_profile}"""

    try:
        response = _generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(system_instruction=CERT_PROJECT_SYSTEM_PROMPT),
        )
        parsed = _parse_learning_json(response.text or "")
    except Exception as e:
        print(f"[자격증/프로젝트 추천 실패] {type(e).__name__}: {e}")
        return {"certificates": [], "projects": []}

    return {
        "certificates": [s for s in (parsed.get("certificates") or []) if isinstance(s, str) and s.strip()],
        "projects": [s for s in (parsed.get("projects") or []) if isinstance(s, str) and s.strip()],
    }


def _learning_inputs(uid: str, job_id: int) -> tuple:
    """추천학습 재료: (부족한 기술 {이름: tech_id}, 공고, 회사가 중시하는 가치). 부족한 기술은
    비교분석이 저장해둔 roadmap 행에서 읽는다 — 여기서 갭 분석을 다시 하지 않는다."""
    gap_rows = (
        _db().table("roadmap").select("tech_id, techstack(name)").eq("user_id", uid).eq("job_id", job_id).execute().data
        or []
    )
    tech_by_name: dict[str, int] = {}
    for row in gap_rows:
        name = (row.get("techstack") or {}).get("name")
        if name:
            tech_by_name[name] = row["tech_id"]

    # 자격증/프로젝트 제안용으로 공고 정보 + accepted_profile을 가져온다 — 비교분석에서 이미
    # 합성해뒀으면 캐시만 읽어서 Gemini 재호출 없음.
    job = None
    accepted_profile = ""
    try:
        job_res = (
            _db()
            .table("job")
            .select("title, description, career, company_tags, company_id, company(name)")
            .eq("id", job_id)
            .maybe_single()
            .execute()
        )
        job = job_res.data if job_res else None
        if job:
            accepted_profile = _get_or_create_accepted_profile(job_id, job)
            # 자격증 제안이 지원자 경력에 맞게(신입에게 CCIE·PMP 같은 고경력 자격증을 권하지 않게)
            job = {**job, "applicant_career": _career_text(_career_years(uid))}
    except Exception as e:
        print(f"[추천학습 공고 조회 실패] {type(e).__name__}: {e}")
    return tech_by_name, job, accepted_profile


def _learning_prompt(job: Optional[dict], tech_by_name: dict) -> str:
    """학습 계획 입력 — 예전엔 기술 이름만 넘겨서 공고 문맥을 몰랐다(한화 가상화 공고의 HCI를 UX로 해석해 사용자
    여정 지도·Figma 할 일을 만든 사례, 2026-10-25 점검). 직무명과 업무·자격 발췌를 같이 넘긴다."""
    job = job or {}
    return f"""직무: {job.get("title") or ""}
공고 내용 발췌(주요 업무·자격 요건):
{_job_context(job) or "없음"}
부족한 기술 목록: {', '.join(tech_by_name.keys())}"""


def _plan_rows(uid: str, job_id: int, tech_by_name: dict, plan_items: list, start_order: int = 1) -> list[dict]:
    rows = []
    step_order = start_order
    for item in plan_items:
        tech_id = tech_by_name.get(_match_plan_tech((item or {}).get("techName"), tech_by_name))
        if not tech_id:
            continue  # 목록에 없는 기술(_match_plan_tech로도 못 찾은 이름)은 건너뜀
        for stage_item in item.get("stages") or []:
            stage = ((stage_item or {}).get("stage") or "").strip() or None
            for todo_text in (stage_item or {}).get("todos") or []:
                rows.append(
                    {
                        "user_id": uid,
                        "job_id": job_id,
                        "tech_id": tech_id,
                        "category": "tech",
                        "stage": stage,
                        "content": todo_text,
                        "step_order": step_order,
                        "is_completed": False,
                    }
                )
                step_order += 1
    return rows


def _suggestion_rows(uid: str, job_id: int, suggestions: Optional[dict], start_order: int) -> list[dict]:
    rows = []
    step_order = start_order
    for category, texts in (
        ("certificate", (suggestions or {}).get("certificates") or []),
        ("project", (suggestions or {}).get("projects") or []),
    ):
        for text in texts:
            rows.append(
                {
                    "user_id": uid,
                    "job_id": job_id,
                    "tech_id": None,
                    "category": category,
                    "stage": None,
                    "content": text,
                    "step_order": step_order,
                    "is_completed": False,
                }
            )
            step_order += 1
    return rows


def _save_learning(uid: str, job_id: int, rows: list[dict], tech_by_name: dict) -> list[dict]:
    """이전 학습 계획을 교체 저장하고(roadmap/roadmap_summary와 같은 정책) 화면용 todos를 돌려준다."""
    _db().table("learning_todo").delete().eq("user_id", uid).eq("job_id", job_id).execute()
    if not rows:
        return []
    inserted = _db().table("learning_todo").insert(rows).execute().data or []
    name_by_tech_id = {tid: name for name, tid in tech_by_name.items()}
    todos = [
        {
            "id": row["id"],
            "techId": row["tech_id"],
            "techName": name_by_tech_id.get(row["tech_id"], "") if row["tech_id"] else "",
            "category": row["category"],
            "stage": row.get("stage"),
            "content": row["content"],
            "stepOrder": row["step_order"],
            "isCompleted": row["is_completed"],
        }
        for row in inserted
    ]
    todos.sort(key=lambda t: t["stepOrder"])
    return todos


def generate_learning_plan(uid: str, job_id: int) -> dict:
    """한 번에 받는 버전(POST /api/roadmap/learning). 부족한 기술마다 학습 할 일(category='tech')을,
    그리고 회사가 중시하는 가치(acceptedprofile)에 근거해 자격증/프로젝트 아이디어(category=
    'certificate'/'project')를 만든다. "무엇이 부족한지"는 비교분석의 역할이고 여기는 "어떻게
    준비할지"만 맡아서, 비교분석을 먼저 돌려야 의미가 있다."""
    tech_by_name, job, accepted_profile = _learning_inputs(uid, job_id)

    # 둘 다 만들 재료가 없으면 Gemini를 부르지 않고 바로 빈 목록(토큰도 아낌).
    if not tech_by_name and not accepted_profile:
        return {"todos": _save_learning(uid, job_id, [], tech_by_name)}

    # 기술별 학습 계획과 자격증/프로젝트 제안은 서로의 결과가 필요 없어서 Gemini를 동시에 부른다
    # (2026-10-24 속도 개선 — 예전엔 차례로 불러서 두 응답 시간이 더해졌다: 약 3.1초 + 1.2초).
    with ThreadPoolExecutor(max_workers=2) as pool:
        plan_future = (
            pool.submit(
                _generate_content,
                model=MODEL,
                contents=_learning_prompt(job, tech_by_name),
                config=types.GenerateContentConfig(system_instruction=LEARNING_PLAN_SYSTEM_PROMPT),
            )
            if tech_by_name
            else None
        )
        suggestions_future = (
            pool.submit(_generate_cert_project_suggestions, job, accepted_profile) if accepted_profile else None
        )
        plan_response = plan_future.result() if plan_future else None
        suggestions = suggestions_future.result() if suggestions_future else None

    plan_items = _parse_learning_json(plan_response.text or "") if plan_response is not None else []
    rows = _plan_rows(uid, job_id, tech_by_name, plan_items)
    rows += _suggestion_rows(uid, job_id, suggestions, len(rows) + 1)
    return {"todos": _save_learning(uid, job_id, rows, tech_by_name)}


def _parse_json_line(text: str) -> list[dict]:
    """JSON 한 줄(또는 여러 줄을 이어 붙인 덩어리)에서 객체를 꺼낸다. 모델이 지시를 어기고 배열로
    감싸거나 줄 끝에 쉼표를 붙여도 읽히게, 바깥 [ ] 와 끝 쉼표를 떼고 한 번 더 시도한다."""
    text = text.strip()
    for candidate in (text, text.rstrip(",").lstrip("[").rstrip("]").strip().rstrip(",")):
        try:
            value = json.loads(candidate)
        except ValueError:
            continue
        items = value if isinstance(value, list) else [value]
        return [v for v in items if isinstance(v, dict)]
    return []


class _JsonLineReader:
    """스트리밍으로 조각조각 들어오는 글을 줄 단위로 모아서, 완성된 JSON 객체만 꺼낸다.
    모델이 객체 하나를 여러 줄에 걸쳐 쓰면 이어 붙여서 다시 시도한다."""

    def __init__(self):
        self.buffer = ""
        self.pending = ""

    def feed(self, text: str) -> list[dict]:
        self.buffer += text
        items = []
        while "\n" in self.buffer:
            line, self.buffer = self.buffer.split("\n", 1)
            items += self._line(line)
        return items

    def finish(self) -> list[dict]:
        items = self._line(self.buffer)
        self.buffer = ""
        return items

    def _line(self, line: str) -> list[dict]:
        line = line.strip()
        if not line or line.startswith("```") or line in ("[", "]"):
            return []
        if self.pending:
            items = _parse_json_line(line)
            if items:  # 앞에 덜 끝난 덩어리가 있어도 이 줄이 혼자 완성된 객체면 그걸 쓴다
                self.pending = ""
                return items
        self.pending = f"{self.pending}\n{line}" if self.pending else line
        items = _parse_json_line(self.pending)
        if items:
            self.pending = ""
        return items


def _learning_events(uid: str, job_id: int) -> Iterator[dict]:
    """추천학습 스트리밍(POST /api/roadmap/learning/stream)용 이벤트 생성기.

        {"type": "tech", "techName": "...", "stages": [...]}   → 기술 하나의 학습 계획이 완성될 때마다
        {"type": "suggestions", "certificates": [...], "projects": [...]}  → 자격증/프로젝트 제안(동시 생성)
        {"type": "done", "todos": [...]}  → DB 저장까지 끝난 최종 목록(완료 체크용 id 포함)

    10초 넘게 걸리던 화면이 첫 기술부터 몇 초 만에 채워지기 시작한다(2026-10-24)."""
    tech_by_name, job, accepted_profile = _learning_inputs(uid, job_id)
    if not tech_by_name and not accepted_profile:
        yield {"type": "done", "todos": _save_learning(uid, job_id, [], tech_by_name)}
        return

    plan_items: list[dict] = []
    suggestions = None
    pool = ThreadPoolExecutor(max_workers=1)
    suggestions_future = (
        pool.submit(_generate_cert_project_suggestions, job, accepted_profile) if accepted_profile else None
    )

    def suggestions_event(result):
        return {"type": "suggestions", "certificates": result["certificates"], "projects": result["projects"]}

    def accept(item):
        name = _match_plan_tech(item.get("techName"), tech_by_name)
        if name and name not in {p["techName"] for p in plan_items}:
            item = {**item, "techName": name}  # "Linux/UNIX" → "Linux": 화면 묶음·저장 모두 목록 이름 기준
            plan_items.append(item)
            return {"type": "tech", "techName": name, "stages": item.get("stages") or []}
        return None

    try:
        if tech_by_name:
            reader = _JsonLineReader()
            full_text = []
            for delta in _stream_content(
                model=MODEL,
                contents=_learning_prompt(job, tech_by_name),
                config=types.GenerateContentConfig(system_instruction=LEARNING_PLAN_STREAM_PROMPT),
            ):
                full_text.append(delta)
                for item in reader.feed(delta):
                    event = accept(item)
                    if event:
                        yield event
                if suggestions_future and suggestions is None and suggestions_future.done():
                    suggestions = suggestions_future.result()
                    yield suggestions_event(suggestions)
            for item in reader.finish():
                event = accept(item)
                if event:
                    yield event
            if not plan_items and full_text:
                # 모델이 형식을 무시하고 여러 줄짜리 배열로 썼으면 끝에서 통째로 한 번 더 읽어본다.
                try:
                    for item in _parse_learning_json("".join(full_text)):
                        event = accept(item or {})
                        if event:
                            yield event
                except ValueError:
                    pass
        if suggestions_future and suggestions is None:
            suggestions = suggestions_future.result()
            yield suggestions_event(suggestions)
    finally:
        pool.shutdown(wait=False)

    rows = _plan_rows(uid, job_id, tech_by_name, plan_items)
    rows += _suggestion_rows(uid, job_id, suggestions, len(rows) + 1)
    yield {"type": "done", "todos": _save_learning(uid, job_id, rows, tech_by_name)}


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
    # 어떤 이력서(부분집합) 기준으로 분석할지 — 생략/None이면 유저 전체 마스터 풀을 본다
    # (docs/supabase_schema.sql 17번 항목). 프론트는 보통 본인 이력서 목록에서만 고르지만,
    # 서버에서도 소유 확인한다(_resolve_resume_id).
    resume_id: Optional[int] = None
    # True면 입력이 같아도 저장된 결과를 재사용하지 않고 새로 분석("다시 분석하기" 버튼).
    force: bool = False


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
    resumeId: Optional[int] = None
    missingInResume: list[str] = []  # 보유했지만 이 이력서엔 안 넣은 요구 기술(학습 추천 아님)
    ownedTechs: list[str] = []  # 공고 요구 기술 중 이미 가진 것(missingInResume 포함) — 체크된 채로 표시


@app.post("/api/roadmap",response_model=RoadmapResponse)
def roadmap_endpoint(req: RoadmapRequest, authorization: Optional[str] = Header(None)) -> RoadmapResponse:
    # _verify_user를 포함해 핸들러 전체를 감싼다 — 여기서 하나라도 안 잡힌 예외가 새면
    # FastAPI가 바디 없는 맨 "Internal Server Error" 500을 그대로 내보내서 프론트가 원인을
    # 전혀 못 보여준다(parse-pdf.py에서 같은 패턴의 버그를 먼저 발견해서 고쳤음).
    try:
        uid = _verify_user(authorization)
        result = generate_roadmap(uid, req.job_id, req.resume_id, req.force)
    except HTTPException:
        raise
    except Exception as e:
        print(f"[roadmap 생성 실패] {type(e).__name__}: {e}")
        if quota := _quota_info(e):
            return _quota_response(quota)
        raise HTTPException(status_code=502, detail="로드맵 생성에 실패했어요. 잠시 후 다시 시도해주세요.")
    return RoadmapResponse(**result)


class LearningTodo(BaseModel):
    id: int
    techId: Optional[int] = None
    techName: str
    category: str = "tech"
    stage: Optional[str] = None
    content: str
    stepOrder: int
    isCompleted: bool


class LearningPlanResponse(BaseModel):
    todos: list[LearningTodo]


@app.post("/api/roadmap/learning", response_model=LearningPlanResponse)
def learning_endpoint(req: RoadmapRequest, authorization: Optional[str] = Header(None)) -> LearningPlanResponse:
    try:
        uid = _verify_user(authorization)
        result = generate_learning_plan(uid, req.job_id)
    except HTTPException:
        raise
    except Exception as e:
        print(f"[추천학습 생성 실패] {type(e).__name__}: {e}")
        if quota := _quota_info(e):
            return _quota_response(quota)
        raise HTTPException(status_code=502, detail="학습 계획 생성에 실패했어요. 잠시 후 다시 시도해주세요.")
    return LearningPlanResponse(**result)


# ---------------------------------------------------------------------------
# 스트리밍 버전 (2026-10-24) — 응답 본문을 NDJSON(한 줄에 JSON 이벤트 하나)으로 흘려보낸다.
# 기존 POST /api/roadmap, /api/roadmap/learning은 그대로 두고(테스트·측정 스크립트가 씀) 화면만 이쪽을 쓴다.
# 스트림이 이미 시작된 뒤엔 HTTP 상태 코드를 바꿀 수 없어서, 그 뒤의 실패는 {"type": "error"} 줄로 알린다.
# ---------------------------------------------------------------------------
def _ndjson_response(make_events, failure_detail: str, label: str) -> StreamingResponse:
    def body():
        try:
            for event in make_events():
                yield json.dumps(event, ensure_ascii=False) + "\n"
        except HTTPException as e:
            yield json.dumps({"type": "error", "detail": e.detail}, ensure_ascii=False) + "\n"
        except Exception as e:
            print(f"[{label} 실패] {type(e).__name__}: {e}")
            if quota := _quota_info(e):
                error = {"type": "error", "detail": QUOTA_MESSAGES[quota["kind"]], "quota": quota}
            else:
                error = {"type": "error", "detail": failure_detail}
            yield json.dumps(error, ensure_ascii=False) + "\n"

    return StreamingResponse(
        body(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/api/roadmap/stream")
def roadmap_stream_endpoint(req: RoadmapRequest, authorization: Optional[str] = Header(None)) -> StreamingResponse:
    uid = _verify_user(authorization)  # 로그인 실패는 스트림 시작 전에 401로
    return _ndjson_response(
        lambda: _roadmap_events(uid, req.job_id, req.resume_id, req.force, stream=True),
        "로드맵 생성에 실패했어요. 잠시 후 다시 시도해주세요.",
        "roadmap 스트리밍",
    )


@app.post("/api/roadmap/learning/stream")
def learning_stream_endpoint(req: RoadmapRequest, authorization: Optional[str] = Header(None)) -> StreamingResponse:
    uid = _verify_user(authorization)
    return _ndjson_response(
        lambda: _learning_events(uid, req.job_id),
        "학습 계획 생성에 실패했어요. 잠시 후 다시 시도해주세요.",
        "추천학습 스트리밍",
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8001)
