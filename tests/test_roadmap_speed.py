"""비교분석/추천학습 속도 개선(2026-10-24) 단위테스트.

1) 비교분석: 입력이 지난번과 같으면 Gemini(_explain)를 부르지 않고 저장된 결과를 재사용,
   입력이 바뀌거나 "다시 분석하기"(force)면 새로 분석.
2) 추천학습: Gemini 호출 2개(학습 계획, 자격증·프로젝트 제안)를 차례가 아니라 동시에.
DB와 Gemini는 전부 가짜로 바꾼다.
"""

import time
from types import SimpleNamespace

import pytest

import roadmap


# ---------------------------------------------------------------------------
# 가짜 DB — 어떤 체인 호출이든 받아주고, 테이블별로 정해둔 데이터를 돌려준다
# ---------------------------------------------------------------------------
class FakeQuery:
    def __init__(self, db, table):
        self.db, self.table, self.op, self.payload = db, table, "select", None
        self.filters = []

    def __getattr__(self, name):  # select/eq/maybe_single/order/limit/... 전부 체인 유지
        def chain(*a, **k):
            self.filters.append((name, a))
            return self
        return chain

    @property
    def not_(self):  # .not_.in_(...) — 다음 필터를 "제외" 조건으로
        self.filters.append(("not", ()))
        return self

    def insert(self, rows, **k):
        self.op, self.payload = "insert", rows
        return self

    def delete(self, *a, **k):
        self.op = "delete"
        return self

    def upsert(self, row, **k):
        self.op, self.payload = "upsert", row
        return self

    def execute(self):
        self.db.log.append((self.op, self.table))
        self.db.queries.append((self.op, self.table, list(self.filters)))
        if self.op == "insert":
            rows = self.payload if isinstance(self.payload, list) else [self.payload]
            return SimpleNamespace(data=[{**r, "id": 100 + i} for i, r in enumerate(rows)])
        if self.op == "select":
            return SimpleNamespace(data=self.db.data.get(self.table, []))
        return SimpleNamespace(data=[])


class FakeDB:
    def __init__(self, data=None):
        self.data, self.log, self.queries = data or {}, [], []

    def table(self, name):
        return FakeQuery(self, name)


ANALYSIS = {
    "job": {"title": "백엔드"},
    "job_title": "백엔드",
    "company_name": "A사",
    "company_tags": [],
    "required": {1: "Docker", 2: "AWS", 3: "Java"},
    "possessed": {3: "Java"},
    "gap": {1: "Docker", 2: "AWS"},
    "missing_in_resume": {},
    "resume_id": 7,
}
NARRATIVE = {"bio": "안녕하세요", "projects_text": "P1"}


def skip_plan_review_steps(monkeypatch):
    """과제 중심 학습 계획(2026-11-07)의 새 LLM 단계(공통 과제·판정·다시 쓰기)와 프로필 조회를 끈다 — 이 테스트들은 예전부터
    있던 흐름(동시 호출·스트리밍 이벤트·저장)만 본다. 새 단계는 test_learning_plan_v2.py가 따로 검사한다."""
    monkeypatch.setattr(roadmap, "_generate_anchor_project", lambda *a, **k: None)
    monkeypatch.setattr(roadmap, "_review_plan", lambda prompt, job, items, *a: (items, {}))
    monkeypatch.setattr(roadmap, "_learner_profile", lambda uid: {"owned": [], "projects": "", "career": ""})


@pytest.fixture
def setup(monkeypatch):
    """비교분석에 필요한 앞 단계(이력서 확인, 갭 분석, 회사 가치, 자기소개)를 고정값으로."""
    monkeypatch.setattr(roadmap, "_resolve_resume_id", lambda uid, rid: rid)
    monkeypatch.setattr(roadmap, "_gap_analysis", lambda uid, job_id, rid: ANALYSIS)
    monkeypatch.setattr(roadmap, "_get_or_create_accepted_profile", lambda job_id, job: "성장 중시")
    monkeypatch.setattr(roadmap, "_user_narrative", lambda uid: NARRATIVE)
    db = FakeDB()
    monkeypatch.setattr(roadmap, "_db", lambda: db)
    explain_calls = []

    def fake_explain(analysis, accepted_profile="", narrative=None):
        explain_calls.append(1)
        return "새로 만든 설명"

    monkeypatch.setattr(roadmap, "_explain", fake_explain)
    current_hash = roadmap._input_hash(ANALYSIS, "성장 중시", NARRATIVE)
    return SimpleNamespace(db=db, explain_calls=explain_calls, hash=current_hash)


