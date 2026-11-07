"""과제 중심 단계형 학습 계획(2026-11-07) 단위테스트 — docs/research/관련연구_및_평가설계.md 6-5.

0 입력(프로필) → 1 공통 과제 검사 → 2 출발 수준 → 3 순서 → 4 할 일 설명 → 5 코드 검사·판정·다시 쓰기 → 6 검증된 자료 링크.
Gemini와 DB는 전부 가짜 — 실제로 부르지 않는다(부르면 테스트가 느려지고 결과가 매번 달라진다).
"""

from types import SimpleNamespace

import pytest

import roadmap
from test_roadmap_speed import FakeDB, FakeQuery

GAP = {"TypeScript": 1, "Docker": 2, "Linux": 3}


# ---------------------------------------------------------------------------
# 2단계 출발 수준
# ---------------------------------------------------------------------------
def test_관련_기술을_가졌으면_기초_생략_적어둔_수준도_같이():
    levels = roadmap._start_levels(["TypeScript", "Docker"], [{"name": "javascript", "level": "중급, 토이 프로젝트 2개"}])
    assert levels["TypeScript"].startswith("기초 생략") and "javascript(중급, 토이 프로젝트 2개)" in levels["TypeScript"]
    assert levels["Docker"] == "입문"


def test_관련표에_없는_기술은_입문():
    assert roadmap._start_levels(["물류"], [{"name": "Excel", "level": ""}]) == {"물류": "입문"}


# ---------------------------------------------------------------------------
# 1단계 공통 과제 검사 + 3단계 순서
# ---------------------------------------------------------------------------
ANCHOR = {
    "title": "서버 비용 대시보드",
    "goal": "공고의 비용 분석 업무를 본뜸",
    "components": [
        {"name": "수집 서버", "skills": ["Docker", "Linux/UNIX"], "description": "컨테이너로 수집기 실행"},
        {"name": "대시보드 화면", "skills": ["TypeScript", "없는기술"], "description": "비용 차트"},
    ],
}


def test_과제_기술이름을_목록이름으로_맞추고_빠진_기술을_남김():
    anchor = roadmap._check_anchor(ANCHOR, ["TypeScript", "Docker", "Linux", "Go"], unlisted=[])
    assert anchor["components"][0]["skills"] == ["Docker", "Linux"]  # "Linux/UNIX" → "Linux"
    assert anchor["components"][1]["skills"] == ["TypeScript"]  # 목록에 없는 이름은 버림
    assert anchor["uncovered"] == ["Go"]


def test_업무_연결_없는_기술은_과제에_없어도_빠진_것으로_안_침():
    assert roadmap._check_anchor(ANCHOR, ["Docker", "Go"], unlisted=["Go"])["uncovered"] == []


@pytest.mark.parametrize("bad", [None, [], {"title": ""}, {"title": "과제", "components": []}, {"title": "과제", "components": ["x"]}])
def test_과제_형식이_틀리면_None(bad):
    assert roadmap._check_anchor(bad, ["Docker"], []) is None


def test_순서는_과제_순서를_기본으로_계층을_아는_기술은_언어_먼저_배포_나중():
    anchor = roadmap._check_anchor(ANCHOR, ["TypeScript", "Go", "Docker", "Linux"], unlisted=[])
    # 과제 순서로는 Docker, Linux(수집 서버) → TypeScript(화면) → Go(과제 밖)지만, 언어(TS·Go)가 배포·인프라(Docker·Linux)보다 먼저
    assert roadmap._order_techs(["TypeScript", "Go", "Docker", "Linux"], anchor) == ["TypeScript", "Go", "Docker", "Linux"]
    assert roadmap._order_techs(["B", "A"], None) == ["B", "A"]  # 표에 없는 기술은 순서 그대로


