"""스트리밍(2026-10-24) 단위테스트 — roadmap.py.

- _stream_content: 첫 조각이 늦으면 대체 모델로, 대체 모델도 막히면 기본 모델을 끝까지 기다림
- _JsonLineReader: 조각조각 들어오는 글에서 완성된 JSON 객체만 꺼내기
- _roadmap_events / _learning_events: 이벤트 순서(체크리스트 → 설명 조각 → 완료, 기술별 → 완료)
Gemini와 DB는 전부 가짜.
"""

import time
from types import SimpleNamespace

import pytest

import roadmap
from test_roadmap_speed import ANALYSIS, NARRATIVE, FakeDB, skip_plan_review_steps


@pytest.fixture(autouse=True)
def reset_flags(monkeypatch):
    roadmap._main_model_down_until = 0.0
    roadmap._fallback_down_until = 0.0
    monkeypatch.setattr(roadmap, "MAIN_TIMEOUT_MS", 200)  # 테스트에선 "첫 조각 대기"를 0.2초로
    yield
    roadmap._main_model_down_until = 0.0
    roadmap._fallback_down_until = 0.0


class FakeStreamGemini:
    """모델별로 (첫 조각 전 지연 초, 조각 목록 또는 Exception)을 정해두는 가짜 스트리밍 Gemini."""

    def __init__(self, plan):
        self.plan, self.calls, self.models = plan, [], self

    def generate_content_stream(self, **kwargs):
        self.calls.append(kwargs["model"])
        delay, outcome = self.plan[kwargs["model"]]
        if isinstance(outcome, Exception) and delay == 0:
            raise outcome
        return self._iterate(delay, outcome)

    @staticmethod
    def _iterate(delay, outcome):
        time.sleep(delay)
        if isinstance(outcome, Exception):
            raise outcome
        for text in outcome:
            yield SimpleNamespace(text=text)


def _use(monkeypatch, fake):
    monkeypatch.setattr(roadmap, "_gemini", lambda timeout_ms=None: fake)


# ---------------------------------------------------------------------------
# _stream_content
# ---------------------------------------------------------------------------
def test_스트리밍_정상이면_기본_모델_조각_그대로(monkeypatch):
    fake = FakeStreamGemini({roadmap.MODEL: (0, ["안녕", "하세요"])})
    _use(monkeypatch, fake)
    assert list(roadmap._stream_content(model=roadmap.MODEL, contents="q")) == ["안녕", "하세요"]
    assert fake.calls == [roadmap.MODEL]


def test_첫_조각이_늦으면_대체_모델로(monkeypatch):
    fake = FakeStreamGemini({
        roadmap.MODEL: (1.0, ["늦은 답"]),
        roadmap.FALLBACK_MODEL: (0, ["대체", " 답"]),
    })
    _use(monkeypatch, fake)
    assert "".join(roadmap._stream_content(model=roadmap.MODEL, contents="q")) == "대체 답"
    assert fake.calls == [roadmap.MODEL, roadmap.FALLBACK_MODEL]


def test_기본_모델_503이면_대체_모델로(monkeypatch):
    fake = FakeStreamGemini({
        roadmap.MODEL: (0, RuntimeError("503 UNAVAILABLE")),
        roadmap.FALLBACK_MODEL: (0, ["대체 답"]),
    })
    _use(monkeypatch, fake)
    assert "".join(roadmap._stream_content(model=roadmap.MODEL, contents="q")) == "대체 답"


def test_대체_모델도_한도초과면_늦게_오는_기본_모델을_끝까지_기다림(monkeypatch):
    fake = FakeStreamGemini({
        roadmap.MODEL: (0.5, ["늦었지만 ", "기본 모델 답"]),
        roadmap.FALLBACK_MODEL: (0, RuntimeError("429 RESOURCE_EXHAUSTED")),
    })
    _use(monkeypatch, fake)
    assert "".join(roadmap._stream_content(model=roadmap.MODEL, contents="q")) == "늦었지만 기본 모델 답"
    assert fake.calls == [roadmap.MODEL, roadmap.FALLBACK_MODEL]  # 기본 모델을 새로 부르지 않고 기존 요청을 기다림
    assert roadmap._fallback_down_until > 0


