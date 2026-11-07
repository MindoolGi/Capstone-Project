"""AI 서버 4개(roadmap/chat/match/parse-pdf) 통합테스트 — DB는 실제 Supabase, Gemini만 가짜.

AI가 서비스의 핵심인데 core.py 통합테스트는 AI 서버를 아예 호출하지 않았다(커버리지 분석으로 확인, 2026-10-31).
AI 서버 안에도 "내 스펙과 공고를 비교해 부족한 기술 계산 → DB 저장 → 같은 입력이면 재사용" 같은 우리 코드가
많아서, Gemini 자리에만 정해진 답을 끼우고 나머지는 실제 DB로 끝까지 돌린다. Gemini 답 자체의 품질은
RAGAS(eval/)와 생성물 점검(docs/test-results/ai-quality-review.md)이 따로 본다.

이 파일의 테스트는 위에서 아래 순서대로 같은 임시 계정 상태를 이어 쓴다(분석 → 재사용 → 스펙 변경 → 학습 계획).
준비·정리·실행 방법은 conftest.py.
"""

import json
import os
from types import SimpleNamespace

import pymupdf
import pytest

from live_helpers import TempUser

pytestmark = pytest.mark.skipif(os.environ.get("RUN_INTEGRATION") != "1", reason="RUN_INTEGRATION=1일 때만(실제 DB 필요)")

import chat  # noqa: E402  (tests/conftest.py가 frontend/api를 import 경로에 넣어둠)
import match  # noqa: E402
import roadmap  # noqa: E402

LEFTOVER_TABLES = ("roadmap", "roadmap_summary", "learning_todo", "matchresult", "usertech", "resume", "project")


# ---------------------------------------------------------------------------
# 준비: 회사 가치 분석이 이미 캐시된 공고 + 임시 계정 A(주인공)·B
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def target(admin):
    """회사 가치 분석(acceptedprofile)이 이미 있는 공고를 고른다 — 없으면 Gemini로 새로 만들어 공유 테이블에 쓰게 되므로."""
    for row in admin.table("acceptedprofile").select("job_id").execute().data:
        techs = admin.table("jobtech").select("techstack(id, name)").eq("job_id", row["job_id"]).execute().data
        names = sorted({t["techstack"]["name"]: t["techstack"]["id"] for t in techs if t.get("techstack")}.items())
        if len(names) >= 5:
            return {"job_id": row["job_id"], "techs": names}  # [(이름, id), ...] 이름순
    pytest.skip("회사 가치 분석이 캐시된 요구 기술 5개 이상 공고가 없음")


@pytest.fixture(scope="module")
def ai_users(core_module, admin, target):
    """A: 요구 기술 중 앞의 2개를 보유(그중 1개만 이력서에 넣음) + 자기소개·프로젝트. B: 아무것도 없음."""
    created = []
    try:
        a = TempUser(core_module, admin, "ai-a")
        created.append(a)
        b = TempUser(core_module, admin, "ai-b")
        created.append(b)
        (own0, id0), (own1, id1) = target["techs"][0], target["techs"][1]
        a.insert("usertech", [{"user_id": a.id, "techstack_id": id0}, {"user_id": a.id, "techstack_id": id1}])
        resume = a.insert("resume", {"user_id": a.id, "title": "AI 통합테스트", "is_default": True})[0]
        a.insert("resume_usertech", {"resume_id": resume["id"], "techstack_id": id0, "user_id": a.id})
        a.insert("project", {"user_id": a.id, "title": "통합테스트 프로젝트", "description": "React와 FastAPI로 만든 서비스"})
        admin.table("user").update({"bio": "통합테스트 자기소개입니다"}).eq("id", a.id).execute()
        a.resume_id, a.owned = resume["id"], {own0, own1}
        yield a, b
    finally:
        for u in created:
            admin.auth.admin.delete_user(u.id)
            for table in LEFTOVER_TABLES:
                left = admin.table(table).select("user_id").eq("user_id", u.id).execute().data
                assert not left, f"임시 계정 삭제 후 {table}에 {len(left)}행이 남음"


# ---------------------------------------------------------------------------
# 가짜 Gemini — 어떤 프롬프트로 불렸는지에 따라 정해진 답을 준다(호출 기록도 남김)
# ---------------------------------------------------------------------------
def _names_after(prompt, label):
    # "부족한 기술: A, B"(비교분석) 또는 "[부족한 기술] A, B"(추천학습, 2026-11-07부터) 둘 다
    line = next((ln for ln in prompt.splitlines() if ln.startswith(label)), "")
    rest = line[len(label):].lstrip(":] ")
    return [n.strip() for n in rest.split(",") if n.strip()]


