"""core.py(일반 API 13개) 통합테스트 — 실제 Supabase에서 저장·조회·삭제가 되고, 남의 데이터는 못 건드리는지.

준비·정리는 conftest.py(임시 계정 A·B). 실행 방법도 거기 적혀 있다.
"""

import os
from datetime import date, timedelta

import pytest

pytestmark = pytest.mark.skipif(os.environ.get("RUN_INTEGRATION") != "1", reason="RUN_INTEGRATION=1일 때만(실제 DB 필요)")

PNG_1PX = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c636000000200"
    "0154a24f5d0000000049454e44ae426082"
)


@pytest.fixture(scope="module")
def job_id(client, users):
    a, _ = users
    items = client.get("/api/core/jobs?keyword=백엔드&size=1", headers=a.headers).json()["items"]
    assert items, "검색 결과가 없음 — 공고 데이터 확인 필요"
    return items[0]["id"]


@pytest.fixture(scope="module")
def tech_ids(admin):
    rows = admin.table("techstack").select("id,name").in_("name", ["Docker", "AWS"]).execute().data
    by_name = {r["name"]: r["id"] for r in rows}
    assert {"Docker", "AWS"} <= set(by_name), "기술 사전에 Docker/AWS가 없음"
    return by_name


@pytest.fixture(scope="module")
def resume_id(users):
    a, _ = users
    # 이력서 생성은 화면(ResumeList.jsx)이 Supabase를 직접 부르는 기능이라 같은 방식(사용자 토큰)으로 만든다
    return a.insert("resume", {"user_id": a.id, "title": "통합테스트 이력서", "is_default": True})[0]["id"]


# ---------------------------------------------------------------------------
# 인증
# ---------------------------------------------------------------------------
def test_토큰이_가짜면_401(client):
    assert client.get("/api/core/user/me", headers={"Authorization": "Bearer not-a-real-token"}).status_code == 401


# ---------------------------------------------------------------------------
# User API
# ---------------------------------------------------------------------------
def test_회원가입하면_프로필이_자동으로_생기고_이름을_바꿀_수_있다(client, users):
    a, _ = users
    me = client.get("/api/core/user/me", headers=a.headers).json()
    assert me["id"] == a.id and me["email"] == a.email  # auth.users → public.user 트리거

    assert client.patch("/api/core/user/name", headers=a.headers, json={"name": "통합테스트"}).json()["name"] == "통합테스트"
    assert client.get("/api/core/user/me", headers=a.headers).json()["name"] == "통합테스트"
    assert client.patch("/api/core/user/name", headers=a.headers, json={"name": "  "}).status_code == 400


def test_프로필_사진_업로드(client, users):
    a, _ = users
    res = client.put("/api/core/user/profile-image", headers={**a.headers, "Content-Type": "image/png"}, content=PNG_1PX)
    url = res.json()["avatar_url"]
    assert f"{a.id}/avatar" in url
    import httpx

    assert httpx.get(url).status_code == 200  # Storage에 실제로 올라가서 공개 URL로 열림


# ---------------------------------------------------------------------------
# Resume API — 이력서 저장이 마스터 풀(경력 수정)과 사이드바 요약에 반영되는지
# ---------------------------------------------------------------------------
RESUME_BODY = {
    "personal": {"name": "통합테스트"},
    "education": [],
    "career": [{"period": "2024.01", "periodSub": "2025.12", "title": "테스트 회사", "note": "백엔드"}],
    "project": [{"period": "2025-03", "periodSub": "2026-10", "title": "Future Drive", "note": "취업 역량 분석 서비스"}],
    "license": [{"period": "2026", "periodSub": "한국산업인력공단", "title": "정보처리기사", "note": ""}],
    "skills": [{"period": "Java"}, {"period": "Python"}],
}


def test_이력서_저장하고_다시_읽기(client, users, resume_id):
    a, _ = users
    saved = client.put(f"/api/core/resume/{resume_id}", headers=a.headers, json=RESUME_BODY).json()
    assert [s["period"] for s in saved["skills"]] == ["Java", "Python"]
    assert [p["title"] for p in saved["project"]] == ["Future Drive"]
    assert [c["title"] for c in saved["license"]] == ["정보처리기사"]

    assert client.get(f"/api/core/resume/{resume_id}", headers=a.headers).json() == saved
    assert [r["id"] for r in client.get("/api/core/resume", headers=a.headers).json()] == [resume_id]


