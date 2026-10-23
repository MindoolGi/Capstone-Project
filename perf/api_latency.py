"""API 응답 시간 측정 (성능 지표) — 개발용 오프라인 스크립트.

단위테스트와 달리 **실제 Supabase와 실제 Gemini를 부른다**(응답 시간을 재는 게 목적이라). 실제 사용자
데이터를 건드리지 않도록 매번 임시 테스트 계정을 만들어 쓰고, 끝나면 지운다(계정과 연결된 데이터는
cascade로 같이 지워짐). 비교분석이 만드는 "회사가 중시하는 가치" 캐시(acceptedprofile)는 공고 단위
공유 캐시라 남는다.

측정 방식:
    각 FastAPI 앱(core/chat/roadmap/parse-pdf/match)을 TestClient로 같은 프로세스 안에서 호출하고,
    요청 하나의 시작~응답 수신 시간을 잰다. 그래서 "브라우저 → 우리 서버" 네트워크 구간은 빠지고,
    우리 서버 처리 + Supabase/Gemini 왕복 시간이 들어간다. 일반 API는 10회, Gemini를 부르는 API는
    무료 티어 한도 때문에 2~3회만 재고 호출 사이에 쉰다.

준비/실행 (프로젝트 루트에서, .env에 GEMINI_API_KEY / SUPABASE_URL / SUPABASE_SERVICE_KEY,
frontend/.env에 VITE_SUPABASE_PUBLISHABLE_KEY 필요):
    python perf/api_latency.py                 # 결과: docs/test-results/api-latency.md
    python perf/api_latency.py --quick         # 일반 API만 (Gemini 안 부름)
"""

import argparse
import io
import os
import statistics
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "frontend" / "api"
sys.path.insert(0, str(API_DIR))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import importlib.util  # noqa: E402

import httpx  # noqa: E402
import pymupdf  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from supabase import create_client  # noqa: E402

import chat  # noqa: E402
import core  # noqa: E402
import match  # noqa: E402
import roadmap  # noqa: E402

_spec = importlib.util.spec_from_file_location("parse_pdf", API_DIR / "parse-pdf.py")
parse_pdf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(parse_pdf)

OUT = ROOT / "docs" / "test-results" / "api-latency.md"
results = []  # (그룹, 이름, [초], 비고)


def measure(group, name, fn, n, pause=0.0, note=""):
    times, errors = [], []
    for i in range(n):
        fallback_before = _fallback_flags()
        t = time.perf_counter()
        res = fn()
        elapsed = time.perf_counter() - t
        if res.status_code >= 400:
            errors.append(f"{res.status_code} {res.text[:80]}")
        else:
            times.append(elapsed)
        if _fallback_flags() != fallback_before:
            note = (note + " · " if note else "") + "측정 중 대체 모델 전환 발생"
        print(f"  {name} #{i + 1}: {elapsed:.3f}s {res.status_code}")
        if pause and i < n - 1:
            time.sleep(pause)
    if errors:
        note = (note + " · " if note else "") + f"실패 {len(errors)}회: {errors[0]}"
    results.append((group, name, times, note))


def _fallback_flags():
    return tuple(m._main_model_down_until > 0 for m in (chat, roadmap, parse_pdf))


def make_pdf() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    lines = [
        "이력서", "이름: 테스트", "학력: 강남대학교 소프트웨어전공 (2021~2027)",
        "경력: 테스트회사 백엔드 인턴 (2025.01~2025.06)",
        "프로젝트: Future Drive - React와 FastAPI로 만든 취업 역량 분석 서비스 (2025.03~2026.10)",
        "자격증: 정보처리기사 (2026, 한국산업인력공단)", "기술: Java, Python, SQL, React",
    ]
    for i, line in enumerate(lines):
        page.insert_text((60, 80 + i * 28), line, fontname="korea", fontsize=12)
    data = doc.tobytes()
    doc.close()
    return data


def fmt(x):
    return f"{x * 1000:.0f}ms" if x < 1 else f"{x:.1f}초"


