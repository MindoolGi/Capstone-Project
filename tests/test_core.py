"""core.py(일반 API 13개) 단위테스트 — DB 없이 검사할 수 있는 규칙들.

실제 DB를 쓰는 통합테스트(임시 계정으로 13개 API 호출)는 따로 한다. 여기선 Supabase 호출을
가짜 객체로 바꿔서 "요청을 어떻게 만들고, 응답을 어떻게 가공하는지"만 본다.
"""

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

import core


# ---------------------------------------------------------------------------
# 입력 정리 규칙
# ---------------------------------------------------------------------------
def test_sanitize_검색문법을_깨는_문자_제거():
    # PostgREST or()/and() 안에 들어가면 "failed to parse logic tree" 에러가 나는 문자들
    assert core._sanitize("Java(Spring), 100%*") == "JavaSpring 100"


def test_quote_for_in_쉼표가_있는_이름도_한_값으로():
    # "C, C++" 같은 이름을 in.() 필터에 그대로 넣으면 두 값으로 쪼개진다 → 큰따옴표로 감싸서 인코딩
    assert core._quote_for_in("C, C++") == "%22C%2C%20C%2B%2B%22"


def test_blank_to_none():
    assert core._blank_to_none("  ") is None
    assert core._blank_to_none(None) is None
    assert core._blank_to_none("1급") == "1급"


def test_entry_빈값은_빈문자열로():
    assert core._entry(None, "B", None, 0) == {"period": "", "periodSub": "B", "title": "", "note": 0}


def test_dedupe_같은_항목은_하나만_빈_항목은_제거():
    # 같은 기술이 두 번 들어오면 upsert가 같은 행을 두 번 건드려 Postgres가 통째로 에러를 냄
    items = [core.Entry(period="Java"), core.Entry(period=" Java "), core.Entry(period=""), core.Entry(period="Python")]
    result = core._dedupe(items, lambda e: core._s(e.period).strip())
    assert [e.period for e in result] == ["Java", "Python"]


def test_first():
    assert core._first([]) == {}
    assert core._first([{"id": 1}, {"id": 2}]) == {"id": 1}


# ---------------------------------------------------------------------------
# 가짜 DB로 엔드포인트 로직 검사
# ---------------------------------------------------------------------------
class FakeDB:
    def __init__(self, responses):
        self.responses = responses  # {경로 앞부분: 돌려줄 값}
        self.requests = []

    def _lookup(self, path):
        self.requests.append(path)
        for prefix, value in self.responses.items():
            if path.startswith(prefix):
                return value
        return []

    def get(self, path):
        return self._lookup(path)

    def get_paged(self, path):
        rows = self._lookup(path)
        return rows, len(rows)

    def delete(self, path):
        self.requests.append(("DELETE", path))


@pytest.fixture
def client():
    return TestClient(core.app)


def _login_as(monkeypatch, db, uid="user-1"):
    monkeypatch.setattr(core, "_auth", lambda authorization: (uid, db))


def test_로그인_토큰이_없으면_401(client):
    assert client.get("/api/core/user/me").status_code == 401
    assert client.get("/api/core/user/me", headers={"Authorization": "Basic abc"}).status_code == 401


def test_roadmap_jobs_공고별로_완료_전체_개수_집계(monkeypatch, client):
    rows = [
        {"job_id": 20, "is_completed": True, "job": {"title": "백엔드", "company": {"name": "A사"}}},
        {"job_id": 20, "is_completed": False, "job": {"title": "백엔드", "company": {"name": "A사"}}},
        {"job_id": 10, "is_completed": True, "job": {"title": "데이터", "company": None}},
        {"job_id": 20, "is_completed": None, "job": {"title": "백엔드", "company": {"name": "A사"}}},
    ]
    _login_as(monkeypatch, FakeDB({"/roadmap?": rows}))

    body = client.get("/api/core/roadmap/jobs", headers={"Authorization": "Bearer x"}).json()
    assert body == [
        {"jobId": 20, "title": "백엔드", "companyName": "A사", "total": 3, "completed": 1},
        {"jobId": 10, "title": "데이터", "companyName": None, "total": 1, "completed": 1},
    ]


def test_user_summary_사이드바_요약_가공(monkeypatch, client):
    db = FakeDB(
        {
            "/usertech?": [{"techstack": {"name": "Java"}}, {"techstack": None}],
            "/project?": [{"title": "P1"}],
            "/usercertificate?": [{"grade": "1급", "certificate": {"name": "정보처리기사"}}, {"certificate": None}],
            "/resume?": [{"parsed_data": {"career": [{"title": "회사"}]}}],
        }
    )
    _login_as(monkeypatch, db)

    body = client.get("/api/core/user/summary", headers={"Authorization": "Bearer x"}).json()
    assert body == {
        "skills": ["Java"],
        "projects": [{"title": "P1"}],
        "certs": [{"name": "정보처리기사", "grade": "1급"}],
        "career": [{"title": "회사"}],
    }


