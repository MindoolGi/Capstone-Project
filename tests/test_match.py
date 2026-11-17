"""match.py(적합도 계산) 단위테스트 — 점수 공식을 이루는 규칙 함수들.

total_score = tech_score×0.50 + relevance_score×0.35 + career_score×0.15 (CLAUDE.md 6번)
"""

import pytest

import match


# ---------------------------------------------------------------------------
# tech_score — 공고 요구 기술 중 내가 가진 비율
# ---------------------------------------------------------------------------
def test_tech_score_보유_비율():
    assert match.tech_score({"Java", "Spring", "AWS", "Docker"}, {"Java", "AWS"}) == 0.5


def test_tech_score_모두_보유():
    assert match.tech_score({"Java", "Python"}, {"Java", "Python", "C"}) == 1.0


def test_tech_score_하나도_없음():
    assert match.tech_score({"Go", "Rust"}, {"Java"}) == 0.0


def test_tech_score_공고에_요구기술_정보가_없으면_중립값():
    # "다 갖췄다"(1.0)도 "하나도 없다"(0.0)도 아닌 "비교할 데이터가 없음" → 불리/유리하지 않게 0.5
    assert match.tech_score(set(), {"Java"}) == 0.5


def test_tech_score_내_스펙에_무관한_기술이_더_있어도_영향없음():
    assert match.tech_score({"Java"}, {"Java"}) == match.tech_score({"Java"}, {"Java", "Figma", "Excel"})


def test_tech_score_표기만_다른_이름도_같은_기술로_본다():
    # 예전엔 글자까지 같아야 겹쳐서 비교분석(보유)과 추천 공고(미일치)가 어긋났다(2026-11-17)
    assert match.tech_score({"AWS", "Node.js"}, {"aws", "NodeJS"}) == 1.0


def test_matched_tech_names_공고_쪽_표기로_돌려준다():
    assert match.matched_tech_names({"Spring Boot", "AWS", "Go"}, {"springboot", "aws"}) == ["AWS", "Spring Boot"]


def test_matched_tech_names_C와_C샵은_구분():
    assert match.matched_tech_names({"C#", "C++"}, {"C"}) == []


# ---------------------------------------------------------------------------
# parse_required_career — 공고 경력 텍스트 → (최소, 최대) 연차
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "text, expected",
    [
        ("신입", (0, 1)),
        ("신입·경력", (0, 1)),
        ("3~5년", (3, 5)),
        ("3 ~ 5 년", (3, 5)),
        ("10년 이상", (10, None)),
        ("2년", (2, 2)),
        ("", (0, 1)),
        ("경력무관", (0, None)),  # 해석 못 하면 조건 없는 것으로 — 지원자를 불리하게 만들지 않음
    ],
)
def test_parse_required_career(text, expected):
    assert match.parse_required_career(text) == expected


# ---------------------------------------------------------------------------
# user_career_years — 이력서 경력사항 합산 연차
# ---------------------------------------------------------------------------
def test_user_career_years_여러_회사_합산():
    entries = [
        {"period": "2020.03", "periodSub": "2022.03"},
        {"period": "2022-05", "periodSub": "2023-05"},
    ]
    assert match.user_career_years(entries) == 3


def test_user_career_years_퇴사일이_없으면_재직중으로_보고_2026까지():
    assert match.user_career_years([{"period": "2024", "periodSub": ""}]) == 2


def test_user_career_years_잘못된_데이터는_무시():
    assert match.user_career_years([None, "문자열", {"period": "날짜없음"}]) == 0
    assert match.user_career_years(None) == 0


# ---------------------------------------------------------------------------
# career_score — 요구 연차 범위와 내 연차 비교
# ---------------------------------------------------------------------------
def test_career_score_범위_안이면_만점():
    assert match.career_score((3, 5), 4) == 1.0


def test_career_score_범위에서_멀어질수록_감점():
    near = match.career_score((3, 5), 2)
    far = match.career_score((3, 5), 0)
    assert 0 <= far < near < 1


def test_career_score_N년_이상_조건():
    assert match.career_score((5, None), 7) == 1.0
    assert match.career_score((5, None), 0) == 0.0


def test_career_score_신입공고에_경력자():
    # 신입 공고(0~1년)에 10년차 → 0점까지 떨어지되 음수는 안 됨
    assert match.career_score((0, 1), 10) == 0.0


