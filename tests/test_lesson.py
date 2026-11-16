"""학습 상세보기 "수업 노트"(2026-11-16) 단위테스트 — roadmap.py.

할 일 하나를 열면 그 차시의 수업 노트(학습 목표·진행표·따라 하기·핵심 개념·스스로 점검·프로젝트 설계)를 만들어 learning_todo.guide(31번)에
저장하고, 다음부턴 저장된 걸 쓴다. DB와 Gemini는 전부 가짜.
"""

import json
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

import roadmap


# ---------------------------------------------------------------------------
# 가짜 DB — 테이블별 select 결과를 정해 두고, eq 필터(id·user_id·study_plan_id)를 실제로 적용한다
# ---------------------------------------------------------------------------
class FakeQuery:
    def __init__(self, db, table):
        self.db, self.table, self.op, self.payload, self.columns = db, table, "select", None, ""
        self.eqs = {}

    def select(self, columns="*", **k):
        self.columns = columns
        return self

    def eq(self, col, value):
        self.eqs[col] = value
        return self

    def update(self, payload):
        self.op, self.payload = "update", payload
        return self

    def __getattr__(self, name):  # limit/order/... 체인 유지
        return lambda *a, **k: self

    def execute(self):
        if self.table == "learning_todo" and "guide" in self.columns and self.db.no_guide:
            raise Exception("column learning_todo.guide does not exist (42703)")
        if self.op == "update":
            if self.db.no_guide and "guide" in self.payload:
                raise Exception("Could not find the 'guide' column of 'learning_todo'")
            self.db.updates.append((self.table, self.payload, dict(self.eqs)))
            return SimpleNamespace(data=[])
        rows = [r for r in self.db.data.get(self.table, []) if all(r.get(k, v) == v for k, v in self.eqs.items())]
        return SimpleNamespace(data=rows)


class FakeDB:
    def __init__(self, data, no_guide=False):
        self.data, self.no_guide, self.updates = data, no_guide, []

    def table(self, name):
        return FakeQuery(self, name)


UID = "u1"


def todo(id, step, content, stage="학습", **extra):
    return {
        "id": id, "user_id": UID, "job_id": None, "study_plan_id": 10, "tech_id": 1, "category": "tech", "stage": stage,
        "content": content, "detail": "", "step_order": step, "is_completed": False, "guide": None,
        "techstack": {"name": "AWS"}, "calendar_event": [], **extra,
    }


def plan_db(**kw):
    return FakeDB(
        {
            "learning_todo": [
                todo(1, 1, "(1일) 리전·가용 영역 정리하기"),
                todo(2, 2, "(2일) AWS 핵심 클라우드 개념 및 주요 서비스 구성 파악",
                     calendar_event=[{"event_date": "2026-11-17", "start_time": "20:00:00", "end_time": "22:00:00", "title": "AWS: …"},
                                     {"event_date": "2026-11-18", "start_time": "20:00:00", "end_time": "22:00:00", "title": "AWS: …"}],
                     detail="콘솔에서 서비스 위치를 확인해요"),
                todo(3, 3, "(1일) 방명록 API 뼈대 만들기", stage="미니 프로젝트",
                     guide={"steps": [{"how": "x"}], "project": {"title": "S3 방명록"}}),
                todo(9, 1, "(1일) 남의 할 일", user_id="other"),
            ],
            "study_plan": [{"id": 10, "user_id": UID, "goal": "루모스 · AI/ML 엔지니어", "item_name": "AWS",
                            "overview": "모델 배포에 AWS가 필요해요", "job_id": 7}],
            "job": [{"id": 7, "title": "AI/ML 엔지니어", "description": "회사 소개\n[주요 업무]\n모델 서빙 인프라 운영",
                     "company": {"name": "루모스"}}],
        },
        **kw,
    )


@pytest.fixture
def no_profile(monkeypatch):
    monkeypatch.setattr(roadmap, "_learner_profile", lambda uid: {"owned": [{"name": "Python", "level": "중급"}], "projects": "", "career": "신입(경력 없음)"})


GOOD = {
    "summary": "리전과 IAM을 직접 확인해요",
    "objectives": ["리전과 가용 영역의 차이를 설명할 수 있다", "IAM 사용자를 만들 수 있다"],
    "connection": "모델 서빙 인프라 운영에 쓰여요",
    "timeline": [{"minutes": 120, "activity": "개념 읽기"}, {"minutes": 240, "activity": "따라 하기"}],
    "steps": [{"title": "콘솔 접속", "how": "AWS 콘솔에 로그인해요", "example": "", "verify": "대시보드가 보이면 성공"},
              {"title": "", "how": ""}, "문자열은 버림"],
    "concepts": [{"term": "리전", "explain": "데이터센터 묶음"}, {"explain": "용어 없음"}],
    "selfCheck": [{"question": "리전과 AZ의 차이는?", "hint": "물리적 위치"}],
    "deliverable": "그림 1장",
    "doneWhen": ["그림에 리전 2개 이상"],
    "pitfalls": [{"problem": "루트 계정 사용", "fix": "IAM 사용자로"}],
    "keywords": ["AWS 리전", "IAM 사용자"],
    "project": {"title": "프로젝트 차시가 아니면 버림"},
}


