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


# ---------------------------------------------------------------------------
# AI 생성물 점검(2026-10-25)에서 나온 문제의 회귀 테스트
# ---------------------------------------------------------------------------
GAP = {"Linux": 1, "UNIX": 2, "AWS": 3, "GCP": 4, "Azure": 5, "Spring Boot": 6, "C": 7, "C++": 8}


@pytest.mark.parametrize(
    "name, expected",
    [
        ("Linux", "Linux"),
        ("springboot", "Spring Boot"),  # 표기만 다름
        ("Linux/UNIX", "Linux"),  # 합친 이름 → 첫 번째로 맞는 기술
        ("AWS / GCP / Azure", "AWS"),
        ("AWS, GCP", "AWS"),
        ("Docker 및 AWS", "AWS"),  # 앞쪽은 목록에 없음 → 다음으로 맞는 기술
        ("C++", "C++"),  # +는 나누지 않음
        ("Docker", None),
        ("", None),
        (None, None),
    ],
)
def test_학습계획_기술명_매칭(name, expected):
    assert roadmap._match_plan_tech(name, GAP) == expected


def test_합친_이름도_할_일이_버려지지_않음():
    items = [{"techName": "Linux/UNIX", "stages": [{"stage": "학습", "todos": ["권한 설정", "셸 스크립트"]}]}]
    rows = roadmap._plan_rows("u", 10, GAP, items)
    assert [(r["tech_id"], r["content"]) for r in rows] == [(1, "권한 설정"), (1, "셸 스크립트")]


@pytest.mark.parametrize("years, text", [(None, "알 수 없음(이력서 없음)"), (0.0, "신입(경력 없음)"), (3.0, "약 3년")])
def test_경력_표기(years, text):
    assert roadmap._career_text(years) == text


def test_경력_연차_합산(monkeypatch):
    from test_roadmap_speed import FakeDB

    career = [{"period": "2019.03", "periodSub": "2021.02"}, {"period": "2022.01", "periodSub": ""}, "깨진 값"]
    monkeypatch.setattr(roadmap, "_db", lambda: FakeDB({"resume": [{"parsed_data": {"career": career}}]}))
    monkeypatch.setattr(roadmap.time, "localtime", lambda: type("T", (), {"tm_year": 2026})())
    assert roadmap._career_years("u") == 2 + 4  # 2019~2021 + 2022~재직 중(2026)


def test_이력서가_없으면_경력은_모름(monkeypatch):
    from test_roadmap_speed import FakeDB

    monkeypatch.setattr(roadmap, "_db", lambda: FakeDB({"resume": []}))
    assert roadmap._career_years("u") is None


def test_공고_발췌는_주요_업무부터():
    job = {"description": "회사 소개 길게...\n\n[주요 업무]\n• 서버 운영\n[자격 요건]\n• 가상화(HCI) 경험"}
    assert roadmap._job_context(job).startswith("[주요 업무]")
    assert "HCI" in roadmap._job_context(job)
    assert roadmap._job_context({"description": "업무 설명만"}) == "업무 설명만"
    assert roadmap._job_context({}) == ""


def test_코멘트_입력에_경력과_공고_발췌가_들어감():
    analysis = {"company_name": "A", "job_title": "SE", "required": {1: "HCI"}, "possessed": {}, "gap": {1: "HCI"},
                "missing_in_resume": {}, "company_tags": [], "job_career": "3년 이상", "user_career_years": 0.0,
                "job_context": "[자격 요건] 가상화(HCI, Nutanix)"}
    prompt = roadmap._explain_prompt(analysis, "", {})
    assert "공고 요구 경력: 3년 이상" in prompt
    assert "지원자 경력: 신입(경력 없음)" in prompt
    assert "Nutanix" in prompt


def test_학습계획_입력에_공고_문맥이_들어감():
    prompt = roadmap._learning_prompt({"title": "SE", "description": "[주요 업무] 가상화(HCI) 운영"}, {"HCI": 1})
    assert "가상화(HCI)" in prompt and "부족한 기술 목록: HCI" in prompt


def test_경력이_바뀌면_비교분석을_다시_만든다():
    from test_roadmap_speed import ANALYSIS, NARRATIVE

    base = roadmap._input_hash(ANALYSIS, "가치", NARRATIVE)
    assert roadmap._input_hash({**ANALYSIS, "user_career_years": 3.0}, "가치", NARRATIVE) != base
    assert roadmap._input_hash({**ANALYSIS, "job_career": "5년 이상"}, "가치", NARRATIVE) != base


COMMENT = """[한 줄 요약]
• 사업 기획 경험이 부족해요.
[우선 보완할 기술]
• 사업 전략은 이 직무의 핵심이에요.
• 프로젝트 리딩 및 이해관계 조율 능력도 필요해요.
[추천 자격증]
• ADsP가 도움이 될 수 있어요."""


def test_부족한_기술에_없는_역량_줄은_뺀다():
    out = roadmap._drop_invented_gap_lines(COMMENT, ["사업 전략"])
    assert "프로젝트 리딩" not in out
    assert "사업 전략은" in out and "ADsP" in out and "[추천 자격증]" in out


def test_표기가_달라도_부족한_기술이면_남긴다():
    text = "[우선 보완할 기술]\n• springboot는 핵심이에요.\n• AWS도 필요해요."
    assert roadmap._drop_invented_gap_lines(text, ["Spring Boot", "AWS"]) == text


@pytest.mark.parametrize("gap", [[], ["Kotlin"]])  # 부족한 기술 없음 / 전부 걸러질 상황 → 손대지 않음
def test_거르면_안_되는_경우는_그대로(gap):
    assert roadmap._drop_invented_gap_lines(COMMENT, gap) == COMMENT


