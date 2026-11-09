"""챗봇 공고 카드 → 비교분석 E2E(2026-11-09).

시스템 테스트 S11에서 카드를 눌러도 비교분석 화면으로 안 넘어가는 문제가 나와서, 채팅 기록(카드 포함)을 DB에 넣어 두고
화면에서 같은 순서(다른 메뉴 화면 → 로고로 홈 → 채팅 기록 열기 → 카드 클릭)를 재현한다. Gemini API는 conftest가 막는다.
"""

import os

import pytest

from test_back_navigation import _go

pytestmark = pytest.mark.skipif(os.environ.get("RUN_E2E") != "1", reason="RUN_E2E=1일 때만(실제 DB + 브라우저 필요)")


@pytest.fixture
def chat_with_cards(user, e2e_env):
    admin = e2e_env["admin"]
    job = (
        admin.table("job")
        .select("id,title,career,address,url,company(name)")
        .eq("is_closed", False)
        .limit(1)
        .execute()
        .data[0]
    )
    card = {
        "id": job["id"],
        "company": job["company"]["name"],
        "title": job["title"],
        "career": job["career"],
        "location": job["address"],
        "url": job["url"],
        "skills": [],
        "matchedSkills": [],
        "companyTags": [],
    }
    session = user.insert("chat_session", [{"user_id": user.id, "title": "카드 테스트"}])[0]
    user.insert(
        "chat_message",
        [
            {"session_id": session["id"], "user_id": user.id, "role": "user", "content": "공고 추천해줘", "jobs": None},
            {"session_id": session["id"], "user_id": user.id, "role": "ai", "content": "찾아봤어요.", "jobs": [card]},
        ],
    )
    return job


def _compare_opened(page):
    """비교분석 상세로 넘어갔는지 — AI API는 막혀 있어서 분석 내용은 비지만 화면 전환은 일어나야 한다"""
    page.locator(".roadmap .roadmap-back").wait_for()
    assert page.locator(".chat-job-card").count() == 0


def _open_card(page):
    page.locator(".chat-history-open").first.click()
    page.locator(".chat-job-card").first.wait_for()
    page.locator(".chat-job-card .chat-job-card-title").first.click()  # 가운데는 원티드 링크 줄에 걸릴 수 있음


def test_채팅_카드를_누르면_비교분석으로_간다(chat_with_cards, page):  # 채팅을 먼저 넣고 로그인(목록은 로그인 때 읽음)
    _open_card(page)
    _compare_opened(page)


def test_다른_화면에_갔다가_홈으로_와도_카드를_누르면_비교분석으로_간다(chat_with_cards, page):  # 채팅을 먼저 넣고 로그인(목록은 로그인 때 읽음)
    _go(page, "내 정보", "정보 수정")
    page.locator(".mypage-title").wait_for()
    page.locator(".brand-row").click()  # 시스템 테스트 S08처럼 로고로 홈
    page.get_by_placeholder("무엇이 궁금하신가요?").wait_for()
    _open_card(page)
    _compare_opened(page)


def test_이력서를_만든_뒤_홈으로_와도_카드를_누르면_비교분석으로_간다(chat_with_cards, page):  # 시스템 테스트 S07 → S08 → S11 순서
    page.on("dialog", lambda d: d.accept())
    _go(page, "내 정보", "이력서 업로드")
    page.get_by_role("button", name="+ 새 이력서 만들기").click()
    page.get_by_placeholder("이력서 이름 (예: 카카오 지원용)").fill("카드 테스트용")
    page.get_by_role("button", name="만들기").click()
    page.locator(".resume-head-title", has_text="카드 테스트용").wait_for()
    page.locator(".brand-row").click()
    page.get_by_placeholder("무엇이 궁금하신가요?").wait_for()
    _open_card(page)
    _compare_opened(page)
