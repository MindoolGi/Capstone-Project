"""공부 계획(docs/supabase_schema.sql 27·29번) 통합테스트 — 실제 Supabase, Gemini만 가짜.

비교분석의 "공부 계획 세우기"(공고·기술 하나 단위 계획)가 실제 DB에 저장되고, 화면(jobStudyPlans.js)과 같은 조회로
계획 설명·할 일 설명·캘린더 날짜까지 읽히는지, 같은 기술로 다시 세우면 교체되는지, 남의 계획엔 못 붙는지, 목표기업을
지우면 계획·할 일·일정이 같이 지워지는지 확인한다(2026-11-05, 29번 실제 DB 적용 확인용으로 추가).
준비·정리·실행 방법은 conftest.py.
"""

import json
import os
from datetime import date, timedelta
from types import SimpleNamespace

import httpx
import pytest

pytestmark = pytest.mark.skipif(os.environ.get("RUN_INTEGRATION") != "1", reason="RUN_INTEGRATION=1일 때만(실제 DB 필요)")

import chat  # noqa: E402  (tests/conftest.py가 frontend/api를 import 경로에 넣어둠)

# 화면(frontend/src/jobStudyPlans.js PLAN_COLUMNS)과 같은 조회
PLAN_COLUMNS = (
    "id,goal,item_name,overview,weekdays,created_at,"
    "learning_todo(id,stage,content,detail,step_order,is_completed,calendar_event(event_date,start_time,end_time))"
)


@pytest.fixture(scope="module")
def job_id(client, users):
    a, _ = users
    items = client.get("/api/core/jobs?keyword=백엔드&size=1", headers=a.headers).json()["items"]
    assert items, "검색 결과가 없음 — 공고 데이터 확인 필요"
    return items[0]["id"]


def _fake_plan(overview):
    return json.dumps(
        [
            {
                "name": "Docker",
                "overview": overview,
                "stages": [
                    {"stage": "학습", "todos": [{"todo": "(2일) 컨테이너 개념 정리하기", "detail": "이미지와 컨테이너 차이를 정리한다"}]},
                    {"stage": "실습", "todos": [{"todo": "(3일) Dockerfile로 API 서버 띄우기", "detail": "FastAPI 앱을 컨테이너로 실행한다"}]},
                ],
            }
        ],
        ensure_ascii=False,
    )


def _create(monkeypatch, uid, job, overview):
    monkeypatch.setattr(chat, "_generate_content", lambda **_kw: SimpleNamespace(text=_fake_plan(overview)))
    return chat.create_study_plan(uid, job["label"], [{"kind": "tech", "name": "Docker"}], [1, 3, 5], True, "20:00", "22:00", job)


def test_29번_칸이_실제_DB에_있다(admin):
    # 칸이 없으면 PostgREST가 400(42703)을 낸다
    admin.table("study_plan").select("job_id,item_name,overview").limit(1).execute()
    admin.table("learning_todo").select("detail,study_plan_id").limit(1).execute()
    admin.table("calendar_event").select("study_plan_id").limit(1).execute()


def test_공부_계획_저장하고_화면처럼_다시_읽기(monkeypatch, users, job_id):
    a, _ = users
    job = chat.job_plan_context(job_id)
    assert job and job["context"], "공고 정보(업무·자격 발췌)를 못 만듦"

    result = _create(monkeypatch, a.id, job, "공고 업무에 맞춘 첫 계획")
    assert len(result["todos"]) == 2 and result["overviews"]["Docker"] == "공고 업무에 맞춘 첫 계획"

    # 프론트(studySchedule.js)가 하듯 할 일 날짜를 캘린더에 넣는다 — 사용자 토큰으로
    day = (date.today() + timedelta(days=1)).isoformat()
    a.insert("calendar_event", {
        "user_id": a.id, "event_date": day, "start_time": "20:00", "end_time": "22:00", "title": "Docker: 학습",
        "learning_todo_id": result["todos"][0]["id"], "study_plan_id": result["planId"],
    })

    plans = a.select("study_plan", f"select={PLAN_COLUMNS}&user_id=eq.{a.id}&job_id=eq.{job_id}")
    assert len(plans) == 1
    plan = plans[0]
    assert plan["item_name"] == "Docker" and plan["overview"] == "공고 업무에 맞춘 첫 계획" and plan["weekdays"] == [1, 3, 5]
    todos = sorted(plan["learning_todo"], key=lambda t: t["step_order"])
    assert [t["detail"] for t in todos] == ["이미지와 컨테이너 차이를 정리한다", "FastAPI 앱을 컨테이너로 실행한다"]
    assert todos[0]["calendar_event"][0]["event_date"] == day


def test_같은_기술로_다시_세우면_예전_계획이_교체된다(monkeypatch, users, job_id):
    a, _ = users
    old = a.select("study_plan", f"select=id&user_id=eq.{a.id}&job_id=eq.{job_id}")
    _create(monkeypatch, a.id, chat.job_plan_context(job_id), "다시 세운 계획")

    plans = a.select("study_plan", f"select=id,overview&user_id=eq.{a.id}&job_id=eq.{job_id}")
    assert [p["overview"] for p in plans] == ["다시 세운 계획"]
    assert plans[0]["id"] not in {p["id"] for p in old}
    # 예전 계획의 할 일·캘린더 일정은 cascade로 지워짐
    for p in old:
        assert a.select("learning_todo", f"study_plan_id=eq.{p['id']}") == []
        assert a.select("calendar_event", f"study_plan_id=eq.{p['id']}") == []


def test_남의_계획은_안_보이고_할_일이나_일정을_붙일_수도_없다(users, job_id):
    a, b = users
    plan = a.select("study_plan", f"select=id,learning_todo(id)&user_id=eq.{a.id}&job_id=eq.{job_id}")[0]
    assert b.select("study_plan", f"id=eq.{plan['id']}") == []
    with pytest.raises(httpx.HTTPStatusError):  # 27번 ④ 정책
        b.insert("learning_todo", {"user_id": b.id, "study_plan_id": plan["id"], "content": "끼워 넣기", "category": "tech"})
    with pytest.raises(httpx.HTTPStatusError):
        b.insert("calendar_event", {
            "user_id": b.id, "event_date": date.today().isoformat(), "start_time": "09:00", "title": "끼워 넣기",
            "learning_todo_id": plan["learning_todo"][0]["id"],
        })


def test_목표기업을_지우면_그_공고의_계획만_같이_지워진다(client, users, job_id):
    a, _ = users
    # 챗봇 "직무 준비"로 만든 공고 없는 계획은 남아야 한다
    other = a.insert("study_plan", {"user_id": a.id, "goal": "백엔드 개발자"})[0]
    plan = a.select("study_plan", f"select=id&user_id=eq.{a.id}&job_id=eq.{job_id}")[0]

    assert client.delete(f"/api/core/roadmap/{job_id}", headers=a.headers).status_code == 200

    assert a.select("study_plan", f"user_id=eq.{a.id}&job_id=eq.{job_id}") == []
    assert a.select("learning_todo", f"study_plan_id=eq.{plan['id']}") == []
    assert a.select("calendar_event", f"study_plan_id=eq.{plan['id']}") == []
    assert a.select("study_plan", f"id=eq.{other['id']}") != []