# ---------------------------------------------------------------------------
# 공고 본문에 없는 요구 기술 — 필요 이유를 지어내지 못하게 코드로 막는다(트러블슈팅 A8)
# ---------------------------------------------------------------------------
NET_JOB = {
    "description": "[회사 소개]\nC#으로 만든 사내 툴이 있어요\n\n"  # 소개에만 나오는 건 본문으로 안 침
    "[주요 업무]\n• Cisco 장비 운영\n• Linux 서버 관리\n\n[자격 요건]\n• CCNA 보유\n\n"
    "[혜택 및 복지]\n• Python 교육비 지원"  # 복지에만 나오는 것도 마찬가지
}


def test_본문에_없는_요구_기술을_고름():
    assert roadmap._unlisted_in_job(["Cisco", "Linux", "C#", "C++", "Python"], NET_JOB) == ["C#", "C++", "Python"]


@pytest.mark.parametrize(
    "name, text, unlisted",
    [
        ("C", "• C 언어 경험", False),
        ("C", "• C++ 경험", True),  # C++ 안의 C는 C가 아님
        ("C", "• CCNA 보유", True),
        ("Go", "• Go로 서버 개발", False),
        ("Go", "• Google Cloud 경험", True),
        ("Node.js", "• NodeJS 서버", False),  # 표기만 달라도 같은 기술
    ],
)
def test_짧은_이름은_단어_경계로(name, text, unlisted):
    job = {"description": f"[주요 업무]\n{text}"}
    assert (roadmap._unlisted_in_job([name], job) == [name]) is unlisted


def test_본문_머리글이_없으면_고르지_않음():
    assert roadmap._unlisted_in_job(["C#"], {"description": "그냥 소개글"}) == []


NET_COMMENT = """[한 줄 요약]
• 네트워크 운영 경험을 쌓으면 좋아요.
[우선 보완할 기술]
• Cisco: 장비 운영이 주요 업무라 가장 먼저 익히세요.
• C#: 윈도우 모니터링 툴 개발 때문에 필수입니다.
• C#은 사내 툴 유지보수에도 쓰입니다.
• Linux와 C#: 서버 관리 자동화에 함께 쓰입니다.
[추천 자격증]
• CCNA"""


def test_본문에_없는_기술만_다룬_줄은_정해진_문장으로():
    out = roadmap._replace_unlisted_gap_lines(NET_COMMENT, ["Cisco", "Linux", "C#"], ["C#"])
    assert "윈도우 모니터링 툴" not in out and "사내 툴 유지보수" not in out
    assert out.count(f"• C#: {roadmap.UNLISTED_LINE}") == 1  # 같은 기술 두 줄 → 한 줄
    assert "• Cisco: 장비 운영이 주요 업무라" in out
    assert "• Linux와 C#: 서버 관리 자동화" in out  # 본문에 있는 기술이 섞인 줄은 그대로
    assert out.startswith("[한 줄 요약]") and out.endswith("• CCNA")


def test_본문에_없는_기술이_없으면_그대로():
    assert roadmap._replace_unlisted_gap_lines(NET_COMMENT, ["Cisco", "Linux", "C#"], []) == NET_COMMENT


def test_코멘트_입력에_본문에_없는_기술_안내가_들어감():
    analysis = {
        "required": {1: "Cisco", 2: "C#"}, "possessed": {}, "gap": {1: "Cisco", 2: "C#"}, "missing_in_resume": {},
        "company_name": "에스넷", "job_title": "네트워크 엔지니어", "company_tags": [], "unlisted_gap": ["C#"],
    }
    prompt = roadmap._explain_prompt(analysis)
    assert "C#은 원티드 기술 태그에만 있고" in prompt
    analysis["unlisted_gap"] = []
    assert "원티드 기술 태그에만" not in roadmap._explain_prompt(analysis)


def test_본문에_없는_기술이_바뀌면_비교분석을_다시_만든다():
    base = {
        "required": {1: "C#"}, "possessed": {}, "gap": {1: "C#"}, "missing_in_resume": {}, "resume_id": None,
        "job_career": "", "user_career_years": None,
    }
    before = roadmap._input_hash({**base, "unlisted_gap": []}, "", {})
    assert roadmap._input_hash({**base, "unlisted_gap": ["C#"]}, "", {}) != before


def test_짧은_이름이_다른_기술_줄에_걸리지_않고_한_줄로_모임():
    # 실제 생성물(에스넷 네트워크 엔지니어, 2026-11-04): "C"가 "Cisco" 줄에도 걸려 겹치는 두 줄이 나왔던 것
    comment = """[우선 보완할 기술]
• Cisco: 장비 운영이 주요 업무입니다.
• C: 임베디드 장비 펌웨어 때문에 필요합니다.
• C#과 C++: 윈도우 모니터링 툴 개발에 필수입니다.
[추천 자격증]
• CCNA"""
    out = roadmap._replace_unlisted_gap_lines(comment, ["Cisco", "C", "C++", "C#"], ["C", "C++", "C#"])
    assert out == f"""[우선 보완할 기술]
• Cisco: 장비 운영이 주요 업무입니다.
• C, C++, C#: {roadmap.UNLISTED_LINE}
[추천 자격증]
• CCNA"""


def test_지어낸_줄_거르기도_짧은_이름은_경계로():
    # 부족한 기술이 C 하나인데 "CISCO" 줄이 "C"에 걸려 안 빠지던 버그(2026-11-04 실제 생성물)
    comment = """[우선 보완할 기술]
• C: 기초 문법부터 익히세요.
• CISCO Nexus 장비 운영 기술이 가장 핵심입니다.
[추천 자격증]
• CCNA"""
    out = roadmap._drop_invented_gap_lines(comment, ["C"])
    assert "CISCO Nexus" not in out and "• C: 기초 문법부터" in out
