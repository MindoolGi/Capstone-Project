"""chat.py(AI 챗봇) 단위테스트 — Gemini가 넘긴 검색 조건을 DB 검색어로 바꾸는 규칙.

Gemini 자체는 부르지 않는다. search_jobs는 DB 조회(_query_jobs)만 가짜로 바꿔서
"개수 제한 / 내 스펙 일치 표시" 처리만 검사한다.
"""

import pytest

import chat


# ---------------------------------------------------------------------------
# _clean_keyword — 공고 제목 검색어 정리
# ---------------------------------------------------------------------------
def test_clean_keyword_띄어쓰기는_와일드카드():
    assert chat._clean_keyword("네트워크 엔지니어") == "네트워크%엔지니어"


def test_clean_keyword_붙여쓴_직무명도_띄어쓴_제목에_걸리게():
    # "네트워크엔지니어"로 검색해도 "네트워크 엔지니어" 제목이 나와야 함 (2026-10-14 수정분)
    assert chat._clean_keyword("네트워크엔지니어") == "네트워크%엔지니어"
    assert chat._clean_keyword("백엔드개발자") == "백엔드%개발자"


def test_clean_keyword_검색문법을_깨는_특수문자_제거():
    # PostgREST or() 문법을 깨뜨리는 문자 — 그대로 두면 "failed to parse logic tree" 에러
    assert chat._clean_keyword('Spring, "백엔드"*') == "Spring%백엔드"
    assert chat._clean_keyword("C(언어)") == "C언어"


def test_clean_keyword_빈_문자열():
    assert chat._clean_keyword("  ") == ""


# ---------------------------------------------------------------------------
# _split_locations — "서울, 경기" 같은 지역 문자열을 주소 검색어 목록으로 (회귀 테스트)
# 예전엔 "서울, 경기"를 통째로 찾아서 항상 0건이었다.
# ---------------------------------------------------------------------------
def test_split_locations_쉼표로_나눔():
    terms = chat._split_locations("서울, 부산")
    assert terms == ["서울", "부산"]


def test_split_locations_접미사_제거():
    assert chat._split_locations("서울특별시") == ["서울"]
    assert chat._split_locations("부산광역시") == ["부산"]
    assert chat._split_locations("대전 지역") == ["대전"]


def test_split_locations_경기는_주요_도시까지_펼침():
    # 주소가 "성남시 분당구 …"처럼 도 이름 없이 적힌 공고도 잡아야 함
    terms = chat._split_locations("경기권")
    assert "경기" in terms and "성남" in terms and "판교" in terms


def test_split_locations_수도권():
    # "수도권"에서 "권"을 먼저 떼면 "수도"가 돼버리는 함정
    terms = chat._split_locations("수도권")
    assert "서울" in terms and "인천" in terms and "성남" in terms
    assert "수도" not in terms


def test_split_locations_중복_제거_순서_유지():
    assert chat._split_locations("서울, 서울특별시, 부산") == ["서울", "부산"]


def test_split_locations_빈_입력():
    assert chat._split_locations("") == []


# ---------------------------------------------------------------------------
# search_jobs — 카드 개수(count)와 "내 스펙과 일치" 표시 (회귀 테스트)
# "5개만 해달라는데 10개 해줌" 버그(2026-10-15) 재발 방지
# ---------------------------------------------------------------------------
def _fake_row(job_id, skills):
    return {
        "id": job_id,
        "title": f"공고{job_id}",
        "career": "0~3년",
        "address": "서울",
        "due_date": None,
        "url": f"https://example.com/{job_id}",
        "company": {"name": f"회사{job_id}"},
        "company_tags": [],
        "jobtech": [{"techstack": {"name": s}} for s in skills],
    }


@pytest.fixture
def fake_db(monkeypatch):
    """DB 조회 대신 공고 10개를 돌려준다. 겹치는 기술 수가 공고마다 다르게."""
    rows = [_fake_row(i, ["Go"]) for i in range(1, 8)] + [
        _fake_row(8, ["Java"]),
        _fake_row(9, ["Java", "Python"]),
        _fake_row(10, ["Python"]),
    ]
    monkeypatch.setattr(chat, "_query_jobs", lambda *a, **k: rows)
    monkeypatch.setattr(chat, "_vector_job_ids", lambda *a, **k: [])  # 벡터 검색은 아래 별도 테스트에서
    chat._request_ctx.set({"userTechNames": {"Java", "Python"}})


