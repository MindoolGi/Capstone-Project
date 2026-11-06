"""Gemini 사용량 한도(429) 팝업용 "다시 쓸 수 있는 시각" 계산 단위테스트 (2026-11-03).

chat.py/roadmap.py/parse-pdf.py에 같은 함수가 있다(아래 parametrize로 셋 다 검사). 실제 Gemini 대신
Gemini가 보내는 429 오류와 같은 모양의 문구를 가진 가짜 예외를 넣는다.
"""

import json
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

import chat
import roadmap


def _quota_error(quota_id, retry_delay="37s"):
    # google-genai의 ClientError 문자열과 같은 모양 — quotaId로 분당/하루 한도를 구분하고, retryDelay가 대기 시간
    return RuntimeError(
        "429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'message': 'You exceeded your current quota', "
        "'status': 'RESOURCE_EXHAUSTED', 'details': [{'@type': 'type.googleapis.com/google.rpc.QuotaFailure', "
        f"'violations': [{{'quotaId': '{quota_id}'}}]}}, "
        f"{{'@type': 'type.googleapis.com/google.rpc.RetryInfo', 'retryDelay': '{retry_delay}'}}]}}}}"
    )


DAILY = "GenerateRequestsPerDayPerProjectPerModel-FreeTier"
MINUTE = "GenerateRequestsPerMinutePerProjectPerModel-FreeTier"
UTC = timezone.utc


@pytest.fixture(params=["chat", "roadmap", "parse_pdf"])
def module(request, parse_pdf):
    return {"chat": chat, "roadmap": roadmap, "parse_pdf": parse_pdf}[request.param]


def test_하루_한도는_태평양_자정_한국_오후_5시(module):
    # 11/3 20:00 KST = 11/3 03:00 PST(11/1부터 서머타임 끝) → 다음 자정 11/4 00:00 PST = 08:00 UTC = 17:00 KST
    quota = module._quota_info(_quota_error(DAILY), datetime(2026, 11, 3, 11, 0, tzinfo=UTC))
    assert quota["kind"] == "daily"
    assert datetime.fromisoformat(quota["retryAt"]) == datetime(2026, 11, 4, 8, 0, tzinfo=UTC)


def test_서머타임_중엔_한국_오후_4시(module):
    quota = module._quota_info(_quota_error(DAILY), datetime(2026, 7, 1, 12, 0, tzinfo=UTC))
    assert datetime.fromisoformat(quota["retryAt"]) == datetime(2026, 7, 2, 7, 0, tzinfo=UTC)


def test_서머타임이_끝나는_날_새벽에도_자정을_맞게(module):
    # 11/1 01:30 PDT(아직 서머타임) → 그날 02:00에 PST로 바뀌므로 다음 자정은 11/2 00:00 PST = 08:00 UTC
    quota = module._quota_info(_quota_error(DAILY), datetime(2026, 11, 1, 8, 30, tzinfo=UTC))
    assert datetime.fromisoformat(quota["retryAt"]) == datetime(2026, 11, 2, 8, 0, tzinfo=UTC)


def test_분당_한도는_retryDelay만큼(module):
    now = datetime(2026, 11, 3, 11, 0, tzinfo=UTC)
    quota = module._quota_info(_quota_error(MINUTE, "36.4s"), now)
    assert quota["kind"] == "minute"
    assert datetime.fromisoformat(quota["retryAt"]) == now + timedelta(seconds=37)


def test_대기_시간이_없으면_1분(module):
    now = datetime(2026, 11, 3, 11, 0, tzinfo=UTC)
    quota = module._quota_info(RuntimeError("429 RESOURCE_EXHAUSTED. Resource has been exhausted"), now)
    assert datetime.fromisoformat(quota["retryAt"]) == now + timedelta(seconds=60)


def test_한도가_아닌_오류는_None(module):
    assert module._quota_info(RuntimeError("503 UNAVAILABLE. high demand")) is None
    assert module._quota_info(RuntimeError("공고 429번을 찾을 수 없어요")) is None


def test_챗봇은_429와_한도_정보를_돌려준다(monkeypatch):
    monkeypatch.setattr(chat, "_verify_user", lambda authorization: "uid")

    def fail(*args, **kwargs):
        raise _quota_error(DAILY)

    monkeypatch.setattr(chat, "chat", fail)
    res = TestClient(chat.app).post("/api/chat", json={"message": "공고 찾아줘", "history": []})
    assert res.status_code == 429
    body = res.json()
    assert body["detail"] == "오늘 AI 사용량을 다 썼어요."
    assert body["quota"]["kind"] == "daily"


def test_챗봇_일반_오류는_그대로_502(monkeypatch):
    monkeypatch.setattr(chat, "_verify_user", lambda authorization: "uid")

    def fail(*args, **kwargs):
        raise RuntimeError("503 UNAVAILABLE")

    monkeypatch.setattr(chat, "chat", fail)
    res = TestClient(chat.app).post("/api/chat", json={"message": "공고 찾아줘", "history": []})
    assert res.status_code == 502
    assert "quota" not in res.json()


def test_PDF_분석도_429(monkeypatch, parse_pdf):
    monkeypatch.setattr(parse_pdf, "_verify_user", lambda authorization: "uid")
    monkeypatch.setattr(parse_pdf, "extract_text", lambda data: "이력서 " * 50)

    def fail(text):
        raise _quota_error(MINUTE)

    monkeypatch.setattr(parse_pdf, "parse_resume_text", fail)
    res = TestClient(parse_pdf.app).post("/api/parse-pdf", content=b"%PDF-1.4", headers={"Content-Type": "application/pdf"})
    assert res.status_code == 429
    assert res.json()["quota"]["kind"] == "minute"


def test_스트리밍은_error_이벤트에_한도_정보를_싣는다(monkeypatch):
    monkeypatch.setattr(roadmap, "_verify_user", lambda authorization: "uid")

    def events(*args, **kwargs):
        yield {"type": "steps", "steps": []}
        raise _quota_error(DAILY)

    monkeypatch.setattr(roadmap, "_roadmap_events", events)
    res = TestClient(roadmap.app).post("/api/roadmap/stream", json={"job_id": 1})
    lines = [json.loads(line) for line in res.text.splitlines() if line.strip()]
    assert lines[-1]["type"] == "error"
    assert lines[-1]["detail"] == "오늘 AI 사용량을 다 썼어요."
    assert lines[-1]["quota"]["kind"] == "daily"


def test_비스트리밍_비교분석도_429(monkeypatch):
    monkeypatch.setattr(roadmap, "_verify_user", lambda authorization: "uid")

    def fail(*args, **kwargs):
        raise _quota_error(MINUTE)

    monkeypatch.setattr(roadmap, "generate_roadmap", fail)
    res = TestClient(roadmap.app).post("/api/roadmap", json={"job_id": 1})
    assert res.status_code == 429
    assert res.json()["quota"]["kind"] == "minute"
