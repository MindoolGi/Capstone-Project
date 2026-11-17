"""chat.py "직무 준비 → 공부 계획" 단위테스트 (2026-11-04).

공고 본문에서 자격증 이름 찾기, 직무 공통 요구사항 집계(이미 가진 것 빼기), 공부 시간·시험 일정을 묻는 답변,
모델 계획 → 저장할 할 일 변환, 저장(계획 + 할 일, 실패 시 빈 계획 정리), API 입력 검사.
실제 Supabase/Gemini는 부르지 않는다 — DB·Gemini는 가짜로 바꿔 끼운다.
"""

import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import chat


# ---------------------------------------------------------------------------
# extract_certificates — 공고에 실제로 적힌 자격증 이름만
# ---------------------------------------------------------------------------
def test_자격증_이름_목록과_끝말로_찾음():
    text = "• 정보처리기사 또는 SQLD 자격증 소지자 우대\n• 네트워크관리사 2급, 리눅스마스터 1급"
    assert chat.extract_certificates(text) == {"정보처리기사", "SQLD", "네트워크관리사", "리눅스마스터"}


def test_자격증_표기_변형():
    assert chat.extract_certificates("정보처리(산업)기사 보유") == {"정보처리기사"}
    assert chat.extract_certificates("SQL 개발자 자격") == {"SQLD"}
    assert chat.extract_certificates("토익 700점 이상") == {"TOEIC"}
    assert chat.extract_certificates("빅데이터분석기사 취득자") == {"빅데이터분석기사"}


def test_자격증_앞에_붙은_우대_관련_같은_말은_뗌():
    assert chat.extract_certificates("우대정보처리기사") == {"정보처리기사"}


def test_자격증이_아닌_말은_안_잡음():
    # 운전기사(직무), 관리사원(직원), 회계사무소(장소), MOSQUITO(다른 단어 속 MOS)
    text = "운전기사 모집 / 총무 관리사원 / 회계사무소 근무 경험 / MOSQUITO 프로젝트 / 관련 기사 참고"
    assert chat.extract_certificates(text) == set()


def test_띄어쓴_기사나_일반_단어_앞말은_자격증이_아님():
    # 2026-11-17: "홍보 기사"가 "홍보기사"로, 실제 회계 공고의 "경험회계사"가 자격증으로 잡혔다
    assert chat.extract_certificates("보도자료·홍보 기사 작성 경험") == set()
    assert chat.extract_certificates("회계법인 경험회계사 우대") == set()  # 앞에 다른 한글이 붙은 "○○회계사"는 안 잡음
    assert chat.extract_certificates("실무 경험관리사") == set()


def test_공인회계사_세무사_노무사를_찾음():
    # 예전엔 "공인"이 지워지고 남은 글자가 없어서 못 잡았다(2026-11-17)
    assert chat.extract_certificates("공인회계사(CPA) 자격 보유자") == {"공인회계사"}
    # 마케팅 지표 CPA(전환당 비용)·단독 "산업기사"는 자격증으로 안 잡음(실제 공고에서 잡히던 것)
    assert chat.extract_certificates("CPA, ROAS 등 광고 지표 분석 경험") == set()
    assert chat.extract_certificates("정보통신기사/산업기사 우대") == {"정보통신기사"}
    assert chat.extract_certificates("한국공인회계사 우대") == {"공인회계사"}
    assert chat.extract_certificates("세무사 또는 회계사 자격 소지자 우대") == {"세무사", "공인회계사"}
    assert chat.extract_certificates("공인노무사 자격") == {"공인노무사"}
    assert chat.extract_certificates("세무사무실 근무 경험 / 회계사무소") == set()


# ---------------------------------------------------------------------------
# aggregate_role_requirements — 공고 수로 세고, 이미 가진 것은 빼서 owned로
# ---------------------------------------------------------------------------
def _row(job_id, techs, requirements="", preferred=""):
    return {
        "id": job_id,
        "title": f"공고{job_id}",
        "jobtech": [{"techstack": {"name": t}} for t in techs],
        "detail": {"requirements": requirements, "preferred_points": preferred, "intro": "SQLD 우대 문화"},
    }