def write_report(started, quick):
    lines = [
        "# API 응답 시간 측정 결과",
        "",
        f"- 측정 시각: {started} (로컬, Windows, Python {sys.version.split()[0]})",
        "- 방법: `perf/api_latency.py` — 임시 테스트 계정으로 실제 Supabase·Gemini를 호출, 요청 하나의 시작~응답 시간.",
        "  서버를 같은 프로세스에서 호출해서 브라우저↔우리 서버 네트워크 구간은 빠져 있다. 배포(Vercel) 환경에선 콜드 스타트 등으로 더 걸릴 수 있다.",
        f"- 범위: {'일반 API만 (--quick)' if quick else '일반 API 13개 + AI API 6개'}",
        "",
        "| 구분 | API | 횟수 | 평균 | 중앙값 | 최소 | 최대 | 비고 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for group, name, times, note in results:
        if times:
            lines.append(
                f"| {group} | `{name}` | {len(times)} | {fmt(statistics.mean(times))} | "
                f"{fmt(statistics.median(times))} | {fmt(min(times))} | {fmt(max(times))} | {note} |"
            )
        else:
            lines.append(f"| {group} | `{name}` | 0 | - | - | - | - | {note} |")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n저장: {OUT}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true", help="Gemini를 부르는 API는 건너뜀")
    args = parser.parse_args()
    started = datetime.now().strftime("%Y-%m-%d %H:%M")

    url, anon = core._supabase_url(), core._anon_key()
    admin = create_client(url, os.environ["SUPABASE_SERVICE_KEY"])
    email, pw = f"perf-{uuid.uuid4().hex[:8]}@example.com", "Perf-pass-12345"
    uid = admin.auth.admin.create_user({"email": email, "password": pw, "email_confirm": True}).user.id
    print(f"임시 계정 생성: {email}")
    try:
        token = httpx.post(
            f"{url}/auth/v1/token?grant_type=password", headers={"apikey": anon},
            json={"email": email, "password": pw},
        ).json()["access_token"]
        H = {"Authorization": f"Bearer {token}"}
        c_core, c_chat = TestClient(core.app), TestClient(chat.app)
        c_road, c_pdf, c_match = TestClient(roadmap.app), TestClient(parse_pdf.app), TestClient(match.app)

        # --- 준비: 이력서 + 보유 기술, 목표 공고 ---
        c_core.patch("/api/core/user/name", headers=H, json={"name": "성능측정"})
        rid = admin.table("resume").insert({"user_id": uid, "title": "측정용", "is_default": True}).execute().data[0]["id"]
        resume_body = {
            "personal": {"name": "성능측정"}, "education": [], "career": [],
            "project": [{"period": "2025-03", "periodSub": "2026-10", "title": "Future Drive",
                         "note": "React와 FastAPI로 만든 취업 역량 분석 서비스"}],
            "license": [{"period": "2026", "periodSub": "한국산업인력공단", "title": "정보처리기사", "note": ""}],
            "skills": [{"period": s} for s in ("Java", "Python", "SQL", "React")],
        }
        c_core.put(f"/api/core/resume/{rid}", headers=H, json=resume_body)
        job_id = c_core.get("/api/core/jobs?keyword=백엔드&size=1", headers=H).json()["items"][0]["id"]
        print(f"목표 공고 id: {job_id}")

        # --- AI API (Gemini) — 비교분석을 먼저 만들어야 로드맵/추천학습 측정이 가능 ---
        if not args.quick:
            print("\n[AI API]")
            measure("AI", "POST /api/roadmap (비교분석)", lambda: c_road.post(
                "/api/roadmap", headers=H, json={"job_id": job_id, "resume_id": rid}), 3, pause=5,
                note="1회차는 회사 가치 분석 캐시가 없으면 더 걸림")
            measure("AI", "POST /api/roadmap/learning (추천학습)", lambda: c_road.post(
                "/api/roadmap/learning", headers=H, json={"job_id": job_id}), 2, pause=5)
            measure("AI", "POST /api/chat (챗봇 공고 검색)", lambda: c_chat.post(
                "/api/chat", headers=H, json={"message": "백엔드 공고 3개 찾아줘", "history": []}), 3, pause=5)
            pdf = make_pdf()
            measure("AI", "POST /api/parse-pdf (PDF 분석)", lambda: c_pdf.post(
                "/api/parse-pdf", headers={**H, "Content-Type": "application/pdf"}, content=pdf), 3, pause=5)
            measure("AI", "POST /api/match (적합도 계산)", lambda: c_match.post(
                "/api/match", headers=H, json={}), 2, pause=60,
                note="공고 30건 임베딩 — 1분 간격으로 측정(분당 한도)")
            measure("AI", "GET /api/match/top (추천 공고 조회)", lambda: c_match.get(
                "/api/match/top?size=10", headers=H), 10, note="저장된 결과 조회만, Gemini 안 부름")
        else:
            ts = admin.table("techstack").select("id").in_("name", ["Docker", "AWS"]).execute().data
            admin.table("roadmap").insert([{"user_id": uid, "job_id": job_id, "tech_id": t["id"], "step_order": i + 1,
                                            "is_completed": False} for i, t in enumerate(ts)]).execute()

        # --- 일반 API (core.py) ---
        print("\n[일반 API]")
        steps = c_core.get(f"/api/core/roadmap/{job_id}", headers=H).json()
        step_id = steps[0]["id"] if steps else None
        png = bytes.fromhex(
            "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c636000000200"
            "0154a24f5d0000000049454e44ae426082")
        N = 10
        measure("일반", "GET /user/me", lambda: c_core.get("/api/core/user/me", headers=H), N)
        measure("일반", "GET /user/summary", lambda: c_core.get("/api/core/user/summary", headers=H), N,
                note="DB 조회 4번")
        measure("일반", "PATCH /user/name", lambda: c_core.patch("/api/core/user/name", headers=H, json={"name": "성능측정"}), N)
        measure("일반", "PUT /user/profile-image", lambda: c_core.put(
            "/api/core/user/profile-image", headers={**H, "Content-Type": "image/png"}, content=png), N,
            note="Storage 업로드 + DB 수정")
        measure("일반", "GET /resume", lambda: c_core.get("/api/core/resume", headers=H), N)
        measure("일반", "GET /resume/{id}", lambda: c_core.get(f"/api/core/resume/{rid}", headers=H), N,
                note="DB 조회 6번")
        measure("일반", "PUT /resume/{id}", lambda: c_core.put(f"/api/core/resume/{rid}", headers=H, json=resume_body), N,
                note="DB 쓰기 여러 번 + 상세 재조회")
        measure("일반", "GET /jobs (검색)", lambda: c_core.get("/api/core/jobs?keyword=백엔드&size=8", headers=H), N,
                note="회사명 조회 + 공고 조회(12,061건 중)")
        measure("일반", "GET /jobs/{id}", lambda: c_core.get(f"/api/core/jobs/{job_id}", headers=H), N)
        measure("일반", "GET /roadmap/jobs", lambda: c_core.get("/api/core/roadmap/jobs", headers=H), N)
        measure("일반", "GET /roadmap/{jobId}", lambda: c_core.get(f"/api/core/roadmap/{job_id}", headers=H), N)
        if step_id:
            measure("일반", "PATCH /roadmap/{id}/complete", lambda: c_core.patch(
                f"/api/core/roadmap/{step_id}/complete", headers=H, json={"completed": True}), N)
        measure("일반", "DELETE /roadmap/{jobId}", lambda: c_core.delete(f"/api/core/roadmap/{job_id}", headers=H), N,
                note="첫 회 이후엔 지울 행이 없는 상태")
    finally:
        try:
            admin.storage.from_("avatars").remove([f"{uid}/avatar"])
        except Exception:
            pass
        admin.auth.admin.delete_user(uid)
        print("임시 계정 삭제 완료")
    write_report(started, args.quick)


if __name__ == "__main__":
    main()
