"""
KBS 뉴스 기사 스크래퍼 (Playwright async)

설치:
    pip install playwright
    playwright install chromium

실행:
    python kbs_scraper.py
"""

import asyncio
from playwright.async_api import async_playwright

URL = "https://news.kbs.co.kr/news/pc/view/view.do?ncd=8585495&ref=A"
# 엘레레 테스트용
# 사이트 구조가 바뀌어도 깨지지 않도록 후보 셀렉터를 여러 개 시도한다.
# 가장 확실한 건 보통 og: 메타태그라서 폴백으로 함께 사용.
TITLE_SELECTORS = [
    "meta[property='og:title']",   # 메타태그가 가장 안정적
    "h4.headline-title",
    ".view-headline .title",
    "h1",
]
BODY_SELECTORS = [
    "#cont_newstext",
    ".detail-body",
    ".view_cont_body",
    "div.box-detail-body",
    "article",
]
DATE_SELECTORS = [
    "meta[property='article:published_time']",
    "time",
    ".input-date",
    ".date",
]


async def _first_text(page, selectors: list[str]) -> str | None:
    """후보 셀렉터를 순서대로 시도해서 처음 잡히는 텍스트를 반환."""
    for sel in selectors:
        el = await page.query_selector(sel)
        if not el:
            continue
        if sel.startswith("meta"):
            val = await el.get_attribute("content")
        else:
            val = await el.inner_text()
        if val and val.strip():
            return val.strip()
    return None


async def scrape_kbs(url: str) -> dict:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            locale="ko-KR",
        )
        page = await context.new_page()
        # networkidle: JS 렌더링 + 추가 로딩이 끝날 때까지 대기
        await page.goto(url, wait_until="networkidle", timeout=30_000)

        title = await _first_text(page, TITLE_SELECTORS)
        date = await _first_text(page, DATE_SELECTORS)

        # 본문: 후보 셀렉터 중 '충분히 긴' 블록만 본문으로 인정
        body = None
        for sel in BODY_SELECTORS:
            el = await page.query_selector(sel)
            if not el:
                continue
            text = (await el.inner_text()).strip()
            if len(text) > 100:
                body = text
                break

        # 폴백: 어떤 셀렉터도 안 맞으면 페이지에서 가장 긴 텍스트 블록 추출
        if not body:
            body = await page.evaluate(
                """() => {
                    const els = [...document.querySelectorAll('div, article, section')];
                    let best = '';
                    for (const el of els) {
                        const t = el.innerText || '';
                        if (t.length > best.length) best = t;
                    }
                    return best.trim();
                }"""
            )

        await browser.close()
        return {"url": url, "title": title, "date": date, "body": body}


async def main():
    data = await scrape_kbs(URL)
    print("제목 :", data["title"])
    print("날짜 :", data["date"])
    print("본문 길이 :", len(data["body"] or ""), "자")
    print("-" * 50)
    print((data["body"] or "")[:500])


if __name__ == "__main__":
    asyncio.run(main())

    # hello world 출력하기
    print("Hello, World!")
    