def test_평가에서_나온_어색한_순서가_바로잡힘():
    # 백엔드 공고: JPA가 AWS 배포 뒤로 갔다 / 프론트 공고: Ubuntu 배포를 Django API보다 먼저
    assert roadmap._order_techs(["Java", "Spring Framework", "Kotlin", "AWS", "JPA"], None) == ["Java", "Kotlin", "Spring Framework", "JPA", "AWS"]
    assert roadmap._order_techs(["GitHub", "JIRA", "Ubuntu", "Django", "MySQL", "PHP"], None) == ["GitHub", "JIRA", "PHP", "Django", "MySQL", "Ubuntu"]


def test_선수_기술이_뒤에_있으면_그_뒤로():
    assert roadmap._order_techs(["Next.js", "React"], None) == ["React", "Next.js"]  # 같은 계층이어도 선수 관계
    assert roadmap._order_techs(["Kotlin", "Java"], None) == ["Java", "Kotlin"]
    assert roadmap._order_techs(["Kubernetes", "물류", "Docker"], None) == ["물류", "Docker", "Kubernetes"]


def test_선수_관계_표는_비대칭_비반사_사이클_없음():
    # Liang et al. 2015의 선수 관계 성질 — 사이클이 있으면 순서를 정할 수 없다
    graph = {roadmap._tech_key(k): {roadmap._tech_key(v) for v in vs} for k, vs in roadmap.TECH_PREREQS.items()}
    assert all(k not in vs for k, vs in graph.items())  # 비반사
    seen, stack = set(), set()

    def visit(node):
        assert node not in stack, f"사이클: {node}"
        if node in seen:
            return
        stack.add(node)
        for nxt in graph.get(node, ()):
            visit(nxt)
        stack.discard(node)
        seen.add(node)

    for node in graph:
        visit(node)


# ---------------------------------------------------------------------------
# 4단계 할 일 설명 + 6단계 자료 링크
# ---------------------------------------------------------------------------
def test_할일_설명은_목표_근거_산출물_완료기준_자료순():
    parts = roadmap._todo_parts({"todo": "(2일) 타입 정의", "goal": "구현할 수 있다", "why": "비용 데이터", "output": "types.ts", "check": "tsc 통과"})
    assert roadmap._todo_detail(parts, "https://x") == (
        "목표: 구현할 수 있다\n왜 필요한가: 비용 데이터\n산출물: types.ts\n완료 기준: tsc 통과\n자료: https://x"
    )


def test_예전_형식_문자열_할일도_받음():
    assert roadmap._todo_parts("(1일) 문서 읽기") == {"todo": "(1일) 문서 읽기"}
    assert roadmap._todo_detail({"todo": "x"}) == ""


def test_자료_링크는_기술마다_첫_할일에만_그리고_모든_줄에_detail_칸():
    items = [{"techName": "Docker", "stages": [
        {"stage": "학습", "todos": [{"todo": "(1일) 이미지 이해", "output": "메모", "check": "설명 가능"}, "(1일) 예전 형식"]},
    ]}]
    rows = roadmap._plan_rows("u", 10, GAP, items)
    assert roadmap.LEARNING_RESOURCES["Docker"] in rows[0]["detail"]
    assert rows[1]["detail"] is None
    # Supabase는 여러 줄을 한 번에 넣을 때 모든 줄의 칸 구성이 같아야 한다
    anchor_rows = roadmap._anchor_row("u", 10, roadmap._check_anchor(ANCHOR, list(GAP), []))
    suggestion_rows = roadmap._suggestion_rows("u", 10, {"certificates": ["정보처리기사"], "projects": []}, 5)
    assert {frozenset(r) for r in rows + anchor_rows + suggestion_rows} == {frozenset(rows[0])}


def test_검증된_자료_목록은_전부_https():
    assert roadmap.LEARNING_RESOURCES and all(u.startswith("https://") for u in roadmap.LEARNING_RESOURCES.values())