def test_공통_요구사항을_공고_수로_세고_가진_건_뺌():
    rows = [
        _row(1, ["Java", "Spring", "Docker"], "정보처리기사 소지", "SQLD 우대"),
        _row(2, ["Java", "Docker"], "", "SQLD, SQLD 보유자"),  # 한 공고에 두 번 → 1건
        _row(3, ["Java", "Kotlin"], "정보처리기사"),
    ]
    result = chat.aggregate_role_requirements(rows, {chat._tech_key("java")}, {chat._cert_key("SQLD")})
    assert result["sampleSize"] == 3
    assert result["techs"] == [{"name": "Docker", "count": 2}, {"name": "Kotlin", "count": 1}, {"name": "Spring", "count": 1}]
    assert result["certificates"] == [{"name": "정보처리기사", "count": 2}]
    assert set(result["owned"]) == {"Java", "SQLD"}


def test_회사_소개에만_있는_자격증은_안_셈():
    # intro 구간의 "SQLD 우대 문화"는 자격 요건·우대 사항이 아니라서 세지 않는다
    result = chat.aggregate_role_requirements([_row(1, [])], set(), set())
    assert result["certificates"] == []


def test_공고가_많으면_드물게_적힌_건_공통으로_안_봄():
    rows = [_row(i, ["Java"] + (["Rust"] if i == 0 else [])) for i in range(20)]
    result = chat.aggregate_role_requirements(rows, set(), set())
    assert [t["name"] for t in result["techs"]] == ["Java"]  # Rust는 20건 중 1건(10% 미만)


def test_공고가_많으면_자격증도_5퍼센트_이상만():
    # 100건 중 2건만 적힌 자격증은 다른 직무 공고가 섞인 것일 수 있어 안 띄운다(5건부터, 2026-11-17)
    rows = [_row(i, [], "전자기사" if i < 2 else ("전산회계" if i < 13 else "")) for i in range(100)]
    names = [c["name"] for c in chat.aggregate_role_requirements(rows, set(), set())["certificates"]]
    assert names == ["전산회계"]


def test_직무_분석이_버튼_데이터를_남김(monkeypatch):
    monkeypatch.setattr(chat, "_role_job_rows", lambda keywords, query: [_row(1, ["Docker"], "SQLD")])
    monkeypatch.setattr(chat, "_owned_cert_keys", lambda uid: set())
    chat._request_ctx.set({"uid": "u", "userTechNames": set()})
    chat._last_widget.set(None)
    result = chat.analyze_role_requirements("백엔드 개발자", ["백엔드"], "서버 개발")
    assert result["sampleSize"] == 1
    widget = chat._last_widget.get()
    assert widget["type"] == "role_options" and widget["goal"] == "백엔드 개발자"
    assert widget["items"] == [{"kind": "tech", "name": "Docker", "count": 1}, {"kind": "cert", "name": "SQLD", "count": 1}]


def test_직무_분석_결과가_없으면_버튼도_없음(monkeypatch):
    monkeypatch.setattr(chat, "_role_job_rows", lambda keywords, query: [])
    monkeypatch.setattr(chat, "_owned_cert_keys", lambda uid: set())
    chat._request_ctx.set({"uid": "u", "userTechNames": set()})
    assert chat.analyze_role_requirements("없는 직무", ["없는직무"])["sampleSize"] == 0
    assert chat._last_widget.get() is None


# ---------------------------------------------------------------------------
# study_setup_answer — 공부 시간을 묻고, 자격증이 있으면 시험 일정을 직접 입력해 달라고(날짜는 챗봇이 말하지 않음)
# ---------------------------------------------------------------------------
def test_자격증이_있으면_시험_일정_입력을_부탁함():
    items = [{"kind": "cert", "name": "정보처리기사"}, {"kind": "cert", "name": "SQLD"}, {"kind": "tech", "name": "Docker"}]
    text = chat.study_setup_answer("백엔드 개발자", items)
    assert "• 정보처리기사, SQLD: 시행 기관 공지에서 원서접수일과 시험일을 확인해" in text
    assert text.endswith("공부할 수 있는 요일과 시간대를 알려주세요.")