class FakeGemini:
    def __init__(self):
        self.calls = []  # (종류, 입력 프롬프트)

    def _kind(self, config):
        system = config.system_instruction
        if system == roadmap.SYSTEM_PROMPT:
            return "explain"
        if system in (roadmap.LEARNING_PLAN_SYSTEM_PROMPT, roadmap.LEARNING_PLAN_STREAM_PROMPT):
            return "plan"
        if system == roadmap.CERT_PROJECT_SYSTEM_PROMPT:
            return "cert"
        if system == roadmap.ANCHOR_PROJECT_PROMPT:  # 추천학습 공통 과제(2026-11-07)
            return "anchor"
        if system == roadmap.LEARNING_JUDGE_PROMPT:  # 추천학습 기준표 판정(2026-11-07)
            return "judge"
        raise AssertionError("예상 못 한 Gemini 호출(회사 가치 분석 캐시가 없는 공고?)")

    def _explain(self, prompt):
        gap = _names_after(prompt, "부족한 기술:")
        # 두 번째 줄은 부족한 기술 목록에 없는 역량 — 코드(_drop_invented_gap_lines)가 지워야 한다
        return f"[한 줄 요약]\n• 테스트용 요약이에요.\n[우선 보완할 기술]\n• {gap[0]}은 핵심 업무에 필요해요.\n• 프로젝트 리딩 역량도 필요해요."

    def _plan_items(self, prompt):
        gap = _names_after(prompt, "[부족한 기술]")
        items = [{"techName": f"{gap[0]}/{gap[1]}", "stages": [{"stage": "학습", "todos": ["(1일) 개념 정리"]}]}]  # AI가 합쳐 씀
        items += [{"techName": g, "stages": [{"stage": "실습", "todos": [f"(2일) {g} 실습"]}]} for g in gap[2:]]
        items.append({"techName": "목록에없는기술", "stages": [{"stage": "학습", "todos": ["무시돼야 함"]}]})
        return items

    def generate(self, **kwargs):
        kind = self._kind(kwargs["config"])
        self.calls.append((kind, kwargs["contents"]))
        if kind == "explain":
            text = self._explain(kwargs["contents"])
        elif kind == "plan":
            text = json.dumps(self._plan_items(kwargs["contents"]), ensure_ascii=False)
        elif kind == "anchor":
            gap = _names_after(kwargs["contents"], "[부족한 기술]")
            text = json.dumps({"title": "테스트 공통 과제", "goal": "공고 업무를 본뜸",
                               "components": [{"name": "구성요소", "skills": gap, "description": "만드는 것"}]}, ensure_ascii=False)
        elif kind == "judge":
            text = json.dumps({"job": 8, "level": 8, "concrete": 8, "feedback": ""})
        else:
            text = json.dumps({"certificates": ["정보처리기사"], "projects": ["포트폴리오 프로젝트"]}, ensure_ascii=False)
        return SimpleNamespace(text=text)

    def stream(self, **kwargs):
        kind = self._kind(kwargs["config"])
        self.calls.append((kind, kwargs["contents"]))
        if kind == "explain":
            text = self._explain(kwargs["contents"])
            yield text[:20]
            yield text[20:]
        else:
            for item in self._plan_items(kwargs["contents"]):
                yield json.dumps(item, ensure_ascii=False) + "\n"

    def count(self, kind):
        return sum(1 for k, _ in self.calls if k == kind)


@pytest.fixture
def fake(monkeypatch):
    f = FakeGemini()
    monkeypatch.setattr(roadmap, "_generate_content", f.generate)
    monkeypatch.setattr(roadmap, "_stream_content", f.stream)
    return f


@pytest.fixture(scope="module")
def road():
    from fastapi.testclient import TestClient

    return TestClient(roadmap.app)


def _ndjson(res):
    return [json.loads(line) for line in res.text.splitlines() if line.strip()]


