"""roadmap.py(비교분석/추천학습) 단위테스트 — Gemini 응답을 다루는 보조 함수들."""

import pytest

import roadmap


# ---------------------------------------------------------------------------
# _tech_key — 기술명 비교용 키 (대소문자/공백/점/하이픈 무시)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "a, b",
    [
        ("Node.js", "NodeJS"),
        ("Spring Boot", "springboot"),
        ("React-Native", "react native"),
        ("AWS", "aws"),
    ],
)
def test_tech_key_표기만_다르면_같은_기술(a, b):
    assert roadmap._tech_key(a) == roadmap._tech_key(b)


@pytest.mark.parametrize("a, b", [("C", "C++"), ("C", "C#"), ("C++", "C#"), ("Java", "JavaScript")])
def test_tech_key_진짜_다른_기술은_구분(a, b):
    assert roadmap._tech_key(a) != roadmap._tech_key(b)


def test_tech_key_None():
    assert roadmap._tech_key(None) == ""


# ---------------------------------------------------------------------------
# _parse_learning_json — Gemini가 준 추천학습 JSON 읽기
# ---------------------------------------------------------------------------
def test_parse_learning_json_그냥_JSON():
    assert roadmap._parse_learning_json('[{"tech": "Docker"}]') == [{"tech": "Docker"}]


def test_parse_learning_json_코드블록으로_감싸져_와도():
    # Gemini가 가끔 ```json ... ``` 으로 감싸서 준다
    text = '```json\n[{"tech": "Docker"}]\n```'
    assert roadmap._parse_learning_json(text) == [{"tech": "Docker"}]


def test_parse_learning_json_언어표시_없는_코드블록():
    assert roadmap._parse_learning_json('```\n[1, 2]\n```') == [1, 2]


def test_parse_learning_json_JSON이_아니면_에러():
    with pytest.raises(ValueError):
        roadmap._parse_learning_json("죄송합니다, 생성할 수 없어요.")


# ---------------------------------------------------------------------------
# 비교분석 COMMENT 프롬프트 (2026-10-24: 항목별 형식 + 자격증/프로젝트 추천)
# ---------------------------------------------------------------------------
def test_코멘트_프롬프트에_항목이_순서대로():
    sections = ["[한 줄 요약]", "[이미 갖춘 강점]", "[우선 보완할 기술]", "[이력서·자기소개 보완]", "[추천 자격증]", "[추천 프로젝트 경험]"]
    positions = [roadmap.SYSTEM_PROMPT.index(s) for s in sections]
    assert positions == sorted(positions)


def test_보완할_재료가_없으면_이력서_항목을_쓰지_말라고_명시():
    # 자기소개·프로젝트가 없는데도 모델이 자기소개를 지어내 조언하던 문제 방지
    note = roadmap._resume_section_note([], {})
    assert "[이력서·자기소개 보완] 항목은 통째로 쓰지 마세요" in note


@pytest.mark.parametrize(
    "missing, narrative",
    [(["SQL"], {}), ([], {"bio": "안녕하세요"}), ([], {"projects_text": "P1"})],
)
def test_보완할_재료가_하나라도_있으면_안내_없음(missing, narrative):
    assert roadmap._resume_section_note(missing, narrative) == ""


def test_코멘트_입력에_안내가_붙음():
    analysis = {"company_name": "A", "job_title": "백엔드", "required": {1: "Java"}, "possessed": {1: "Java"},
                "gap": {}, "missing_in_resume": {}, "company_tags": []}
    assert "통째로 쓰지 마세요" in roadmap._explain_prompt(analysis, "", {})
    assert "통째로 쓰지 마세요" not in roadmap._explain_prompt(analysis, "", {"bio": "개발자"})