def test_기술만_고르면_시험_일정은_안_물음():
    text = chat.study_setup_answer("백엔드", [{"kind": "tech", "name": "Docker"}])
    assert "시험" not in text and "Docker" in text


# ---------------------------------------------------------------------------
# clean_study_items / build_study_todos
# ---------------------------------------------------------------------------
def test_항목_정리_중복_잘못된_종류_빈_이름():
    items = chat.clean_study_items([
        {"kind": "tech", "name": " Docker "},
        {"kind": "tech", "name": "docker"},
        {"kind": "skill", "name": "AWS"},
        {"kind": "cert", "name": ""},
        {"kind": "cert", "name": "SQLD"},
    ])
    assert [(i["kind"], i["name"]) for i in items] == [("tech", "Docker"), ("cert", "SQLD")]


def test_항목은_최대_8개():
    assert len(chat.clean_study_items([{"kind": "tech", "name": f"T{i}"} for i in range(12)])) == chat.MAX_STUDY_ITEMS


def test_모델_계획을_할_일로_바꿈_이름은_대소문자_공백_무시():
    items = [{"kind": "tech", "name": "Docker"}, {"kind": "cert", "name": "SQLD"}]
    plans = [
        {"name": "docker", "stages": [{"stage": "학습", "todos": ["(2일) 컨테이너 개념 정리", ""]}]},
        {"name": "Kubernetes", "stages": [{"stage": "학습", "todos": ["(1일) 목록에 없는 항목"]}]},
    ]
    todos = chat.build_study_todos(items, plans)
    assert todos[0] == {"itemName": "Docker", "kind": "tech", "stage": "학습", "content": "(2일) 컨테이너 개념 정리"}
    # SQLD는 계획이 빠져서 기본 할 일(3단계, 하루 분량으로 나뉨 — 2026-11-07)로 채움, 목록에 없는 Kubernetes는 버림
    assert list(dict.fromkeys(t["stage"] for t in todos[1:])) == ["개념 정리", "기출 풀이", "마무리"]
    assert all(chat.todo_days(t["content"]) <= chat.MAX_TODO_DAYS for t in todos[1:])
    assert all(t["itemName"] == "SQLD" and "SQLD" in t["content"] for t in todos[1:])


def test_계획_JSON이_코드블록으로_와도_읽음():
    assert chat._parse_json_array('```json\n[{"name": "A"}]\n```') == [{"name": "A"}]


def test_공부_계획_프롬프트에_기한과_일수():
    prompt = chat._study_plan_prompt(
        "백엔드", [{"kind": "cert", "name": "SQLD", "deadline": "2027-03-01", "availableDays": 20}, {"kind": "tech", "name": "Docker"}],
        "20:00", "22:00",
    )
    assert "[자격증] SQLD — 공부할 수 있는 날 20일" in prompt and "[기술] Docker — 기한 없음" in prompt
    assert "하루 20:00~22:00" in prompt


# ---------------------------------------------------------------------------
# create_study_plan — 계획 + 할 일 저장, 할 일 저장이 실패하면 빈 계획을 지움
# ---------------------------------------------------------------------------
class FakeTable:
    def __init__(self, db, name):
        self.db, self.name, self.op, self.payload, self.filters = db, name, "select", None, []

    def insert(self, payload):
        self.op, self.payload = "insert", payload
        return self

    def delete(self):
        self.op = "delete"
        return self

    def select(self, *_args):
        return self

    def in_(self, *_args):
        return self

    def eq(self, column, value):
        self.payload = (column, value)
        self.filters.append(("eq", column, value))
        return self

    def neq(self, column, value):
        self.filters.append(("neq", column, value))
        return self

    def execute(self):
        self.db.log.append((self.name, self.op, self.payload))
        self.db.calls.append((self.name, self.op, self.filters))
        if self.op == "insert" and self.name in self.db.fail:
            raise RuntimeError(f"{self.name} 저장 실패")
        if (
            self.op == "insert"
            and self.name == "learning_todo"
            and self.db.no_detail
            and any("detail" in r for r in self.payload)
        ):
            raise RuntimeError("{'code': 'PGRST204', 'message': \"Could not find the 'detail' column of 'learning_todo'\"}")
        if self.op == "insert" and self.name == "study_plan":
            return SimpleNamespace(data=[{"id": 99, **self.payload}])
        if self.op == "insert" and self.name == "learning_todo":
            return SimpleNamespace(data=[{"id": 500 + r["step_order"], **r} for r in self.payload])
        if self.name == "techstack":
            return SimpleNamespace(data=[{"id": 7, "name": "Docker"}])
        return SimpleNamespace(data=[])


