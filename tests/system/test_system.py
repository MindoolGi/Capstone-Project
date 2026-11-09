"""시스템 테스트 — 한 사용자가 서비스를 처음부터 끝까지 쓰는 흐름을 실제 화면·실제 DB·실제 Gemini로 따라간다.

시나리오 번호(S01~S22) 순서대로 이어진다: 로그인 → 프로필 → 스펙 등록 → 이력서 PDF 분석 → 챗봇 공고 추천 →
비교분석 → 추천 공고 → 추천학습 → 캘린더 → 오늘 할 학습 → 채용공고 DB → 목표기업 삭제 → 모바일 → 로그아웃.
앞 단계가 만든 데이터(스펙, 목표기업, 학습 계획)를 뒤 단계가 쓴다. 준비·실행 방법은 conftest.py.

AI 답은 매번 달라서 문장을 비교하지 않는다. 대신 "화면에 결과가 떴는가 + DB에 저장됐는가 + 우리 규칙(개수·형식)을
지켰는가"를 본다. 이메일 인증번호가 필요한 회원가입·비밀번호 찾기·비밀번호 변경은 자동화하지 않았다(결과서에 수동 항목으로).
"""

import os
import time
from datetime import date

import fitz
import httpx
import pytest
from playwright.sync_api import expect

from live_helpers import TempUser

pytestmark = pytest.mark.skipif(os.environ.get("RUN_SYSTEM") != "1", reason="RUN_SYSTEM=1일 때만(실제 DB + Gemini + 브라우저)")

AI_TIMEOUT = 180_000  # Gemini가 느릴 때(대체 모델 전환 포함) 비교분석이 30초를 넘긴 기록이 있어 넉넉히
NAME = "시스템사용자"  # 이름은 공백 없이 한글·영문 2~10자(마이페이지 검사 규칙)
state = {}  # 앞 시나리오가 만든 값(공고 id 등)을 뒤 시나리오에 넘긴다


def _wait_until(check, timeout=15):
    """화면 동작 뒤 DB가 바뀌길 기다린다. Supabase 연결이 가끔 순간적으로 끊겨서(SSL 핸드셰이크 시간 초과) 그건 다시 시도한다."""
    end = time.time() + timeout
    while time.time() < end:
        try:
            if check():
                return True
        except httpx.TransportError:
            pass
        time.sleep(0.5)
    return False


def _resume_pdf(path):
    """텍스트 레이어가 있는 간단한 이력서 PDF(한글)를 만든다 — 실제 사용자가 올리는 PDF와 같은 형식."""
    doc = fitz.open()
    page = doc.new_page()
    lines = [
        "이력서",
        "이름: 김테스트   생년월일: 2001-03-15   연락처: 010-0000-0000   주소: 경기도 용인시",
        "학력: 강남대학교 소프트웨어전공 (2020.03 ~ 2027.02), 학점 3.8",
        "경력: 퓨처랩 백엔드 인턴 (2025.07 ~ 2025.12) - Spring Boot API 개발",
        "프로젝트: 취업 역량 분석 서비스 (2026.03 ~ 2026.11) - FastAPI, PostgreSQL",
        "보유 기술: Java, Spring Boot, Python, PostgreSQL",
        "자격증: 정보처리기사 (2026.06, 한국산업인력공단)",
    ]
    for i, line in enumerate(lines):
        page.insert_text((50, 70 + i * 28), line, fontname="korea", fontsize=11)
    doc.save(path)


@pytest.fixture(scope="module")
def user(system_env):
    u = TempUser(system_env["core"], system_env["admin"], "sys")
    system_env["admin"].table("user").update({"name": NAME}).eq("id", u.id).execute()
    yield u
    try:
        system_env["admin"].storage.from_("avatars").remove([f"{u.id}/avatar"])
    finally:
        system_env["admin"].auth.admin.delete_user(u.id)  # 딸린 데이터는 FK cascade