def fake_gemini(monkeypatch, answers):
    calls = []

    def generate(**kwargs):
        calls.append(kwargs)
        answer = answers[min(len(calls), len(answers)) - 1]
        return SimpleNamespace(text=answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False))

    monkeypatch.setattr(roadmap, "_generate_content", generate)
    return calls


# ---------------------------------------------------------------------------
def test_item_name_rule_matches_frontend():
    plan = {"item_name": "Docker"}
    assert roadmap._lesson_item_name({"techstack": {"name": "AWS"}}, plan) == "AWS"
    assert roadmap._lesson_item_name({"techstack": None}, plan) == "Docker"
    assert roadmap._lesson_item_name({"calendar_event": [{"title": "정보처리기사: 1과목 (1/2일차)"}]}) == "정보처리기사"
    assert roadmap._lesson_item_name({"stage": "공통 과제", "category": "project"}) == "공통 과제"
    assert roadmap._lesson_item_name({"category": "certificate"}) == "추천 자격증"


def test_lesson_minutes_from_calendar_or_duration():
    events = [{"start_time": "20:00:00", "end_time": "22:00:00"}, {"start_time": "09:00", "end_time": "10:30"}]
    assert roadmap._lesson_minutes({"calendar_event": events}) == 210
    assert roadmap._lesson_minutes({"content": "(3일) 실습", "calendar_event": []}) == 360  # 3일 × 2시간


def test_scale_timeline_fits_planned_minutes():
    timeline = [{"minutes": 60, "activity": "a"}, {"minutes": 240, "activity": "b"}]
    scaled = roadmap._scale_timeline(timeline, 120)
    assert [t["minutes"] for t in scaled] == [20, 100]
    assert roadmap._scale_timeline(timeline, 300) == timeline  # 이미 맞으면 그대로


def test_context_prompt_has_syllabus_neighbors_job_and_learner(monkeypatch, no_profile):
    db = plan_db()
    monkeypatch.setattr(roadmap, "_db", lambda: db)
    ctx = roadmap._lesson_context(UID, 2)
    assert ctx["item"] == "AWS" and ctx["index"] == 1 and ctx["minutes"] == 240
    assert [c["id"] for c in ctx["course"]] == [1, 2, 3]  # 남의 할 일(9)은 안 섞임
    prompt = roadmap._lesson_prompt(ctx)
    assert "2차시 [학습] AWS 핵심 클라우드 개념 및 주요 서비스 구성 파악  ← 이번 차시" in prompt
    assert "[앞 차시] 리전·가용 영역 정리하기" in prompt and "[다음 차시] 방명록 API 뼈대 만들기" in prompt
    assert "(2일)" not in prompt  # 기간 표시는 떼고 넘긴다
    assert "모델 서빙 인프라 운영" in prompt and "회사 소개" not in prompt  # 공고는 [주요 업무]부터
    assert "모델 배포에 AWS가 필요해요" in prompt and "콘솔에서 서비스 위치를 확인해요" in prompt
    assert "Python(중급)" in prompt
    assert "[프로젝트 차시]" not in prompt


def test_project_lesson_continues_existing_project(monkeypatch, no_profile):
    db = plan_db()
    db.data["learning_todo"].append(todo(4, 4, "(1일) 방명록 저장 기능 붙이기", stage="미니 프로젝트"))
    monkeypatch.setattr(roadmap, "_db", lambda: db)
    ctx = roadmap._lesson_context(UID, 4)
    assert ctx["is_project"] and ctx["project"] == {"title": "S3 방명록"}
    prompt = roadmap._lesson_prompt(ctx)
    assert "[프로젝트 차시] 예" in prompt and "S3 방명록" in prompt


def test_other_users_todo_is_404(monkeypatch, no_profile):
    monkeypatch.setattr(roadmap, "_db", lambda: plan_db())
    fake_gemini(monkeypatch, [GOOD])
    with pytest.raises(HTTPException) as e:
        roadmap.generate_lesson(UID, 9)
    assert e.value.status_code == 404


