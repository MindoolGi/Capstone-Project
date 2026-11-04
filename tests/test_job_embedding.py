"""backfill_job_embedding.py(공고 → 임베딩할 글) 규칙 단위테스트 (RAG 2단계, 2026-11-03).

회사 소개·복지는 어느 회사에나 비슷한 문구("성장", "복지")가 있어서 직무와 상관없이 공고끼리 비슷해 보이게 만든다 —
jobtech 보정 때 이 구간 때문에 22%가 오매칭된 것과 같은 이유로 업무·자격·우대 구간만 쓴다.
"""

import importlib.util
from pathlib import Path

import pytest

_path = Path(__file__).resolve().parents[1] / "Claude Code Files" / "backfill_job_embedding.py"


@pytest.fixture(scope="module")
def backfill():
    spec = importlib.util.spec_from_file_location("backfill_job_embedding", _path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_업무_자격_우대만_쓰고_소개_복지는_뺌(backfill):
    detail = {
        "intro": "211개국에 수출하는 글로벌 기업",
        "main_tasks": "로그 데이터 분석",
        "requirements": "SQL 가능자",
        "preferred_points": "Python 경험",
        "benefits": "맥북 지급",
    }
    text = backfill.job_embedding_text("데이터 분석가", detail)
    assert text == "데이터 분석가\n[주요 업무]\n로그 데이터 분석\n[자격 요건]\nSQL 가능자\n[우대 사항]\nPython 경험"


def test_빈_구간은_머리글도_안_넣음(backfill):
    text = backfill.job_embedding_text("백엔드", {"main_tasks": "API 개발", "requirements": "  ", "preferred_points": None})
    assert text == "백엔드\n[주요 업무]\nAPI 개발"


def test_원본_구간이_없으면_description으로(backfill):
    assert backfill.job_embedding_text("백엔드", None, "Java 서버 개발") == "백엔드\nJava 서버 개발"


def test_너무_길면_자름(backfill):
    text = backfill.job_embedding_text("백엔드", {"main_tasks": "가" * 5000})
    assert len(text) == backfill.MAX_CHARS


# ---------------------------------------------------------------------------
# 무료 티어 분당 30,000토큰 한도 (회귀 테스트) — 처음엔 100건씩 묶어 보냈는데 묶음 하나가 한도보다 커서
# 60초 쉬고 다시 보내도 영원히 429였다(2026-11-03, 200건 시험이 10분 넘게 0건)
# ---------------------------------------------------------------------------
def test_묶음은_분당_한도보다_작게(backfill):
    texts = ["가" * 1400] * 300  # 상위 10% 길이의 공고 300건
    batches = backfill.make_batches(texts)
    assert sorted(i for b in batches for i in b) == list(range(300))  # 빠지거나 겹치는 공고 없음
    for b in batches:
        assert sum(backfill.estimate_tokens(texts[i]) for i in b) <= backfill.BATCH_TOKENS < 30_000
        assert len(b) <= backfill.MAX_BATCH


def test_한도보다_긴_공고_하나도_따로_묶음(backfill):
    assert backfill.make_batches(["가" * 30_000, "나"]) == [[0], [1]]


def test_1분_동안_보낸_양이_한도를_넘으면_기다림(backfill):
    now = [0.0]
    slept = []

    def sleep(seconds):
        slept.append(seconds)
        now[0] += seconds

    pacer = backfill.Pacer(per_minute=10_000, clock=lambda: now[0], sleep=sleep)
    pacer.wait(9_000)
    pacer.wait(500)  # 합쳐도 한도 안 → 바로 보냄
    assert slept == []
    pacer.wait(9_000)  # 넘음 → 처음 보낸 기록이 1분 지나서 빠질 때까지
    assert now[0] >= 60


def test_하루_한도는_기다리지_않고_멈춤(backfill):
    # 실제 429 응답 문구(2026-11-03) — 분당 한도처럼 60초씩 쉬며 헛돌던 것 재발 방지
    daily = "Embed content requests per day limit exceeded on Free Tier. quotaId': 'EmbedContentRequestsPerDayPerUserPerProjectPerModel-FreeTier'"
    per_minute = "Embed content tokens per minute limit exceeded on Free Tier. Please retry in 7.8s"
    assert backfill.is_daily_limit(daily)
    assert not backfill.is_daily_limit(per_minute)

    class Client:
        class models:
            @staticmethod
            def embed_content(**kwargs):
                raise RuntimeError("429 RESOURCE_EXHAUSTED " + daily)

    with pytest.raises(SystemExit):
        backfill.embed_batch(Client, ["공고"])


def test_결제_문제_402는_기다리지_않고_멈춤(backfill):
    # 실제 응답(2026-11-04) — RESOURCE_EXHAUSTED가 들어 있어 429로 착각하고 60초씩 헛돌았다
    billing = "402 RESOURCE_EXHAUSTED. {'error': {'code': 402, 'message': 'Your prepayment credits are depleted.'}}"
    assert backfill.is_billing_error(billing)
    assert not backfill.is_billing_error("429 RESOURCE_EXHAUSTED tokens per minute. Please retry in 7.8s")

    class Client:
        class models:
            @staticmethod
            def embed_content(**kwargs):
                raise RuntimeError(billing)

    with pytest.raises(SystemExit):
        backfill.embed_batch(Client, ["공고"])


def test_429면_알려준_시간만큼_기다림(backfill):
    assert backfill.retry_delay("429 RESOURCE_EXHAUSTED ... Please retry in 7.81s.") == pytest.approx(8.81)
    assert backfill.retry_delay("429 그냥 한도") == 60.0