class FakeStudyDB:
    def __init__(self, fail=(), no_detail=False):
        self.log, self.calls, self.fail, self.no_detail = [], [], set(fail), no_detail

    def table(self, name):
        return FakeTable(self, name)


@pytest.fixture
def fake_gemini(monkeypatch):
    text = '[{"name": "Docker", "stages": [{"stage": "학습", "todos": ["(2일) 컨테이너 개념 정리"]}]}]'
    monkeypatch.setattr(chat, "_generate_content", lambda **kwargs: SimpleNamespace(text=text))


def test_공부_계획_저장(monkeypatch, fake_gemini):
    db = FakeStudyDB()
    monkeypatch.setattr(chat, "_db", lambda: db)
    items = [{"kind": "tech", "name": "Docker"}, {"kind": "cert", "name": "SQLD"}]
    result = chat.create_study_plan("u", "백엔드", items, [1, 3], True, "20:00", "22:00")

    plan_insert = next(p for name, op, p in db.log if name == "study_plan" and op == "insert")
    assert plan_insert == {"user_id": "u", "goal": "백엔드", "weekdays": [1, 3], "skip_holidays": True}
    todo_rows = next(p for name, op, p in db.log if name == "learning_todo" and op == "insert")
    assert all(r["study_plan_id"] == 99 and "job_id" not in r for r in todo_rows)
    assert todo_rows[0]["tech_id"] == 7 and todo_rows[0]["category"] == "tech"
    assert {r["category"] for r in todo_rows[1:]} == {"certificate"} and todo_rows[1]["tech_id"] is None
    assert result["planId"] == 99
    assert [t["id"] for t in result["todos"]] == list(range(501, 501 + len(todo_rows)))  # 넣은 할 일마다 id
    assert result["todos"][0]["itemName"] == "Docker" and result["todos"][1]["itemName"] == "SQLD"


def test_할_일_설명과_계획_설명을_읽음_예전_문자열_형식도():
    items = [{"kind": "tech", "name": "Docker"}, {"kind": "tech", "name": "AWS"}]
    plans = [
        {
            "name": "Docker",
            "overview": "공고의 배포 업무에 컨테이너가 필요해요.",
            "stages": [{"stage": "학습", "todos": [{"todo": "(2일) 이미지 개념 정리", "detail": "공식 문서로 이미지·컨테이너 차이 정리"}]}],
        },
        {"name": "AWS", "stages": [{"stage": "학습", "todos": ["(1일) EC2 띄우기"]}]},
    ]
    todos = chat.build_study_todos(items, plans)
    assert todos[0] == {
        "itemName": "Docker", "kind": "tech", "stage": "학습",
        "content": "(2일) 이미지 개념 정리", "detail": "공식 문서로 이미지·컨테이너 차이 정리",
    }
    assert "detail" not in todos[1]  # 문자열로 온 할 일은 설명 없이
    assert chat.study_overviews(items, plans) == {"Docker": "공고의 배포 업무에 컨테이너가 필요해요."}