def test_공통_과제는_project_한줄로_맨앞():
    row = roadmap._anchor_row("u", 10, roadmap._check_anchor(ANCHOR, list(GAP), []))[0]
    assert (row["category"], row["stage"], row["content"], row["step_order"]) == ("project", "공통 과제", "서버 비용 대시보드", 0)
    assert "1. 수집 서버" in row["detail"]
    assert roadmap._anchor_row("u", 10, None) == []


# ---------------------------------------------------------------------------
# 5단계 코드 검사
# ---------------------------------------------------------------------------
def _item(name, stages):
    return {"techName": name, "stages": stages}


GOOD = {"todo": "(2일) 컨테이너화", "output": "Dockerfile", "check": "docker run 성공"}


def test_코드검사_빠진_기술_막연한_할일_과제단계_없음():
    anchor = roadmap._check_anchor(ANCHOR, ["Docker", "TypeScript"], [])
    problems = roadmap._validate_plan(
        [_item("Docker", [{"stage": "학습", "todos": [GOOD, "(1일) 문서 읽기"]}])], ["Docker", "TypeScript"], anchor
    )
    assert any("계획이 빠진 기술: TypeScript" in p for p in problems)
    assert any("Docker: 산출물이나 완료 기준이 없는 할 일 — (1일) 문서 읽기" in p for p in problems)
    assert any("Docker: 공통 과제에 들어가는 기술인데 '과제' 단계가 없음" in p for p in problems)


def test_코드검사_통과():
    anchor = roadmap._check_anchor(ANCHOR, ["Docker"], [])
    plan = [_item("Docker", [{"stage": "실습", "todos": [GOOD]}, {"stage": "과제", "todos": [GOOD]}])]
    assert roadmap._validate_plan(plan, ["Docker"], anchor) == []


# ---------------------------------------------------------------------------
# 5단계 판정·다시 쓰기
# ---------------------------------------------------------------------------
PASSING = [_item("Docker", [{"stage": "과제", "todos": [GOOD]}])]


def _review(monkeypatch, judgement, plan=PASSING, rewritten=None):
    calls = []
    monkeypatch.setattr(roadmap, "_judge_learning_plan", lambda *a: judgement)

    def fake_rewrite(prompt, items, problems, judged, tech_by_name, levels=None):
        calls.append((problems, judged))
        return rewritten or [_item("Docker", [{"stage": "과제", "todos": [{**GOOD, "todo": "(2일) 다시 쓴 할 일"}]}])]

    monkeypatch.setattr(roadmap, "_rewrite_plan", fake_rewrite)
    anchor = roadmap._check_anchor(ANCHOR, ["Docker"], [])
    final, review = roadmap._review_plan("p", {}, plan, ["Docker"], {"Docker": "입문"}, anchor, {"Docker": 2})
    return final, review, calls


def test_판정_통과하고_문제없으면_다시_안_씀(monkeypatch):
    final, review, calls = _review(monkeypatch, {"job": 8, "level": 9, "concrete": 7, "feedback": "", "passed": True})
    assert final is PASSING and calls == [] and review["rewritten"] is False


def test_판정이_기준_미만이면_피드백_붙여_한_번_다시_씀(monkeypatch):
    judged = {"job": 4, "level": 8, "concrete": 8, "feedback": "게시판 말고 비용 화면으로", "passed": False}
    final, review, calls = _review(monkeypatch, judged)
    assert len(calls) == 1 and calls[0][1]["feedback"] == "게시판 말고 비용 화면으로"
    assert final[0]["stages"][0]["todos"][0]["todo"] == "(2일) 다시 쓴 할 일" and review["rewritten"] is True


def test_판정이_실패해도_코드검사_문제가_있으면_다시_씀(monkeypatch):
    plan = [_item("Docker", [{"stage": "학습", "todos": ["(1일) 문서 읽기"]}])]
    _final, review, calls = _review(monkeypatch, None, plan=plan)
    assert len(calls) == 1 and calls[0][0] and review["rewritten"] is True


