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
# 과제 중심 단계형 학습 계획(2026-11-07, docs/research/관련연구_및_평가설계.md 6-5) — 예전엔 기술마다 따로 "학습 → 실습 →
# 미니 프로젝트"를 써서, FinOps 공고에 "게시판 만들기"처럼 공고와 무관한 튜토리얼이 나왔다(실제 생성물 점검). 이제 먼저 공고
# 업무를 본뜬 [공통 과제]를 정하고(_generate_anchor_project), 기술마다 단계의 마지막이 그 과제의 한 부분을 만드는 일이 되게 한다.
# 할 일마다 학습 목표·이 공고에 왜 필요한지·산출물·완료 기준을 받아 detail에 저장한다(PlanGlow: 날마다 근거·학습 목표).
LEARNING_PLAN_SYSTEM_PROMPT = """당신은 Future Drive의 취업 컨설턴트 전문가입니다. 지원자가 [목표 공고]에 지원하려고
[부족한 기술]을 익히는 학습 계획을, [공통 과제] 하나를 완성해 가는 흐름으로 세우세요.

- 기술마다 "학습"(핵심 개념 이해) → "실습"(직접 적용) → "과제"([공통 과제]에서 그 기술이 쓰이는 구성요소 만들기)
  순서로 단계를 쓰세요. 단계마다 할 일 1~4개, "학습" 안에서도 작은 단위로 쪼개세요.
- 기간을 먼저 정하지 말고 내용부터 세우세요. 이 기술을 [목표 공고]·[공통 과제]에 쓸 수준으로 익히는 데 필요한 것을 빠짐없이
  할 일로 쓰고, 할 일마다 실제로 드는 시간을 hours(시간 단위 숫자)로 추정하세요. 기간(며칠)은 프로그램이 하루 공부 2시간 기준으로
  계산합니다 — todo 문장에 "(3일)" 같은 기간 표시는 쓰지 마세요. 할 일 개수에 제한은 없습니다.
- 내용을 빠뜨리지 않게, 먼저 이 기술에서 [목표 공고] 업무와 [공통 과제]에 실제로 쓰이는 하위 주제를 빠짐없이 떠올리고
  하위 주제마다 "이해하기"와 "직접 해 보기" 할 일을 쓰세요([기술별 출발 수준]이 "기초 생략"이면 이미 아는 부분은 빼세요).
- 할 일 하나는 한두 번 앉아서 끝낼 수 있는 크기(hours 4 이하)로 쪼개세요. 더 크면 나누세요. hours는 처음 해 보는 사람이 실제로
  걸리는 시간으로 넉넉히 잡으세요(검색·오류 해결 포함). 기준: 개념 하나 이해하고 정리 2~3시간, 설정·실습 하나 3~4시간,
  과제 기능 하나 4~8시간(나눠서). todo는 "개념 정리"처럼 뭉뚱그리지 말고 그날 할 구체적인 동작으로
  쓰세요(예: "비용 데이터 타입 3개 정의하기").
- [기술별 출발 수준]이 "기초 생략"인 기술은 "학습" 단계를 할 일 1개 이하로 줄이고, 이미 아는 관련 기술과
  다른 점부터 다루세요. 처음부터 다시 가르치지 마세요.
- "과제" 단계는 반드시 [공통 과제]의 구성요소 이름을 들어 그 부분을 만드는 일로 쓰세요. [공통 과제]에 들어가지
  않은 기술(업무 연결 없음)은 "학습"·"실습"만 할 일 2~3개로 짧게 쓰세요.
- [지원자 프로젝트]가 있고 그 기술을 붙여 볼 수 있으면 "실습"에서 그 프로젝트를 활용해도 됩니다.
- 할 일마다 다섯 칸을 쓰세요.
  todo: 20~45자 한 문장(기간 표시 없이 — 캘린더 제목에 그대로 들어갑니다)
  hours: 이 할 일에 실제로 드는 시간(숫자)
  goal: 학습 목표 한 문장 — "설명할 수 있다", "구현할 수 있다", "설계할 수 있다"처럼 확인할 수 있는 동사로
  why: 이 공고에서 왜 필요한지 한 문장 — [공고 내용 발췌]의 업무나 [공통 과제]와 연결하고, 공고에 없는 내용을 지어내지 마세요
  output: 끝나면 남는 산출물(코드 파일·화면·문서·다이어그램 등)
  check: 다 했는지 스스로 확인하는 기준 한 문장(예: "샘플 데이터로 실행해 결과 표가 나온다")
- 특정 강의·책·사이트 이름은 쓰지 마세요(자료 링크는 따로 붙입니다).
- "찾아보기", "살펴보기", "팔로우하기"처럼 결과물이 안 남는 할 일은 쓰지 마세요.
- techName에는 [부족한 기술]의 이름을 글자 그대로, 기술 하나당 계획 하나씩 쓰세요. "Linux/UNIX",
  "AWS/GCP/Azure"처럼 여러 기술을 하나로 합치지 마세요(합치면 저장할 때 연결이 안 됩니다).
- 기술 이름이 여러 뜻으로 읽히면 [공고 내용 발췌]의 문맥대로 해석하세요. 예: 가상화·서버 인프라 공고의
  "HCI"는 UX(Human-Computer Interaction)가 아니라 하이퍼컨버지드 인프라(Hyper-Converged Infrastructure)입니다.
- 기술은 [부족한 기술]에 적힌 순서대로 쓰세요(과제를 만드는 순서로 정렬해 둔 것입니다).
- [목표 깊이]에 맞추세요. 맛보기면 "과제" 단계는 할 일 1개로 짧게, 실무 대비면 하위 주제마다 테스트·예외 처리·성능·배포 같은 심화 할 일을 더하세요.
- 기술이 6개 이상이면 기술당 할 일을 3~4개로 줄여 전체 분량이 너무 길어지지 않게 하세요.
"""
LEARNING_PLAN_RULES = LEARNING_PLAN_SYSTEM_PROMPT

_LEARNING_TODO_JSON = '{"todo": "할 일", "hours": 3, "goal": "학습 목표", "why": "이 공고에 필요한 이유", "output": "산출물", "check": "완료 기준"}'

# 한 번에 받는 버전(POST /api/roadmap/learning, 그리고 검토 뒤 다시 쓰기): 전체를 JSON 배열 하나로.
LEARNING_PLAN_SYSTEM_PROMPT = LEARNING_PLAN_RULES + f"""- 반드시 아래 JSON 형식으로만 답하세요 — 다른 설명이나 마크다운 코드 블록 표시 없이 JSON만
  출력하세요.

[{{"techName": "기술명", "stages": [
  {{"stage": "학습", "todos": [{_LEARNING_TODO_JSON}]}},
  {{"stage": "실습", "todos": [...]}},
  {{"stage": "과제", "todos": [...]}}
]}}, ...]"""

# 스트리밍 버전(POST /api/roadmap/learning/stream): 기술 하나가 끝날 때마다 화면에 바로 보여줄 수
# 있게, 배열로 감싸지 않고 기술 하나당 JSON 객체 한 줄(NDJSON)로 쓰게 한다.
LEARNING_PLAN_STREAM_PROMPT = LEARNING_PLAN_RULES + f"""- 기술 하나당 JSON 객체 하나를 한 줄에 쓰고 줄바꿈으로 구분하세요. 배열([ ])로 감싸지 말고,
  객체 안에서 줄을 바꾸지 말고, 다른 설명이나 마크다운 코드 블록 표시 없이 그 줄들만 출력하세요.

{{"techName": "기술명", "stages": [{{"stage": "학습", "todos": [{_LEARNING_TODO_JSON}]}}, {{"stage": "실습", "todos": [...]}}, {{"stage": "과제", "todos": [...]}}]}}
{{"techName": "다른 기술명", "stages": [...]}}"""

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


# 1단계 — 공고 업무를 본뜬 공통 과제(Abu-Rasheed et al. 2024: 학습자가 풀 문제에서 학습 목표를 뽑음 / GenMentor: 직무 목표 → 기술)
ANCHOR_PROJECT_PROMPT = """당신은 Future Drive의 취업 컨설턴트 전문가입니다. [목표 공고]의 주요 업무를 본뜬 포트폴리오 과제
하나를 정하세요. 지원자가 [부족한 기술]을 익히면서 직접 만들어 이력서에 쓸 수 있는 크기(2~6주)여야 합니다.

- title: 과제 이름(40자 이내)
- goal: 이 과제가 공고의 어떤 업무를 본뜬 것인지, 완성하면 무엇을 보여줄 수 있는지 2문장 이내로
- components: 구성요소 3~5개. 각각 name(20자 이내), skills(이 구성요소에 쓰는 [부족한 기술] 이름을 글자 그대로,
  없으면 빈 배열), description(무엇을 만드는지 한 문장)
- [업무 연결 없음]에 적힌 기술은 억지로 넣지 마세요. 그 밖의 [부족한 기술]은 모두 어느 구성요소엔가 들어가게 하세요.
- 구성요소는 만드는 순서대로 쓰세요(데이터·기반 → 기능 → 화면·배포처럼).
- 과제 크기는 [목표 깊이]에 맞추세요(맛보기면 작게, 실무 대비면 테스트·배포·운영까지).
- outcome: [목표 깊이]까지 이 계획을 마치면 지원자가 실제로 할 수 있게 되는 것을 1~2문장으로 — 과장하지 마세요(입문이면 입문이라고).
- beyond: 이 공고가 요구하는 실무 수준(경력자 수준)까지 이 계획 뒤에 더 필요한 것을 1~2문장으로.
- 공고에 없는 업무를 지어내지 마세요. 공고 업무가 기술과 거의 무관하면 그 기술들을 연습할 수 있는 가장 가까운 과제로 정하세요.
- 반드시 아래 JSON 형식으로만 답하세요 — 다른 설명이나 마크다운 코드 블록 표시 없이 JSON만 출력하세요.

{"title": "과제 이름", "goal": "과제 설명", "outcome": "마치면 할 수 있는 것", "beyond": "실무 수준까지 더 필요한 것", "components": [{"name": "구성요소", "skills": ["기술명"], "description": "만드는 것"}]}"""