def _login(browser, base, user, **context_args):
    context = browser.new_context(locale="ko-KR", **context_args)
    page = context.new_page()
    page.set_default_timeout(20_000)
    page.on("dialog", lambda d: d.accept())  # 삭제 확인창 등은 모두 "확인"
    page.goto(base)
    page.get_by_role("button", name="지금 시작하기").click()
    page.get_by_placeholder("이메일").fill(user.email)
    page.get_by_placeholder("비밀번호").fill(user.password)
    page.get_by_role("button", name="로그인").click()
    return context, page


@pytest.fixture(scope="module")
def page(browser, system_env, user):
    context, pg = _login(browser, system_env["base"], user, viewport={"width": 1440, "height": 900})
    pg.locator(".profile-name", has_text=NAME).first.wait_for()
    yield pg
    context.close()


def _go(page, group, item=None):
    """왼쪽 메뉴: 하위 항목은 그룹에 마우스를 올려야 펼쳐진다. 하위가 없는 그룹(채용공고 DB)은 바로 누른다."""
    button = page.locator(".menu").get_by_role("button", name=group, exact=True)
    if item is None:
        button.click()
        return
    button.hover()
    page.get_by_role("link", name=item, exact=True).click()


def _sidebar(page, title):
    return page.locator(".sidebar-block", has_text=title).first


def _wait_analysis(page):
    """비교분석은 코멘트를 써지는 대로 보여주므로(스트리밍) "다시 분석하기"가 다시 켜질 때까지 = 생성·저장이 끝날 때까지 기다린다."""
    page.locator(".roadmap-comment-text").wait_for(timeout=AI_TIMEOUT)
    expect(page.get_by_role("button", name="다시 분석하기")).to_be_enabled(timeout=AI_TIMEOUT)


def _job_label(admin, job_id):
    job = admin.table("job").select("title,company(name)").eq("id", job_id).execute().data[0]
    return f"{job['company']['name']} · {job['title']}", job["title"]


# --- 계정·프로필 ---------------------------------------------------------------------------------------------


def test_S01_틀린_비밀번호로는_로그인되지_않는다(browser, system_env, user):
    context = browser.new_context(locale="ko-KR")
    pg = context.new_page()
    pg.goto(system_env["base"])
    pg.get_by_role("button", name="지금 시작하기").click()
    pg.get_by_placeholder("이메일").fill(user.email)
    pg.get_by_placeholder("비밀번호").fill("wrong-password-123")
    pg.get_by_role("button", name="로그인").click()
    pg.locator(".form-error").wait_for()
    assert pg.locator(".profile-name").count() == 0
    context.close()


def test_S02_로그인하면_메인에_내_이름과_빈_상태_안내가_보인다(page):
    assert page.locator(".profile-name").first.inner_text() == NAME
    _sidebar(page, "🎯 목표 기업").get_by_text("아직 설정한 목표 기업이 없어요").wait_for()
    _sidebar(page, "🛠️ 내 스펙").get_by_text("아직 등록한 기술이 없어요").wait_for()


def test_S03_마이페이지에서_이름을_바꾸면_DB와_사이드바에_반영된다(page, user):
    _go(page, "내 정보", "정보 수정")
    page.locator(".mypage-row-button", has_text="이름").click()
    page.locator(".name-modal-fields input").fill("테스터")
    page.locator(".avatar-modal .primary").click()
    assert _wait_until(lambda: user.select("user", f"id=eq.{user.id}")[0]["name"] == "테스터")
    page.locator(".profile-name", has_text="테스터").wait_for()
    # 뒤 시나리오가 이름으로 화면을 찾으니 원래대로
    page.locator(".mypage-row-button", has_text="이름").click()
    page.locator(".name-modal-fields input").fill(NAME)
    page.locator(".avatar-modal .primary").click()
    page.locator(".profile-name", has_text=NAME).wait_for()