def test_2일보다_긴_할일은_코드검사에서_걸림():
    plan = [_item("Docker", [{"stage": "실습", "todos": [{**GOOD, "todo": "(7일) EC2 서버 구축"}, {**GOOD, "todo": "(2~3일) 배포"}, GOOD]}])]
    problems = roadmap._validate_plan(plan, ["Docker"], None)
    assert problems == ["Docker: 2일보다 긴 할 일(하루치로 나눌 것) — (7일) EC2 서버 구축, (2~3일) 배포"]


def test_다시_쓴_계획이_코드검사에서_더_나쁘면_처음_계획(monkeypatch):
    # 실제 생성 확인(FinOps 공고)에서 다시 쓰다가 "과제" 단계가 빠진 일이 있었다
    judged = {"job": 4, "level": 8, "concrete": 8, "feedback": "업무와 연결", "passed": False}
    worse = [_item("Docker", [{"stage": "학습", "todos": ["(1일) 막연한 할 일"]}])]
    final, review, calls = _review(monkeypatch, judged, rewritten=worse)
    assert len(calls) == 1 and final is PASSING and review["rewritten"] is False and review["problems_after"]


def test_판정_입력에_부족한_기술_목록이_들어감(monkeypatch):
    seen = {}
    monkeypatch.setattr(roadmap, "_generate_content",
                        lambda **k: seen.update(k) or SimpleNamespace(text='{"job": 8, "level": 8, "concrete": 8}'))
    roadmap._judge_learning_plan({}, PASSING, {"Docker": "입문", "AWS": "입문"}, None)
    assert "[부족한 기술] Docker, AWS" in seen["contents"]
    assert "바꿀 수 없습니다" in roadmap.LEARNING_JUDGE_PROMPT  # 목록 밖 기술을 배우라고 하지 않게


def test_판정_점수는_가장_낮은_기준으로_통과_여부(monkeypatch):
    monkeypatch.setattr(roadmap, "_generate_content",
                        lambda **k: SimpleNamespace(text='{"job": 9, "level": 6, "concrete": 9, "feedback": "기초 반복"}'))
    judged = roadmap._judge_learning_plan({}, PASSING, {"Docker": "입문"}, None)
    assert judged["passed"] is False and judged["level"] == 6


def test_판정_응답이_이상하면_None(monkeypatch):
    monkeypatch.setattr(roadmap, "_generate_content", lambda **k: SimpleNamespace(text="[1, 2]"))
    assert roadmap._judge_learning_plan({}, PASSING, {}, None) is None


def test_다시_쓰기가_실패하면_처음_계획(monkeypatch):
    def boom(**k):
        raise RuntimeError("503")
    monkeypatch.setattr(roadmap, "_generate_content", boom)
    assert roadmap._rewrite_plan("p", PASSING, ["문제"], None, {"Docker": 2}) is PASSING