def test_공고가_있으면_프롬프트에_공고_내용을_넣음():
    prompt = chat._study_plan_prompt("회사 · 백엔드", [{"kind": "tech", "name": "Docker"}], "20:00", None, "주요 업무: 배포 자동화")
    assert prompt.endswith("[목표 공고]\n주요 업무: 배포 자동화")
    assert "[목표 공고]" not in chat._study_plan_prompt("백엔드", [{"kind": "tech", "name": "Docker"}], "20:00", None)


@pytest.fixture
def fake_gemini_detail(monkeypatch):
    text = (
        '[{"name": "Docker", "overview": "배포 업무에 필요해요.", '
        '"stages": [{"stage": "학습", "todos": [{"todo": "(2일) 컨테이너 개념 정리", "detail": "설명"}]}]}]'
    )
    monkeypatch.setattr(chat, "_generate_content", lambda **kwargs: SimpleNamespace(text=text))


def test_비교분석_공부_계획은_공고와_기술을_남기고_예전_계획을_교체(monkeypatch, fake_gemini_detail):
    db = FakeStudyDB()
    monkeypatch.setattr(chat, "_db", lambda: db)
    job = {"id": 20, "label": "회사 · 백엔드", "context": "주요 업무: 배포"}
    result = chat.create_study_plan("u", "회사 · 백엔드", [{"kind": "tech", "name": "Docker"}], [1], True, "20:00", None, job)

    plan_insert = next(p for name, op, p in db.log if name == "study_plan" and op == "insert")
    assert plan_insert["job_id"] == 20 and plan_insert["item_name"] == "Docker"
    assert plan_insert["overview"] == "배포 업무에 필요해요."
    todo_rows = next(p for name, op, p in db.log if name == "learning_todo" and op == "insert")
    # 할 일엔 job_id를 안 넣는다 — 추천학습 재생성(그 공고 할 일 전부 삭제)에 휘말리지 않게
    assert all("job_id" not in r and r["study_plan_id"] == 99 for r in todo_rows)
    assert todo_rows[0]["detail"] == "설명"
    # 새 계획이 저장된 뒤, 같은 공고·같은 기술의 다른(예전) 계획만 지운다
    deletes = [f for name, op, f in db.calls if name == "study_plan" and op == "delete"]
    assert deletes == [[("eq", "user_id", "u"), ("eq", "job_id", 20), ("eq", "item_name", "Docker"), ("neq", "id", 99)]]
    assert result["overviews"] == {"Docker": "배포 업무에 필요해요."}


def test_챗봇_계획은_공고_칸을_안_건드림(monkeypatch, fake_gemini_detail):
    db = FakeStudyDB()
    monkeypatch.setattr(chat, "_db", lambda: db)
    chat.create_study_plan("u", "백엔드", [{"kind": "tech", "name": "Docker"}], [1], True, "20:00", None)
    assert not [c for c in db.calls if c[0] == "study_plan" and c[1] == "delete"]


def test_설명_칸이_없는_DB면_설명만_빼고_저장(monkeypatch, fake_gemini_detail):
    db = FakeStudyDB(no_detail=True)
    monkeypatch.setattr(chat, "_db", lambda: db)
    result = chat.create_study_plan("u", "백엔드", [{"kind": "tech", "name": "Docker"}], [1], True, "20:00", None)
    inserts = [p for name, op, p in db.log if name == "learning_todo" and op == "insert"]
    assert len(inserts) == 2 and "detail" not in inserts[1][0]
    assert result["todos"][0]["id"] == 501


def test_할_일_저장이_실패하면_빈_계획을_지움(monkeypatch, fake_gemini):
    db = FakeStudyDB(fail={"learning_todo"})
    monkeypatch.setattr(chat, "_db", lambda: db)
    with pytest.raises(RuntimeError):
        chat.create_study_plan("u", "백엔드", [{"kind": "tech", "name": "Docker"}], [1], True, "20:00", None)
    assert ("study_plan", "delete", ("id", 99)) in db.log


# ---------------------------------------------------------------------------
# API 입력 검사 (로그인 확인은 가짜로)
# ---------------------------------------------------------------------------
@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(chat, "_verify_user", lambda authorization: "u")
    return TestClient(chat.app)