# ---------------------------------------------------------------------------
# cosine_similarity / relevance_score — 프로젝트 설명 vs 공고 본문 임베딩
# ---------------------------------------------------------------------------
def test_cosine_similarity_같은_방향이면_1():
    assert match.cosine_similarity([1, 2, 3], [2, 4, 6]) == pytest.approx(1.0)


def test_cosine_similarity_직교면_0():
    assert match.cosine_similarity([1, 0], [0, 1]) == 0.0


def test_cosine_similarity_음수는_0으로_자름():
    assert match.cosine_similarity([1, 0], [-1, 0]) == 0.0


def test_cosine_similarity_빈_벡터():
    assert match.cosine_similarity([], [1, 2]) == 0.0
    assert match.cosine_similarity([0, 0], [1, 2]) == 0.0


def test_relevance_score_여러_프로젝트_중_가장_비슷한_것():
    assert match.relevance_score([[0, 1], [1, 0]], [1, 0]) == pytest.approx(1.0)


def test_relevance_score_프로젝트가_없으면_중립값():
    assert match.relevance_score([], [1, 0]) == 0.5


# ---------------------------------------------------------------------------
# embed_many — Gemini 사용량 한도(429)에 걸려도 계산이 멈추지 않아야 함 (회귀 테스트)
# ---------------------------------------------------------------------------
class _FakeEmbedding:
    def __init__(self, values):
        self.values = values


def test_embed_many_빈_텍스트는_API에_안_보냄(monkeypatch):
    sent = []

    class FakeModels:
        def embed_content(self, model, contents, config):
            sent.append(contents)
            return type("R", (), {"embeddings": [_FakeEmbedding([1.0]) for _ in contents]})()

    monkeypatch.setattr(match, "_gemini", lambda: type("C", (), {"models": FakeModels()})())
    result = match.embed_many(["공고A", "", "  ", "공고B"])

    assert sent == [["공고A", "공고B"]]  # 한 번에 묶어서 1번만 호출
    assert result == [[1.0], [], [], [1.0]]  # 빈 텍스트 자리는 [] (→ 관련성 중립값)


def test_embed_many_본문은_앞_1000자만(monkeypatch):
    sent = []

    class FakeModels:
        def embed_content(self, model, contents, config):
            sent.extend(contents)
            return type("R", (), {"embeddings": [_FakeEmbedding([1.0]) for _ in contents]})()

    monkeypatch.setattr(match, "_gemini", lambda: type("C", (), {"models": FakeModels()})())
    match.embed_many(["가" * 5000])
    assert len(sent[0]) == 1000


def test_embed_many_한도초과_429면_에러없이_빈값(monkeypatch):
    class FakeModels:
        def embed_content(self, **_):
            raise RuntimeError("429 RESOURCE_EXHAUSTED")

    monkeypatch.setattr(match, "_gemini", lambda: type("C", (), {"models": FakeModels()})())
    assert match.embed_many(["공고A", "공고B"]) == [[], []]


def test_새_이력서처럼_parsed_data가_비어도_추천_계산은_됨(monkeypatch):
    # 새로 만든 이력서는 저장 전까지 parsed_data가 null — 예전엔 여기서 터져서 추천 공고 계산 전체가 실패했다
    # (2026-10-31 AI 통합테스트에서 발견)
    from test_roadmap_speed import FakeDB

    db = FakeDB({
        "usertech": [{"techstack_id": 1, "techstack": {"name": "Java"}}],
        "project": [],
        "resume": [{"parsed_data": None}],
        "job": [{"id": 10, "title": "백엔드", "career": "0~3년", "url": "u", "description": "Java 서버",
                 "company": {"name": "A사"}, "jobtech": [{"techstack": {"name": "Java"}}]}],
    })
    monkeypatch.setattr(match, "_db", lambda: db)
    monkeypatch.setattr(match, "candidate_job_ids", lambda _db, ids, size: [10])
    monkeypatch.setattr(match, "embed_many", lambda texts, max_chars=1000: [[1.0] for _ in texts])

    results = match.compute_matches("u", "token", {}, 5)

    assert [r["job_id"] for r in results] == [10]
    assert results[0]["matchedTechNames"] == ["Java"]