def test_search_jobs_요청한_개수만큼만(fake_db):
    result = chat.search_jobs(["백엔드"], "", "", 5)
    assert result["count"] == 5
    assert len(chat._last_jobs.get()) == 5  # 화면 카드도 5장


def test_search_jobs_줄일땐_내_스펙과_많이_겹치는_공고부터(fake_db):
    jobs = chat.search_jobs(["백엔드"], "", "", 3)["jobs"]
    assert [j["id"] for j in jobs] == [9, 8, 10]
    assert jobs[0]["matchedSkills"] == ["Java", "Python"]


def test_search_jobs_표기만_다른_내_기술도_일치로_표시(monkeypatch):
    # "aws"/"AWS", "NodeJS"/"Node.js" — 비교분석은 같은 기술로 보는데 카드만 미일치로 나오던 것(2026-11-17)
    monkeypatch.setattr(chat, "_query_jobs", lambda *a, **k: [_fake_row(1, ["AWS", "Node.js", "Go"])])
    monkeypatch.setattr(chat, "_vector_job_ids", lambda *a, **k: [])
    chat._request_ctx.set({"userTechNames": {"aws", "NodeJS"}})
    jobs = chat.search_jobs(["백엔드"], "", "", 5)["jobs"]
    assert jobs[0]["matchedSkills"] == ["AWS", "Node.js"]  # 카드엔 공고 쪽 표기 그대로


@pytest.mark.parametrize("count, expected", [(0, 1), (99, 10), ("abc", 5), (None, 5)])
def test_search_jobs_이상한_개수는_1에서_10_사이로(fake_db, count, expected):
    # 범위를 벗어나면 1~10으로 자르고, 값 자체가 없거나 숫자가 아니면 기본 5개(2026-10-24)
    assert chat.search_jobs(["백엔드"], "", "", count)["count"] == expected


def test_search_jobs_검색어가_비면_DB를_안_부름(monkeypatch):
    def fail(*a, **k):
        raise AssertionError("검색어가 없는데 DB를 조회함")

    monkeypatch.setattr(chat, "_query_jobs", fail)
    monkeypatch.setattr(chat, "_vector_job_ids", fail)
    assert chat.search_jobs(["  ", "()"], "", "", 5) == {"count": 0, "jobs": []}


def test_직무_접미사만_있는_검색어는_다른_검색어가_있으면_뺌(monkeypatch):
    # RAGAS semantic-06: ["기술지원", "고객지원", "Technical Support", "엔지니어"]의 "엔지니어" 때문에
    # 머신러닝·백엔드 엔지니어 공고가 섞였다
    seen = {}
    monkeypatch.setattr(chat, "_query_jobs", lambda kws, *a: seen.setdefault("kws", kws) and [])
    monkeypatch.setattr(chat, "_vector_job_ids", lambda *a, **k: [])
    chat.search_jobs(["기술지원", "Technical Support", "엔지니어", "Engineer"], "", "", 5)
    assert seen["kws"] == ["기술지원", "Technical%Support"]


def test_직무_접미사뿐이면_그대로_검색():
    assert chat._drop_generic_keywords(["개발자"]) == ["개발자"]
    assert chat._drop_generic_keywords(["네트워크%엔지니어", "엔지니어"]) == ["네트워크%엔지니어"]


def test_기본_공고_개수는_5개():
    # 개수를 말하지 않으면 5개 — 시스템 프롬프트와 search_jobs 설명(Gemini가 보는 docstring) 둘 다
    assert chat.DEFAULT_JOBS == 5
    assert "말하지 않았으면 5를 넣으세요" in chat.BASE_SYSTEM_PROMPT
    assert "않았으면 5." in chat.search_jobs.__doc__



# ---------------------------------------------------------------------------
# 벡터 검색(RAG 2단계, 2026-11-03) — 제목 키워드 결과와 의미 검색 결과 합치기
# ---------------------------------------------------------------------------
def test_rrf_양쪽에_다_나온_공고가_위로():
    assert chat._rrf_merge([1, 2, 3], [3, 4]) == [3, 1, 2, 4]


def test_rrf_점수가_같으면_키워드_결과_순서():
    assert chat._rrf_merge([1, 2], [3, 4]) == [1, 3, 2, 4]