def test_이력서에_넣은_스펙이_사이드바_요약에도_보인다(client, users, resume_id):
    a, _ = users
    client.put(f"/api/core/resume/{resume_id}", headers=a.headers, json=RESUME_BODY)
    summary = client.get("/api/core/user/summary", headers=a.headers).json()
    assert sorted(summary["skills"]) == ["Java", "Python"]
    assert [p["title"] for p in summary["projects"]] == ["Future Drive"]
    assert [c["name"] for c in summary["certs"]] == ["정보처리기사"]
    assert summary["career"][0]["title"] == "테스트 회사"


def test_같은_내용으로_다시_저장해도_중복이_안_생긴다(client, users, resume_id):
    a, _ = users
    client.put(f"/api/core/resume/{resume_id}", headers=a.headers, json=RESUME_BODY)
    client.put(f"/api/core/resume/{resume_id}", headers=a.headers, json=RESUME_BODY)
    assert len(a.select("usertech", f"user_id=eq.{a.id}")) == 2
    assert len(a.select("resume_usertech", f"resume_id=eq.{resume_id}")) == 2


# ---------------------------------------------------------------------------
# Job API — 실제 공고 12,000여 건에서 검색
# ---------------------------------------------------------------------------
def test_공고_검색과_상세(client, users, job_id):
    a, _ = users
    body = client.get("/api/core/jobs?keyword=백엔드&size=5", headers=a.headers).json()
    assert body["total"] > 0 and 0 < len(body["items"]) <= 5
    detail = client.get(f"/api/core/jobs/{job_id}", headers=a.headers).json()
    assert detail["id"] == job_id and detail["description"]


def test_연봉_조건을_걸어도_연봉_비공개_공고는_빠지지_않는다(client, users):
    a, _ = users
    items = client.get("/api/core/jobs?salary=100000000&size=20", headers=a.headers).json()["items"]
    assert items and all(i["salary"] is None or i["salary"] >= 100000000 for i in items)
    assert any(i["salary"] is None for i in items)  # 대부분이 비공개(NULL)라 이걸 거르면 결과가 거의 사라짐


# ---------------------------------------------------------------------------
# Roadmap API — 목표기업 체크리스트, 완료 체크, 삭제(추천학습 할 일·캘린더 일정까지)
# ---------------------------------------------------------------------------
def _make_target(user, job_id, tech_ids):
    """비교분석·추천학습·캘린더 연동이 만들어 두는 행들을 그대로 넣는다(Gemini 없이)."""
    steps = user.insert("roadmap", [
        {"user_id": user.id, "job_id": job_id, "tech_id": tid, "step_order": i + 1, "is_completed": False}
        for i, tid in enumerate(tech_ids.values())
    ])
    todo = user.insert("learning_todo", {
        "user_id": user.id, "job_id": job_id, "tech_id": tech_ids["Docker"], "category": "tech",
        "content": "(2일) Dockerfile 작성해보기", "step_order": 1, "is_completed": False,
    })[0]
    day = (date.today() + timedelta(days=1)).isoformat()
    event = user.insert("calendar_event", {
        "user_id": user.id, "event_date": day, "start_time": "20:00", "end_time": "22:00",
        "title": "Docker: Dockerfile 작성해보기 (1/2일차)", "learning_todo_id": todo["id"],
    })[0]
    return steps, todo, event


def test_목표기업_체크리스트_조회와_완료_체크(client, users, job_id, tech_ids):
    a, _ = users
    steps, _, _ = _make_target(a, job_id, tech_ids)

    listed = client.get(f"/api/core/roadmap/{job_id}", headers=a.headers).json()
    assert sorted(s["techstack"]["name"] for s in listed) == ["AWS", "Docker"]

    done = client.patch(f"/api/core/roadmap/{steps[0]['id']}/complete", headers=a.headers, json={"completed": True}).json()
    assert done["is_completed"] is True
    target = next(t for t in client.get("/api/core/roadmap/jobs", headers=a.headers).json() if t["jobId"] == job_id)
    assert (target["total"], target["completed"]) == (2, 1)  # 화면의 "N/M 완료"는 실제 집계값


def test_목표기업을_지우면_추천학습_할_일과_캘린더_학습_일정도_지워진다(client, users, job_id, tech_ids):
    # 2026-10-25 사용자 보고 버그의 회귀 테스트: 예전엔 체크리스트만 지워지고 할 일·일정이 남았다
    a, _ = users
    _, todo, event = _make_target(a, job_id, tech_ids)
    my_event = a.insert("calendar_event", {  # 직접 넣은 일반 일정은 남아야 함
        "user_id": a.id, "event_date": date.today().isoformat(), "start_time": "10:00", "title": "면접",
    })[0]

    assert client.delete(f"/api/core/roadmap/{job_id}", headers=a.headers).status_code == 200

    assert client.get(f"/api/core/roadmap/{job_id}", headers=a.headers).json() == []
    assert all(t["jobId"] != job_id for t in client.get("/api/core/roadmap/jobs", headers=a.headers).json())
    assert a.select("learning_todo", f"id=eq.{todo['id']}") == []
    assert a.select("calendar_event", f"id=eq.{event['id']}") == []  # learning_todo_id on delete cascade
    assert a.select("calendar_event", f"id=eq.{my_event['id']}") != []


