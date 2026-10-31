"""E2E(화면 끝까지) 테스트 준비 — 진짜 브라우저(Playwright, Chromium)로 화면을 눌러 보고 결과를 실제 DB에서 확인한다.

사용자가 띄워 둔 개발 서버(vite 5173, API 8000~8004)와 절대 부딪히지 않게 E2E 전용 환경을 따로 만든다.
- 화면: `vite build` 결과(frontend/dist)를 4199번에서 정적으로 서빙
- API: core.py를 18004번에 따로 띄우고, 브라우저의 /api/core/* 요청만 그쪽으로 돌린다(Playwright route)
- Gemini를 부르는 API(/api/chat, /api/roadmap, /api/match ...)는 쓰지 않는 흐름만 고르고, 화면이 불러도
  빈 응답으로 막는다 — 결과가 매번 같고 무료 한도도 안 씀
- 계정: 테스트마다 실제 Supabase에 임시 계정을 만들고 끝나면 지운다

실행 (프로젝트 루트, 처음 한 번: pip install -r tests/requirements-e2e.txt; python -m playwright install chromium):
    $env:RUN_E2E=1; python -m pytest tests/e2e -v
    화면을 직접 보고 싶으면 $env:E2E_HEADED=1 도 같이.
"""

import functools
import http.server
import os
import socket
import subprocess
import threading
import time
from pathlib import Path

import httpx
import pytest

from live_helpers import TempUser

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "frontend" / "dist"
WEB_PORT, CORE_PORT = 4199, 18004
WEB = f"http://127.0.0.1:{WEB_PORT}"
ENABLED = os.environ.get("RUN_E2E") == "1"


def _port_free(port):
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) != 0


@pytest.fixture(scope="session")
def e2e_env():
    if not ENABLED:
        pytest.skip("E2E는 RUN_E2E=1일 때만 실행(실제 DB + 브라우저 필요)")
    for port in (WEB_PORT, CORE_PORT):
        assert _port_free(port), f"{port}번 포트가 이미 사용 중 — E2E 전용 포트라 비어 있어야 함"

    # 지금 코드로 화면을 다시 빌드(개발 서버와 무관한 dist 폴더만 바뀜)
    subprocess.run("npx vite build", cwd=ROOT / "frontend", shell=True, check=True, capture_output=True)

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(DIST))
    handler.log_message = lambda *a: None
    web = http.server.ThreadingHTTPServer(("127.0.0.1", WEB_PORT), handler)
    threading.Thread(target=web.serve_forever, daemon=True).start()

    import core
    import uvicorn

    server = uvicorn.Server(uvicorn.Config(core.app, host="127.0.0.1", port=CORE_PORT, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    for _ in range(50):
        try:
            if httpx.get(f"http://127.0.0.1:{CORE_PORT}/api/core/ping").status_code == 200:
                break
        except httpx.HTTPError:
            time.sleep(0.1)

    from supabase import create_client

    admin = create_client(core._supabase_url(), os.environ["SUPABASE_SERVICE_KEY"])
    yield {"core": core, "admin": admin}
    server.should_exit = True
    web.shutdown()


@pytest.fixture(scope="session")
def browser(e2e_env):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = p.chromium.launch(headless=os.environ.get("E2E_HEADED") != "1")
        yield b
        b.close()


@pytest.fixture
def user(e2e_env):
    """테스트마다 새 임시 계정(이름은 "E2E 사용자") — 끝나면 지운다(딸린 데이터는 FK cascade)."""
    u = TempUser(e2e_env["core"], e2e_env["admin"], "e2e")
    e2e_env["admin"].table("user").update({"name": "E2E 사용자"}).eq("id", u.id).execute()
    yield u
    e2e_env["admin"].auth.admin.delete_user(u.id)


def _route_api(route):
    url = route.request.url
    if "/api/core/" in url:
        upstream = url.replace(WEB, f"http://127.0.0.1:{CORE_PORT}")
        route.fulfill(response=route.fetch(url=upstream))
    else:  # Gemini를 부르는 API — 이 테스트들에선 안 씀
        route.fulfill(status=200, content_type="application/json", body="[]")


@pytest.fixture
def page(browser, user):
    """로그인까지 마친 화면(데스크톱 크기). 시작 화면 → "지금 시작하기" → 이메일/비밀번호 → 로그인."""
    context = browser.new_context(viewport={"width": 1440, "height": 900}, locale="ko-KR")
    context.route("**/api/**", _route_api)
    pg = context.new_page()
    pg.set_default_timeout(15_000)
    pg.goto(WEB)
    pg.get_by_role("button", name="지금 시작하기").click()
    pg.get_by_placeholder("이메일").fill(user.email)
    pg.get_by_placeholder("비밀번호").fill(user.password)
    pg.get_by_role("button", name="로그인").click()
    pg.locator(".profile-name", has_text="E2E 사용자").first.wait_for()
    yield pg
    context.unroute_all(behavior="ignoreErrors")  # 화면이 아직 보내던 요청 때문에 다음 테스트가 깨지지 않게
    context.close()
