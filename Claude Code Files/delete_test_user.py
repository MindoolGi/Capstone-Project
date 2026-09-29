"""
delete_test_user.py
디버깅용 — 테스트 계정을 auth.users에서 통째로 삭제한다.

Supabase 대시보드에서 테이블 하나하나 지울 필요 없이, 이메일 하나로 계정 전체를 지운다.
auth.users를 지우면 public.user가 FK(on delete cascade)로 같이 지워지고, 거기 연결된
resume/project/usertech/usercertificate/resume_project 등도 전부 연쇄 삭제된다.

auth.users 행 자체가 없어지는 거라 "이미 가입된 이메일"이라는 상태도 완전히 사라진다 —
그래서 같은 이메일로 다시 회원가입하면 인증번호(OTP) 메일이 처음 가입처럼 다시 발송된다.
(public.user만 지우고 auth.users를 안 지우면 이메일 인증 기록이 남아서 재가입이 꼬인다.)

사용:
    python "Claude Code Files/delete_test_user.py" someone@example.com
"""

import os
import sys

from dotenv import load_dotenv
from supabase import create_client

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

load_dotenv()

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_KEY"]
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)


def find_user_by_email(email: str):
    page = 1
    while True:
        users = supabase.auth.admin.list_users(page=page, per_page=1000)
        if not users:
            return None
        for u in users:
            if (u.email or "").lower() == email.lower():
                return u
        if len(users) < 1000:
            return None
        page += 1


def main():
    if len(sys.argv) != 2:
        print("사용법: python delete_test_user.py <이메일>")
        sys.exit(1)

    email = sys.argv[1].strip()
    user = find_user_by_email(email)
    if not user:
        print(f"해당 이메일의 계정을 못 찾았어: {email}")
        sys.exit(1)

    answer = input(
        f"'{email}' (id={user.id}) 계정을 완전히 삭제할까? "
        f"이력서/프로젝트/자격증/기술 등 관련 데이터도 전부 같이 지워져. (y/N): "
    )
    if answer.strip().lower() != "y":
        print("취소했어.")
        return

    supabase.auth.admin.delete_user(user.id)
    print(f"삭제 완료: {email} (다시 같은 이메일로 가입하면 인증번호가 새로 발송돼)")


if __name__ == "__main__":
    main()