# ---------------------------------------------------------------------------
# 권한(RLS) — B가 A의 데이터를 읽거나 바꾸거나 지울 수 없어야 한다
# ---------------------------------------------------------------------------
def test_남의_목표기업은_안_보이고_체크도_삭제도_안_된다(client, users, job_id, tech_ids):
    a, b = users
    steps, todo, event = _make_target(a, job_id, tech_ids)

    assert client.get(f"/api/core/roadmap/{job_id}", headers=b.headers).json() == []
    assert client.get("/api/core/roadmap/jobs", headers=b.headers).json() == []

    assert client.patch(f"/api/core/roadmap/{steps[0]['id']}/complete", headers=b.headers, json={"completed": True}).json() == {}
    client.delete(f"/api/core/roadmap/{job_id}", headers=b.headers)

    mine = client.get(f"/api/core/roadmap/{job_id}", headers=a.headers).json()
    assert len(mine) == 2 and not any(s["is_completed"] for s in mine)  # B의 체크·삭제가 안 먹힘
    assert a.select("learning_todo", f"id=eq.{todo['id']}") != []
    assert a.select("calendar_event", f"id=eq.{event['id']}") != []
    client.delete(f"/api/core/roadmap/{job_id}", headers=a.headers)  # 정리


def test_남의_학습_할_일과_일정은_직접_조회해도_안_보인다(users, job_id, tech_ids, client):
    a, b = users
    _, todo, event = _make_target(a, job_id, tech_ids)
    assert b.select("learning_todo", f"id=eq.{todo['id']}") == []
    assert b.select("calendar_event", f"id=eq.{event['id']}") == []
    assert b.select("roadmap", f"user_id=eq.{a.id}") == []
    client.delete(f"/api/core/roadmap/{job_id}", headers=a.headers)


def test_남의_이력서는_읽을_수도_고칠_수도_없다(client, users, resume_id, admin):
    a, b = users
    client.put(f"/api/core/resume/{resume_id}", headers=a.headers, json=RESUME_BODY)
    before = client.get(f"/api/core/resume/{resume_id}", headers=a.headers).json()

    assert client.get(f"/api/core/resume/{resume_id}", headers=b.headers).json() == {}
    hijack = {**RESUME_BODY, "career": [], "skills": [{"period": "Kotlin"}], "project": [{"title": "B의 프로젝트"}]}
    client.put(f"/api/core/resume/{resume_id}", headers=b.headers, json=hijack)

    assert client.get(f"/api/core/resume/{resume_id}", headers=a.headers).json() == before
    # A 화면에 안 보이는 것만으로는 부족하다 — RLS가 "행 주인 = 나"만 보면, B 소유 행이 A의 이력서를 가리키는 채로
    # 저장되고 A에게만 안 보일 수 있다. 관리자 권한으로 DB를 직접 봐서 그런 행이 아예 없는지 확인.
    for table in ("resume_project", "resume_usertech", "resume_usercertificate"):
        foreign = admin.table(table).select("user_id").eq("resume_id", resume_id).neq("user_id", a.id).execute().data
        assert foreign == [], f"{table}에 B가 A의 이력서로 연결한 행이 {len(foreign)}개 저장됨"


def test_남의_이력서에_직접_연결해_넣는_것도_DB가_막는다(users, resume_id, tech_ids):
    # 이력서 화면(Resume.jsx)은 core.py를 안 거치고 Supabase에 직접 넣기도 해서, API 확인만으론 부족하고 DB 정책(24번)이
    # 막아야 한다. 막지 않으면 (resume_id, techstack_id)가 기본키라 B가 먼저 넣은 행 때문에 A가 그 기술을 자기 이력서에
    # 못 넣게 되는 문제까지 생긴다.
    import httpx

    a, b = users
    with pytest.raises(httpx.HTTPStatusError):
        b.insert("resume_usertech", {"resume_id": resume_id, "techstack_id": tech_ids["AWS"], "user_id": b.id})


def test_남의_프로필은_안_보인다(users):
    a, b = users
    assert b.select("user", f"id=eq.{a.id}") == []