def _saved(monkeypatch, input_hash, tech_ids=(1, 2)):
    summary = {"explanation": "저장된 설명", "input_hash": input_hash}
    rows = [
        {"id": 50 + tid, "tech_id": tid, "step_order": i + 1, "is_completed": tid == 1}
        for i, tid in enumerate(tech_ids)
    ]
    monkeypatch.setattr(roadmap, "_load_saved_roadmap", lambda uid, job_id: (summary, rows))


# ---------------------------------------------------------------------------
# 1) 입력 지문
# ---------------------------------------------------------------------------
def test_input_hash_같은_입력이면_같은_지문():
    assert roadmap._input_hash(ANALYSIS, "가치", NARRATIVE) == roadmap._input_hash(dict(ANALYSIS), "가치", dict(NARRATIVE))


@pytest.mark.parametrize(
    "change",
    [
        {"possessed": {3: "Java", 2: "AWS"}},   # 기술을 추가함
        {"resume_id": 8},                       # 다른 이력서로 분석
        {"missing_in_resume": {4: "SQL"}},      # 이력서에서 기술을 뺌
    ],
)
def test_input_hash_스펙이_바뀌면_다른_지문(change):
    assert roadmap._input_hash({**ANALYSIS, **change}, "가치", NARRATIVE) != roadmap._input_hash(ANALYSIS, "가치", NARRATIVE)


def test_input_hash_자기소개나_회사분석이_바뀌어도_다른_지문():
    base = roadmap._input_hash(ANALYSIS, "가치", NARRATIVE)
    assert roadmap._input_hash(ANALYSIS, "가치", {**NARRATIVE, "bio": "수정"}) != base
    assert roadmap._input_hash(ANALYSIS, "다른 가치", NARRATIVE) != base


# ---------------------------------------------------------------------------
# 1) 저장된 결과 재사용
# ---------------------------------------------------------------------------
def test_입력이_같으면_Gemini를_안_부르고_저장된_결과(monkeypatch, setup):
    _saved(monkeypatch, setup.hash)
    result = roadmap.generate_roadmap("u", 10, 7)

    assert setup.explain_calls == []                 # Gemini 호출 없음
    assert result["explanation"] == "저장된 설명"
    assert [s["techName"] for s in result["steps"]] == ["Docker", "AWS"]
    assert result["steps"][0]["isCompleted"] is True  # 완료 체크 유지
    assert not any(op != "select" for op, _ in setup.db.log)  # DB에 아무것도 안 씀


def test_스펙이_바뀌었으면_새로_분석(monkeypatch, setup):
    _saved(monkeypatch, "예전-지문")
    result = roadmap.generate_roadmap("u", 10, 7)
    assert setup.explain_calls == [1]
    assert result["explanation"] == "새로 만든 설명"


def test_다시_분석하기_버튼은_항상_새로(monkeypatch, setup):
    _saved(monkeypatch, setup.hash)
    result = roadmap.generate_roadmap("u", 10, 7, force=True)
    assert setup.explain_calls == [1]
    assert result["explanation"] == "새로 만든 설명"


def test_체크리스트가_어긋나_있으면_새로_분석(monkeypatch, setup):
    # 지문은 같아도 저장된 체크리스트 행이 지금 부족한 기술과 다르면(예: 행이 지워짐) 다시 만든다
    _saved(monkeypatch, setup.hash, tech_ids=(1,))
    roadmap.generate_roadmap("u", 10, 7)
    assert setup.explain_calls == [1]


def test_저장된_결과가_없으면_새로_분석하고_지문도_저장(monkeypatch, setup):
    monkeypatch.setattr(roadmap, "_load_saved_roadmap", lambda uid, job_id: (None, []))
    upserts = []
    original_table = setup.db.table

    def table(name):
        q = original_table(name)
        if name == "roadmap_summary":
            q.upsert = lambda row, **k: (upserts.append(row), FakeQuery.upsert(q, row))[1]
        return q

    setup.db.table = table
    roadmap.generate_roadmap("u", 10, 7)
    assert setup.explain_calls == [1]
    assert upserts[0]["input_hash"] == setup.hash


