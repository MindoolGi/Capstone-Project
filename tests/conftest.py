"""pytest 공통 설정 — frontend/api/*.py(FastAPI 서버 파일)를 모듈로 import할 수 있게 한다.

단위테스트는 실제 Supabase/Gemini를 절대 부르지 않는다. DB나 Gemini가 필요한 함수는 각 테스트에서
monkeypatch로 가짜 객체를 끼워 넣고, 우리 코드의 규칙/분기 처리만 검사한다 — 그래서 인터넷이나
.env 없이도(예: GitHub Actions) 몇 초 안에 항상 같은 결과로 돈다.

실행 (프로젝트 루트에서):
    pip install -r frontend/requirements.txt pytest
    python -m pytest tests
"""

import importlib.util
import sys
from pathlib import Path

import pytest

API_DIR = Path(__file__).resolve().parents[1] / "frontend" / "api"
sys.path.insert(0, str(API_DIR))
sys.path.insert(0, str(Path(__file__).resolve().parent))  # live_helpers.py(실제 DB 테스트 공용)


@pytest.fixture(scope="session")
def parse_pdf():
    """parse-pdf.py는 파일명에 하이픈이 있어서 일반 import가 안 돼 경로로 직접 불러온다."""
    spec = importlib.util.spec_from_file_location("parse_pdf", API_DIR / "parse-pdf.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
