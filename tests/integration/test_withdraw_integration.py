"""회원 탈퇴 통합테스트(2026-11-08) — 실제 Supabase에서 계정 하나를 지우면 개인 데이터가 전부 같이 지워지는지.

A·B(conftest의 users)는 다른 테스트가 쓰므로 여기선 탈퇴 전용 임시 계정을 따로 만든다. 실행 방법은 conftest.py.
"""

import os
from datetime import date, timedelta

import pytest

from live_helpers import TempUser

pytestmark = pytest.mark.skipif(os.environ.get("RUN_INTEGRATION") != "1", reason="RUN_INTEGRATION=1일 때만(실제 DB 필요)")

PNG_1PX = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c636000000200"
    "0154a24f5d0000000049454e44ae426082"
)
# 탈퇴 후 비어 있어야 하는 개인 테이블(사용자 id 칸 이름)
OWNED = {
    "user": "id", "resume": "user_id", "usertech": "user_id", "project": "user_id", "roadmap": "user_id",
    "learning_todo": "user_id", "calendar_event": "user_id", "chat_session": "user_id", "chat_message": "user_id",
}


def test_탈퇴하면_계정과_개인_데이터가_모두_지워지고_남의_데이터는_그대로(client, admin, core_module, users):
    other, _ = users  # 같은 DB의 다른 사용자 — 탈퇴에 휩쓸리면 안 됨
    u = TempUser(core_module, admin, "withdraw")
    try:
        job_id = client.get("/api/core/jobs?keyword=백엔드&size=1", headers=u.headers).json()["items"][0]["id"]
        tech = admin.table("techstack").select("id").eq("name", "Docker").single().execute().data["id"]
        client.put("/api/core/user/profile-image", headers={**u.headers, "Content-Type": "image/png"}, content=PNG_1PX)
        u.insert("resume", {"user_id": u.id, "title": "탈퇴 테스트", "is_default": True})
        u.insert("usertech", {"user_id": u.id, "techstack_id": tech})
        u.insert("project", {"user_id": u.id, "title": "p", "description": "d"})
        u.insert("roadmap", {"user_id": u.id, "job_id": job_id, "tech_id": tech, "step_order": 1, "is_completed": False})
        todo = u.insert("learning_todo", {"user_id": u.id, "job_id": job_id, "tech_id": tech, "category": "tech",
                                          "content": "(1일) t", "step_order": 1, "is_completed": False})[0]
        u.insert("calendar_event", {"user_id": u.id, "event_date": (date.today() + timedelta(days=1)).isoformat(),
                                    "start_time": "20:00", "title": "t", "learning_todo_id": todo["id"]})
        session = u.insert("chat_session", {"user_id": u.id, "title": "t"})[0]
        u.insert("chat_message", {"session_id": session["id"], "user_id": u.id, "role": "user", "content": "안녕"})
        other_before = admin.table("user").select("id").eq("id", other.id).execute().data
        assert all(admin.table(t).select("*").eq(col, u.id).execute().data for t, col in OWNED.items()), "준비 데이터가 덜 들어감"

        wrong = client.request("DELETE", "/api/core/user/me", headers=u.headers, json={"password": "틀린-비밀번호"})
        assert wrong.status_code == 403
        assert admin.table("user").select("id").eq("id", u.id).execute().data  # 틀리면 아무것도 안 지움

        assert client.request("DELETE", "/api/core/user/me", headers=u.headers, json={"password": u.password}).status_code == 200

        for table, col in OWNED.items():
            assert admin.table(table).select("*").eq(col, u.id).execute().data == [], f"{table}에 남음"
        assert not any(f.get("name") == "avatar" for f in admin.storage.from_("avatars").list(u.id)), "프로필 사진이 남음"
        assert client.get("/api/core/user/me", headers=u.headers).status_code == 401  # 남은 토큰으로도 못 씀
        assert admin.table("user").select("id").eq("id", other.id).execute().data == other_before
    finally:
        try:
            admin.auth.admin.delete_user(u.id)  # 테스트가 중간에 실패했을 때만 실제로 지울 게 있음
        except Exception:
            pass
