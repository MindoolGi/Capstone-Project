"""잡코리아 채용공고 캡처.

설치:
    pip install playwright
    playwright install chromium

사용:
    python AI/capture.py       # 실행 후 공고 주소를 붙여넣는다
                               # 캡처는 프로젝트 루트의 Captures/ 에 저장된다

    from capture import capture
    path = capture("https://www.jobkorea.co.kr/Recruit/GI_Read/49654227")
"""

import asyncio
import re
import sys
import threading
from pathlib import Path

from playwright.async_api import async_playwright

# 이 파일은 AI/ 안에 있고 데이터는 프로젝트 루트에 둔다.
# 어느 디렉터리에서 실행하든 같은 곳을 보도록 스크립트 위치 기준으로 잡는다.
BASE = Path(__file__).resolve().parent.parent
CAPTURE_DIR = BASE / "Captures"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")

# 잡코리아 상세요강은 GI_Read 페이지가 iframe으로 불러오는 별도 문서다.
# 그 문서를 직접 열면 사이트 헤더/탭 없이 공고 내용만 캡처된다.
DETAIL_URL = "https://www.jobkorea.co.kr/Recruit/GI_Read_Comt_Ifrm?Gno={gno}"

# 지연 로딩 이미지를 끝까지 스크롤해서 강제로 불러온 뒤 맨 위로 복귀
LOAD_ALL_JS = """async () => {
    for (let y = 0; y < document.body.scrollHeight; y += 700) {
        window.scrollTo(0, y);
        await new Promise(r => setTimeout(r, 150));
    }
    window.scrollTo(0, 0);
    await Promise.all([...document.images].filter(i => !i.complete)
        .map(i => new Promise(r => { i.onload = i.onerror = r; })));
}"""


def _gno(url: str) -> str:
    """잡코리아 공고 URL에서 공고 번호(Gno)를 뽑는다."""
    m = re.search(r"GI_Read/(\d+)", url)
    if not m:
        raise ValueError(f"잡코리아 공고 URL이 아니야: {url}")
    return m.group(1)


def _next_path(out_dir: Path) -> Path:
    """Captures 폴더에서 1부터 순차 증가하는 다음 파일명을 만든다."""
    out_dir.mkdir(parents=True, exist_ok=True)
    used = [int(p.stem) for p in out_dir.glob("*.jpg") if p.stem.isdigit()]
    return out_dir / f"{max(used, default=0) + 1}.jpg"


async def _capture(url: str, out_dir: Path) -> Path:
    gno = _gno(url)
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent=UA, locale="ko-KR",
            viewport={"width": 1280, "height": 900},
        )
        page = await context.new_page()
        await page.goto(DETAIL_URL.format(gno=gno), referer=url,
                        wait_until="domcontentloaded", timeout=60_000)
        await page.wait_for_timeout(1_500)
        await page.evaluate(LOAD_ALL_JS)

        # full_page 캡처는 뷰포트보다 넓은 부분을 잘라내므로, 넓으면 뷰포트를 키운다
        width = await page.evaluate(
            "Math.max(document.body.scrollWidth, document.documentElement.scrollWidth)")
        if width > 1280:
            await page.set_viewport_size({"width": int(width) + 20, "height": 900})
            await page.evaluate(LOAD_ALL_JS)

        if await page.evaluate("document.body.innerText.trim().length") < 50:
            raise RuntimeError(f"공고 내용을 못 읽었어. 마감/삭제된 공고일 수 있어: {url}")

        path = _next_path(out_dir)
        await page.screenshot(path=str(path), full_page=True)
        await browser.close()

    return path


def capture(url: str, out_dir: Path = CAPTURE_DIR) -> Path:
    """잡코리아 채용공고의 상세요강을 캡처해서 Captures/N.jpg 로 저장한다.

    await 없이 그냥 capture(url) 로 호출한다.
    윈도우 주피터 커널의 이벤트 루프(SelectorEventLoop)는 subprocess를 못 띄워서
    Playwright가 브라우저를 실행할 때 NotImplementedError가 난다. 그래서
    subprocess를 지원하는 ProactorEventLoop를 별도 스레드에 만들어 거기서 돌린다.
    """
    box = {}

    def runner():
        loop = (asyncio.ProactorEventLoop() if sys.platform == "win32"
                else asyncio.new_event_loop())
        asyncio.set_event_loop(loop)
        try:
            box["value"] = loop.run_until_complete(_capture(url, out_dir))
        except BaseException as e:  # 스레드 안 예외를 호출한 쪽으로 넘긴다
            box["error"] = e
        finally:
            loop.close()

    thread = threading.Thread(target=runner)
    thread.start()
    thread.join()

    if "error" in box:
        raise box["error"]
    return box["value"]


if __name__ == "__main__":
    url = input("잡코리아 공고 주소를 붙여넣고 Enter: ").strip()
    try:
        print("저장 완료:", capture(url))
    except (ValueError, RuntimeError) as e:
        print("실패:", e)