def test_공부_계획_API_요일이_없으면_400(client):
    res = client.post("/api/chat/study/plan", json={
        "goal": "백엔드", "items": [{"kind": "tech", "name": "Docker"}], "weekdays": [], "startTime": "20:00",
    })
    assert res.status_code == 400 and "요일" in res.json()["detail"]


def test_공부_계획_API_끝나는_시간이_앞서면_400(client):
    res = client.post("/api/chat/study/plan", json={
        "goal": "백엔드", "items": [{"kind": "tech", "name": "Docker"}], "weekdays": [1],
        "startTime": "20:00", "endTime": "19:00",
    })
    assert res.status_code == 400


def test_공부_계획_API_테이블이_없으면_안내(client, monkeypatch):
    def missing(*args):
        raise RuntimeError("{'code': '42P01', 'message': 'relation \"public.study_plan\" does not exist'}")

    monkeypatch.setattr(chat, "create_study_plan", missing)
    res = client.post("/api/chat/study/plan", json={
        "goal": "백엔드", "items": [{"kind": "tech", "name": "Docker"}], "weekdays": [1], "startTime": "20:00",
    })
    assert res.status_code == 503 and "27번" in res.json()["detail"]


def test_공고_계획_API_항목이_여러_개면_400(client):
    res = client.post("/api/chat/study/plan", json={
        "goal": "x", "items": [{"kind": "tech", "name": "Docker"}, {"kind": "tech", "name": "AWS"}],
        "weekdays": [1], "startTime": "20:00", "jobId": 20,
    })
    assert res.status_code == 400 and "하나씩" in res.json()["detail"]


def test_공고_계획_API_없는_공고면_404(client, monkeypatch):
    monkeypatch.setattr(chat, "job_plan_context", lambda job_id: None)
    res = client.post("/api/chat/study/plan", json={
        "goal": "x", "items": [{"kind": "tech", "name": "Docker"}], "weekdays": [1], "startTime": "20:00", "jobId": 20,
    })
    assert res.status_code == 404


def test_공고_계획_API는_공고_이름을_계획_이름으로(client, monkeypatch):
    job = {"id": 20, "label": "회사 · 백엔드", "context": "c"}
    monkeypatch.setattr(chat, "job_plan_context", lambda job_id: job)
    seen = {}

    def fake_create(uid, goal, items, weekdays, skip, start, end, job_arg=None, depth="project"):
        seen.update(goal=goal, job=job_arg)
        return {"planId": 1, "overviews": {}, "todos": []}

    monkeypatch.setattr(chat, "create_study_plan", fake_create)
    res = client.post("/api/chat/study/plan", json={
        "goal": "프론트가 보낸 이름", "items": [{"kind": "tech", "name": "Docker"}], "weekdays": [1], "startTime": "20:00", "jobId": 20,
    })
    assert res.status_code == 200 and res.json()["goal"] == "회사 · 백엔드"
    assert seen == {"goal": "회사 · 백엔드", "job": job}


def test_공고_계획_API_29번이_없으면_안내(client, monkeypatch):
    monkeypatch.setattr(chat, "job_plan_context", lambda job_id: {"id": 20, "label": "a", "context": ""})

    def missing(*args):
        raise RuntimeError("{'code': 'PGRST204', 'message': \"Could not find the 'item_name' column of 'study_plan' in the schema cache\"}")

    monkeypatch.setattr(chat, "create_study_plan", missing)
    res = client.post("/api/chat/study/plan", json={
        "goal": "x", "items": [{"kind": "tech", "name": "Docker"}], "weekdays": [1], "startTime": "20:00", "jobId": 20,
    })
    assert res.status_code == 503 and "29번" in res.json()["detail"]


