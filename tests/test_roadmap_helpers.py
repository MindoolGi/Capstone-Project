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