@pytest.fixture
def hybrid(monkeypatch):
    """키워드 검색은 공고 1·2, 벡터 검색은 공고 2·3(제목엔 검색어가 없는 공고)을 찾는 상황."""
    rows = {i: _fake_row(i, []) for i in (1, 2, 3)}
    calls = {}
    monkeypatch.setattr(chat, "_query_jobs", lambda kws, *a: [rows[1], rows[2]])

    def vector(query, career, locations, limit):
        calls["vector"] = (query, career, locations)
        return [2, 3]

    def fetch(ids):
        calls["fetch"] = ids
        return [rows[i] for i in ids]

    monkeypatch.setattr(chat, "_vector_job_ids", vector)
    monkeypatch.setattr(chat, "_fetch_jobs", fetch)
    chat._request_ctx.set({"userTechNames": set()})
    return calls


def test_가중치를_주면_비중이_큰_목록이_앞선다():
    # 키워드 [1,2], 벡터 [3,4] — 같은 비중이면 1이 먼저지만, 벡터 ×2면 벡터 1등(3)이 키워드 1등(1)보다 위
    assert chat._rrf_merge([1, 2], [3, 4], weights=(1.0, 2.0)) == [3, 4, 1, 2]


def test_제목에_없는_공고도_벡터_검색으로_찾음(hybrid):
    jobs = chat.search_jobs(["데이터"], "", "", 5, query="데이터로 서비스 개선하는 일")["jobs"]
    # 양쪽에 다 나온 2번이 맨 위, 그다음은 벡터만 찾은 3번이 키워드만 찾은 1번보다 위(벡터 가중치 2, 2026-11-06)
    assert [j["id"] for j in jobs] == [2, 3, 1]
    assert hybrid["fetch"] == [3]  # 키워드 검색에서 이미 가져온 공고는 다시 조회하지 않음


def test_벡터_검색도_신입_지역_조건을_같이_받음(hybrid):
    chat.search_jobs(["데이터"], "신입", "서울, 부산", 5, query="데이터 분석")
    assert hybrid["vector"] == ("데이터 분석", "신입", ["서울", "부산"])


def test_query가_없으면_검색어로_의미_검색(hybrid):
    chat.search_jobs(["네트워크엔지니어", "Network"], "", "", 5)
    assert hybrid["vector"][0] == "네트워크 엔지니어 Network"


def test_벡터_검색이_실패하면_키워드_결과만(monkeypatch):
    # 25번 스키마를 적용하기 전(컬럼/함수 없음)이나 임베딩 429 — 예전과 같은 결과로 계속 답해야 함
    monkeypatch.setattr(chat, "_query_jobs", lambda *a: [_fake_row(1, [])])

    def broken(*a, **k):
        raise RuntimeError("PGRST202 function match_jobs not found")

    monkeypatch.setattr(chat, "_embed_query", lambda text: [0.1] * 4)
    monkeypatch.setattr(chat, "_db", lambda: type("DB", (), {"rpc": broken})())
    chat._request_ctx.set({"userTechNames": set()})
    assert [j["id"] for j in chat.search_jobs(["데이터"], "", "", 5, query="데이터")["jobs"]] == [1]


def test_덜_비슷한_공고는_버림(monkeypatch):
    class FakeRPC:
        def execute(self):
            return type("R", (), {"data": [{"id": 1, "similarity": 0.9}, {"id": 2, "similarity": 0.1}]})()

    monkeypatch.setattr(chat, "_embed_query", lambda text: [0.1] * 4)
    monkeypatch.setattr(chat, "_db", lambda: type("DB", (), {"rpc": lambda self, name, params: FakeRPC()})())
    monkeypatch.setattr(chat, "VECTOR_MIN_SIMILARITY", 0.5)
    assert chat._vector_job_ids("데이터", "", [], 10) == [1]


def test_새_이력서처럼_parsed_data가_비어도_내_스펙은_읽음(monkeypatch):
    # 새로 만든 이력서는 저장 전까지 parsed_data가 null — 예전엔 여기서 터져서 챗봇이 내 스펙을 통째로 몰랐다
    # (2026-10-31 AI 통합테스트에서 발견, 실제 이력서 5개 중 2개가 이 상태였음)
    from test_roadmap_speed import FakeDB

    db = FakeDB({
        "usertech": [{"techstack": {"name": "Java"}}],
        "project": [{"title": "캡스톤"}],
        "usercertificate": [],
        "resume": [{"parsed_data": None}],
    })
    monkeypatch.setattr(chat, "_db", lambda: db)
    text, names = chat.user_profile_summary("u")
    assert names == {"Java"} and "보유 기술: Java" in text and "프로젝트: 캡스톤" in text