# 5단계 — 기준표 판정(PathBuilder: 점수가 기준 미만이면 피드백을 붙여 다시 생성 / PlanGlow: 초안 → 비평 → 개선)
LEARNING_JUDGE_PROMPT = """당신은 취업 준비 학습 계획 검토자입니다. 아래 학습 계획을 네 기준으로 1~10점 매기세요.

- job: 할 일과 과제가 [목표 공고]의 실제 업무와 이어지는가(공고와 무관한 일반 튜토리얼이면 낮게)
- level: [기술별 출발 수준]을 반영했는가(관련 기술을 이미 아는데 기초부터 반복하면 낮게)
- concrete: 할 일마다 산출물·완료 기준이 구체적이고 확인 가능한가(막연하면 낮게)
- time: 할 일 앞 기간(하루 2시간 공부 기준)이 [기술별 출발 수준]에서 처음 해 보는 사람에게 현실적인가(큰 주제 하나를 하루이틀에
  몰아넣는 등 낙관적이면 낮게 — 그럴 땐 할 일을 나누고 시간을 늘리라고 쓰세요)

[부족한 기술] 목록은 비교분석이 공고와 지원자 스펙을 비교해 정한 것이라 바꿀 수 없습니다. 목록 밖의 다른 기술·도구를
배우라고 하거나 목록의 기술을 빼라고 하지 말고, 목록의 기술을 공고 업무에 어떻게 쓰는 방향으로 고칠지만 쓰세요.
7점 미만인 기준이 있으면 feedback에 고칠 점을 기술 이름과 할 일을 들어 구체적으로 쓰세요. 다 7점 이상이면 빈 문자열.
반드시 아래 JSON 형식으로만 답하세요 — 다른 설명이나 마크다운 코드 블록 표시 없이 JSON만 출력하세요.

{"job": 0, "level": 0, "concrete": 0, "time": 0, "feedback": ""}"""
LEARNING_JUDGE_THRESHOLD = 7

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


# ---------------------------------------------------------------------------
# 과제 중심 단계형 학습 계획 (2026-11-07) — docs/research/관련연구_및_평가설계.md 6-5
#   0 입력(공고·부족한 기술·내 프로필) → 1 공통 과제(LLM) → 2 출발 수준(규칙) → 3 순서(규칙) → 4 단계별 할 일(LLM)
#   → 5 코드 검사 + 기준표 판정, 미달이면 피드백 붙여 1회 다시 쓰기(LLM) → 6 검증된 자료 링크(규칙) → 7 일정은 프론트 기존 코드
# ---------------------------------------------------------------------------

# 6단계 — 공식 문서·튜토리얼 링크. 모델이 자료를 지어내지 않게(2026-10-25 점검) 코드가 붙인다(PlanGlow: 자료는 검색·검증해서
# 붙이고 생성하지 않음). 공고에 자주 나오는 개발 도구 위주로, 2026-11-07에 전부 접속(HTTP 200) 확인 — 접속이 거부된 Photoshop·
# MySQL·Tableau 공식 페이지는 확인할 수 없어 뺐다. 목록에 없는 기술은 링크를 안 붙인다.
LEARNING_RESOURCES = {
    "Python": "https://docs.python.org/ko/3/tutorial/index.html",
    "AWS": "https://aws.amazon.com/ko/getting-started/",
    "SQL": "https://www.postgresql.org/docs/current/tutorial-sql.html",
    "Excel": "https://support.microsoft.com/ko-kr/excel",
    "Figma": "https://help.figma.com/hc/en-us",
    "Git": "https://git-scm.com/book/ko/v2",
    "GitHub": "https://docs.github.com/ko/get-started",
    "Notion": "https://www.notion.com/help",
    "React": "https://ko.react.dev/learn",
    "Docker": "https://docs.docker.com/get-started/",
    "Java": "https://dev.java/learn/",
    "TypeScript": "https://www.typescriptlang.org/ko/docs/handbook/intro.html",
    "Kubernetes": "https://kubernetes.io/ko/docs/tutorials/",
    "JavaScript": "https://developer.mozilla.org/ko/docs/Web/JavaScript/Guide",
    "HTML": "https://developer.mozilla.org/ko/docs/Web/HTML",
    "C++": "https://learn.microsoft.com/ko-kr/cpp/cpp/",
    "Linux": "https://ubuntu.com/tutorials/command-line-for-beginners",
    "Adobe Illustrator": "https://helpx.adobe.com/kr/illustrator/tutorials.html",
    "PostgreSQL": "https://www.postgresql.org/docs/current/tutorial.html",
    "PyTorch": "https://pytorch.org/tutorials/",
    "TensorFlow": "https://www.tensorflow.org/tutorials?hl=ko",
    "JIRA": "https://support.atlassian.com/jira-software-cloud/",
    "Node.js": "https://nodejs.org/en/learn",
    "Kotlin": "https://kotlinlang.org/docs/getting-started.html",
    "Google Analytics": "https://support.google.com/analytics/?hl=ko",
    "Spring Framework": "https://spring.io/guides",
    "Spring": "https://spring.io/guides",
    "Spring Boot": "https://docs.spring.io/spring-boot/",
    "GCP": "https://cloud.google.com/docs/get-started?hl=ko",
    "Azure": "https://learn.microsoft.com/ko-kr/training/azure/",
    "Next.js": "https://nextjs.org/learn",
    "Vue.js": "https://ko.vuejs.org/guide/introduction.html",
    "Vue": "https://ko.vuejs.org/guide/introduction.html",
    "Django": "https://docs.djangoproject.com/ko/5.0/intro/",
    "FastAPI": "https://fastapi.tiangolo.com/ko/tutorial/",
    "Terraform": "https://developer.hashicorp.com/terraform/tutorials",
    "Redis": "https://redis.io/docs/latest/",
    "MongoDB": "https://www.mongodb.com/docs/manual/tutorial/",
    "Unity": "https://learn.unity.com/",
    "Swift": "https://docs.swift.org/swift-book/documentation/the-swift-programming-language/",
    "Flutter": "https://docs.flutter.dev/get-started",
    "Android": "https://developer.android.com/courses",
    "Jenkins": "https://www.jenkins.io/doc/tutorials/",
    "Power BI": "https://learn.microsoft.com/ko-kr/training/powerplatform/power-bi",
    "Pandas": "https://pandas.pydata.org/docs/getting_started/index.html",
    "Go": "https://go.dev/tour/",
    "Rust": "https://doc.rust-lang.org/book/",
    "C#": "https://learn.microsoft.com/ko-kr/dotnet/csharp/",
    "Elasticsearch": "https://www.elastic.co/guide/en/elasticsearch/reference/current/getting-started.html",
    "Kafka": "https://kafka.apache.org/quickstart",
    "Apache Spark": "https://spark.apache.org/docs/latest/quick-start.html",
    "Airflow": "https://airflow.apache.org/docs/apache-airflow/stable/tutorial/index.html",
    "Selenium": "https://www.selenium.dev/documentation/",
    "Unreal Engine": "https://dev.epicgames.com/documentation/ko-kr/unreal-engine",
}

# 2단계 — 관련 기술표: 부족한 기술(키) 중 하나라도 이미 가진 기술(값)이 있으면 기초를 줄인다(PlanGlow: ZPD·스키마 이론으로
# 이미 아는 것과 연결 / GenMentor: 익힌 것은 걸러냄). 넓게 잡지 않고 "개념이 대부분 겹치는" 쌍만 넣었다.
RELATED_TECHS = {
    "TypeScript": ["JavaScript"],
    "JavaScript": ["TypeScript"],
    "React": ["Vue.js", "Vue", "Next.js"],
    "Next.js": ["React"],
    "Vue.js": ["React"],
    "Vue": ["React"],
    "Node.js": ["JavaScript", "TypeScript"],
    "Kotlin": ["Java"],
    "Java": ["Kotlin", "C#"],
    "C#": ["Java"],
    "Spring Boot": ["Spring Framework", "Spring"],
    "Spring Framework": ["Spring Boot", "Spring"],
    "Kubernetes": ["Docker"],
    "PostgreSQL": ["MySQL", "SQL", "Oracle", "MariaDB"],
    "MySQL": ["PostgreSQL", "SQL", "Oracle", "MariaDB"],
    "SQL": ["MySQL", "PostgreSQL", "Oracle", "MariaDB"],
    "PyTorch": ["TensorFlow"],
    "TensorFlow": ["PyTorch"],
    "Django": ["FastAPI", "Flask"],
    "FastAPI": ["Django", "Flask"],
    "GCP": ["AWS", "Azure"],
    "Azure": ["AWS", "GCP"],
    "AWS": ["GCP", "Azure"],
    "GitHub": ["Git"],
    "GitLab": ["Git", "GitHub"],
    "C++": ["C"],
    "Swift": ["Kotlin"],
}


def _learner_profile(uid: str) -> dict:
    """0단계 — 내 프로필: 보유 기술(+ 경력 수정에서 적은 수준·설명 usertech.level), 프로젝트, 경력 연차.
    예전 추천학습은 이걸 전혀 안 넘겨서 JavaScript를 알아도 TypeScript를 기초부터 시켰다(2026-11-07 생성물 점검)."""
    owned = []
    try:
        rows = _db().table("usertech").select("level, techstack(name)").eq("user_id", uid).execute().data or []
        owned = [
            {"name": (r.get("techstack") or {}).get("name"), "level": (r.get("level") or "").strip()}
            for r in rows
            if (r.get("techstack") or {}).get("name")
        ]
    except Exception as e:
        print(f"[보유 기술 조회 실패 — 프로필 없이 진행] {type(e).__name__}: {e}")
    try:
        projects = _user_narrative(uid).get("projects_text", "")
    except Exception:
        projects = ""
    return {"owned": owned, "projects": projects, "career": _career_text(_career_years(uid))}


