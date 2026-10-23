"""Gemini 과부하/지연 대응 로직 단위테스트 (roadmap.py의 _generate_content).

실제 Gemini 대신 "503을 내는 가짜", "시간 초과(504)를 내는 가짜"를 끼워 넣고
"대체 모델로 넘어가는지", "1분 동안 기본 모델을 건너뛰는지"만 검사한다.
2026-10 발표 전 테스트 중 기본 모델이 503을 계속 내거나 279초씩 걸린 문제에 대한 회귀 테스트.
chat.py/parse-pdf.py에도 같은 함수가 있다(아래 parametrize로 셋 다 검사).
"""

import pytest

import chat
import roadmap


class FakeGemini:
    """models.generate_content 호출을 기록하고, 모델별로 정해둔 동작을 한다."""

    def __init__(self, behavior):
        self.behavior = behavior  # {모델명: "ok" | Exception}
        self.calls = []
        self.models = self

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        outcome = self.behavior.get(kwargs["model"], "ok")
        if isinstance(outcome, Exception):
            raise outcome
        return f"answer from {kwargs['model']}"


@pytest.fixture(params=["chat", "roadmap", "parse_pdf"])
def module(request, parse_pdf):
    mod = {"chat": chat, "roadmap": roadmap, "parse_pdf": parse_pdf}[request.param]
    mod._main_model_down_until = 0.0
    mod._fallback_down_until = 0.0
    yield mod
    mod._main_model_down_until = 0.0
    mod._fallback_down_until = 0.0


def _install(monkeypatch, module, fake):
    monkeypatch.setattr(module, "_gemini", lambda timeout_ms=None: fake)


def test_정상이면_기본_모델만_부름(monkeypatch, module):
    fake = FakeGemini({})
    _install(monkeypatch, module, fake)

    assert module._generate_content(model=module.MODEL, contents="질문") == f"answer from {module.MODEL}"
    assert [c["model"] for c in fake.calls] == [module.MODEL]


def test_503이면_대체_모델로(monkeypatch, module):
    fake = FakeGemini({module.MODEL: RuntimeError("503 UNAVAILABLE. high demand")})
    _install(monkeypatch, module, fake)

    result = module._generate_content(model=module.MODEL, contents="질문")
    assert result == f"answer from {module.FALLBACK_MODEL}"
    assert [c["model"] for c in fake.calls] == [module.MODEL, module.FALLBACK_MODEL]


def test_시간초과_504도_대체_모델로(monkeypatch, module):
    fake = FakeGemini({module.MODEL: RuntimeError("504 DEADLINE_EXCEEDED. Deadline expired")})
    _install(monkeypatch, module, fake)

    assert module._generate_content(model=module.MODEL, contents="질문") == f"answer from {module.FALLBACK_MODEL}"


def test_한번_막히면_1분동안_기본_모델을_건너뜀(monkeypatch, module):
    fake = FakeGemini({module.MODEL: RuntimeError("503 UNAVAILABLE")})
    _install(monkeypatch, module, fake)

    module._generate_content(model=module.MODEL, contents="1번째")
    module._generate_content(model=module.MODEL, contents="2번째")
    # 2번째 호출은 막힌 기본 모델을 다시 시도하지 않고 바로 대체 모델로 (3번 호출, 4번 아님)
    assert [c["model"] for c in fake.calls] == [module.MODEL, module.FALLBACK_MODEL, module.FALLBACK_MODEL]


def test_1분이_지나면_다시_기본_모델(monkeypatch, module):
    fake = FakeGemini({})
    _install(monkeypatch, module, fake)
    module._main_model_down_until = 1.0  # 이미 지난 시각

    module._generate_content(model=module.MODEL, contents="질문")
    assert fake.calls[0]["model"] == module.MODEL


def test_과부하가_아닌_에러는_그대로_올려보냄(monkeypatch, module):
    # 예: 400 잘못된 요청 — 대체 모델로 숨기면 진짜 버그를 놓친다
    fake = FakeGemini({module.MODEL: RuntimeError("400 INVALID_ARGUMENT")})
    _install(monkeypatch, module, fake)

    with pytest.raises(RuntimeError, match="400"):
        module._generate_content(model=module.MODEL, contents="질문")
    assert len(fake.calls) == 1


def test_대체_모델은_생각단계를_low로(monkeypatch, module):
    fake = FakeGemini({module.MODEL: RuntimeError("503 UNAVAILABLE")})
    _install(monkeypatch, module, fake)

    module._generate_content(model=module.MODEL, contents="질문")
    fallback_config = fake.calls[1]["config"]
    assert fallback_config.thinking_config.thinking_level.name.lower() == "low"


# ---------------------------------------------------------------------------
# 대체 모델도 막혔을 때 (무료 티어 하루 20회 한도 — 2026-10-24 실제로 소진됨)
# ---------------------------------------------------------------------------
def _install_recording(monkeypatch, module, fake):
    """_gemini(timeout_ms)가 어떤 시간 제한으로 불렸는지도 기록한다."""
    timeouts = []

    def factory(timeout_ms=None):
        timeouts.append(timeout_ms)
        return fake

    monkeypatch.setattr(module, "_gemini", factory)
    return timeouts


def test_대체_모델이_한도초과면_기본_모델을_제한없이_다시(monkeypatch, module):
    fake = FakeGemini({
        module.MODEL: RuntimeError("504 DEADLINE_EXCEEDED"),
        module.FALLBACK_MODEL: RuntimeError("429 RESOURCE_EXHAUSTED. Generate content requests per day limit"),
    })
    timeouts = _install_recording(monkeypatch, module, fake)
    first_try = {"done": False}
    original = fake.generate_content

    def flaky(**kwargs):  # 기본 모델은 첫 시도만 시간 초과, 제한 없이 다시 부르면 성공
        if kwargs["model"] == module.MODEL and not first_try["done"]:
            first_try["done"] = True
            fake.calls.append(kwargs)
            raise RuntimeError("504 DEADLINE_EXCEEDED")
        if kwargs["model"] == module.MODEL:
            fake.calls.append(kwargs)
            return f"answer from {module.MODEL}"
        return original(**kwargs)

    fake.generate_content = flaky
    result = module._generate_content(model=module.MODEL, contents="질문")

    assert result == f"answer from {module.MODEL}"
    assert [c["model"] for c in fake.calls] == [module.MODEL, module.FALLBACK_MODEL, module.MODEL]
    assert timeouts == [module.MAIN_TIMEOUT_MS, None, None]  # 마지막 재시도는 시간 제한 없음
    assert module._fallback_down_until > 0


def test_대체_모델이_막혀있는_동안엔_기본_모델만_제한없이(monkeypatch, module):
    module._fallback_down_until = 1e18  # 아직 막혀 있음
    module._main_model_down_until = 1e18  # 기본 모델도 "막힘" 표시가 남아 있어도
    fake = FakeGemini({})
    timeouts = _install_recording(monkeypatch, module, fake)

    module._generate_content(model=module.MODEL, contents="질문")
    assert [c["model"] for c in fake.calls] == [module.MODEL]
    assert timeouts == [None]


def test_대체_모델이_막혀있으면_기본_모델_에러는_그대로(monkeypatch, module):
    module._fallback_down_until = 1e18
    fake = FakeGemini({module.MODEL: RuntimeError("503 UNAVAILABLE")})
    _install_recording(monkeypatch, module, fake)
    with pytest.raises(RuntimeError, match="503"):
        module._generate_content(model=module.MODEL, contents="질문")

