"""학습 상세보기 삭제 E2E(2026-11-17, 사용자 "학습 상세보기에서 공부항목들을 임의로 삭제, 캘린더와 체크리스트에서도 빠지게").

화면에서 차시 ×·과목 ×를 눌러 지우고, 실제 DB(할 일·캘린더 일정·공부 계획)와 체크리스트 화면에서 빠졌는지 본다.
캘린더 학습 일정은 learning_todo를 지우면 DB가 같이 지운다(on delete cascade) — 그게 실제로 되는지도 여기서 확인.
준비·실행은 conftest.py(RUN_E2E=1).
"""

import os
from datetime import date

import pytest

from test_flows import _wait_until

pytestmark = pytest.mark.skipif(os.environ.get("RUN_E2E") != "1", reason="RUN_E2E=1일 때만(실제 DB + 브라우저 필요)")

TODAY = date.today().isoformat()


@pytest.fixture
def plans(e2e_env, user):
    """공부 계획 두 개를 Gemini 없이 직접 넣는다.
    - docker: 비교분석 "공부 계획 세우기" 계획(공고·기술 Docker 하나) — 할 일 2개, 오늘 학습 일정 2개
    - mixed: 챗봇 "직무 준비" 계획(여러 과목) — SQLD(자격증) 할 일 1개 + 시험 일정 2개, Git 할 일 1개
    """
    admin = e2e_env["admin"]
    job = admin.table("job").select("id").eq("is_closed", False).order("id").limit(1).execute().data[0]
    docker_plan = user.insert("study_plan", {"user_id": user.id, "goal": "테스트 공고", "job_id": job["id"], "item_name": "Docker"})[0]
    docker_todos = user.insert("learning_todo", [
        {"user_id": user.id, "study_plan_id": docker_plan["id"], "category": "tech", "stage": "학습", "step_order": i + 1,
         "content": text, "is_completed": False}
        for i, text in enumerate(["(1일) 컨테이너 개념 정리하기", "(1일) Dockerfile 직접 써 보기"])
    ])
    user.insert("calendar_event", [
        {"user_id": user.id, "event_date": TODAY, "start_time": f"{19 + i}:00", "title": f"Docker: {t['content'][5:]}",
         "learning_todo_id": t["id"], "study_plan_id": docker_plan["id"]}
        for i, t in enumerate(docker_todos)
    ])

    mixed_plan = user.insert("study_plan", {"user_id": user.id, "goal": "백엔드 개발자"})[0]
    sqld, git = user.insert("learning_todo", [
        {"user_id": user.id, "study_plan_id": mixed_plan["id"], "category": "certificate", "stage": "개념 정리", "step_order": 1,
         "content": "(1일) SQLD 1과목 개념 정리하기", "is_completed": False},
        {"user_id": user.id, "study_plan_id": mixed_plan["id"], "category": "tech", "stage": "학습", "step_order": 2,
         "content": "(1일) Git 브랜치 연습하기", "is_completed": False},
    ])
    user.insert("calendar_event", [
        {"user_id": user.id, "event_date": TODAY, "start_time": "21:00", "title": "SQLD: SQLD 1과목 개념 정리하기",
         "learning_todo_id": sqld["id"], "study_plan_id": mixed_plan["id"]},
        {"user_id": user.id, "event_date": TODAY, "start_time": "22:00", "title": "Git: Git 브랜치 연습하기",
         "learning_todo_id": git["id"], "study_plan_id": mixed_plan["id"]},
        # 시험 일정 — 할 일이 아니라 계획에 직접 붙는다(studySchedule.buildExamEvents와 같은 제목)
        # (한 번에 넣는 행은 칸 이름이 같아야 해서 learning_todo_id도 None으로 적음)
        {"user_id": user.id, "event_date": "2026-12-20", "start_time": "09:00", "title": "✏️ SQLD 시험",
         "learning_todo_id": None, "study_plan_id": mixed_plan["id"]},
        {"user_id": user.id, "event_date": "2027-01-10", "start_time": "09:00", "title": "📢 SQLD 합격 발표",
         "learning_todo_id": None, "study_plan_id": mixed_plan["id"]},
    ])
    return {"docker_plan": docker_plan, "docker_todos": docker_todos, "mixed_plan": mixed_plan, "sqld": sqld, "git": git}


