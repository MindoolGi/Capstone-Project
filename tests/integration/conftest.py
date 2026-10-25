"""통합테스트 공통 준비 — 실제 Supabase(DB·인증·권한)에 붙는다.

단위테스트(tests/*.py)는 DB를 가짜로 바꿔 끼워 "우리 코드의 규칙"만 보지만, 여기서는 진짜 DB에 임시 계정 2개를
만들어 core.py API가 실제로 저장·조회·삭제되는지, 그리고 RLS(행 단위 권한) 때문에 남의 데이터를 못 건드리는지까지
확인한다. 끝나면 임시 계정을 지운다(계정에 딸린 데이터는 FK cascade로 같이 삭제).

Gemini는 부르지 않는다(비교분석·추천학습 생성 대신 그 결과 행을 직접 넣고 검사) — 결과가 매번 같고 무료 한도도 안 씀.

실행 (프로젝트 루트, .env에 SUPABASE_URL·SUPABASE_SERVICE_KEY·anon 키 필요):
    RUN_INTEGRATION=1 python -m pytest tests/integration -v        (PowerShell: $env:RUN_INTEGRATION=1; python -m pytest tests/integration -v)
환경 변수가 없으면 전부 건너뛴다 — GitHub Actions(키 없음)에서 도는 단위테스트에는 영향 없음.
"""

import os
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient

ENABLED = os.environ.get("RUN_INTEGRATION") == "1"


@pytest.fixture(scope="session")
def core_module():
    import core  # tests/conftest.py가 frontend/api를 import 경로에 넣어둠(import 시 .env도 읽음)

    return core


@pytest.fixture(scope="session")
def admin(core_module):
    from supabase import create_client

    return create_client(core_module._supabase_url(), os.environ["SUPABASE_SERVICE_KEY"])


@pytest.fixture(scope="session")
def client(core_module):
    return TestClient(core_module.app)


class TempUser:
    """임시 계정 하나 — core.py는 TestClient로, 그 외 테이블(학습 할 일·캘린더 등)은 화면처럼 사용자 토큰으로 PostgREST를 직접 부른다."""

    def __init__(self, core_module, admin, label):
        self.url, self.anon = core_module._supabase_url(), core_module._anon_key()
        self.email = f"it-{label}-{uuid.uuid4().hex[:8]}@example.com"
        password = "It-pass-" + uuid.uuid4().hex[:12]
        self.id = admin.auth.admin.create_user({"email": self.email, "password": password, "email_confirm": True}).user.id
        res = httpx.post(
            f"{self.url}/auth/v1/token?grant_type=password",
            headers={"apikey": self.anon},
            json={"email": self.email, "password": password},
        )
        self.token = res.json()["access_token"]
        self.headers = {"Authorization": f"Bearer {self.token}"}

    def _rest_headers(self):
        return {"apikey": self.anon, "Authorization": f"Bearer {self.token}", "Prefer": "return=representation"}

    def select(self, table, query):
        res = httpx.get(f"{self.url}/rest/v1/{table}?{query}", headers=self._rest_headers())
        res.raise_for_status()
        return res.json()

    def insert(self, table, rows):
        res = httpx.post(f"{self.url}/rest/v1/{table}", headers=self._rest_headers(), json=rows)
        res.raise_for_status()
        return res.json()


@pytest.fixture(scope="session")
def users(core_module, admin):
    """임시 계정 A(주인공)·B(남의 데이터를 건드려 보는 쪽). 끝나면 삭제하고 남은 게 없는지 확인한다."""
    if not ENABLED:
        pytest.skip("통합테스트는 RUN_INTEGRATION=1일 때만 실행(실제 DB 필요)")
    created = []
    try:
        a = TempUser(core_module, admin, "a")
        created.append(a)
        b = TempUser(core_module, admin, "b")
        created.append(b)
        yield a, b
    finally:
        for u in created:
            try:
                admin.storage.from_("avatars").remove([f"{u.id}/avatar"])
            except Exception:
                pass
            admin.auth.admin.delete_user(u.id)
            left = admin.table("user").select("id").eq("id", u.id).execute().data
            assert not left, f"임시 계정 {u.email}의 프로필이 남아 있음"