def test_대체_모델이_막혀있으면_첫_조각을_시간제한_없이_기다림(monkeypatch):
    roadmap._fallback_down_until = 1e18
    fake = FakeStreamGemini({roadmap.MODEL: (0.5, ["느린 답"])})  # 0.2초 제한보다 늦음
    _use(monkeypatch, fake)
    assert "".join(roadmap._stream_content(model=roadmap.MODEL, contents="q")) == "느린 답"
    assert fake.calls == [roadmap.MODEL]


def test_과부하가_아닌_에러는_그대로_올려보냄(monkeypatch):
    fake = FakeStreamGemini({roadmap.MODEL: (0, RuntimeError("400 INVALID_ARGUMENT"))})
    _use(monkeypatch, fake)
    with pytest.raises(RuntimeError, match="400"):
        list(roadmap._stream_content(model=roadmap.MODEL, contents="q"))


# ---------------------------------------------------------------------------
# _JsonLineReader — 조각이 줄 중간에서 끊겨 들어와도 완성된 객체만
# ---------------------------------------------------------------------------
def test_한줄씩_들어오는_객체():
    reader = roadmap._JsonLineReader()
    assert reader.feed('{"techName": "Docker"}\n') == [{"techName": "Docker"}]
    assert reader.feed('{"techName": "AWS"}\n') == [{"techName": "AWS"}]


def test_줄_중간에서_끊긴_조각():
    reader = roadmap._JsonLineReader()
    assert reader.feed('{"techName": "Do') == []
    assert reader.feed('cker"}\n{"techName"') == [{"techName": "Docker"}]
    assert reader.feed(': "AWS"}') == []
    assert reader.finish() == [{"techName": "AWS"}]  # 마지막 줄은 줄바꿈 없이 끝나도


def test_여러_줄에_걸친_객체와_배열_감싸기():
    reader = roadmap._JsonLineReader()
    text = '```json\n[\n{"techName": "Docker",\n "stages": []},\n{"techName": "AWS", "stages": []}\n]\n```\n'
    assert [item["techName"] for item in reader.feed(text)] == ["Docker", "AWS"]


def test_깨진_줄이_있어도_다음_줄은_읽음():
    reader = roadmap._JsonLineReader()
    assert reader.feed('여기는 JSON이 아님\n{"techName": "Docker"}\n') == [{"techName": "Docker"}]


# ---------------------------------------------------------------------------
# 이벤트 순서
# ---------------------------------------------------------------------------
@pytest.fixture
def roadmap_inputs(monkeypatch):
    monkeypatch.setattr(roadmap, "_resolve_resume_id", lambda uid, rid: rid)
    monkeypatch.setattr(roadmap, "_gap_analysis", lambda uid, job_id, rid: ANALYSIS)
    monkeypatch.setattr(roadmap, "_get_or_create_accepted_profile", lambda job_id, job: "성장 중시")
    monkeypatch.setattr(roadmap, "_user_narrative", lambda uid: NARRATIVE)
    monkeypatch.setattr(roadmap, "_load_saved_roadmap", lambda uid, job_id: (None, []))
    db = FakeDB()
    monkeypatch.setattr(roadmap, "_db", lambda: db)
    return db