def _start_levels(gap_names: list, owned: list) -> dict:
    """2단계 — 기술마다 출발 수준. 관련 기술을 가졌으면 "기초 생략(관련 보유: X — 적어 둔 수준)", 아니면 "입문"."""
    owned_by_key = {_tech_key(o["name"]): o for o in owned}
    levels = {}
    for name in gap_names:
        related = [
            owned_by_key[_tech_key(r)] for r in RELATED_TECHS.get(name, []) if _tech_key(r) in owned_by_key
        ]
        if related:
            desc = ", ".join(o["name"] + (f"({o['level']})" if o["level"] else "") for o in related)
            levels[name] = f"기초 생략 — 관련 기술 보유: {desc}"
        else:
            levels[name] = "입문"
    return levels


def _check_anchor(anchor, gap_names: list, unlisted: list) -> Optional[dict]:
    """1단계 결과 검사 — 형식이 틀리면 None(과제 없이 진행). 구성요소의 기술 이름은 부족한 기술 목록 이름으로 맞추고
    ("Linux/UNIX" → "Linux"), 업무 연결이 있는데 어느 구성요소에도 안 들어간 기술은 uncovered로 남긴다."""
    if not isinstance(anchor, dict) or not str(anchor.get("title") or "").strip():
        return None
    by_name = {n: n for n in gap_names}
    components = []
    for comp in anchor.get("components") or []:
        if not isinstance(comp, dict) or not str(comp.get("name") or "").strip():
            continue
        skills = []
        for s in comp.get("skills") or []:
            matched = _match_plan_tech(str(s), by_name)
            if matched and matched not in skills:
                skills.append(matched)
        components.append(
            {"name": str(comp["name"]).strip()[:40], "skills": skills, "description": str(comp.get("description") or "").strip()}
        )
    if not components:
        return None
    covered = {s for c in components for s in c["skills"]}
    return {
        "title": str(anchor["title"]).strip()[:60],
        "goal": str(anchor.get("goal") or "").strip(),
        "outcome": str(anchor.get("outcome") or "").strip(),
        "beyond": str(anchor.get("beyond") or "").strip(),
        "components": components,
        "uncovered": [n for n in gap_names if n not in covered and n not in unlisted],
    }


# 3단계 순서용 기술 계층(2026-11-07 평가 후) — 예전엔 과제 구성요소 순서만 봐서, 과제에 안 들어간 JPA가 AWS 배포 뒤로 가거나
# (백엔드 공고) Ubuntu 배포를 Django API보다 먼저 배우는(프론트 공고) 순서가 나왔다. 아는 기술은 "도구 → 언어 → 프레임워크 →
# 데이터 → 배포·인프라" 계층으로, 표에 없는 기술(직무 역량 등)은 과제 순서 그대로 둔다. 우리가 정한 경험 규칙(논문 근거 아님).
_TECH_LAYERS = {
    0: ["Git", "GitHub", "GitLab", "JIRA", "Notion", "Slack", "Confluence"],
    1: ["Java", "Kotlin", "Python", "JavaScript", "TypeScript", "C", "C++", "C#", "Go", "Rust", "Swift", "PHP", "Ruby",
        "Shell", "Powershell", "Bash", "SQL", "HTML", "CSS"],
    2: ["Spring", "Spring Framework", "Spring Boot", "Django", "Flask", "FastAPI", "Express", "NestJS", "Node.js", "React",
        "Vue.js", "Vue", "Next.js", "Angular", "React Native", "Flutter", "Android", "iOS", "Pandas", "PyTorch",
        "TensorFlow", "Unity", "Unreal Engine"],
    3: ["JPA", "Hibernate", "MyBatis", "MySQL", "PostgreSQL", "Oracle", "MariaDB", "MongoDB", "Redis", "Elasticsearch",
        "Kafka", "Airflow", "Apache Spark", "BigQuery"],
    4: ["AWS", "GCP", "Azure", "Docker", "Kubernetes", "Terraform", "Jenkins", "Linux", "Ubuntu", "Nginx", "CI/CD",
        "GitHub Actions"],
}
_LAYER_OF = {_tech_key(n): layer for layer, names in _TECH_LAYERS.items() for n in names}

# 직접 선수 관계(A를 배우기 전에 B) — 둘 다 부족한 기술에 있을 때만 쓴다. 비대칭·비반사(Liang et al. 2015)라 사이클이 없다
# (tests/test_learning_plan_v2.py가 검사).
TECH_PREREQS = {
    "Kotlin": ["Java"],
    "TypeScript": ["JavaScript"],
    "Node.js": ["JavaScript"],
    "React": ["JavaScript", "TypeScript"],
    "Next.js": ["React", "JavaScript", "TypeScript"],
    "React Native": ["React"],
    "Express": ["JavaScript", "Node.js"],
    "NestJS": ["TypeScript", "Node.js"],
    "Spring Framework": ["Java", "Kotlin"],
    "Spring Boot": ["Java", "Kotlin", "Spring Framework"],
    "JPA": ["Java", "Kotlin", "Spring Framework", "Spring Boot"],
    "Django": ["Python"],
    "Flask": ["Python"],
    "FastAPI": ["Python"],
    "Pandas": ["Python"],
    "PyTorch": ["Python"],
    "TensorFlow": ["Python"],
    "Kubernetes": ["Docker"],
}
_PREREQ_OF = {_tech_key(k): {_tech_key(v) for v in vs} for k, vs in TECH_PREREQS.items()}


def _order_techs(gap_names: list, anchor: Optional[dict]) -> list:
    """3단계 — 순서. ① 과제 구성요소 순서(처음 쓰이는 구성요소가 앞인 기술 먼저) ② 계층을 아는 기술끼리는 그 자리들 안에서
    도구 → 언어 → 프레임워크 → 데이터 → 배포 순으로 다시 앉힘(표에 없는 기술은 자리 그대로) ③ 선수 기술이 뒤에 있으면 그 뒤로 옮김."""
    order = list(gap_names)
    if anchor:
        first = {}
        for i, comp in enumerate(anchor["components"]):
            for s in comp["skills"]:
                first.setdefault(s, i)
        order.sort(key=lambda n: (first.get(n, len(anchor["components"])), gap_names.index(n)))
    known = [i for i, n in enumerate(order) if _tech_key(n) in _LAYER_OF]
    for slot, name in zip(known, sorted((order[i] for i in known), key=lambda n: _LAYER_OF[_tech_key(n)])):
        order[slot] = name
    for _ in range(len(order)):  # 선수 기술 뒤로 옮기기 — 표에 사이클이 없어서 몇 번이면 멈춘다
        moved = False
        for i, name in enumerate(order):
            pre = _PREREQ_OF.get(_tech_key(name), set())
            last = max((j for j, other in enumerate(order) if _tech_key(other) in pre), default=-1)
            if last > i:
                order.insert(last, order.pop(i))
                moved = True
                break
        if not moved:
            break
    return order


def _generate_anchor_project(
    job: Optional[dict], gap_names: list, unlisted: list, profile: dict, depth: str = "project"
) -> Optional[dict]:
    """1단계 — 공고 주요 업무를 본뜬 공통 과제(LLM 1회). 실패하면 None — 과제 없이 예전처럼 기술별로 만든다."""
    if not gap_names:
        return None
    job = job or {}
    prompt = f"""[목표 공고] {job.get("title") or ""}
[공고 내용 발췌(주요 업무·자격 요건)]
{_job_context(job) or "없음"}
[부족한 기술] {", ".join(gap_names)}
[업무 연결 없음] {", ".join(unlisted) or "없음"}
[지원자 보유 기술] {", ".join(o["name"] for o in profile.get("owned", [])) or "없음"}
{depth_line(depth)}"""
    try:
        response = _generate_content(
            model=MODEL, contents=prompt, config=types.GenerateContentConfig(system_instruction=ANCHOR_PROJECT_PROMPT)
        )
        return _check_anchor(_parse_learning_json(response.text or ""), gap_names, unlisted)
    except Exception as e:
        print(f"[공통 과제 생성 실패 — 과제 없이 진행] {type(e).__name__}: {e}")
        return None


def _anchor_text(anchor: Optional[dict]) -> str:
    if not anchor:
        return "없음(기술별로 공고 업무와 이어지는 작은 결과물을 정하세요)"
    lines = [f"{anchor['title']} — {anchor['goal']}"]
    for i, c in enumerate(anchor["components"], 1):
        lines.append(f"  {i}. {c['name']} (기술: {', '.join(c['skills']) or '보유 기술'}) — {c['description']}")
    return "\n".join(lines)


