"""시스템 테스트 준비 — 서비스 전체(화면 + API 5개 + 실제 Supabase + 실제 Gemini)를 한 번에 띄우고 진짜 브라우저로 쓴다.

E2E(tests/e2e)와 다른 점:
- E2E는 Gemini를 막고 결과 행을 직접 넣어서 화면 흐름만 봤다. 여기서는 AI를 막지 않는다 — 챗봇·이력서 PDF 분석·
  비교분석·추천학습·추천 공고까지 실제 Gemini가 만든 결과로 끝까지 간다.
- 배포(Vercel)와 같은 모양으로 화면과 /api/*를 한 주소(한 포트)에서 서빙한다: frontend/dist + chat/roadmap/
  parse-pdf/match/core 5개를 경로 앞부분으로 나눠 붙인 ASGI 앱 하나. 브라우저 요청을 가로채지 않아서 스트리밍도 그대로.
- SYSTEM_BASE_URL을 주면 로컬 서버를 안 띄우고 그 주소(예: 배포 사이트)를 그대로 테스트한다.

사용자가 띄워 둔 개발 서버(5173, 8000~8004)와 안 부딪히게 전용 포트 4299를 쓴다. 계정은 실행마다 임시로 만들고 지운다.

실행 (프로젝트 루트, 처음 한 번: pip install -r tests/requirements-e2e.txt; python -m playwright install chromium):
    $env:RUN_SYSTEM=1; python -m pytest tests/system -v
    배포 사이트로:  $env:SYSTEM_BASE_URL="https://..."; 위와 같이
    화면 보기:      $env:SYSTEM_HEADED=1
Gemini를 실제로 10여 번 부르므로 무료 한도를 쓴다(평소·CI에선 skip).
"""

import importlib.util
import os
import socket
import subprocess
import threading
import time
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[2]
API_DIR = ROOT / "frontend" / "api"
DIST = ROOT / "frontend" / "dist"
PORT = 4299
ENABLED = os.environ.get("RUN_SYSTEM") == "1"
BASE_URL = os.environ.get("SYSTEM_BASE_URL", "").rstrip("/")


def _load(name, filename):
    spec = importlib.util.spec_from_file_location(name, API_DIR / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _full_stack_app():
    """Vercel처럼 /api/<파일> 경로는 그 파일의 FastAPI 앱으로, 나머지는 빌드된 화면(SPA)으로 보낸다."""
    from starlette.applications import Starlette
    from starlette.responses import FileResponse
    from starlette.routing import Mount
    from starlette.staticfiles import StaticFiles

    import chat
    import core
    import match
    import roadmap

    routes = [
        ("/api/core", core.app),
        ("/api/chat", chat.app),
        ("/api/roadmap", roadmap.app),
        ("/api/parse-pdf", _load("parse_pdf_system", "parse-pdf.py").app),
        ("/api/match", match.app),
    ]
    static = Starlette(routes=[Mount("/", StaticFiles(directory=DIST, html=True))])  # 없는 파일은 예외 대신 404 응답
    index = FileResponse(DIST / "index.html")

    async def app(scope, receive, send):
        if scope["type"] != "http":
            return
        path = scope["path"]
        for prefix, sub in routes:
            if path == prefix or path.startswith(prefix + "/"):
                return await sub(scope, receive, send)
        if "." not in path.rsplit("/", 1)[-1]:  # 화면 경로는 전부 index.html(라우팅 라이브러리 없음)
            return await index(scope, receive, send)
        return await static(scope, receive, send)

    return app


@pytest.fixture(scope="session")
def system_env():
    if not ENABLED:
        pytest.skip("시스템 테스트는 RUN_SYSTEM=1일 때만 실행(실제 DB + 실제 Gemini + 브라우저)")
    import core
    from supabase import create_client

    admin = create_client(core._supabase_url(), os.environ["SUPABASE_SERVICE_KEY"])
    if BASE_URL:
        yield {"base": BASE_URL, "core": core, "admin": admin}
        return

    with socket.socket() as s:
        assert s.connect_ex(("127.0.0.1", PORT)) != 0, f"{PORT}번 포트가 이미 사용 중 — 시스템 테스트 전용 포트라 비어 있어야 함"
    subprocess.run("npx vite build", cwd=ROOT / "frontend", shell=True, check=True, capture_output=True)

    import uvicorn

    server = uvicorn.Server(
        uvicorn.Config(_full_stack_app(), host="127.0.0.1", port=PORT, log_level="warning", lifespan="off")
    )
    threading.Thread(target=server.run, daemon=True).start()
    base = f"http://127.0.0.1:{PORT}"
    for _ in range(100):
        try:
            if httpx.get(f"{base}/api/core/ping").status_code == 200:
                break
        except httpx.HTTPError:
            pass
        time.sleep(0.1)
    yield {"base": base, "core": core, "admin": admin}
    server.should_exit = True


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    """실패하면 그 순간 화면을 SYSTEM_SHOT_DIR에 저장한다(원인 확인용, 지정했을 때만)."""
    report = yield
    shot_dir = os.environ.get("SYSTEM_SHOT_DIR")
    page = item.funcargs.get("page")
    if report.when == "call" and report.failed and shot_dir and page is not None:
        Path(shot_dir).mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(Path(shot_dir) / f"{item.name}.png"), full_page=True)
    return report


@pytest.fixture(scope="session")
def browser(system_env):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = p.chromium.launch(headless=os.environ.get("SYSTEM_HEADED") != "1")
        yield b
        b.close()
