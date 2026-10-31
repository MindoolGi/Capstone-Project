"""핵심 화면 흐름 E2E — 진짜 브라우저로 눌러 보고, 화면과 실제 DB 둘 다 확인한다.

최근 버그(목표기업을 지워도 일정이 남음, 사이드바가 새로고침 전까지 안 바뀜, 캘린더 칸이 빽빽함)가 모두
"화면을 눌러 봐야 보이는" 종류라, 그 흐름을 그대로 자동화했다. 준비·실행 방법은 conftest.py.
"""

import os
import time
from datetime import date

import pytest

pytestmark = pytest.mark.skipif(os.environ.get("RUN_E2E") != "1", reason="RUN_E2E=1일 때만(실제 DB + 브라우저 필요)")


def _wait_until(check, timeout=10):
    """화면 동작 뒤 DB가 바뀌는 데 걸리는 짧은 시간을 기다린다."""
    end = time.time() + timeout
    while time.time() < end:
        if check():
            return True
        time.sleep(0.3)
    return False


@pytest.fixture
def target(e2e_env, user):
    """목표기업 하나를 비교분석·추천학습·캘린더 연동을 마친 상태로 만든다(Gemini 없이 결과 행을 직접 넣음).
    오늘 날짜에 같은 과목(Docker) 학습 일정 2개 — 캘린더 칸 표시와 오늘 할 학습에 쓰인다."""
    admin = e2e_env["admin"]
    job = admin.table("job").select("id,title,company(name)").eq("is_closed", False).not_.is_("company_id", "null") \
        .order("id").limit(1).execute().data[0]
    tech = {r["name"]: r["id"] for r in admin.table("techstack").select("id,name").in_("name", ["Docker", "AWS"]).execute().data}
    user.insert("roadmap", [
        {"user_id": user.id, "job_id": job["id"], "tech_id": tech[n], "step_order": i + 1, "is_completed": False}
        for i, n in enumerate(["Docker", "AWS"])
    ])
    todos = user.insert("learning_todo", [
        {"user_id": user.id, "job_id": job["id"], "tech_id": tech["Docker"], "category": "tech", "step_order": i + 1,
         "content": text, "is_completed": False}
        for i, text in enumerate(["(1일) Dockerfile 작성해보기", "(1일) Docker Compose로 DB 띄우기"])
    ])
    today = date.today().isoformat()
    events = user.insert("calendar_event", [
        {"user_id": user.id, "event_date": today, "start_time": "20:00", "end_time": "21:00",
         "title": "Docker: Dockerfile 작성해보기", "learning_todo_id": todos[0]["id"]},
        {"user_id": user.id, "event_date": today, "start_time": "21:00", "end_time": "22:00",
         "title": "Docker: Docker Compose로 DB 띄우기", "learning_todo_id": todos[1]["id"]},
    ])
    label = f"{job['company']['name']} · {job['title']}"
    return {"job": job, "label": label, "todos": todos, "events": events}


def _go(page, group, item):
    """왼쪽 메뉴: 그룹에 마우스를 올려야 하위 항목이 펼쳐진다."""
    page.get_by_role("button", name=group).hover()
    page.get_by_role("link", name=item, exact=True).click()


def _reload_home(page):
    page.reload()
    page.locator(".profile-name", has_text="E2E 사용자").first.wait_for()


def test_로그인하면_메인화면에_내_이름과_빈_상태_안내가_보인다(page):
    assert page.locator(".profile-name").first.inner_text() == "E2E 사용자"
    sidebar = page.locator(".sidebar-block", has_text="🎯 목표 기업").first
    sidebar.get_by_text("아직 설정한 목표 기업이 없어요").wait_for()  # "불러오는 중..."이 끝나길 기다림
    page.locator(".sidebar-block", has_text="📋 오늘 할 학습").get_by_text("오늘은 학습 일정이 없어요").wait_for()


def test_사이드바에서_오늘_할_학습을_체크하면_DB에_저장된다(page, user, target):
    _reload_home(page)  # 로그인 후에 넣은 목표기업·일정을 불러오게
    summary = page.locator(".sidebar-block", has_text="📋 오늘 할 학습").first
    item = summary.locator("label", has_text="Docker: Dockerfile 작성해보기")
    item.wait_for()
    assert "2개 중 0개 완료" in summary.inner_text()

    item.locator("input[type=checkbox]").check()

    assert _wait_until(lambda: user.select("learning_todo", f"id=eq.{target['todos'][0]['id']}")[0]["is_completed"])
    assert "2개 중 1개 완료" in summary.inner_text()


def test_캘린더_칸에는_과목명만_한_번_보이고_아래_목록엔_전체_제목(page, target):
    _reload_home(page)
    _go(page, "TO-DO LIST", "캘린더")
    today_cell = page.locator(".calendar-cell.today")
    today_cell.locator(".calendar-event").first.wait_for()

    chips = today_cell.locator(".calendar-event").all_inner_texts()
    assert chips == ["Docker"]  # 같은 날 같은 과목 2개 → 칩 하나, 대제목만

    detail = page.locator(".calendar-detail").inner_text()
    assert "Docker: Dockerfile 작성해보기" in detail and "Docker: Docker Compose로 DB 띄우기" in detail


def test_목표기업을_삭제하면_새로고침_없이_사이드바와_오늘_할_학습에서_사라지고_DB_일정도_지워진다(page, user, target):
    _reload_home(page)
    sidebar_target = page.locator(".sidebar-block", has_text="🎯 목표 기업").first
    sidebar_target.locator("option", has_text=target["job"]["title"]).wait_for(state="attached")
    page.locator(".sidebar-block", has_text="📋 오늘 할 학습").locator("label", has_text="Dockerfile").wait_for()

    _go(page, "취업 로드맵", "비교분석")
    page.once("dialog", lambda d: d.accept())  # "목표기업을 삭제할까요?" 확인창
    page.get_by_role("button", name=f"{target['label']} 삭제").click()

    # 새로고침 없이 바로 반영(예전엔 F5 전까지 사이드바에 남았다 — 2026-10-25 사용자 보고)
    # (같은 문구가 비교분석 화면 본문에도 있어서 반드시 사이드바 블록 안에서만 찾는다)
    sidebar_target.get_by_text("아직 설정한 목표 기업이 없어요").wait_for()
    page.locator(".sidebar-block", has_text="📋 오늘 할 학습").get_by_text("오늘은 학습 일정이 없어요").wait_for()

    # 실제 DB에서도 할 일과 캘린더 일정이 지워졌는지(예전엔 roadmap만 지워져 일정이 남았다)
    assert user.select("roadmap", f"job_id=eq.{target['job']['id']}") == []
    assert user.select("learning_todo", f"job_id=eq.{target['job']['id']}") == []
    assert all(user.select("calendar_event", f"id=eq.{e['id']}") == [] for e in target["events"])