def _learning_prompt(
    job: Optional[dict],
    tech_by_name: dict,
    anchor: Optional[dict] = None,
    levels: Optional[dict] = None,
    profile: Optional[dict] = None,
    unlisted: Optional[list] = None,
    order: Optional[list] = None,
    depth: str = "project",
) -> str:
    """4단계 입력 — 예전엔 기술 이름만 넘겨서 공고 문맥을 몰랐다(한화 가상화 공고의 HCI를 UX로 해석해 사용자
    여정 지도·Figma 할 일을 만든 사례, 2026-10-25 점검). 직무명과 업무·자격 발췌에 더해(2026-11-07) 공통 과제·
    기술별 출발 수준·지원자 프로필을 같이 넘긴다."""
    job = job or {}
    profile = profile or {}
    names = order or list(tech_by_name.keys())
    level_lines = "\n".join(f"- {n}: {(levels or {}).get(n, '입문')}" for n in names)
    return f"""[목표 공고] {job.get("title") or ""}
[공고 내용 발췌(주요 업무·자격 요건)]
{_job_context(job) or "없음"}
[부족한 기술] {', '.join(names)}
[업무 연결 없음] {', '.join(unlisted or []) or "없음"}
[공통 과제]
{_anchor_text(anchor)}
[기술별 출발 수준]
{level_lines}
[지원자 경력] {profile.get("career") or "알 수 없음"}
[지원자 보유 기술] {', '.join(o["name"] for o in profile.get("owned", [])) or "없음"}
[지원자 프로젝트]
{profile.get("projects") or "없음"}
{depth_line(depth)}"""


# 할 일 하나의 최대 기간(2026-11-07) — 5~10일짜리 할 일은 캘린더에 같은 제목이 날마다 반복돼 그날 뭘 할지 안 보였다.
MAX_TODO_DAYS = 2
_DURATION_RE = re.compile(r"^\s*\((\d+)\s*(?:[~\-]\s*(\d+))?\s*(일|주)\)")


def _todo_days(text: str) -> int:
    """할 일 앞 기간 "(2일)"/"(2~3일)"/"(1주)" → 일수(범위면 큰 쪽, 주는 7일, 없으면 1일) — 프론트 parseDuration과 같은 규칙."""
    m = _DURATION_RE.match(text or "")
    if not m:
        return 1
    n = int(m.group(2) or m.group(1))
    return n * 7 if m.group(3) == "주" else n


LEARNING_DAILY_HOURS = 2.0  # 추천학습은 공부 시간을 따로 안 받아서 하루 2시간 기준(캘린더 넣기 기본값 20:00~22:00과 같음)


# 할 일 하나의 최소 시간(시간) — 평가(eval/learning)에서 모델이 처음 배우는 기술도 "Java 기본 문법과 JVM 정리 2일(4시간)"처럼
# 낙관적으로 잡아서(총 기간 46 → 26일) 바닥을 둔다. 우리가 정한 경험값(논문 근거 아님). 관련 기술을 알면(기초 생략) 낮게.
MIN_TODO_HOURS = {"입문": {"학습": 3, "실습": 4, "과제": 4}, "기초 생략": {"학습": 2, "실습": 3, "과제": 3}}


def _min_hours(stage: Optional[str], level: str) -> float:
    floors = MIN_TODO_HOURS["기초 생략" if (level or "").startswith("기초 생략") else "입문"]
    return next((h for key, h in floors.items() if key in (stage or "")), 0)


def _apply_hours(item: dict, daily_hours: float = LEARNING_DAILY_HOURS, level: str = "입문") -> dict:
    """내용 먼저, 기간은 그다음(2026-11-07 사용자 결정) — 할 일마다 모델이 추정한 hours(단계별 최소 시간 아래면 올림)를 하루 공부
    시간으로 나눠 일수를 정하고 todo 앞에 "(N일)"을 붙인다(캘린더 배치가 이걸 읽음). hours가 없는 예전 형식은 그대로."""
    stages = []
    for stage in item.get("stages") or []:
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
                    hours = max(hours, _min_hours(stage.get("stage"), level))
                    text = _DURATION_RE.sub("", str(todo.get("todo") or "")).strip()
                    todo = {**todo, "todo": f"({max(1, math.ceil(round(hours / daily_hours, 2)))}일) {text}", "hours": hours}
            todos.append(todo)
        stages.append({**stage, "todos": todos})
    return {**item, "stages": stages}


def _todo_parts(todo) -> dict:
    """할 일 한 개 → {"todo", "goal", "why", "output", "check"}. 예전 형식(문자열)도 받는다."""
    if isinstance(todo, str):
        return {"todo": todo.strip()}
    if isinstance(todo, dict):
        return {k: str(todo.get(k) or "").strip() for k in ("todo", "goal", "why", "output", "check")}
    return {"todo": ""}


def _todo_detail(parts: dict, resource: str = "") -> str:
    """할 일 설명(learning_todo.detail) — 목표·이 공고에 필요한 이유·산출물·완료 기준(+ 검증된 자료 링크)."""
    labels = (("goal", "목표"), ("why", "왜 필요한가"), ("output", "산출물"), ("check", "완료 기준"))
    lines = [f"{label}: {parts[k]}" for k, label in labels if parts.get(k)]
    if resource:
        lines.append(f"자료: {resource}")
    return "\n".join(lines)


def _validate_plan(plan_items: list, gap_names: list, anchor: Optional[dict], depth: str = "project") -> list:
    """5단계 ① 코드 검사 — 문제 목록(빈 목록이면 통과). 판정 LLM과 같이 다시 쓰기 피드백에 들어간다."""
    problems = []
    planned = {item.get("techName"): item for item in plan_items}
    missing = [n for n in gap_names if n not in planned]
    if missing:
        problems.append(f"계획이 빠진 기술: {', '.join(missing)}")
    in_anchor = {s for c in (anchor or {}).get("components", []) for s in c["skills"]}
    for name, item in planned.items():
        stages = item.get("stages") or []
        todos = [_todo_parts(t) for s in stages for t in (s or {}).get("todos") or []]
        vague = [t["todo"] for t in todos if not t.get("output") or not t.get("check")]
        if vague:
            problems.append(f"{name}: 산출물이나 완료 기준이 없는 할 일 — {', '.join(vague[:3])}")
        too_long = [t["todo"] for t in todos if _todo_days(t["todo"]) > MAX_TODO_DAYS]
        if too_long:
            problems.append(f"{name}: {MAX_TODO_DAYS}일보다 긴 할 일(하루치로 나눌 것) — {', '.join(too_long[:3])}")
        if depth_key(depth) != "basic" and name in in_anchor and not any("과제" in ((s or {}).get("stage") or "") for s in stages):
            problems.append(f"{name}: 공통 과제에 들어가는 기술인데 '과제' 단계가 없음")
    return problems


def _judge_learning_plan(
    job: Optional[dict], plan_items: list, levels: dict, anchor: Optional[dict], depth: str = "project"
) -> Optional[dict]:
    """5단계 ② 기준표 판정(LLM 1회) — {"job","level","concrete","feedback","passed"}. 판정이 실패하면 None(통과로 본다 —
    판정 때문에 계획 자체를 못 만드는 일이 없게)."""
    job = job or {}
    prompt = f"""[목표 공고] {job.get("title") or ""}
[공고 내용 발췌]
{_job_context(job, 800) or "없음"}
[부족한 기술] {", ".join(levels)}
[공통 과제]
{_anchor_text(anchor)}
[기술별 출발 수준]
{chr(10).join(f"- {n}: {lv}" for n, lv in levels.items())}
{depth_line(depth)}
[학습 계획]
{json.dumps(plan_items, ensure_ascii=False)[:6000]}"""
    try:
        response = _generate_content(
            model=MODEL, contents=prompt, config=types.GenerateContentConfig(system_instruction=LEARNING_JUDGE_PROMPT)
        )
        result = _parse_learning_json(response.text or "")
        scores = {k: float(result.get(k)) for k in ("job", "level", "concrete", "time") if result.get(k) is not None}
        if len(scores) < 3:
            raise ValueError("판정 점수 누락")
    except Exception as e:
        print(f"[학습 계획 판정 실패 — 통과로 처리] {type(e).__name__}: {e}")
        return None
    return {
        **scores,
        "feedback": str(result.get("feedback") or "").strip(),
        "passed": min(scores.values()) >= LEARNING_JUDGE_THRESHOLD,
    }


def _rewrite_plan(
    prompt: str, plan_items: list, problems: list, judgement: Optional[dict], tech_by_name: dict, levels: Optional[dict] = None
) -> list:
    """5단계 ③ 다시 쓰기(LLM 1회) — 처음 계획 + 코드 검사 문제 + 판정 피드백을 붙여 한 번만 다시 쓴다. 실패하거나 결과가
    비면 처음 계획을 그대로 쓴다."""
    feedback = "\n".join([*problems, *([judgement["feedback"]] if judgement and judgement.get("feedback") else [])])
    if judgement and judgement.get("time", 10) < LEARNING_JUDGE_THRESHOLD:
        # 시간이 빠듯하다는 판정이면 할 일을 길게 늘리지 말고 나눠서 늘리게 — 늘려 쓰면 "2일 초과" 검사에 걸려 다시 쓴 계획이
        # 버려져서, 판정이 빠듯하다고 해도 기간이 그대로였다(2026-11-07 평가 v2)
        feedback += (
            f"\n기간을 늘릴 때는 할 일 하나의 hours를 {MAX_TODO_DAYS * LEARNING_DAILY_HOURS:g}시간보다 크게 하지 말고, 하위 주제를 더 잘게"
            " 나눠 할 일을 추가하세요(예: \"Java 기본 문법\" 하나 대신 \"변수·타입·조건문\", \"반복문·배열\", \"클래스·객체\" 각각)."
        )
    contents = f"""{prompt}

[처음 계획]
{json.dumps(plan_items, ensure_ascii=False)[:8000]}

[검토 피드백 — 이 점을 고쳐서 전체 계획을 다시 쓰세요]
{feedback}"""
    try:
        response = _generate_content(
            model=MODEL, contents=contents, config=types.GenerateContentConfig(system_instruction=LEARNING_PLAN_SYSTEM_PROMPT)
        )
        rewritten = []
        for item in _parse_learning_json(response.text or ""):
            name = _match_plan_tech((item or {}).get("techName"), tech_by_name)
            if name and name not in {p["techName"] for p in rewritten}:
                rewritten.append(_apply_hours({**item, "techName": name}, level=(levels or {}).get(name, "입문")))
        return rewritten or plan_items
    except Exception as e:
        print(f"[학습 계획 다시 쓰기 실패 — 처음 계획 사용] {type(e).__name__}: {e}")
        return plan_items


