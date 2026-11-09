"""브라우저 뒤로가기 E2E(2026-11-08) — 예전엔 앱 안에서 화면을 옮겨도 뒤로가기 한 번이면 사이트 밖으로 나갔다.

navHistory.js가 화면 이동을 방문 기록 스택에 쌓는지(push), 뒤로가기가 이전 화면으로 돌아가는지(pop),
앱 안 "뒤로" 버튼과 브라우저 뒤로가기가 같은 스택을 쓰는지, 새로고침해도 그 화면에 머무는지 본다.
준비·실행은 conftest.py, 목표기업 준비는 test_flows.py의 target과 같은 방식.
"""

import os

import pytest

from test_flows import target  # noqa: F401 — target은 fixture

pytestmark = pytest.mark.skipif(os.environ.get("RUN_E2E") != "1", reason="RUN_E2E=1일 때만(실제 DB + 브라우저 필요)")


def _go(page, group, item):
    """왼쪽 메뉴(그룹에 마우스를 올리면 하위 항목이 펼쳐짐) — 마이페이지 안에도 비슷한 이름의 버튼이 있어 정확히 같은 이름만"""
    page.mouse.move(900, 450)  # 앞에서 펼친 다른 메뉴 그룹이 닫히게 마우스를 치운다
    page.locator(".menu").get_by_role("button", name=group, exact=True).hover()
    page.locator(".menu").get_by_role("link", name=item, exact=True).click()


def _home(page):
    page.get_by_placeholder("무엇이 궁금하신가요?").wait_for()
    assert page.locator(".mypage-title").count() == 0 and page.locator(".roadmap").count() == 0


def _compare_list(page):
    page.locator(".roadmap-target-row").first.wait_for()
    assert page.locator(".roadmap-banner").count() == 0


def _compare_detail(page, target):
    page.locator(".roadmap-banner", has_text=target["job"]["title"]).wait_for()


def test_뒤로가기는_사이트를_나가지_않고_앱_안의_이전_화면으로(page, target):  # noqa: F811
    _home(page)
    _go(page, "내 정보", "정보 수정")
    page.locator(".mypage-title").wait_for()
    _go(page, "취업 로드맵", "비교분석")
    _compare_list(page)
    page.locator(".roadmap-target-body").first.click()
    _compare_detail(page, target)

    page.go_back()
    _compare_list(page)
    page.go_back()
    page.locator(".mypage-title").wait_for()
    page.go_back()
    _home(page)
    assert page.url.startswith("http://127.0.0.1:4199")  # 아직 우리 사이트

    page.go_forward()  # 앞으로가기도 같은 스택
    page.locator(".mypage-title").wait_for()


def test_앱의_뒤로_버튼과_브라우저_뒤로가기가_같은_스택을_쓴다(page, target):  # noqa: F811
    _go(page, "내 정보", "정보 수정")
    page.locator(".mypage-title").wait_for()
    _go(page, "취업 로드맵", "비교분석")
    page.locator(".roadmap-target-body").first.click()
    _compare_detail(page, target)

    page.locator(".roadmap-back").click()  # 앱 안 "뒤로" = 한 칸 꺼내기
    _compare_list(page)
    page.go_back()  # 그다음 브라우저 뒤로가기는 비교분석 목록을 또 보여주지 않고 마이페이지로
    page.locator(".mypage-title").wait_for()


def test_새로고침해도_보던_화면에_머문다(page, target):  # noqa: F811
    _go(page, "취업 로드맵", "비교분석")
    page.locator(".roadmap-target-body").first.click()
    _compare_detail(page, target)
    page.reload()
    _compare_detail(page, target)
    page.go_back()
    _compare_list(page)


def test_로그아웃한_뒤_뒤로가기로_로그인된_화면이_다시_보이지_않는다(page, target):  # noqa: F811
    _go(page, "내 정보", "정보 수정")
    page.locator(".mypage-title").wait_for()
    _go(page, "취업 로드맵", "비교분석")
    _compare_list(page)
    page.get_by_role("button", name="로그아웃").click()
    page.get_by_placeholder("이메일").wait_for()
    page.go_back()
    page.wait_for_timeout(800)  # 다른 계정 기록을 건너뛰는 뒤로가기가 끝날 때까지
    assert page.locator(".profile-name").count() == 0 and page.locator(".roadmap").count() == 0