# ---------------------------------------------------------------------------
# 비교분석 (roadmap.py)
# ---------------------------------------------------------------------------
def test_비교분석_실제_DB로_부족한_기술을_계산하고_저장(road, ai_users, target, admin, fake):
    a, _ = ai_users
    required = {n for n, _ in target["techs"]}
    res = road.post("/api/roadmap", headers=a.headers, json={"job_id": target["job_id"], "resume_id": a.resume_id, "force": True})
    body = res.json()

    assert res.status_code == 200
    assert {s["techName"] for s in body["steps"]} == required - a.owned  # 마스터 풀에 있는 기술은 학습 추천에서 빠짐
    assert set(body["ownedTechs"]) == a.owned
    assert body["missingInResume"] == [target["techs"][1][0]]  # 보유했지만 이 이력서엔 안 넣은 기술
    # Gemini에 넘긴 입력에 DB의 자기소개·프로젝트·경력 정보가 실제로 들어갔는지
    prompt = fake.calls[-1][1]
    assert "통합테스트 자기소개입니다" in prompt and "통합테스트 프로젝트" in prompt and "공고 요구 경력:" in prompt
    # 부족한 기술 목록에 없는 역량("프로젝트 리딩")은 저장 전에 코드가 지움
    assert "프로젝트 리딩" not in body["explanation"]
    saved = admin.table("roadmap_summary").select("explanation").eq("user_id", a.id).eq("job_id", target["job_id"]).execute().data
    assert saved[0]["explanation"] == body["explanation"]
    rows = admin.table("roadmap").select("tech_id").eq("user_id", a.id).eq("job_id", target["job_id"]).execute().data
    assert len(rows) == len(required - a.owned)


def test_입력이_같으면_두_번째는_AI를_부르지_않고_저장된_결과(road, ai_users, target, fake):
    a, _ = ai_users
    first = road.post("/api/roadmap", headers=a.headers, json={"job_id": target["job_id"], "resume_id": a.resume_id}).json()
    assert fake.count("explain") == 0  # 이전 테스트가 저장한 결과를 입력 지문으로 재사용
    assert first["explanation"]
    road.post("/api/roadmap", headers=a.headers, json={"job_id": target["job_id"], "resume_id": a.resume_id, "force": True})
    assert fake.count("explain") == 1  # "다시 분석하기"는 항상 새로


def test_스펙을_추가하면_다시_분석하고_완료_체크는_유지(road, ai_users, target, admin, fake):
    a, _ = ai_users
    gap = [(n, i) for n, i in target["techs"] if n not in a.owned]
    (done_name, done_id), (new_name, new_id) = gap[0], gap[1]
    admin.table("roadmap").update({"is_completed": True}).eq("user_id", a.id).eq("tech_id", done_id).execute()
    a.insert("usertech", {"user_id": a.id, "techstack_id": new_id})  # "경력 수정"에서 기술 추가
    a.owned = a.owned | {new_name}

    body = road.post("/api/roadmap", headers=a.headers, json={"job_id": target["job_id"], "resume_id": a.resume_id}).json()

    assert fake.count("explain") == 1  # 스펙이 바뀌어 입력 지문이 달라졌으니 다시 분석
    names = {s["techName"]: s["isCompleted"] for s in body["steps"]}
    assert new_name not in names  # 새로 가진 기술은 학습 목록에서 빠짐
    assert names[done_name] is True  # 다시 분석해도 완료 체크가 초기화되지 않음


def test_남의_이력서_id를_넣으면_무시하고_내_스펙으로_분석(road, ai_users, target, fake):
    a, b = ai_users
    body = road.post("/api/roadmap", headers=b.headers, json={"job_id": target["job_id"], "resume_id": a.resume_id, "force": True}).json()
    assert body["resumeId"] is None  # A의 이력서로 분석하지 않음
    assert body["ownedTechs"] == []  # B는 가진 기술이 없음 — A의 스펙이 새지 않음


def test_로그인_없이는_비교분석_불가(road, target):
    assert road.post("/api/roadmap", json={"job_id": target["job_id"]}).status_code == 401
    assert road.post("/api/roadmap", headers={"Authorization": "Bearer fake-token"}, json={"job_id": target["job_id"]}).status_code == 401


def test_비교분석_스트리밍_체크리스트_먼저_설명은_조각으로_그리고_저장(road, ai_users, target, admin, fake):
    a, _ = ai_users
    events = _ndjson(road.post("/api/roadmap/stream", headers=a.headers,
                               json={"job_id": target["job_id"], "resume_id": a.resume_id, "force": True}))
    types_ = [e["type"] for e in events]
    assert types_[0] == "steps" and types_[-1] == "done" and "text" in types_
    saved = admin.table("roadmap_summary").select("explanation").eq("user_id", a.id).eq("job_id", target["job_id"]).execute().data
    assert saved[0]["explanation"] == events[-1]["explanation"]