def test_S04_프로필_사진을_올리면_저장소에_올라가고_주소가_저장된다(page, user, tmp_path):
    png = tmp_path / "avatar.png"
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 64, 64), False)
    pix.set_rect(pix.irect, (20, 60, 120))
    pix.save(png)
    page.get_by_role("button", name="프로필 사진 변경").click()
    page.locator(".avatar-modal input[type=file]").set_input_files(str(png))
    page.locator(".avatar-modal .primary").click()
    assert _wait_until(lambda: (user.select("user", f"id=eq.{user.id}")[0]["avatar_url"] or "").count("/avatars/") == 1)


def test_S05_사이드바에서_자기소개를_저장하면_DB에_반영된다(page, user):
    page.locator(".profile-desc").click()
    page.locator(".bio-editor textarea").fill("백엔드 개발자를 준비하는 소프트웨어전공 4학년입니다.")
    page.locator(".bio-editor .primary").click()
    assert _wait_until(lambda: "백엔드 개발자" in (user.select("user", f"id=eq.{user.id}")[0]["bio"] or ""))


# --- 스펙·이력서 --------------------------------------------------------------------------------------------


def test_S06_경력_수정에서_기술과_프로젝트를_추가하면_마스터_풀에_저장된다(page, user):
    _go(page, "내 정보", "경력 수정")
    for name in ["자바", "Python", "SQL"]:
        page.get_by_role("button", name="+ 기술 추가").click()
        box = page.locator(".spec-pool-new-item")
        box.get_by_placeholder("기술명").fill(name)
        box.get_by_placeholder("기술명").press("Escape")  # 자동완성 목록 닫기
        box.get_by_role("button", name="추가").click()
        box.wait_for(state="detached")
    page.get_by_role("button", name="+ 프로젝트 추가").click()
    box = page.locator(".spec-pool-new-item")
    box.get_by_placeholder("프로젝트명").fill("취업 역량 분석 서비스")
    box.get_by_placeholder("주요 역할 / 사용 기술").fill("FastAPI 백엔드와 PostgreSQL 설계를 맡음")
    box.get_by_role("button", name="추가").click()
    box.wait_for(state="detached")

    techs = {r["techstack"]["name"] for r in user.select("usertech", "select=techstack(name)")}
    assert {"Java", "Python", "SQL"} <= techs  # "자바"는 공고와 같은 "Java"로 저장(별칭 정규화)
    assert [p["title"] for p in user.select("project", "select=title")] == ["취업 역량 분석 서비스"]
    _go(page, "내 정보", "정보 수정")  # 화면을 바꾸면 사이드바가 다시 읽는다
    _sidebar(page, "🛠️ 내 스펙").locator("li", has_text="Java").wait_for()


def test_S07_이력서를_만들고_PDF를_올리면_AI가_분석해_채우고_저장된다(page, user, tmp_path):
    pdf = tmp_path / "resume.pdf"
    _resume_pdf(pdf)
    _go(page, "내 정보", "이력서 업로드")
    page.get_by_role("button", name="+ 새 이력서 만들기").click()
    page.get_by_placeholder("이력서 이름 (예: 카카오 지원용)").fill("백엔드 지원용")
    page.get_by_role("button", name="만들기").click()
    page.locator(".resume-head-title", has_text="백엔드 지원용").wait_for()

    page.locator(".resume-head input[type=file]").set_input_files(str(pdf))
    page.locator(".resume-head .upload-button", has_text="UPLOAD FILE").wait_for(timeout=AI_TIMEOUT)  # '분석 중...' 끝
    assert page.locator(".resume-error").count() == 0
    page.locator(".resume-head .primary", has_text="저장").click()
    page.get_by_role("button", name="편집").wait_for()

    resume = user.select("resume", "select=id,parsed_data")[0]
    text = str(resume["parsed_data"])
    assert "강남대학교" in text and "퓨처랩" in text  # 학력·경력이 PDF에서 들어옴
    linked = {r["techstack"]["name"] for r in user.select("resume_usertech", f"resume_id=eq.{resume['id']}&select=techstack(name)")}
    assert "Java" in linked and "Spring Boot" in linked  # 보유 기술은 마스터 풀과 이력서 둘 다에
    state["resume_id"] = resume["id"]