def test_input_hash_컬럼이_없는_DB면_지문_없이_저장(monkeypatch, setup):
    # docs/supabase_schema.sql 21번을 아직 실행 안 한 DB에서도 비교분석이 실패하면 안 된다
    monkeypatch.setattr(roadmap, "_load_saved_roadmap", lambda uid, job_id: (None, []))
    saved_rows = []
    original_table = setup.db.table

    def table(name):
        q = original_table(name)
        if name == "roadmap_summary":
            def upsert(row, **k):
                if "input_hash" in row:
                    raise RuntimeError("column roadmap_summary.input_hash does not exist")
                saved_rows.append(row)
                return FakeQuery.upsert(q, row)
            q.upsert = upsert
        return q

    setup.db.table = table
    result = roadmap.generate_roadmap("u", 10, 7)
    assert result["explanation"] == "새로 만든 설명"
    assert saved_rows and "input_hash" not in saved_rows[0]


# ---------------------------------------------------------------------------
# 2) 추천학습: Gemini 2번을 동시에
# ---------------------------------------------------------------------------
def test_추천학습_Gemini_두_번을_동시에_부름(monkeypatch):
    db = FakeDB(
        {
            "roadmap": [{"tech_id": 1, "techstack": {"name": "Docker"}}],
            "job": {"title": "백엔드", "description": "", "company_tags": [], "company_id": 1, "company": {"name": "A"}},
        }
    )
    monkeypatch.setattr(roadmap, "_db", lambda: db)
    monkeypatch.setattr(roadmap, "_get_or_create_accepted_profile", lambda job_id, job: "성장 중시")

    def slow_plan(**kwargs):
        time.sleep(0.4)
        return SimpleNamespace(text='[{"techName": "Docker", "stages": [{"stage": "학습", "todos": ["공식 문서 읽기"]}]}]')

    def slow_suggestions(job, accepted_profile):
        time.sleep(0.4)
        return {"certificates": ["정보처리기사"], "projects": ["포트폴리오"]}

    monkeypatch.setattr(roadmap, "_generate_content", slow_plan)
    monkeypatch.setattr(roadmap, "_generate_cert_project_suggestions", slow_suggestions)
    skip_plan_review_steps(monkeypatch)

    started = time.perf_counter()
    result = roadmap.generate_learning_plan("u", 10)
    elapsed = time.perf_counter() - started

    assert elapsed < 0.7  # 차례로 부르면 0.8초 이상
    assert [t["category"] for t in result["todos"]] == ["tech", "certificate", "project"]


# ---------------------------------------------------------------------------
# 부족한 기술이 바뀌면 사라진 기술의 추천학습 할 일 정리 (2026-10-24 DB 점검에서 옛 할 일 92개 발견)
# ---------------------------------------------------------------------------
def _learning_deletes(db):
    return [f for op, table, f in db.queries if op == "delete" and table == "learning_todo"]


def test_새로_분석하면_더는_부족하지_않은_기술의_학습_할일을_지움(monkeypatch, setup):
    monkeypatch.setattr(roadmap, "_load_saved_roadmap", lambda uid, job_id: (None, []))
    roadmap.generate_roadmap("u", 10, 7)
    filters = _learning_deletes(setup.db)
    assert len(filters) == 1
    assert ("eq", ("category", "tech")) in filters[0]  # 자격증/프로젝트 제안은 안 지움
    assert filters[0][-2:] == [("not", ()), ("in_", ("tech_id", [1, 2]))]  # 지금 부족한 1, 2는 남김


def test_부족한_기술이_없어지면_기술_할일을_전부_지움(monkeypatch, setup):
    monkeypatch.setattr(roadmap, "_load_saved_roadmap", lambda uid, job_id: (None, []))
    monkeypatch.setattr(roadmap, "_gap_analysis", lambda uid, job_id, rid: {**ANALYSIS, "gap": {}})
    roadmap.generate_roadmap("u", 10, 7)
    filters = _learning_deletes(setup.db)
    assert len(filters) == 1 and "not" not in [name for name, _ in filters[0]]


def test_저장된_결과를_재사용할땐_학습_할일을_안_건드림(monkeypatch, setup):
    _saved(monkeypatch, setup.hash)
    roadmap.generate_roadmap("u", 10, 7)
    assert _learning_deletes(setup.db) == []