# ---------------------------------------------------------------------------
# 추천학습 (roadmap.py)
# ---------------------------------------------------------------------------
def _gap_rows(admin, a, target):
    rows = admin.table("roadmap").select("tech_id, techstack(name)").eq("user_id", a.id).eq("job_id", target["job_id"]).execute().data
    return {r["techstack"]["name"]: r["tech_id"] for r in rows}


def test_추천학습_실제_DB에_기술별로_저장되고_합친_기술명도_안_버려짐(road, ai_users, target, admin, fake):
    a, _ = ai_users
    gap = _gap_rows(admin, a, target)
    res = road.post("/api/roadmap/learning", headers=a.headers, json={"job_id": target["job_id"]})
    todos = res.json()["todos"]

    assert res.status_code == 200
    saved = admin.table("learning_todo").select("tech_id, category, stage, content, detail").eq("user_id", a.id).eq("job_id", target["job_id"]).execute().data
    assert len(saved) == len(todos)
    by_cat = {c: [t for t in saved if t["category"] == c] for c in ("tech", "certificate", "project")}
    assert [t["content"] for t in by_cat["certificate"]] == ["정보처리기사"]
    # 공통 과제(2026-11-07)는 project 한 줄(stage='공통 과제', 구성요소는 detail), 자격증·프로젝트 제안과 따로
    assert [(t["stage"], t["content"]) for t in by_cat["project"]] == [("공통 과제", "테스트 공통 과제"), (None, "포트폴리오 프로젝트")]
    assert "1. 구성요소" in by_cat["project"][0]["detail"]
    assert {t["tech_id"] for t in by_cat["tech"]} <= set(gap.values())  # 목록에 없는 기술은 안 들어감
    assert not any("무시돼야 함" in t["content"] for t in saved)
    first_gap = sorted(gap)[0]
    assert any(t["tech_id"] == gap[first_gap] for t in by_cat["tech"])  # "A/B"로 합쳐 와도 A에 저장


def test_추천학습_스트리밍도_마지막에_DB_저장_결과로_교체(road, ai_users, target, admin, fake):
    a, _ = ai_users
    events = _ndjson(road.post("/api/roadmap/learning/stream", headers=a.headers, json={"job_id": target["job_id"]}))
    done = events[-1]
    assert done["type"] == "done" and all(isinstance(t["id"], int) for t in done["todos"])  # 화면용 임시 id가 아니라 DB id
    saved_ids = {r["id"] for r in admin.table("learning_todo").select("id").eq("user_id", a.id).eq("job_id", target["job_id"]).execute().data}
    assert {t["id"] for t in done["todos"]} == saved_ids  # 다시 만들면 예전 할 일은 교체


# ---------------------------------------------------------------------------
# 챗봇 (chat.py) — 가짜 Gemini가 "도구 호출"을 흉내 내서 실제 DB 검색 함수를 부른다
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def chat_client():
    from fastapi.testclient import TestClient

    return TestClient(chat.app)


def test_챗봇이_DB의_내_스펙을_읽고_실제_공고를_조건대로_검색(chat_client, ai_users, monkeypatch):
    a, _ = ai_users
    seen = {}

    def fake_generate(**kwargs):
        seen["system"] = kwargs["config"].system_instruction
        chat.search_jobs(["백엔드"], career="신입", location="서울", count=3)  # Gemini가 도구를 부른 것처럼
        return SimpleNamespace(text="서울 신입 백엔드 공고를 찾았어요.", automatic_function_calling_history=[])

    monkeypatch.setattr(chat, "_generate_content", fake_generate)
    # 질문 임베딩도 가짜(고정 벡터) — 벡터 검색 결과도 실제 DB의 match_jobs가 신입·서울 조건으로 거르는지 아래에서 같이 확인
    monkeypatch.setattr(chat, "_embed_query", lambda text: [1.0] + [0.0] * (chat.EMBED_DIM - 1))
    res = chat_client.post("/api/chat", headers=a.headers, json={"message": "서울 신입 백엔드 공고 3개", "history": []})
    cards = res.json()["jobs"]

    assert res.status_code == 200
    assert all(name in seen["system"] for name in a.owned)  # 내 기술을 DB에서 읽어 시스템 프롬프트에 넣음
    assert 0 < len(cards) <= 3
    assert all(c["career"].startswith("0") for c in cards)  # 신입 = 연차가 0부터 시작(예전엔 "신입" 문자열로 찾아 0건)
    assert all("서울" in (c["location"] or "") for c in cards)