def test_준비_API는_DB도_Gemini도_안_부르고_입력_칸을_돌려줌(client, monkeypatch):
    def no_call(*args, **kwargs):
        raise AssertionError("부르면 안 됨")

    monkeypatch.setattr(chat, "_db", no_call)
    monkeypatch.setattr(chat, "_generate_content", no_call)
    res = client.post("/api/chat/study/setup", json={
        "goal": "백엔드", "items": [{"kind": "cert", "name": "SQLD"}, {"kind": "tech", "name": "Docker"}],
    })
    body = res.json()
    assert res.status_code == 200 and "SQLD: 시행 기관 공지에서" in body["answer"]
    assert body["widget"] == {
        "type": "study_setup",
        "goal": "백엔드",
        "items": [{"kind": "cert", "name": "SQLD"}, {"kind": "tech", "name": "Docker"}],
    }


def test_준비_API_항목이_없으면_400(client):
    assert client.post("/api/chat/study/setup", json={"goal": "백엔드", "items": []}).status_code == 400


# ---------------------------------------------------------------------------
# 하루 분량으로 나누기 (2026-11-07 — "(7일) EC2 서버 구축" 하나가 캘린더에 7일 내내 같은 제목으로 떠서 막막했다)
# ---------------------------------------------------------------------------
def test_할일_기간_읽기는_프론트와_같은_규칙():
    assert [chat.todo_days(t) for t in ["(2일) a", "(2~3일) b", "(1주) c", "기간 없음", "(10일) d"]] == [2, 3, 7, 1, 10]


def _plans(*texts):
    return [{"name": "AWS", "stages": [{"stage": "학습", "todos": [{"todo": t, "detail": "x"} for t in texts]}]}]


def test_긴_할일만_골라냄():
    assert chat.long_study_todos(_plans("(1일) a", "(5일) b", "(2~3일) c") + ["이상한 값"]) == ["(5일) b", "(2~3일) c"]


def _hour_plans(*pairs):
    return [{"name": "AWS", "stages": [{"stage": "실습", "todos": [{"todo": t, "hours": h} for t, h in pairs]}]}]


def test_하루_공부_시간_계산():
    assert chat.daily_study_hours("20:00", "22:00") == 2.0
    assert chat.daily_study_hours("09:30", "12:00") == 2.5
    assert chat.daily_study_hours("20:00", None) == chat.DEFAULT_DAILY_HOURS
    assert chat.daily_study_hours("22:00", "20:00") == chat.DEFAULT_DAILY_HOURS


def test_내용_먼저_기간은_시간으로_계산():
    # 2026-11-07 사용자 결정: 기간을 정해 두고 나누지 말고, 할 일마다 걸리는 시간으로 기간을 정한다
    plans = chat.apply_study_hours(_hour_plans(("EC2 만들고 SSH 접속", 4), ("FastAPI 띄우기", 5), ("(5일) 예전 표시", 6)), 2.0)
    assert [t["todo"] for t in plans[0]["stages"][0]["todos"]] == ["(2일) EC2 만들고 SSH 접속", "(3일) FastAPI 띄우기", "(3일) 예전 표시"]
    assert chat.study_total_days(plans) == 8


def test_처음_배우는_학생_기준_최소_시간():
    # 실습은 최소 4시간 — 1시간으로 적어도 2일(하루 2시간)
    plans = chat.apply_study_hours(_hour_plans(("보안 그룹 열기", 1)), 2.0)
    assert plans[0]["stages"][0]["todos"][0]["todo"] == "(2일) 보안 그룹 열기"
    cert = [{"name": "SQLD", "stages": [{"stage": "마무리", "todos": [{"todo": "모의고사", "hours": 1}]}]}]
    assert chat.apply_study_hours(cert, 2.0)[0]["stages"][0]["todos"][0]["todo"] == "(1일) 모의고사"  # 마무리는 2시간
    # hours가 없는 예전 형식은 그대로
    assert chat.apply_study_hours(_plans("(3일) 그대로"), 2.0) == _plans("(3일) 그대로")


