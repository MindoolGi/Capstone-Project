"""메뉴 화면 스크롤 E2E — 내용이 화면보다 길 때 마우스 휠로 실제로 내려가는지 확인한다.

2026-11-17 사용자 보고("비교분석에서 스크롤이 막혔다, 조원이 UI 바꾸면서 이상해졌다")로 만든 테스트.
화면마다 가운데 영역(main.center) 안에서 휠을 굴려, 넘치는 내용이 있으면 무언가가 실제로 스크롤되는지 본다.
"""

import os

import pytest

pytestmark = pytest.mark.skipif(os.environ.get("RUN_E2E") != "1", reason="RUN_E2E=1일 때만(실제 DB + 브라우저 필요)")

# 가운데 영역 안에서 스크롤 가능한 요소(넘치는 내용 + overflow auto/scroll)와, 잘려서 안 보이는 내용이 있는지 잰다
_MEASURE = """() => {
  const center = document.querySelector('main.center');
  if (!center) return {missing: true};
  const box = center.getBoundingClientRect();
  const scrollers = [];
  let clipped = 0;
  for (const el of [center, ...center.querySelectorAll('*')]) {
    const cs = getComputedStyle(el);
    const over = el.scrollHeight - el.clientHeight;
    if (over > 4 && /(auto|scroll)/.test(cs.overflowY)) {
      scrollers.push({cls: el.className.toString().slice(0, 60), over, top: el.scrollTop});
    }
    const r = el.getBoundingClientRect();
    if (r.height > 0 && r.top > box.bottom + 4) clipped++;
  }
  return {centerH: Math.round(box.height), centerScroll: center.scrollHeight, scrollers, clipped};
}"""


def _go(page, group, item):
    page.get_by_role("button", name=group, exact=True).hover()
    page.get_by_role("link", name=item, exact=True).click()


@pytest.fixture
def many_targets(e2e_env, user):
    """목표기업 8개(공고마다 부족한 기술 2개) — 비교분석 목록이 화면보다 길어지게."""
    admin = e2e_env["admin"]
    jobs = admin.table("job").select("id").eq("is_closed", False).not_.is_("company_id", "null").order("id").limit(8).execute().data
    tech = {r["name"]: r["id"] for r in admin.table("techstack").select("id,name").in_("name", ["Docker", "AWS"]).execute().data}
    user.insert("roadmap", [
        {"user_id": user.id, "job_id": j["id"], "tech_id": tech[n], "step_order": i + 1, "is_completed": False}
        for j in jobs for i, n in enumerate(["Docker", "AWS"])
    ])
    return jobs


SCREENS = [
    ("취업 로드맵", "비교분석"),
    ("취업 로드맵", "추천학습"),
    ("취업 로드맵", "학습 상세보기"),
    ("TO-DO LIST", "캘린더"),
    ("TO-DO LIST", "체크리스트"),
    ("내 정보", "정보 수정"),
    ("내 정보", "경력 수정"),
]


def test_메뉴_화면은_내용이_길면_휠로_스크롤된다(page, many_targets):
    results = {}
    for group, item in SCREENS + [(None, "채용공고 DB")]:
        if group:
            _go(page, group, item)
        else:
            page.get_by_role("button", name=item).click()
        page.wait_for_timeout(1500)
        before = page.evaluate(_MEASURE)
        box = page.locator("main.center").bounding_box()
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        page.mouse.wheel(0, 1200)
        page.wait_for_timeout(500)
        after = page.evaluate(_MEASURE)
        moved = any(a["top"] > b["top"] for b, a in zip(before["scrollers"], after["scrollers"]))
        results[item] = {"before": before, "moved": moved}
        print(item, before, "moved:", moved)
    stuck = [k for k, v in results.items() if v["before"]["clipped"] and not v["moved"]]
    assert not stuck, f"내용이 잘렸는데 휠로 안 내려가는 화면: {stuck}"


def _fake_analysis(route):
    """비교분석 상세(POST /api/roadmap/stream)를 AI 없이 길게 — 체크리스트 10개 + 긴 코멘트."""
    import json

    names = ["Docker", "AWS", "Kubernetes", "Redis", "Kafka", "Spring Boot", "JPA", "MySQL", "Linux", "Git"]
    steps = [{"id": 900000 + i, "stepOrder": i + 1, "isCompleted": False, "techName": n} for i, n in enumerate(names)]
    comment = "\n".join(
        ["[한 줄 요약]", "백엔드 기본기는 있지만 배포·운영 경험이 부족해 보여요."]
        + ["[우선 보완할 기술]"] + [f"• {n}: 공고 주요 업무에 쓰이는 기술이라 먼저 익히면 좋아요." for n in names]
        + ["[이력서·자기소개 보완]"] + ["• 프로젝트 설명에 배포 경험을 구체적으로 적어 보세요."] * 6
    )
    lines = [
        {"type": "steps", "steps": steps, "hasRequirements": True, "resumeId": None, "missingInResume": [], "ownedTechs": ["Java"]},
        {"type": "done", "explanation": comment},
    ]
    route.fulfill(status=200, content_type="application/x-ndjson", body="\n".join(json.dumps(x, ensure_ascii=False) for x in lines) + "\n")


@pytest.mark.parametrize("size", [(1440, 900), (2048, 1050), (1150, 800)])
def test_비교분석_상세_화면도_휠로_끝까지_내려간다(page, many_targets, size):
    page.set_viewport_size({"width": size[0], "height": size[1]})
    page.route("**/api/roadmap/stream", _fake_analysis)
    _go(page, "취업 로드맵", "비교분석")
    page.locator(".roadmap-target-row").first.click()
    page.get_by_text("[이력서·자기소개 보완]").or_(page.get_by_text("이력서·자기소개 보완")).first.wait_for()
    page.wait_for_timeout(800)
    before = page.evaluate(_MEASURE)
    box = page.locator("main.center").bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.wheel(0, 3000)
    page.wait_for_timeout(600)
    after = page.evaluate(_MEASURE)
    print(size, before, "->", [s["top"] for s in after["scrollers"]])
    if not before["clipped"]:
        return  # 큰 화면에선 다 들어가서 스크롤할 게 없음
    # 예전엔 체크리스트·코멘트 카드가 패널 높이에 맞춰 찌그러져 잘리고 스크롤 영역이 아예 없었다(2026-11-17)
    assert before["scrollers"], f"{size}: 내용이 잘렸는데 스크롤 가능한 영역이 없음 {before}"
    assert any(a["top"] > 0 for a in after["scrollers"]), f"{size}: 휠을 굴려도 안 내려감 {after}"