def _review_plan(prompt, job, plan_items, gap_names, levels, anchor, tech_by_name, depth: str = "project") -> tuple:
    """5단계 전체 — (최종 계획, 검토 기록). 코드 검사에 문제가 있거나 판정이 기준 미만이면 한 번 다시 쓴다."""
    problems = _validate_plan(plan_items, gap_names, anchor, depth)
    judgement = _judge_learning_plan(job, plan_items, levels, anchor, depth)
    needs_rewrite = bool(problems) or (judgement is not None and not judgement["passed"])
    review = {"problems": problems, "judgement": judgement, "rewritten": False}
    if needs_rewrite and plan_items:
        rewritten = _rewrite_plan(prompt, plan_items, problems, judgement, tech_by_name, levels)
        # 다시 쓴 계획도 코드 검사를 한 번 더 — 실제 생성 확인(FinOps 공고)에서 다시 쓰다가 기술 몇 개의 "과제" 단계가
        # 빠졌다. 검사 문제가 처음보다 많아지면 다시 쓴 계획을 버리고 처음 계획을 쓴다.
        if rewritten is not plan_items:
            # 다시 쓰다가 빠뜨린 기술은 처음 계획에서 그대로 채운다 — 평가(ML 공고)에서 Spring Framework가 통째로 빠졌는데,
            # 다른 문제가 줄어서 다시 쓴 계획이 채택된 일이 있었다(2026-11-07 v2)
            have = {it["techName"] for it in rewritten}
            rewritten = rewritten + [it for it in plan_items if it["techName"] not in have]
            after = _validate_plan(rewritten, gap_names, anchor, depth)
            review["problems_after"] = after
            if len(after) <= len(problems):
                review["rewritten"] = True
                plan_items = rewritten
    print(f"[학습 계획 검토] 문제 {len(problems)}개, 판정 {judgement and {k: v for k, v in judgement.items() if k in ('job', 'level', 'concrete', 'time')}}, 다시 씀 {review['rewritten']}")
    return plan_items, review


def _anchor_row(uid: str, job_id: int, anchor: Optional[dict]) -> list[dict]:
    """공통 과제 → learning_todo 한 줄(category='project', stage='공통 과제'). 구성요소는 detail에."""
    if not anchor:
        return []
    head = [f"목표 깊이: {LEARNING_DEPTHS[depth_key(anchor.get('depth'))][0]}"]
    if anchor.get("outcome"):
        head.append(f"이 계획을 마치면: {anchor['outcome']}")
    if anchor.get("beyond"):
        head.append(f"실무 수준까지 더 필요한 것: {anchor['beyond']}")
    detail = "\n".join(
        [*head, anchor["goal"], *[f"{i}. {c['name']} — {c['description']}" for i, c in enumerate(anchor["components"], 1)]]
    ).strip()
    return [
        {
            "user_id": uid,
            "job_id": job_id,
            "tech_id": None,
            "category": "project",
            "stage": "공통 과제",
            "content": anchor["title"],
            "detail": detail,
            "step_order": 0,
            "is_completed": False,
        }
    ]