def test_챗봇은_화면에_보여준_공고만_상세_조회(chat_client, ai_users, target, admin, monkeypatch):
    a, _ = ai_users
    other = admin.table("job").select("id").neq("id", target["job_id"]).limit(1).execute().data[0]["id"]
    results = []

    def fake_generate(**kwargs):
        results.append(chat.get_job_detail(target["job_id"]))  # 화면에 보여준 공고
        results.append(chat.get_job_detail(other))  # 보여준 적 없는 공고(예: "두 번째"를 번호로 착각)
        return SimpleNamespace(text="자격 요건은 이래요.", automatic_function_calling_history=[])

    monkeypatch.setattr(chat, "_generate_content", fake_generate)
    history = [{"role": "user", "text": "공고 찾아줘"}, {"role": "ai", "text": "카드예요", "jobs": [{"id": target["job_id"]}]}]
    assert chat_client.post("/api/chat", headers=a.headers, json={"message": "첫 번째 공고 자격 요건", "history": history}).status_code == 200

    assert results[0]["found"] is True and results[0]["sections"]
    assert set(results[0]["matchedSkills"]) <= a.owned  # 내 스펙과 겹치는 기술은 DB 기준
    assert results[1]["found"] is False


def test_챗봇_로그인_없이는_불가(chat_client):
    assert chat_client.post("/api/chat", json={"message": "안녕"}).status_code == 401


# ---------------------------------------------------------------------------
# 추천 공고 (match.py) — 임베딩만 가짜
# ---------------------------------------------------------------------------
def test_추천_공고_계산하고_저장한_뒤_조회(ai_users, admin, monkeypatch):
    from fastapi.testclient import TestClient

    a, _ = ai_users
    monkeypatch.setattr(match, "embed_many", lambda texts, max_chars=1000: [[1.0, 0.0] for _ in texts])
    client = TestClient(match.app)

    results = client.post("/api/match", headers=a.headers, json={"limit": 5}).json()

    assert 0 < len(results) <= 5
    assert [r["totalScore"] for r in results] == sorted((r["totalScore"] for r in results), reverse=True)
    assert all(r["matchedTechNames"] and set(r["matchedTechNames"]) <= a.owned for r in results)  # 내 기술이 겹치는 공고만 후보
    saved = admin.table("matchresult").select("job_id").eq("user_id", a.id).execute().data
    assert {r["job_id"] for r in saved} == {r["job_id"] for r in results}
    top = client.get("/api/match/top?size=5", headers=a.headers).json()
    assert [r["job_id"] for r in top] == [r["job_id"] for r in results]  # 저장된 순서 그대로 조회


# ---------------------------------------------------------------------------
# 이력서 PDF 분석 (parse-pdf.py) — 실제 PDF에서 글자를 뽑아 Gemini에 넘기는지
# ---------------------------------------------------------------------------
def _pdf(text):
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), text)
    return doc.tobytes()


def test_이력서_PDF에서_글자를_뽑아_분석(parse_pdf, ai_users, monkeypatch):
    from fastapi.testclient import TestClient

    a, _ = ai_users
    seen = {}

    def fake_generate(**kwargs):
        seen["text"] = kwargs["contents"]
        return SimpleNamespace(text=json.dumps({"personal": {"name": "Hong Gildong"}, "skills": [{"period": "Python"}]}))

    monkeypatch.setattr(parse_pdf, "_generate_content", fake_generate)
    client = TestClient(parse_pdf.app)
    headers = {**a.headers, "Content-Type": "application/pdf"}

    res = client.post("/api/parse-pdf", headers=headers, content=_pdf("Hong Gildong / Backend developer / Python, FastAPI, PostgreSQL"))
    assert res.status_code == 200
    assert "Backend developer" in seen["text"]  # PDF 글자가 실제로 추출돼 넘어감
    assert res.json()["skills"][0]["period"] == "Python"

    assert client.post("/api/parse-pdf", headers=headers, content=b"").status_code == 400
    assert client.post("/api/parse-pdf", headers=headers, content=_pdf("hi")).status_code == 422  # 글자가 거의 없음(스캔본)
    assert client.post("/api/parse-pdf", headers={"Content-Type": "application/pdf"}, content=_pdf("x" * 80)).status_code == 401