# --- AI 챗봇 -----------------------------------------------------------------------------------------------


def _ask(page, text):
    answers = page.locator(".chat-row.ai:not(:has(.chat-bubble-pending))")  # "답변을 준비하고 있어요..."는 제외
    before = answers.count()
    box = page.get_by_placeholder("무엇이 궁금하신가요?")
    box.fill(text)
    box.press("Enter")
    answers.nth(before).wait_for(timeout=AI_TIMEOUT)
    reply = answers.nth(before)
    assert "error" not in (reply.get_attribute("class") or ""), reply.inner_text()
    return reply


def test_S08_챗봇에_공고_3개를_부탁하면_카드_3장과_대화가_저장된다(page, user):
    page.locator(".brand-row").click()
    reply = _ask(page, "백엔드 개발자 공고 3개만 추천해줘")
    cards = reply.locator(".chat-job-card")
    assert cards.count() == 3
    assert "내 스펙과 일치" in cards.first.inner_text() or "일치하는 요구 기술은 없어요" in cards.first.inner_text()

    messages = user.select("chat_message", "select=role,jobs&order=id")
    assert [m["role"] for m in messages] == ["user", "ai"] and len(messages[1]["jobs"]) == 3
    state["chat_jobs"] = messages[1]["jobs"]


def test_S09_챗봇에_첫_번째_공고의_자격_요건을_물으면_답한다(page):
    reply = _ask(page, "첫 번째 공고의 자격 요건 알려줘")
    assert len(reply.locator(".chat-bubble").inner_text()) > 30


def test_S10_채팅_기록을_다시_열면_대화와_카드가_복원된다(page):
    page.get_by_role("button", name="+ 새 채팅").click()
    page.locator(".welcome-title").wait_for()
    page.locator(".chat-history-open").first.click()
    page.locator(".chat-job-card").first.wait_for()
    assert page.locator(".chat-job-card").count() == 3
    assert page.locator(".chat-row.ai").count() == 2


# --- 비교분석·추천 공고 --------------------------------------------------------------------------------------


def test_S11_카드를_누르면_그_공고로_비교분석이_만들어진다(page, user):
    # 카드 가운데를 누르면 공고에 따라 원티드 링크 줄(새 창으로 열림, 카드 클릭으로 안 올라감)에 걸릴 수 있어 제목을 누른다(2026-11-09)
    page.locator(".chat-job-card .chat-job-card-title").first.click()
    _wait_analysis(page)
    assert page.locator(".roadmap-step").count() > 0  # 배울 기술 + 이미 가진 기술 체크리스트
    assert page.locator(".roadmap-comment-heading").count() >= 3  # [한 줄 요약]/[강점]/[보완] 같은 항목 형식

    job_id = state["chat_jobs"][0]["id"]
    summary = user.select("roadmap_summary", f"job_id=eq.{job_id}")
    assert len(summary) == 1 and summary[0]["resume_id"] == state["resume_id"]  # 기본 이력서 기준 분석
    state["job1"] = job_id


def test_S12_비교분석을_다시_열면_저장된_결과를_바로_보여준다(page, system_env):
    page.locator(".roadmap-back").click()
    _, title = _job_label(system_env["admin"], state["job1"])
    started = time.time()
    page.locator(".roadmap-target-body", has_text=title).first.click()
    page.locator(".roadmap-comment-text").wait_for(timeout=AI_TIMEOUT)
    state["reopen_seconds"] = round(time.time() - started, 2)
    assert state["reopen_seconds"] < 10  # 입력이 같으면 Gemini를 다시 부르지 않음
    page.locator(".roadmap-back").click()