# ---------------------------------------------------------------------------
# 전체 흐름(스트리밍) — 과제가 맨 앞에 저장되고, 화면 이벤트 모양은 예전과 같음
# ---------------------------------------------------------------------------
def test_스트리밍_전체_흐름(monkeypatch):
    db = FakeDB({"roadmap": [{"tech_id": 2, "techstack": {"name": "Docker"}}], "job": {"title": "인프라"}})
    monkeypatch.setattr(roadmap, "_db", lambda: db)
    monkeypatch.setattr(roadmap, "_get_or_create_accepted_profile", lambda job_id, job: "")
    monkeypatch.setattr(roadmap, "_learner_profile", lambda uid: {"owned": [], "projects": "", "career": "신입"})
    monkeypatch.setattr(roadmap, "_generate_anchor_project",
                        lambda job, names, unlisted, profile, depth="project": roadmap._check_anchor(ANCHOR, names, unlisted))
    monkeypatch.setattr(roadmap, "_review_plan", lambda prompt, job, items, *a: (items, {}))
    prompts = []

    def fake_stream(**k):
        prompts.append(k["contents"])
        return iter(['{"techName": "Docker", "stages": [{"stage": "과제", "todos": [' + __import__("json").dumps(GOOD, ensure_ascii=False) + ']}]}'])

    monkeypatch.setattr(roadmap, "_stream_content", fake_stream)

    events = list(roadmap._learning_events("u", 10))

    assert "[공통 과제]\n서버 비용 대시보드" in prompts[0] and "- Docker: 입문" in prompts[0]
    assert [e["type"] for e in events] == ["status", "status", "tech", "status", "done"]
    assert events[2]["stages"] == [{"stage": "과제", "todos": ["(2일) 컨테이너화"]}]  # 화면 이벤트는 예전처럼 제목 문자열
    todos = events[-1]["todos"]
    assert [(t["category"], t["content"]) for t in todos] == [("project", "서버 비용 대시보드"), ("tech", "(2일) 컨테이너화")]
    assert "산출물: Dockerfile" in todos[1]["detail"] and roadmap.LEARNING_RESOURCES["Docker"] in todos[1]["detail"]


def test_detail_칸이_없는_DB면_설명_없이_저장(monkeypatch):
    db = FakeDB()
    attempts = []
    original = FakeQuery.insert

    def insert(self, rows, **k):
        attempts.append(rows)
        if len(attempts) == 1:
            raise RuntimeError("Could not find the 'detail' column of 'learning_todo'")
        return original(self, rows, **k)

    monkeypatch.setattr(FakeQuery, "insert", insert)
    monkeypatch.setattr(roadmap, "_db", lambda: db)
    rows = roadmap._plan_rows("u", 10, GAP, [_item("Docker", [{"stage": "과제", "todos": [GOOD]}])])
    todos = roadmap._save_learning("u", 10, rows, GAP)
    assert "detail" in attempts[0][0] and "detail" not in attempts[1][0]
    assert todos[0]["content"] == "(2일) 컨테이너화" and todos[0]["detail"] == ""


# ---------------------------------------------------------------------------
# 내용 먼저, 기간은 시간으로(2026-11-07) — 하루 2시간 기준
# ---------------------------------------------------------------------------
def test_추천학습도_시간으로_기간_계산():
    item = roadmap._apply_hours({"techName": "Docker", "stages": [{"stage": "실습", "todos": [
        {"todo": "Dockerfile 작성", "hours": 3}, {"todo": "(9일) 표시 무시", "hours": 1}, {"todo": "시간 없음"}, "(2일) 예전 형식"]}]})
    # 실습 단계는 처음 배우는 기술이면 최소 4시간(MIN_TODO_HOURS) — 3시간, 1시간으로 적어도 4시간(2일)으로
    assert [roadmap._todo_parts(t)["todo"] for t in item["stages"][0]["todos"]] == [
        "(2일) Dockerfile 작성", "(2일) 표시 무시", "시간 없음", "(2일) 예전 형식"]


def test_받을_때_시간이_기간으로_바뀜():
    items = []
    accepted = roadmap._accept_plan_item(
        {"techName": "docker", "stages": [{"stage": "과제", "todos": [{**GOOD, "todo": "컨테이너화", "hours": 5}]}]}, GAP, items)
    assert accepted["stages"][0]["todos"][0]["todo"] == "(3일) 컨테이너화"  # 과제 단계 최소 6시간


def test_관련_기술을_알면_최소_시간이_낮음():
    item = {"techName": "TypeScript", "stages": [{"stage": "학습", "todos": [{"todo": "타입 차이", "hours": 1}]}]}
    assert roadmap._apply_hours(item, level="입문")["stages"][0]["todos"][0]["todo"] == "(2일) 타입 차이"  # 3시간
    assert roadmap._apply_hours(item, level="기초 생략 — 관련 기술 보유: JavaScript")["stages"][0]["todos"][0]["todo"] == "(1일) 타입 차이"  # 2시간