def _plan_rows(uid: str, job_id: int, tech_by_name: dict, plan_items: list, start_order: int = 1) -> list[dict]:
    rows = []
    step_order = start_order
    for item in plan_items:
        name = _match_plan_tech((item or {}).get("techName"), tech_by_name)
        tech_id = tech_by_name.get(name)
        if not tech_id:
            continue  # 목록에 없는 기술(_match_plan_tech로도 못 찾은 이름)은 건너뜀
        resource = LEARNING_RESOURCES.get(name, "")
        for stage_item in item.get("stages") or []:
            stage = ((stage_item or {}).get("stage") or "").strip() or None
            for todo in (stage_item or {}).get("todos") or []:
                parts = _todo_parts(todo)
                if not parts["todo"]:
                    continue
                detail = _todo_detail(parts, resource)
                resource = ""  # 자료 링크는 기술마다 첫 할 일에만
                rows.append(
                    {
                        "user_id": uid,
                        "job_id": job_id,
                        "tech_id": tech_id,
                        "category": "tech",
                        "stage": stage,
                        "content": parts["todo"],
                        "detail": detail or None,  # 여러 줄을 한 번에 넣을 땐 모든 줄의 칸이 같아야 해서 빈 값도 넣는다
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
                    "detail": None,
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
    try:
        inserted = _db().table("learning_todo").insert(rows).execute().data or []
    except Exception as e:
        # 29번(learning_todo.detail)이 없는 DB — 설명 없이 저장(chat.py _insert_learning_todos와 같은 대처)
        if "detail" not in str(e):
            raise
        print("[learning_todo.detail 칸 없음 — 할 일 설명 없이 저장] docs/supabase_schema.sql 29번 확인")
        inserted = (
            _db().table("learning_todo").insert([{k: v for k, v in r.items() if k != "detail"} for r in rows]).execute().data
            or []
        )
    name_by_tech_id = {tid: name for name, tid in tech_by_name.items()}
    todos = [
        {
            "id": row["id"],
            "techId": row["tech_id"],
            "techName": name_by_tech_id.get(row["tech_id"], "") if row["tech_id"] else "",
            "category": row["category"],
            "stage": row.get("stage"),
            "content": row["content"],
            "detail": row.get("detail") or "",
            "stepOrder": row["step_order"],
            "isCompleted": row["is_completed"],
        }
        for row in inserted
    ]
    todos.sort(key=lambda t: t["stepOrder"])
    return todos


def _plan_context(uid: str, job: Optional[dict], tech_by_name: dict, depth: str = "project") -> dict:
    """0~3단계 — 프로필, 업무 연결 없는 기술, 공통 과제(LLM), 출발 수준, 순서, 그리고 4단계에 넘길 프롬프트."""
    depth = depth_key(depth)
    gap_names = list(tech_by_name)
    profile = _learner_profile(uid)
    unlisted = _unlisted_in_job(gap_names, job or {})
    anchor = _generate_anchor_project(job, gap_names, unlisted, profile, depth=depth)
    if anchor:
        anchor["depth"] = depth
    levels = _start_levels(gap_names, profile["owned"])
    order = _order_techs(gap_names, anchor)
    return {
        "gap_names": order,
        "anchor": anchor,
        "levels": levels,
        "depth": depth,
        "prompt": _learning_prompt(job, tech_by_name, anchor, levels, profile, unlisted, order, depth),
    }


def _accept_plan_item(item, tech_by_name: dict, plan_items: list, levels: Optional[dict] = None) -> Optional[dict]:
    """모델이 쓴 기술 계획 하나를 목록 이름으로 맞춰 받는다("Linux/UNIX" → "Linux"). 이미 받은 기술이면 None."""
    name = _match_plan_tech((item or {}).get("techName"), tech_by_name)
    if not name or name in {p["techName"] for p in plan_items}:
        return None
    item = _apply_hours({**item, "techName": name}, level=(levels or {}).get(name, "입문"))
    plan_items.append(item)
    return item


def _sort_plan(plan_items: list, order: list) -> list:
    """저장 순서(=캘린더 배치 순서)를 3단계에서 정한 순서로 — 모델이 다른 순서로 써도 코드가 맞춘다."""
    return sorted(plan_items, key=lambda it: order.index(it["techName"]) if it["techName"] in order else len(order))


def _tech_event(item: dict) -> dict:
    """화면용 이벤트 — 스트리밍 중엔 할 일 제목만 보여준다(설명은 저장 뒤 "done"에서). 이벤트 모양은 예전과 같다."""
    stages = [
        {"stage": (s or {}).get("stage"), "todos": [_todo_parts(t)["todo"] for t in (s or {}).get("todos") or []]}
        for s in item.get("stages") or []
    ]
    return {"type": "tech", "techName": item["techName"], "stages": stages}


def generate_learning_plan(uid: str, job_id: int, depth: str = "project") -> dict:
    """한 번에 받는 버전(POST /api/roadmap/learning). 과제 중심 단계형 학습 계획(공통 과제 + 기술별 단계 할 일, 할 일마다
    목표·근거·산출물·완료 기준)과, 회사가 중시하는 가치(acceptedprofile)에 근거한 자격증/프로젝트 아이디어(category=
    'certificate'/'project')를 만든다. "무엇이 부족한지"는 비교분석의 역할이고 여기는 "어떻게 준비할지"만 맡아서,
    비교분석을 먼저 돌려야 의미가 있다."""
    tech_by_name, job, accepted_profile = _learning_inputs(uid, job_id)

    # 둘 다 만들 재료가 없으면 Gemini를 부르지 않고 바로 빈 목록(토큰도 아낌).
    if not tech_by_name and not accepted_profile:
        return {"todos": _save_learning(uid, job_id, [], tech_by_name)}

    # 자격증/프로젝트 제안은 학습 계획과 서로의 결과가 필요 없어서 먼저 띄워 두고 동시에 진행한다
    # (2026-10-24 속도 개선 — 예전엔 차례로 불러서 두 응답 시간이 더해졌다: 약 3.1초 + 1.2초).
    with ThreadPoolExecutor(max_workers=1) as pool:
        suggestions_future = (
            pool.submit(_generate_cert_project_suggestions, job, accepted_profile) if accepted_profile else None
        )
        ctx = _plan_context(uid, job, tech_by_name, depth) if tech_by_name else None
        plan_items: list[dict] = []
        if ctx:
            plan_response = _generate_content(
                model=MODEL,
                contents=ctx["prompt"],
                config=types.GenerateContentConfig(system_instruction=LEARNING_PLAN_SYSTEM_PROMPT),
            )
            for item in _parse_learning_json(plan_response.text or ""):
                _accept_plan_item(item, tech_by_name, plan_items, ctx["levels"])
            plan_items, _review = _review_plan(
                ctx["prompt"], job, plan_items, ctx["gap_names"], ctx["levels"], ctx["anchor"], tech_by_name, ctx["depth"]
            )
            plan_items = _sort_plan(plan_items, ctx["gap_names"])
        suggestions = suggestions_future.result() if suggestions_future else None

    rows = _anchor_row(uid, job_id, ctx and ctx["anchor"])
    rows += _plan_rows(uid, job_id, tech_by_name, plan_items)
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


def _learning_events(uid: str, job_id: int, depth: str = "project") -> Iterator[dict]:
    """추천학습 스트리밍(POST /api/roadmap/learning/stream)용 이벤트 생성기.

        {"type": "status", "message": "..."}                   → 지금 하는 단계(공통 과제 정하기, 검토 중 등)
        {"type": "tech", "techName": "...", "stages": [...]}   → 기술 하나의 학습 계획이 완성될 때마다(할 일 제목만)
        {"type": "suggestions", "certificates": [...], "projects": [...]}  → 자격증/프로젝트 제안(동시 생성)
        {"type": "done", "todos": [...]}  → 검토·저장까지 끝난 최종 목록(완료 체크용 id, 할 일 설명 포함)

    10초 넘게 걸리던 화면이 첫 기술부터 몇 초 만에 채워지기 시작한다(2026-10-24). 2026-11-07부터 앞에 공통 과제 정하기,
    뒤에 검토(판정·필요하면 다시 쓰기)가 붙어서, 검토 뒤 계획이 바뀌면 "done"의 목록이 스트리밍 중 보인 것을 대신한다."""
    tech_by_name, job, accepted_profile = _learning_inputs(uid, job_id)
    if not tech_by_name and not accepted_profile:
        yield {"type": "done", "todos": _save_learning(uid, job_id, [], tech_by_name)}
        return

    plan_items: list[dict] = []
    suggestions = None
    ctx = None
    pool = ThreadPoolExecutor(max_workers=1)
    suggestions_future = (
        pool.submit(_generate_cert_project_suggestions, job, accepted_profile) if accepted_profile else None
    )

    def suggestions_event(result):
        return {"type": "suggestions", "certificates": result["certificates"], "projects": result["projects"]}

    try:
        if tech_by_name:
            yield {"type": "status", "message": "공고 업무에 맞춘 공통 과제를 정하고 있어요"}
            ctx = _plan_context(uid, job, tech_by_name, depth)
            yield {"type": "status", "message": "기술별 학습 계획을 만들고 있어요"}
            reader = _JsonLineReader()
            full_text = []
            for delta in _stream_content(
                model=MODEL,
                contents=ctx["prompt"],
                config=types.GenerateContentConfig(system_instruction=LEARNING_PLAN_STREAM_PROMPT),
            ):
                full_text.append(delta)
                for item in reader.feed(delta):
                    accepted = _accept_plan_item(item, tech_by_name, plan_items, ctx["levels"])
                    if accepted:
                        yield _tech_event(accepted)
                if suggestions_future and suggestions is None and suggestions_future.done():
                    suggestions = suggestions_future.result()
                    yield suggestions_event(suggestions)
            for item in reader.finish():
                accepted = _accept_plan_item(item, tech_by_name, plan_items, ctx["levels"])
                if accepted:
                    yield _tech_event(accepted)
            if not plan_items and full_text:
                # 모델이 형식을 무시하고 여러 줄짜리 배열로 썼으면 끝에서 통째로 한 번 더 읽어본다.
                try:
                    for item in _parse_learning_json("".join(full_text)):
                        accepted = _accept_plan_item(item or {}, tech_by_name, plan_items, ctx["levels"])
                        if accepted:
                            yield _tech_event(accepted)
                except ValueError:
                    pass
            yield {"type": "status", "message": "계획이 공고·내 수준에 맞는지 검토하고 있어요"}
            plan_items, _review = _review_plan(
                ctx["prompt"], job, plan_items, ctx["gap_names"], ctx["levels"], ctx["anchor"], tech_by_name, ctx["depth"]
            )
            plan_items = _sort_plan(plan_items, ctx["gap_names"])
        if suggestions_future and suggestions is None:
            suggestions = suggestions_future.result()
            yield suggestions_event(suggestions)
    finally:
        pool.shutdown(wait=False)

    rows = _anchor_row(uid, job_id, ctx and ctx["anchor"])
    rows += _plan_rows(uid, job_id, tech_by_name, plan_items)
    rows += _suggestion_rows(uid, job_id, suggestions, len(rows) + 1)
    yield {"type": "done", "todos": _save_learning(uid, job_id, rows, tech_by_name)}


# ---------------------------------------------------------------------------
# 학습 상세보기 "수업 노트" (2026-11-16, 사용자 "공부 계획이 너무 단촐해 — 선생님·교수님처럼 상세하게, 프로젝트도 무엇을 어떻게")
#   캘린더엔 "AWS 핵심 클라우드 개념 및 주요 서비스 구성 파악 (3/4일차)" 같은 제목만 떠서 그날 무엇을 어떻게 할지 막연했다.
#   계획 전체를 한 번에 길게 만들면 느리고(할 일 20~40개) 대부분 안 읽히므로, 할 일 하나를 "학습 상세보기"에서 처음 열 때
#   그 할 일 한 차시의 수업 노트를 만들고 learning_todo.guide(31번)에 저장한다. 앞뒤 차시·계획 설명·공고 업무·내 보유 기술을 같이
#   넘겨서 수업이 이어지게 하고, 프로젝트 단계면 같은 계획에서 이미 정한 프로젝트를 이어가게 한다. 자료 링크는 모델이 만들지 않고
#   LEARNING_RESOURCES(접속 확인한 공식 문서)에서 코드가 붙인다. 공부 계획(chat.py)·추천학습(roadmap.py) 할 일 둘 다 같은 방식.
# ---------------------------------------------------------------------------
LESSON_SYSTEM_PROMPT = """당신은 대학에서 실무 과목을 가르치는 친절하고 꼼꼼한 교수입니다. 취업을 준비하는 학생이 공부 계획의 [이번 차시] 할 일
하나를 오늘 혼자 공부할 수 있도록, 그 차시의 수업 노트를 쓰세요. 학생은 이 노트만 보고 무엇을 어떤 순서로 하고, 끝났는지 어떻게
확인하는지 알 수 있어야 합니다.

- 할 일 제목이 막연해도("핵심 개념 파악") 그 차시에서 실제로 다룰 구체적인 내용(무슨 서비스·문법·명령·문제 유형인지)을 정해서
  쓰세요. [앞 차시]·[다음 차시]와 겹치지 않게, 이번 차시 범위만 다루세요.
- objectives: 학습 목표 2~4개. "~을 설명할 수 있다", "~을 직접 만들 수 있다"처럼 끝나고 확인할 수 있는 문장으로.
- connection: 앞 차시와 어떻게 이어지는지, 그리고 이 내용이 [목표 공고]·[목표 직무]의 어떤 업무에 쓰이는지 1~2문장.
  공고에 없는 업무를 지어내지 마세요.
- timeline: 수업 진행표. [공부 시간] 안에서 활동별 분(minutes) 배분 3~6개(예: 개념 읽기 30분 → 따라 하기 60분 → 정리 20분).
- steps: 따라 하기 4~8단계. 단계마다 title(짧게), how(무엇을 어떤 순서로 하는지 2~4문장, 구체적인 메뉴·명령·파일 이름까지),
  example(필요하면 명령어나 짧은 코드 — 없으면 빈 문자열), verify(그 단계가 제대로 됐는지 확인하는 방법)를 쓰세요.
  확실하지 않은 명령어·옵션·설정 이름은 쓰지 말고 "공식 문서의 ~ 부분을 보고"처럼 쓰세요. 유료 과금이 생길 수 있는 실습이면
  무료 범위·삭제 방법을 how에 같이 쓰세요.
- concepts: 핵심 개념 3~6개. term(용어)과 explain(처음 배우는 학생이 이해할 1~2문장 설명, 비유 환영).
- selfCheck: 스스로 점검 질문 3~4개와 hint(답의 방향 한 문장). 면접에서 나올 만한 질문이면 더 좋습니다.
- deliverable: 이번 차시가 끝나면 남는 결과물(노트·코드·스크린샷·문제 풀이 기록 등) 한 문장.
- doneWhen: 완료 기준 2~4개(체크리스트처럼, 확인 가능한 문장).
- pitfalls: 처음 하는 사람이 자주 막히는 점 2~4개와 fix(해결 방법).
- extension: 시간이 남으면 해 볼 심화 과제 한 문장(선택).
- next: 다음 차시 예고 한 문장([다음 차시]가 없으면 계획을 마무리하는 말).
- keywords: 공식 문서·검색에서 찾아볼 검색어 3~5개. 어느 칸에도 특정 강의·책·블로그 이름이나 URL은 쓰지 마세요(링크는 따로 붙입니다).
- [자격증] 차시면 steps를 "출제 영역 확인 → 개념 정리 → 문제 풀이 → 오답 정리"처럼 시험공부 흐름으로 쓰고, 시험 과목·출제 비율은
  확실할 때만 쓰세요. 시험 날짜는 쓰지 마세요.
- [프로젝트 차시]라고 적혀 있으면 project도 쓰세요: title(프로젝트 이름), goal(무엇을 왜 만드는지, 공고 업무와 연결),
  features(꼭 넣을 기능 3~6개), architecture(구성 — 어떤 기술이 어떤 역할로 연결되는지 2~3문장), structure(폴더·파일 구성 예시,
  줄바꿈으로), milestones(이 프로젝트 전체를 끝내는 순서 4~6단계 — 이번 차시가 어디에 해당하는지 steps에서 밝히세요),
  readme(README에 꼭 쓸 항목 3~5개), pitch(이력서·면접에서 이 프로젝트를 소개할 한두 문장 — 무엇을 만들고 무엇을 배웠는지만,
  "획기적으로", "크게 줄였다"처럼 측정하지 않은 효과는 쓰지 마세요). [이미 정한 프로젝트]가
  있으면 새로 정하지 말고 그 프로젝트를 이어서 쓰세요. 프로젝트 차시가 아니면 project는 null.
- [학생 수준]을 보고 이미 아는 기술은 짧게, 처음 보는 내용은 쉽게 풀어 쓰세요. 존댓말("~해요")로 쓰세요.
- 반드시 아래 JSON 하나로만 답하세요 — 다른 설명이나 마크다운 코드 블록 표시 없이.

{"summary": "이번 차시 한 줄 요약", "objectives": ["..."], "connection": "...", "timeline": [{"minutes": 30, "activity": "..."}],
 "steps": [{"title": "...", "how": "...", "example": "", "verify": "..."}], "concepts": [{"term": "...", "explain": "..."}],
 "selfCheck": [{"question": "...", "hint": "..."}], "deliverable": "...", "doneWhen": ["..."],
 "pitfalls": [{"problem": "...", "fix": "..."}], "extension": "...", "next": "...", "keywords": ["..."], "project": null}"""

LESSON_VERSION = 1
LESSON_TODO_COLUMNS = (
    "id, user_id, job_id, study_plan_id, tech_id, category, stage, content, detail, step_order, is_completed, "
    "techstack(name), calendar_event(event_date, start_time, end_time, title)"
)
LESSON_SIBLING_COLUMNS = "id, tech_id, category, stage, content, detail, step_order, techstack(name), calendar_event(title)"
_CATEGORY_LABEL = {"certificate": "추천 자격증", "project": "추천 프로젝트 경험"}


def _missing_guide_column(e: Exception) -> bool:
    """31번(learning_todo.guide)이 없는 DB — 수업 노트를 저장만 못 하고 매번 새로 만든다."""
    text = str(e)
    return "guide" in text and ("does not exist" in text or "Could not find" in text or "PGRST" in text or "42703" in text)


def _lesson_item_name(row: dict, plan: Optional[dict] = None) -> str:
    """할 일이 속한 과목 이름 — 기술 이름 → 계획의 기술 이름 → 캘린더 일정 제목의 "이름:" 앞부분 → 종류 이름.
    챗봇 "직무 준비" 계획은 한 계획에 여러 항목(기술·자격증)이 섞이고 자격증은 tech_id가 없어서, 일정 제목(studySchedule.js가
    "{항목 이름}: {할 일}"로 만듦)에서 읽는다. 프론트 learningCourses.js todoItemName과 같은 규칙."""
    name = ((row.get("techstack") or {}).get("name") or "").strip()
    if name:
        return name
    if (plan or {}).get("item_name"):
        return plan["item_name"].strip()
    for event in row.get("calendar_event") or []:
        title = (event or {}).get("title") or ""
        if ": " in title:
            return title.split(": ", 1)[0].strip()
    if row.get("stage") == "공통 과제":
        return "공통 과제"
    return _CATEGORY_LABEL.get(row.get("category"), "학습")


def _is_project_todo(row: dict) -> bool:
    stage = str(row.get("stage") or "")
    return row.get("category") == "project" or "프로젝트" in stage or "과제" in stage


def _lesson_minutes(todo: dict, daily_hours: float = LEARNING_DAILY_HOURS) -> int:
    """이번 할 일에 쓰는 총 공부 시간(분) — 캘린더에 넣은 날 수 × 하루 공부 시간(일정 시각), 일정이 없으면 "(N일)" × 2시간."""
    events = todo.get("calendar_event") or []
    if events:
        total = 0
        for event in events:
            try:
                sh, sm = (int(x) for x in str(event.get("start_time") or "")[:5].split(":"))
                eh, em = (int(x) for x in str(event.get("end_time") or "")[:5].split(":"))
                minutes = (eh * 60 + em) - (sh * 60 + sm)
            except ValueError:
                minutes = 0
            total += minutes if minutes > 0 else int(daily_hours * 60)
        return total
    return int(_todo_days(todo.get("content") or "") * daily_hours * 60)


def _lesson_context(uid: str, todo_id: int) -> Optional[dict]:
    """수업 노트 재료 — 본인 할 일이 아니면 None(service_role이라 user_id를 직접 확인한다)."""
    db = _db()
    has_guide = True
    try:
        rows = (
            db.table("learning_todo").select(LESSON_TODO_COLUMNS + ", guide").eq("id", todo_id).eq("user_id", uid)
            .limit(1).execute().data or []
        )
    except Exception as e:
        if not _missing_guide_column(e):
            raise
        has_guide = False
        rows = db.table("learning_todo").select(LESSON_TODO_COLUMNS).eq("id", todo_id).eq("user_id", uid).limit(1).execute().data or []
    if not rows:
        return None
    todo = rows[0]

    plan = None
    if todo.get("study_plan_id"):
        plans = (
            db.table("study_plan").select("id, goal, item_name, overview, job_id")
            .eq("id", todo["study_plan_id"]).eq("user_id", uid).limit(1).execute().data or []
        )
        plan = plans[0] if plans else None

    job_id = todo.get("job_id") or (plan or {}).get("job_id")
    job = None
    if job_id:
        jobs = db.table("job").select("title, description, company(name)").eq("id", job_id).limit(1).execute().data or []
        job = jobs[0] if jobs else None

    query = db.table("learning_todo").select(LESSON_SIBLING_COLUMNS + (", guide" if has_guide else "")).eq("user_id", uid)
    if todo.get("study_plan_id"):
        query = query.eq("study_plan_id", todo["study_plan_id"])
    elif todo.get("job_id"):
        query = query.eq("job_id", todo["job_id"])
    else:
        query = query.eq("id", todo_id)
    siblings = query.order("step_order").execute().data or []
    if not any(s.get("id") == todo_id for s in siblings):
        siblings = [*siblings, todo]

    item = _lesson_item_name(todo, plan)
    course = sorted(
        (s for s in siblings if _lesson_item_name(s, plan) == item),
        key=lambda s: (s.get("step_order") is None, s.get("step_order") or 0),
    )
    index = next(i for i, s in enumerate(course) if s.get("id") == todo_id)
    # 추천학습의 공통 과제(2026-11-07) — 기술별 할 일의 "과제" 단계가 이 과제의 일부라 같이 넘긴다
    anchor = next((s for s in siblings if s.get("stage") == "공통 과제" and s.get("id") != todo_id), None)
    # 같은 과목에서 이미 정한 프로젝트 — 프로젝트 차시마다 다른 프로젝트를 새로 만들지 않게
    project = next(
        ((s.get("guide") or {}).get("project") for s in course if s.get("id") != todo_id and (s.get("guide") or {}).get("project")),
        None,
    )
    try:
        learner = _learner_profile(uid)
    except Exception as e:
        print(f"[수업 노트 프로필 조회 실패 — 없이 진행] {type(e).__name__}: {e}")
        learner = {"owned": [], "projects": "", "career": ""}
    return {
        "todo": todo,
        "guide": todo.get("guide") if has_guide else None,
        "has_guide_column": has_guide,
        "item": item,
        "kind": "cert" if todo.get("category") == "certificate" else "tech",
        "plan": plan,
        "job": job,
        "course": course,
        "index": index,
        "anchor": anchor,
        "project": project,
        "is_project": _is_project_todo(todo),
        "minutes": _lesson_minutes(todo),
        "learner": learner,
    }


def _strip_duration(text: str) -> str:
    return _DURATION_RE.sub("", text or "").strip()


def _lesson_prompt(ctx: dict) -> str:
    todo, plan, job, course, index = ctx["todo"], ctx["plan"] or {}, ctx["job"], ctx["course"], ctx["index"]
    company = ((job or {}).get("company") or {}).get("name")
    lines = [f"[과목] {'[자격증] ' if ctx['kind'] == 'cert' else ''}{ctx['item']}"]
    if plan.get("goal"):
        lines.append(f"[목표 직무] {plan['goal']}")
    if job:
        lines.append(f"[목표 공고] {' · '.join(p for p in [company, job.get('title')] if p)}\n{_job_context(job, 900)}")
    if plan.get("overview"):
        lines.append(f"[계획 설명]\n{plan['overview']}")
    if ctx.get("anchor"):
        lines.append(f"[공통 과제 — 이 공고를 본뜬 과제, 기술별 과제 단계는 이것의 일부]\n{_strip_duration(ctx['anchor'].get('content'))}\n"
                     f"{(ctx['anchor'].get('detail') or '')[:500]}")

    syllabus = []
    for i, row in enumerate(course):
        mark = "  ← 이번 차시" if i == index else ""
        syllabus.append(f"{i + 1}차시 [{row.get('stage') or '학습'}] {_strip_duration(row.get('content'))}{mark}")
    lines.append(f"[강의 계획표 — 전체 {len(course)}차시]\n" + "\n".join(syllabus))
    if index > 0:
        lines.append(f"[앞 차시] {_strip_duration(course[index - 1].get('content'))}")
    if index + 1 < len(course):
        lines.append(f"[다음 차시] {_strip_duration(course[index + 1].get('content'))}")

    lines.append(f"[이번 차시] {index + 1}차시 · 단계 \"{todo.get('stage') or '학습'}\" · {_strip_duration(todo.get('content'))}")
    if todo.get("detail"):
        lines.append(f"[계획에 적힌 설명]\n{todo['detail'][:600]}")
    hours = ctx["minutes"] / 60
    lines.append(f"[공부 시간] 이번 차시 전체 약 {ctx['minutes']}분(약 {hours:g}시간) — 여러 날에 나눠 해도 됩니다")
    if ctx["is_project"]:
        lines.append("[프로젝트 차시] 예 — project를 쓰세요")
        if ctx.get("project"):
            lines.append(f"[이미 정한 프로젝트]\n{json.dumps(ctx['project'], ensure_ascii=False)[:1200]}")

    learner = ctx.get("learner") or {}
    owned = ", ".join(
        f"{o['name']}({o['level']})" if o.get("level") else o["name"] for o in (learner.get("owned") or [])[:20]
    )
    lines.append(
        f"[학생 수준] 경력 {learner.get('career') or '알 수 없음'} · 보유 기술 {owned or '없음'}"
        + (f"\n지금까지 한 프로젝트: {learner['projects'][:400]}" if learner.get("projects") else "")
    )
    return "\n\n".join(lines)


# 모델이 쓴 외부 주소 — 자료 링크는 코드가 검증된 목록에서만 붙이므로(LEARNING_RESOURCES) 지운다. 실습 예시의 localhost 주소는 둔다.
_EXTERNAL_URL = re.compile(r"https?://(?!localhost\b|127\.0\.0\.1\b)[^\s)\]>\"']+")


def _text(value, limit: int) -> str:
    if value is None:
        return ""
    return re.sub(r"[ \t]+", " ", _EXTERNAL_URL.sub("", str(value))).strip()[:limit]


def _text_list(value, limit: int, count: int) -> list[str]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    return [t for t in (_text(v, limit) for v in value if not isinstance(v, (dict, list))) if t][:count]


def _dict_list(value, fields: dict, required: str, count: int) -> list[dict]:
    """[{...}] 정리 — fields {키: 최대 길이}, required 키가 빈 항목은 버린다."""
    if not isinstance(value, list):
        return []
    out = []
    for item in value:
        if not isinstance(item, dict):
            continue
        row = {k: _text(item.get(k), limit) for k, limit in fields.items()}
        if row.get(required):
            out.append(row)
    return out[:count]


def _scale_timeline(timeline: list[dict], total_minutes: int) -> list[dict]:
    """진행표 분 합을 이번 차시 공부 시간에 맞춘다(모델이 2시간 차시에 5시간 진행표를 쓰는 일 방지). 10분 단위, 최소 10분."""
    if not timeline or total_minutes <= 0:
        return timeline
    total = sum(t["minutes"] for t in timeline)
    if total <= 0:
        return timeline
    if abs(total - total_minutes) <= max(10, total_minutes * 0.1):
        return timeline
    ratio = total_minutes / total
    return [{**t, "minutes": max(10, int(round(t["minutes"] * ratio / 10)) * 10)} for t in timeline]


def _clean_lesson(raw, ctx: dict) -> dict:
    """모델 답 → 저장할 수업 노트. 형식이 틀린 칸은 버리고, 따라 하기(steps)가 하나도 없으면 실패로 본다(ValueError)."""
    if not isinstance(raw, dict):
        raise ValueError("수업 노트가 JSON 객체가 아니에요")
    steps = _dict_list(raw.get("steps"), {"title": 60, "how": 600, "example": 800, "verify": 300}, "how", 8)
    if not steps:
        raise ValueError("수업 노트에 따라 하기 단계가 없어요")
    timeline = []
    for item in raw.get("timeline") if isinstance(raw.get("timeline"), list) else []:
        if not isinstance(item, dict):
            continue
        try:
            minutes = int(float(item.get("minutes")))
        except (TypeError, ValueError):
            continue
        activity = _text(item.get("activity"), 80)
        if minutes > 0 and activity:
            timeline.append({"minutes": minutes, "activity": activity})
    guide = {
        "v": LESSON_VERSION,
        "summary": _text(raw.get("summary"), 200),
        "objectives": _text_list(raw.get("objectives"), 150, 5),
        "connection": _text(raw.get("connection"), 400),
        "timeline": _scale_timeline(timeline[:6], ctx.get("minutes") or 0),
        "minutes": ctx.get("minutes") or 0,
        "steps": steps,
        "concepts": _dict_list(raw.get("concepts"), {"term": 40, "explain": 300}, "term", 6),
        "selfCheck": _dict_list(raw.get("selfCheck"), {"question": 200, "hint": 250}, "question", 5),
        "deliverable": _text(raw.get("deliverable"), 250),
        "doneWhen": _text_list(raw.get("doneWhen"), 150, 5),
        "pitfalls": _dict_list(raw.get("pitfalls"), {"problem": 150, "fix": 300}, "problem", 5),
        "extension": _text(raw.get("extension"), 250),
        "next": _text(raw.get("next"), 250),
        "keywords": _text_list(raw.get("keywords"), 40, 6),
        "project": None,
        # 자료 링크 — 모델이 쓴 게 아니라 접속 확인한 공식 문서 목록에서(목록에 없으면 빈 값)
        "resource": LEARNING_RESOURCES.get(ctx.get("item") or "", ""),
        "createdAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    project = raw.get("project")
    if ctx.get("is_project") and isinstance(project, dict) and _text(project.get("title"), 80):
        guide["project"] = {
            "title": _text(project.get("title"), 80),
            "goal": _text(project.get("goal"), 400),
            "features": _text_list(project.get("features"), 150, 8),
            "architecture": _text(project.get("architecture"), 500),
            # 폴더 구조는 줄바꿈을 살린다
            "structure": "\n".join(
                l.rstrip() for l in _EXTERNAL_URL.sub("", str(project.get("structure") or "")).splitlines() if l.strip()
            )[:800],
            "milestones": _text_list(project.get("milestones"), 150, 8),
            "readme": _text_list(project.get("readme"), 120, 6),
            "pitch": _text(project.get("pitch"), 300),
        }
    elif ctx.get("is_project") and ctx.get("project"):
        guide["project"] = ctx["project"]  # 모델이 빠뜨리면 이미 정한 프로젝트를 그대로 보여준다
    return guide


def _save_lesson(uid: str, todo_id: int, guide: dict) -> bool:
    """수업 노트 저장 — 31번 칸이 없으면 저장 없이 False(화면은 그대로 보여줌)."""
    try:
        _db().table("learning_todo").update({"guide": guide}).eq("id", todo_id).eq("user_id", uid).execute()
        return True
    except Exception as e:
        if _missing_guide_column(e):
            print("[수업 노트 저장 안 함] learning_todo.guide 칸이 없어요 — docs/supabase_schema.sql 31번")
            return False
        raise


def generate_lesson(uid: str, todo_id: int, force: bool = False) -> dict:
    """할 일 하나의 수업 노트 — 저장된 게 있으면 그대로(force면 새로). 반환: {guide, cached, saved}."""
    ctx = _lesson_context(uid, todo_id)
    if ctx is None:
        raise HTTPException(status_code=404, detail="할 일을 찾을 수 없어요.")
    saved_guide = ctx.get("guide")
    if isinstance(saved_guide, dict) and saved_guide.get("steps") and not force:
        return {"guide": saved_guide, "cached": True, "saved": True}
    config = types.GenerateContentConfig(system_instruction=LESSON_SYSTEM_PROMPT, response_mime_type="application/json")
    response = _generate_content(model=MODEL, contents=_lesson_prompt(ctx), config=config)
    try:
        guide = _clean_lesson(_parse_learning_json(response.text), ctx)
    except ValueError as e:  # json.JSONDecodeError도 ValueError
        print(f"[수업 노트 형식 오류 — 한 번 더] {e}: {(response.text or '')[:200]}")
        response = _generate_content(model=MODEL, contents=_lesson_prompt(ctx), config=config)
        guide = _clean_lesson(_parse_learning_json(response.text), ctx)
    saved = _save_lesson(uid, todo_id, guide) if ctx.get("has_guide_column") else False
    return {"guide": guide, "cached": False, "saved": saved}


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
    # 추천학습 목표 깊이 — "basic"(맛보기) / "project"(과제 완성, 기본) / "job"(실무 대비). 비교분석엔 안 쓴다.
    depth: Optional[str] = None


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
        result = generate_learning_plan(uid, req.job_id, req.depth or "project")
    except HTTPException:
        raise
    except Exception as e:
        print(f"[추천학습 생성 실패] {type(e).__name__}: {e}")
        if quota := _quota_info(e):
            return _quota_response(quota)
        raise HTTPException(status_code=502, detail="학습 계획 생성에 실패했어요. 잠시 후 다시 시도해주세요.")
    return LearningPlanResponse(**result)


class LessonRequest(BaseModel):
    todoId: int
    force: bool = False  # "다시 만들기" — 저장된 수업 노트가 있어도 새로


@app.post("/api/roadmap/lesson")
def lesson_endpoint(req: LessonRequest, authorization: Optional[str] = Header(None)) -> dict:
    """학습 상세보기의 할 일 하나 → 수업 노트(처음이면 만들어 저장, 다음부턴 저장된 것)."""
    try:
        uid = _verify_user(authorization)
        return generate_lesson(uid, req.todoId, req.force)
    except HTTPException:
        raise
    except Exception as e:
        print(f"[수업 노트 생성 실패] {type(e).__name__}: {e}")
        if quota := _quota_info(e):
            return _quota_response(quota)
        raise HTTPException(status_code=502, detail="수업 노트를 만들지 못했어요. 잠시 후 다시 시도해주세요.")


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
        lambda: _learning_events(uid, req.job_id, req.depth or "project"),
        "학습 계획 생성에 실패했어요. 잠시 후 다시 시도해주세요.",
        "추천학습 스트리밍",
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8001)