def test_S13_검색으로_목표기업을_추가하면_비교분석이_만들어진다(page, user):
    page.get_by_placeholder("회사명 또는 직무명으로 검색").fill("데이터 엔지니어")
    page.locator(".roadmap-search-results button").first.click(timeout=AI_TIMEOUT)
    _wait_analysis(page)
    assert len(user.select("roadmap_summary", "select=job_id")) == 2
    page.locator(".roadmap-back").click()


def test_S14_추천_공고_찾기를_누르면_내_스펙에_맞는_공고를_계산해_보여준다(page, user):
    page.get_by_role("button", name="추천 공고 찾기").click()
    page.locator(".roadmap-recommend-item, .roadmap-empty:has-text('추천 공고가 전부')").first.wait_for(timeout=AI_TIMEOUT)
    assert len(user.select("matchresult", "select=job_id")) > 0
    assert page.locator(".roadmap-error").count() == 0


# --- 추천학습·캘린더·오늘 할 학습 -------------------------------------------------------------------------------


def test_S15_추천학습에서_학습_계획을_생성하면_기술별_할_일이_저장된다(page, user, system_env):
    _go(page, "취업 로드맵", "추천학습")
    _, title = _job_label(system_env["admin"], state["job1"])
    page.locator(".roadmap-target-body", has_text=title).first.click()
    page.get_by_role("button", name="학습 계획 생성하기").click()
    # 기술 하나가 끝날 때마다 블록이 나타나고(스트리밍), 전부 끝나 저장되면 "캘린더에 넣기" 버튼이 켜진다
    expect(page.get_by_role("button", name="📅 캘린더에 학습 일정 넣기")).to_be_enabled(timeout=AI_TIMEOUT)

    todos = user.select("learning_todo", f"job_id=eq.{state['job1']}&select=id,category,tech_id")
    assert any(t["category"] == "tech" and t["tech_id"] for t in todos)
    assert page.locator(".roadmap-target-row", has_text="완료").count() > 0  # 과목별 블록 "0/N 완료"


def test_S16_캘린더에_학습_일정을_넣으면_오늘부터_일정이_생긴다(page, user):
    today = date.today().isoformat()
    page.get_by_role("button", name="📅 캘린더에 학습 일정 넣기").click()
    modal = page.get_by_role("dialog", name="캘린더에 학습 일정 넣기")
    modal.locator("input[type=date]").fill(today)
    modal.get_by_label("주말·공휴일에도 공부하기").check()
    modal.get_by_role("button", name="캘린더에 넣기").click()
    page.locator(".learning-schedule-status").wait_for()

    events = user.select("calendar_event", "learning_todo_id=not.is.null&select=event_date,title&order=event_date")
    assert events and events[0]["event_date"] == today
    assert all(":" in e["title"] for e in events)  # "기술: 할 일" 형식


def test_S17_오늘_할_학습을_체크하면_할_일이_완료로_저장된다(page, user):
    page.locator(".brand-row").click()
    _sidebar(page, "🎯 목표 기업").locator(".sidebar-target-select").select_option(str(state["job1"]))
    item = _sidebar(page, "📋 오늘 할 학습").locator("label").first
    item.wait_for()
    title = item.inner_text().strip()
    item.locator("input[type=checkbox]").check()

    event = user.select("calendar_event", f"title=eq.{title}&select=learning_todo_id")[0]
    assert _wait_until(lambda: user.select("learning_todo", f"id=eq.{event['learning_todo_id']}")[0]["is_completed"])