def test_user_summary_이력서가_없으면_커리어는_빈목록(monkeypatch, client):
    _login_as(monkeypatch, FakeDB({}))
    assert client.get("/api/core/user/summary", headers={"Authorization": "Bearer x"}).json()["career"] == []


def test_user_name_빈_이름은_거부(monkeypatch, client):
    _login_as(monkeypatch, FakeDB({}))
    res = client.patch("/api/core/user/name", headers={"Authorization": "Bearer x"}, json={"name": "   "})
    assert res.status_code == 400


def test_jobs_연봉_필터는_비공개_공고를_빼지않음(monkeypatch, client):
    # 대부분 공고가 연봉 비공개(NULL)라 "salary >= N"만 걸면 다 사라진다 (CLAUDE.md 6번)
    db = FakeDB({})
    _login_as(monkeypatch, db)
    client.get("/api/core/jobs?salary=4000", headers={"Authorization": "Bearer x"})
    assert "or=(salary.is.null,salary.gte.4000)" in db.requests[-1]


def test_jobs_검색어는_제목과_회사명_둘다(monkeypatch, client):
    db = FakeDB({"/company?": [{"id": 7}, {"id": 9}]})
    _login_as(monkeypatch, db)
    client.get("/api/core/jobs?keyword=백엔드", headers={"Authorization": "Bearer x"})
    job_query = db.requests[-1]
    assert "title.ilike.*%EB%B0%B1%EC%97%94%EB%93%9C*" in job_query
    assert "company_id.in.(7,9)" in job_query


def test_jobs_연봉과_검색어를_같이_쓰면_and로_묶음(monkeypatch, client):
    db = FakeDB({})
    _login_as(monkeypatch, db)
    client.get("/api/core/jobs?salary=4000&keyword=AI", headers={"Authorization": "Bearer x"})
    assert "&and=(or(salary.is.null,salary.gte.4000),or(title.ilike.*AI*))" in db.requests[-1]


def test_auth_검증은_supabase_응답이_200이고_id가_있을때만(monkeypatch):
    class FakeResponse:
        def __init__(self, status, body):
            self.status_code, self._body = status, body

        def json(self):
            return self._body

    monkeypatch.setattr(core, "_supabase_url", lambda: "https://example.supabase.co")
    monkeypatch.setattr(core, "_anon_key", lambda: "anon")

    monkeypatch.setattr(core._http, "get", lambda *a, **k: FakeResponse(401, {}))
    with pytest.raises(HTTPException) as e:
        core._auth("Bearer 만료된토큰")
    assert e.value.status_code == 401

    monkeypatch.setattr(core._http, "get", lambda *a, **k: FakeResponse(200, {"id": "uid-1"}))
    uid, db = core._auth("Bearer 정상토큰")
    assert uid == "uid-1" and db.token == "정상토큰"


def test_목표기업_삭제는_추천학습_할_일과_분석_코멘트까지_지운다(monkeypatch, client):
    # 예전엔 roadmap만 지워서 할 일과(cascade로 딸린) 캘린더 학습 일정이 남았다(2026-10-25 사용자 보고).
    # 분석 코멘트(roadmap_summary)도 남아 있었다(2026-11-02 시스템 테스트로 발견).
    db = FakeDB({})
    _login_as(monkeypatch, db, uid="user-1")

    assert client.delete("/api/core/roadmap/20", headers={"Authorization": "Bearer x"}).status_code == 200
    assert db.requests == [
        ("DELETE", "/learning_todo?job_id=eq.20&user_id=eq.user-1"),
        ("DELETE", "/study_plan?job_id=eq.20&user_id=eq.user-1"),  # 비교분석에서 세운 기술별 공부 계획(29번)
        ("DELETE", "/roadmap?job_id=eq.20&user_id=eq.user-1"),
        ("DELETE", "/roadmap_summary?job_id=eq.20&user_id=eq.user-1"),
    ]


