"""실제 Supabase에 붙는 테스트(tests/integration, tests/e2e)가 같이 쓰는 임시 계정 도우미."""

import uuid

import httpx


class TempUser:
    """임시 계정 하나 — core.py는 TestClient로, 그 외 테이블(학습 할 일·캘린더 등)은 화면처럼 사용자 토큰으로 PostgREST를 직접 부른다."""

    def __init__(self, core_module, admin, label):
        self.url, self.anon = core_module._supabase_url(), core_module._anon_key()
        self.email = f"it-{label}-{uuid.uuid4().hex[:8]}@example.com"
        self.password = password = "It-pass-" + uuid.uuid4().hex[:12]  # E2E는 화면에서 이 비밀번호로 로그인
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