def test_S18_캘린더에_일반_일정을_추가하고_삭제할_수_있다(page, user):
    _go(page, "TO-DO LIST", "캘린더")
    page.locator(".calendar-cell.today").click()  # 날짜 칸을 누르면 그날의 24시간 보기가 바로 열린다
    page.get_by_role("button", name="+ 일정 추가").click()
    page.get_by_placeholder("일정 이름 (예: 정보처리기사 필기 공부)").fill("시스템 테스트 일정")
    page.locator(".calendar-form").get_by_role("button", name="추가").click()
    assert _wait_until(lambda: len(user.select("calendar_event", "title=eq.시스템 테스트 일정")) == 1)

    page.get_by_role("button", name="시스템 테스트 일정 일정 삭제").click()
    assert _wait_until(lambda: user.select("calendar_event", "title=eq.시스템 테스트 일정") == [])
    page.get_by_role("button", name="닫기").click()


# --- 채용공고 DB·목표기업 삭제 ---------------------------------------------------------------------------------


def _admin_rows(page):
    page.wait_for_timeout(600)  # 검색어 입력 디바운스(400ms)
    page.locator(".admin-jobs-table tbody").get_by_text("불러오는 중...").wait_for(state="detached")
    return page.locator(".admin-jobs-table tbody tr").count(), page.locator(".admin-jobs-table tbody").inner_text()


def test_S19_채용공고_DB에서_검색하고_경력_조건으로_거를_수_있다(page):
    _go(page, "채용공고 DB")
    page.get_by_placeholder("회사명 또는 직무명 검색").fill("백엔드")
    count, text = _admin_rows(page)
    assert count > 0 and "조건에 맞는 공고가 없어요" not in text

    page.locator(".admin-jobs-filters select").first.select_option("new")
    count, text = _admin_rows(page)
    assert "조건에 맞는 공고가 없어요" not in text, "백엔드 + 신입 조건 결과가 0건"


def test_S20_목표기업을_삭제하면_학습_할_일과_일정까지_지워진다(page, user, system_env):
    _go(page, "취업 로드맵", "비교분석")
    label, _ = _job_label(system_env["admin"], state["job1"])
    page.get_by_role("button", name=f"{label} 삭제").click()
    page.get_by_role("button", name=f"{label} 삭제").wait_for(state="detached")

    job = state["job1"]
    assert user.select("roadmap_summary", f"job_id=eq.{job}") == []
    assert user.select("learning_todo", f"job_id=eq.{job}") == []
    assert user.select("calendar_event", "learning_todo_id=not.is.null") == []
    assert len(user.select("roadmap_summary", "select=job_id")) == 1  # S13에서 추가한 목표기업은 그대로


# --- 모바일·로그아웃 -----------------------------------------------------------------------------------------


def test_S21_휴대폰_화면에서는_하단_탭으로_이동한다(browser, system_env, user):
    context, pg = _login(browser, system_env["base"], user, viewport={"width": 390, "height": 844}, is_mobile=True)
    tabbar = pg.locator(".m-tabbar")
    tabbar.wait_for()
    tabbar.get_by_role("button", name="요약").click()
    pg.locator(".profile-name", has_text=NAME).first.wait_for()
    tabbar.get_by_role("button", name="메뉴").click()
    pg.get_by_role("link", name="비교분석", exact=True).click()
    pg.locator(".roadmap-title", has_text="비교분석").wait_for()
    tabbar.get_by_role("button", name="챗봇").click()
    assert pg.get_by_placeholder("무엇이 궁금하신가요?").is_visible()
    context.close()


def test_S22_로그아웃하면_로그인_화면으로_가고_새로고침해도_로그인이_풀려_있다(page):
    page.get_by_role("button", name="로그아웃").click()
    page.locator(".login-title").wait_for()
    assert page.locator(".profile-name").count() == 0
    page.reload()
    # 세션이 남아 있었다면 바로 메인으로 들어갔을 것. 새로고침하면 보던 화면(로그인)에 머문다(2026-11-08 navHistory —
    # 예전엔 첫 화면 "지금 시작하기"로 돌아갔다)
    page.locator(".login-title").wait_for()
    assert page.locator(".profile-name").count() == 0
