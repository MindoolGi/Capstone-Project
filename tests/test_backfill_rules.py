"""backfill_jobtech.py(공고 본문 → 요구 기술 대조) 규칙 단위테스트 (2026-10-24 DB 점검 후 수정분).

예전엔 본문 전체를 대조해서 회사 소개·복지 문구에서도 걸렸고("제작자", "수출", "급여"), 한글은 더 긴 단어
속에서도 걸렸다("키워드"의 "워드"). 지금은 업무·자격·우대 구간만, 한글은 앞 글자가 한글이면 버린다.
"""

import importlib.util
from pathlib import Path

import pytest

_path = Path(__file__).resolve().parents[1] / "Claude Code Files" / "backfill_jobtech.py"


@pytest.fixture(scope="module")
def backfill(monkeypatch_module=None):
    import os
    os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")  # 모듈이 import 때 읽음(호출은 안 함)
    os.environ.setdefault("SUPABASE_SERVICE_KEY", "test")
    spec = importlib.util.spec_from_file_location("backfill_jobtech", _path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def matcher(backfill):
    names = ["Java", "Spring Boot", "AWS", "워드", "영상", "제작자", "수출", "서버", "급여", "보안"]
    return backfill.build_matcher([{"id": i, "name": n} for i, n in enumerate(names)])


def _names(backfill, matcher, detail):
    pattern, name_to_id = matcher
    inverse = {v: k for k, v in name_to_id.items()}
    return {inverse[i] for i in backfill.match_sections(detail, pattern, name_to_id)}


def test_회사소개와_복지는_대조하지_않음(backfill, matcher):
    detail = {
        "intro": "아티스트와 제작자의 권리를 보호하며 211개국에 수출하고 있습니다",
        "main_tasks": "Java(Spring Boot) 서버 개발",
        "requirements": "AWS 경험",
        "benefits": "급여 외 성과급",
    }
    assert _names(backfill, matcher, detail) == {"java", "spring boot", "서버", "aws"}


def test_한글_기술명이_다른_단어_속에_있으면_버림(backfill, matcher):
    detail = {"main_tasks": "타겟 키워드 기반 운영상의 문제 해결", "preferred_points": "정보보안기사"}
    assert _names(backfill, matcher, detail) == set()


def test_한글_뒤에_붙는_조사는_허용(backfill, matcher):
    detail = {"requirements": "영상을 편집하고 보안에 관심 있는 분, 서버와 통신"}
    assert _names(backfill, matcher, detail) == {"영상", "보안", "서버"}


def test_영문은_다른_단어의_일부면_안_걸림(backfill, matcher):
    assert _names(backfill, matcher, {"requirements": "JavaScript 개발 경험"}) == set()


def test_상세_정보가_없으면_빈_결과(backfill, matcher):
    assert _names(backfill, matcher, None) == set()