def test_공부_계획_칸이_없는_DB에서도_목표기업은_지워진다(monkeypatch, client):
    # 29번(study_plan.job_id) 미적용이면 계획 삭제 요청만 실패 — 지울 계획도 없으니 roadmap 삭제는 계속해야 한다
    db = FakeDB({})
    original = db.delete

    def delete(path):
        original(path)
        if path.startswith("/study_plan"):
            raise core.HTTPException(status_code=502, detail="데이터베이스 요청에 실패했어요.")

    db.delete = delete
    _login_as(monkeypatch, db, uid="user-1")

    assert client.delete("/api/core/roadmap/20", headers={"Authorization": "Bearer x"}).status_code == 200
    # 계획 삭제가 실패해도 그 뒤 삭제(roadmap, 분석 코멘트)는 계속된다 — 순서 대신 포함 여부로 본다(합치며 roadmap_summary 삭제가 뒤에 붙음)
    assert ("DELETE", "/roadmap?job_id=eq.20&user_id=eq.user-1") in db.requests
    assert ("DELETE", "/roadmap_summary?job_id=eq.20&user_id=eq.user-1") in db.requests


def test_남의_이력서_저장은_404(monkeypatch, client):
    # 사용자 토큰으로 조회해서 안 보이면(=남의 것) 아무것도 저장하지 않는다(2026-10-25 통합테스트에서 발견한 구멍)
    db = FakeDB({"/resume?select=id": []})
    _login_as(monkeypatch, db)
    res = client.put("/api/core/resume/99", headers={"Authorization": "Bearer x"}, json={"skills": [{"period": "Java"}]})
    assert res.status_code == 404
    assert db.requests == ["/resume?select=id&id=eq.99"]  # 확인 조회 말고는 아무 요청도 안 감


# ---------------------------------------------------------------------------
# 회원 탈퇴 (2026-11-08)
# ---------------------------------------------------------------------------
class _Res:
    def __init__(self, status, body=None):
        self.status_code, self._body, self.text = status, body or {}, ""

    def json(self):
        return self._body


def _withdraw_setup(monkeypatch, password_ok=True, delete_status=200):
    calls = []
    monkeypatch.setattr(core, "_auth", lambda authorization: ("uid-1", None))
    monkeypatch.setattr(core, "_supabase_url", lambda: "https://x.supabase.co")
    monkeypatch.setattr(core, "_anon_key", lambda: "anon")
    monkeypatch.setattr(core, "_service_headers", lambda: {"apikey": "svc", "Authorization": "Bearer svc"})
    monkeypatch.setattr(core._http, "get", lambda url, **k: _Res(200, {"id": "uid-1", "email": "a@b.c"}))

    def post(url, **k):
        calls.append(("POST", url, k.get("json")))
        return _Res(200, {"user": {"id": "uid-1"}}) if password_ok else _Res(400, {"error": "invalid_grant"})

    def request(method, url, **k):
        calls.append((method, url, k.get("json")))
        return _Res(200)

    def delete(url, **k):
        calls.append(("DELETE", url, None))
        return _Res(delete_status)

    monkeypatch.setattr(core._http, "post", post)
    monkeypatch.setattr(core._http, "request", request)
    monkeypatch.setattr(core._http, "delete", delete)
    return calls


def test_탈퇴는_비밀번호_확인_후_사진과_계정을_지운다(monkeypatch, client):
    calls = _withdraw_setup(monkeypatch)
    res = client.request("DELETE", "/api/core/user/me", json={"password": "pw"}, headers={"Authorization": "Bearer t"})
    assert res.status_code == 200
    assert calls[0] == ("POST", "https://x.supabase.co/auth/v1/token?grant_type=password", {"email": "a@b.c", "password": "pw"})
    assert calls[1] == ("DELETE", "https://x.supabase.co/storage/v1/object/avatars", {"prefixes": ["uid-1/avatar"]})
    assert calls[2] == ("DELETE", "https://x.supabase.co/auth/v1/admin/users/uid-1", None)


def test_탈퇴_비밀번호가_틀리면_403이고_아무것도_안_지운다(monkeypatch, client):
    calls = _withdraw_setup(monkeypatch, password_ok=False)
    res = client.request("DELETE", "/api/core/user/me", json={"password": "틀림"}, headers={"Authorization": "Bearer t"})
    assert res.status_code == 403
    assert [c[0] for c in calls] == ["POST"]


def test_탈퇴_빈_비밀번호는_400(monkeypatch, client):
    calls = _withdraw_setup(monkeypatch)
    res = client.request("DELETE", "/api/core/user/me", json={"password": ""}, headers={"Authorization": "Bearer t"})
    assert res.status_code == 400 and calls == []


def test_탈퇴_계정_삭제가_실패하면_502(monkeypatch, client):
    _withdraw_setup(monkeypatch, delete_status=500)
    res = client.request("DELETE", "/api/core/user/me", json={"password": "pw"}, headers={"Authorization": "Bearer t"})
    assert res.status_code == 502