def test_판정에_일정_현실성_기준(monkeypatch):
    monkeypatch.setattr(roadmap, "_generate_content",
                        lambda **k: SimpleNamespace(text='{"job": 9, "level": 9, "concrete": 9, "time": 5, "feedback": "기초 2일은 빠듯"}'))
    judged = roadmap._judge_learning_plan({}, PASSING, {"Docker": "입문"}, None)
    assert judged["time"] == 5 and judged["passed"] is False


def test_다시_쓰다가_빠뜨린_기술은_처음_계획에서_채움(monkeypatch):
    judged = {"job": 4, "level": 8, "concrete": 8, "feedback": "업무와 연결", "passed": False}
    plan = [_item("Docker", [{"stage": "과제", "todos": [GOOD]}]), _item("AWS", [{"stage": "실습", "todos": [GOOD]}])]
    rewritten_only_docker = [_item("Docker", [{"stage": "과제", "todos": [{**GOOD, "todo": "(2일) 다시 씀"}]}])]
    monkeypatch.setattr(roadmap, "_judge_learning_plan", lambda *a: judged)
    monkeypatch.setattr(roadmap, "_rewrite_plan", lambda *a, **k: rewritten_only_docker)
    final, review = roadmap._review_plan("p", {}, plan, ["Docker", "AWS"], {}, None, {"Docker": 2, "AWS": 1})
    assert [it["techName"] for it in final] == ["Docker", "AWS"] and review["rewritten"] is True
    assert final[0]["stages"][0]["todos"][0]["todo"] == "(2일) 다시 씀"  # 다시 쓴 기술은 새 내용, 빠진 AWS는 처음 계획


# ---- 목표 깊이 (2026-11-07) ----
def test_깊이_값_정리와_프롬프트_줄():
    assert roadmap.depth_key("basic") == "basic" and roadmap.depth_key("엉뚱") == "project" and roadmap.depth_key(None) == "project"
    assert "맛보기" in roadmap.depth_line("basic") and "실무 대비" in roadmap.depth_line("job")
    prompt = roadmap._learning_prompt({"title": "SE"}, {"Docker": 1}, depth="job")
    assert "[목표 깊이] 실무 대비" in prompt


def test_맛보기는_과제_단계_없어도_통과():
    anchor = {"title": "t", "goal": "g", "components": [{"name": "c", "skills": ["Docker"], "description": "d"}]}
    todo = {"todo": "(1일) 개념", "hours": 2, "output": "o", "check": "c"}
    plan = [{"techName": "Docker", "stages": [{"stage": "학습", "todos": [todo]}]}]
    assert any("과제" in p for p in roadmap._validate_plan(plan, ["Docker"], anchor))
    assert not any("과제" in p for p in roadmap._validate_plan(plan, ["Docker"], anchor, "basic"))


def test_공통_과제_설명_맨_위에_깊이와_도달_수준():
    anchor = {"title": "t", "goal": "목표", "depth": "basic", "outcome": "개념 설명 가능", "beyond": "운영 경험",
              "components": [{"name": "c", "skills": ["Docker"], "description": "d"}]}
    detail = roadmap._anchor_row("u", 1, anchor)[0]["detail"]
    lines = detail.splitlines()
    assert lines[:3] == ["목표 깊이: 맛보기", "이 계획을 마치면: 개념 설명 가능", "실무 수준까지 더 필요한 것: 운영 경험"]


def test_공통_과제_검사가_도달_수준을_남김():
    raw = {"title": "t", "goal": "g", "outcome": "o", "beyond": "b", "components": [{"name": "c", "skills": ["Docker"], "description": "d"}]}
    checked = roadmap._check_anchor(raw, ["Docker"], [])
    assert checked["outcome"] == "o" and checked["beyond"] == "b"