def _go(page, group, item):
    page.mouse.move(900, 450)  # 앞에서 펼친 다른 메뉴 그룹이 닫히게
    page.locator(".menu").get_by_role("button", name=group, exact=True).hover()
    page.locator(".menu").get_by_role("link", name=item, exact=True).click()


def _rows(user, table, query):
    return user.select(table, query)


def test_차시를_지우면_할_일과_캘린더_일정이_빠지고_체크리스트에서도_사라진다(page, user, plans):
    page.on("dialog", lambda d: d.accept())
    first, second = plans["docker_todos"]

    _go(page, "TO-DO LIST", "체크리스트")
    page.get_by_text("컨테이너 개념 정리하기").first.wait_for()  # 지우기 전엔 오늘 할 학습에 있음

    _go(page, "취업 로드맵", "학습 상세보기")
    page.locator(".roadmap-target-row", has_text="Docker").locator(".roadmap-target-body").click()
    page.get_by_role("button", name="1차시 삭제").click()

    assert _wait_until(lambda: not _rows(user, "learning_todo", f"select=id&id=eq.{first['id']}"))
    # 캘린더 학습 일정은 DB cascade로 같이 지워짐, 다른 차시와 그 일정은 그대로
    assert not _rows(user, "calendar_event", f"select=id&learning_todo_id=eq.{first['id']}")
    assert _rows(user, "calendar_event", f"select=id&learning_todo_id=eq.{second['id']}")
    assert _rows(user, "study_plan", f"select=id&id=eq.{plans['docker_plan']['id']}")  # 할 일이 남아 계획은 유지
    # 화면: 남은 차시가 1차시로 번호가 당겨짐
    page.locator(".lesson-syllabus li", has_text="Dockerfile 직접 써 보기").get_by_text("1차시").wait_for()

    _go(page, "TO-DO LIST", "체크리스트")
    page.get_by_text("Dockerfile 직접 써 보기").first.wait_for()
    assert page.get_by_text("컨테이너 개념 정리하기").count() == 0


def test_과목을_통째로_지우면_비는_공부_계획도_지운다(page, user, plans):
    page.on("dialog", lambda d: d.accept())
    _go(page, "취업 로드맵", "학습 상세보기")
    page.get_by_role("button", name="Docker 과목 삭제").click()

    plan_id = plans["docker_plan"]["id"]
    assert _wait_until(lambda: not _rows(user, "study_plan", f"select=id&id=eq.{plan_id}"))
    assert not _rows(user, "learning_todo", f"select=id&study_plan_id=eq.{plan_id}")
    assert not _rows(user, "calendar_event", f"select=id&study_plan_id=eq.{plan_id}")
    assert page.locator(".roadmap-target-row", has_text="Docker").count() == 0
    # 다른 계획은 그대로
    assert _rows(user, "study_plan", f"select=id&id=eq.{plans['mixed_plan']['id']}")


def test_여러_과목이_섞인_계획에서_자격증_과목만_지우면_그_시험_일정만_빠진다(page, user, plans):
    page.on("dialog", lambda d: d.accept())
    _go(page, "취업 로드맵", "학습 상세보기")
    page.get_by_role("button", name="SQLD 과목 삭제").click()

    plan_id = plans["mixed_plan"]["id"]
    assert _wait_until(lambda: not _rows(user, "learning_todo", f"select=id&id=eq.{plans['sqld']['id']}"))
    assert _wait_until(lambda: not _rows(user, "calendar_event", f"select=id&study_plan_id=eq.{plan_id}&title=like.*SQLD*"))
    # 같은 계획의 Git 과목과 그 일정, 계획 자체는 남는다
    assert _rows(user, "study_plan", f"select=id&id=eq.{plan_id}")
    assert _rows(user, "calendar_event", f"select=id&learning_todo_id=eq.{plans['git']['id']}")
    page.locator(".roadmap-target-row", has_text="Git").wait_for()