def test_긴_할일만_시간_합을_지키며_나누게_다시_씀(monkeypatch):
    seen = []

    def fake(**k):
        seen.append(k["contents"])
        return SimpleNamespace(text=json.dumps(_hour_plans(("인스턴스", 4), ("보안 그룹", 4), ("FastAPI", 4), ("호출 테스트", 2)), ensure_ascii=False))

    monkeypatch.setattr(chat, "_generate_content", fake)
    plans = chat.apply_study_hours(_hour_plans(("EC2 서버 구축", 14)), 2.0)  # 7일
    result = chat._split_long_todos(plans, "백엔드", [{"kind": "tech", "name": "AWS"}], "20:00", "22:00", None)
    assert len(seen) == 1 and "- (7일) EC2 서버 구축" in seen[0] and "hours 합이 원래 할 일의 hours와 같게" in seen[0]
    assert [t["todo"] for t in result[0]["stages"][0]["todos"]] == ["(2일) 인스턴스", "(2일) 보안 그룹", "(2일) FastAPI", "(2일) 호출 테스트"]
    assert chat.study_total_days(result) == 8  # 총 기간 유지(실습 최소 4시간이라 호출 테스트도 2일)


def test_나누다가_총_기간이_크게_줄면_처음_계획(monkeypatch):
    # 실제로 34일 → 11일로 줄어든 일이 있었다(2026-11-07)
    monkeypatch.setattr(chat, "_generate_content", lambda **k: SimpleNamespace(text=json.dumps(_hour_plans(("EC2", 2), ("SSH", 2)), ensure_ascii=False)))
    plans = chat.apply_study_hours(_hour_plans(("EC2 서버 구축", 14)), 2.0)
    assert chat._split_long_todos(plans, "g", [], "20:00", "22:00", None) is plans


def test_긴_할일이_없으면_다시_안_씀(monkeypatch):
    monkeypatch.setattr(chat, "_generate_content", lambda **k: (_ for _ in ()).throw(AssertionError("부르면 안 됨")))
    plans = _plans("(1일) a", "(2일) b")
    assert chat._split_long_todos(plans, "g", [], "20:00", None, None) is plans


def test_다시_써도_안_줄면_처음_계획(monkeypatch):
    monkeypatch.setattr(chat, "_generate_content", lambda **k: SimpleNamespace(text=json.dumps(_plans("(9일) 여전히 김"), ensure_ascii=False)))
    plans = _plans("(7일) 김")
    assert chat._split_long_todos(plans, "g", [], "20:00", None, None) is plans


# ---- 목표 깊이 (2026-11-07) ----
def test_계획_설명에_깊이와_도달_수준을_붙임():
    items = [{"kind": "tech", "name": "Docker"}]
    plans = [{"name": "Docker", "overview": "배포에 필요", "outcome": "컨테이너 실행 가능", "beyond": "운영 경험", "stages": []}]
    text = chat.study_overviews(items, plans, "job")["Docker"]
    assert text.splitlines() == ["배포에 필요", "목표 깊이: 실무 대비", "이 계획을 마치면: 컨테이너 실행 가능", "실무 수준까지 더 필요한 것: 운영 경험"]


def test_공부_계획_프롬프트에_깊이():
    prompt = chat._study_plan_prompt("백엔드", [{"kind": "tech", "name": "Docker"}], "20:00", "22:00", "", "basic")
    assert "[목표 깊이] 맛보기" in prompt
    assert "[목표 깊이] 과제 완성" in chat._study_plan_prompt("백엔드", [{"kind": "tech", "name": "Docker"}], "20:00", "22:00")


def test_공부_계획_API가_깊이를_넘김(client, monkeypatch):
    seen = {}

    def fake_create(uid, goal, items, weekdays, skip, start, end, job_arg=None, depth="project"):
        seen["depth"] = depth
        return {"planId": 1, "overviews": {}, "todos": []}

    monkeypatch.setattr(chat, "create_study_plan", fake_create)
    body = {"goal": "백엔드", "items": [{"kind": "tech", "name": "Docker"}], "weekdays": [1], "startTime": "20:00"}
    for sent, expected in ((None, "project"), ("job", "job"), ("이상한값", "project")):
        client.post("/api/chat/study/plan", json={**body, **({"depth": sent} if sent else {})})
        assert seen["depth"] == expected