def test_비교분석_스트리밍은_체크리스트_먼저_그다음_설명_조각(monkeypatch, roadmap_inputs):
    monkeypatch.setattr(roadmap, "_explain_stream", lambda *a, **k: iter(["Docker가 ", "부족해요."]))
    events = list(roadmap._roadmap_events("u", 10, 7, stream=True))

    assert [e["type"] for e in events] == ["steps", "text", "text", "done"]
    assert [s["techName"] for s in events[0]["steps"]] == ["Docker", "AWS"]
    assert events[-1]["explanation"] == "Docker가 부족해요."
    assert events[0]["ownedTechs"] == ["Java"]  # 이미 가진 요구 기술도 체크된 채 보여주려고 같이 보냄


def test_비교분석_스트리밍_결과가_비면_안내문구(monkeypatch, roadmap_inputs):
    monkeypatch.setattr(roadmap, "_explain_stream", lambda *a, **k: iter([]))
    events = list(roadmap._roadmap_events("u", 10, 7, stream=True))
    assert events[-1]["explanation"] == roadmap.EXPLAIN_FAILED_MESSAGE


def test_추천학습_스트리밍은_기술마다_이벤트_마지막에_저장(monkeypatch):
    db = FakeDB({"roadmap": [
        {"tech_id": 1, "techstack": {"name": "Docker"}},
        {"tech_id": 2, "techstack": {"name": "AWS"}},
    ], "job": {"title": "백엔드"}})
    monkeypatch.setattr(roadmap, "_db", lambda: db)
    monkeypatch.setattr(roadmap, "_get_or_create_accepted_profile", lambda job_id, job: "성장 중시")
    monkeypatch.setattr(roadmap, "_generate_cert_project_suggestions",
                        lambda job, profile: {"certificates": ["정보처리기사"], "projects": []})
    skip_plan_review_steps(monkeypatch)
    lines = [
        '{"techName": "Docker", "stages": [{"stage": "학습", "todos": ["문서 읽기"]}]}\n',
        '{"techName": "없는기술", "stages": []}\n',  # 목록에 없는 이름은 버림
        '{"techName": "AWS", "stages": [{"stage": "실습", "todos": ["EC2 띄우기", "S3 쓰기"]}]}',
    ]
    monkeypatch.setattr(roadmap, "_stream_content", lambda **k: iter(lines))

    events = list(roadmap._learning_events("u", 10))
    types_ = [e["type"] for e in events]

    assert [e["techName"] for e in events if e["type"] == "tech"] == ["Docker", "AWS"]
    assert types_.index("suggestions") < types_.index("done")
    assert types_[-1] == "done"
    todos = events[-1]["todos"]
    assert [(t["category"], t["content"]) for t in todos] == [
        ("tech", "문서 읽기"), ("tech", "EC2 띄우기"), ("tech", "S3 쓰기"), ("certificate", "정보처리기사"),
    ]
    assert all(isinstance(t["id"], int) for t in todos)  # 저장된 뒤라 완료 체크용 id가 있음


def test_추천학습_스트리밍_합친_기술명도_목록_이름으로(monkeypatch):
    # 모델이 "Linux/UNIX"처럼 합쳐 쓰면 예전엔 조용히 버려졌다(2026-10-25 생성물 점검)
    db = FakeDB({"roadmap": [
        {"tech_id": 1, "techstack": {"name": "Linux"}},
        {"tech_id": 2, "techstack": {"name": "UNIX"}},
    ], "job": {"title": "SE"}})
    monkeypatch.setattr(roadmap, "_db", lambda: db)
    monkeypatch.setattr(roadmap, "_get_or_create_accepted_profile", lambda job_id, job: "")
    skip_plan_review_steps(monkeypatch)
    lines = ['{"techName": "Linux/UNIX", "stages": [{"stage": "학습", "todos": ["권한 설정"]}]}']
    monkeypatch.setattr(roadmap, "_stream_content", lambda **k: iter(lines))

    events = list(roadmap._learning_events("u", 10))

    assert [e["techName"] for e in events if e["type"] == "tech"] == ["Linux"]
    assert [(t["techId"], t["techName"], t["content"]) for t in events[-1]["todos"]] == [(1, "Linux", "권한 설정")]