def test_generate_cleans_saves_and_attaches_verified_link(monkeypatch, no_profile):
    db = plan_db()
    monkeypatch.setattr(roadmap, "_db", lambda: db)
    calls = fake_gemini(monkeypatch, [GOOD])
    result = roadmap.generate_lesson(UID, 2)
    guide = result["guide"]
    assert result["cached"] is False and result["saved"] is True and len(calls) == 1
    assert [s["how"] for s in guide["steps"]] == ["AWS 콘솔에 로그인해요"]  # 빈 단계·문자열 버림
    assert [c["term"] for c in guide["concepts"]] == ["리전"]
    assert guide["project"] is None  # 프로젝트 차시가 아니면 버림
    assert guide["resource"] == roadmap.LEARNING_RESOURCES["AWS"]
    assert sum(t["minutes"] for t in guide["timeline"]) == 240  # 360분 진행표 → 이번 차시 240분에 맞춤
    table, payload, eqs = db.updates[-1]
    assert table == "learning_todo" and payload["guide"] == guide and eqs == {"id": 2, "user_id": UID}


def test_saved_guide_is_reused_unless_force(monkeypatch, no_profile):
    db = plan_db()
    monkeypatch.setattr(roadmap, "_db", lambda: db)
    calls = fake_gemini(monkeypatch, [GOOD])
    cached = roadmap.generate_lesson(UID, 3)
    assert cached["cached"] is True and cached["guide"]["project"] == {"title": "S3 방명록"} and calls == []
    fresh = roadmap.generate_lesson(UID, 3, force=True)
    assert fresh["cached"] is False and len(calls) == 1
    # 프로젝트 차시는 project를 살린다(모델 답의 이름 그대로)
    assert fresh["guide"]["project"]["title"] == "프로젝트 차시가 아니면 버림"


def test_bad_json_retries_once_then_fails(monkeypatch, no_profile):
    monkeypatch.setattr(roadmap, "_db", lambda: plan_db())
    calls = fake_gemini(monkeypatch, ["이건 JSON 아님", GOOD])
    assert roadmap.generate_lesson(UID, 2)["guide"]["steps"]
    assert len(calls) == 2

    calls = fake_gemini(monkeypatch, [{"summary": "단계 없음"}])
    with pytest.raises(ValueError):
        roadmap.generate_lesson(UID, 2)
    assert len(calls) == 2


def test_missing_guide_column_still_returns_note(monkeypatch, no_profile):
    db = plan_db(no_guide=True)
    monkeypatch.setattr(roadmap, "_db", lambda: db)
    calls = fake_gemini(monkeypatch, [GOOD])
    result = roadmap.generate_lesson(UID, 3)  # 저장된 노트를 못 읽으니 새로 만든다
    assert result["saved"] is False and result["cached"] is False and len(calls) == 1
    assert db.updates == []


def test_lesson_prompt_and_model_config(monkeypatch, no_profile):
    monkeypatch.setattr(roadmap, "_db", lambda: plan_db())
    calls = fake_gemini(monkeypatch, [GOOD])
    roadmap.generate_lesson(UID, 2)
    config = calls[0]["config"]
    assert config.system_instruction == roadmap.LESSON_SYSTEM_PROMPT
    assert config.response_mime_type == "application/json"


def test_endpoint_maps_errors(monkeypatch):
    monkeypatch.setattr(roadmap, "_verify_user", lambda auth: UID)

    def boom(uid, todo_id, force):
        raise RuntimeError("gemini down")

    monkeypatch.setattr(roadmap, "generate_lesson", boom)
    with pytest.raises(HTTPException) as e:
        roadmap.lesson_endpoint(roadmap.LessonRequest(todoId=2), "Bearer t")
    assert e.value.status_code == 502

    monkeypatch.setattr(roadmap, "generate_lesson", lambda uid, todo_id, force: {"guide": {"steps": []}, "cached": True, "saved": True})
    assert roadmap.lesson_endpoint(roadmap.LessonRequest(todoId=2, force=True), "Bearer t")["cached"] is True


def test_external_urls_are_removed_but_localhost_kept(monkeypatch, no_profile):
    monkeypatch.setattr(roadmap, "_db", lambda: plan_db())
    answer = {**GOOD, "steps": [{"title": "비용", "how": "요금 계산기(https://calculator.aws/)로 확인해요",
                                  "example": "curl http://localhost:8000/health", "verify": "ok"}]}
    fake_gemini(monkeypatch, [answer])
    step = roadmap.generate_lesson(UID, 2)["guide"]["steps"][0]
    assert "calculator.aws" not in step["how"] and "요금 계산기" in step["how"]
    assert step["example"] == "curl http://localhost:8000/health"
