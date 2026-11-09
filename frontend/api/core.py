"""Future Drive 일반 API (User/Job/Resume/Roadmap 13개) — FastAPI, Vercel Python 함수.

원래 이 13개는 Spring Boot(backend/)로 구현했는데, Vercel이 Java를 돌리지 못해서 배포하려면
Spring Boot만 Render 같은 별도 서버에 올려야 했다. 배포를 Vercel 한 곳으로 단순화하려고
(2026-10 팀 결정) 같은 동작을 Python으로 그대로 옮긴 것이 이 파일이다. Spring Boot 코드는
혹시 몰라 backend/에 그대로 남겨뒀고, frontend/src/springApi.js의 API_BASE 한 줄만 바꾸면
다시 Spring Boot로 되돌릴 수 있다.

동작은 Spring Boot 버전과 1:1로 같다 — 경로/요청/응답 형식 모두 동일(docs/api-spec.md):
- 서비스 롤 키를 쓰지 않는다. 호출한 사용자 본인의 Supabase 로그인 토큰을 그대로 PostgREST에
  실어 보내서, 프론트가 Supabase를 직접 호출할 때와 똑같이 RLS(본인 데이터만)가 적용된다
  (backend/.../SupabaseRestClient.java와 같은 설계).
- 토큰 검증은 Spring Boot가 JWKS로 서명을 확인하던 것 대신 Supabase Auth(/auth/v1/user)에
  토큰을 물어보는 방식 — chat.py 등 다른 FastAPI 파일과 같은 방식이다.

배포 (Vercel, Root Directory = frontend): /api/core/* 로 연결된다. 필요한 환경 변수는
SUPABASE_URL(또는 VITE_SUPABASE_URL)과 VITE_SUPABASE_PUBLISHABLE_KEY(프론트가 이미 쓰는
공개 키) — 서비스 롤 키는 안 쓴다.

로컬 개발:
    python frontend/api/core.py          # http://127.0.0.1:8004
"""

import os
import sys
import time
from pathlib import Path
from typing import Any, Optional
from urllib.parse import quote

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
load_dotenv(ROOT / "frontend" / ".env")  # VITE_SUPABASE_PUBLISHABLE_KEY는 프론트 .env에 있다


def _require_env(*names: str) -> str:
    for name in names:
        value = os.getenv(name)
        if value:
            return value
    raise RuntimeError(
        f"환경 변수 {' 또는 '.join(names)} 가 없어. 로컬이면 .env / frontend/.env 에, "
        "Vercel이면 Settings → Environment Variables 에 등록해줘."
    )


def _supabase_url() -> str:
    return _require_env("SUPABASE_URL", "VITE_SUPABASE_URL").rstrip("/")


def _anon_key() -> str:
    return _require_env("SUPABASE_PUBLISHABLE_KEY", "VITE_SUPABASE_PUBLISHABLE_KEY")


_http = httpx.Client(timeout=30)


# ---------------------------------------------------------------------------
# Supabase 호출 (SupabaseRestClient.java 포팅)
# ---------------------------------------------------------------------------
class Supabase:
    """요청 1건 동안 쓰는 PostgREST/Storage 클라이언트 — 사용자 토큰을 그대로 실어 보낸다."""

    def __init__(self, token: str):
        self.token = token
        self.rest = _supabase_url() + "/rest/v1"
        self.storage = _supabase_url() + "/storage/v1"

    def _headers(self, extra: Optional[dict] = None) -> dict:
        headers = {"apikey": _anon_key(), "Authorization": f"Bearer {self.token}"}
        if extra:
            headers.update(extra)
        return headers

    def _send(self, method: str, path_and_query: str, *, json: Any = None, headers: Optional[dict] = None):
        # path_and_query는 호출하는 쪽에서 필터 값을 이미 퍼센트 인코딩해서 넘긴다 — httpx는
        # 이미 인코딩된 %XX를 다시 인코딩하지 않아서 그대로 보내면 된다.
        res = _http.request(method, self.rest + path_and_query, json=json, headers=self._headers(headers))
        if res.status_code >= 400:
            print(f"[Supabase {method} {path_and_query.split('?')[0]} 실패] {res.status_code} {res.text[:300]}")
            raise HTTPException(status_code=502, detail="데이터베이스 요청에 실패했어요. 잠시 후 다시 시도해주세요.")
        return res

    def get(self, path_and_query: str) -> Any:
        return self._send("GET", path_and_query).json()

    def get_paged(self, path_and_query: str) -> tuple[list, int]:
        res = self._send("GET", path_and_query, headers={"Prefer": "count=exact"})
        content_range = res.headers.get("content-range", "")
        try:
            total = int(content_range.split("/")[1])
        except (IndexError, ValueError):
            total = 0
        return res.json(), total

    def patch(self, path_and_query: str, body: dict) -> list:
        # PATCH 기본값은 응답이 비어있다 — 수정된 행을 돌려받으려면 return=representation 필요.
        return self._send("PATCH", path_and_query, json=body, headers={"Prefer": "return=representation"}).json()

    def insert(self, path_and_query: str, body: Any) -> None:
        self._send("POST", path_and_query, json=body)

    def insert_returning(self, path_and_query: str, body: Any) -> list:
        return self._send("POST", path_and_query, json=body, headers={"Prefer": "return=representation"}).json()

    def upsert(self, path_and_query: str, body: Any) -> list:
        """project/usertech/usercertificate처럼 본인 소유 행에만 쓴다 — techstack/certificate 같은
        공유 어휘 테이블은 update 권한이 없어서 RLS 오류가 나므로 insert_returning만 쓸 것."""
        return self._send(
            "POST", path_and_query, json=body,
            headers={"Prefer": "resolution=merge-duplicates,return=representation"},
        ).json()

    def delete(self, path_and_query: str) -> None:
        self._send("DELETE", path_and_query)

    def upload_to_storage(self, bucket: str, path: str, content_type: str, content: bytes) -> None:
        res = _http.post(
            f"{self.storage}/object/{bucket}/{path}",
            content=content,
            headers=self._headers({"x-upsert": "true", "Content-Type": content_type}),
        )
        if res.status_code >= 400:
            print(f"[Storage 업로드 실패] {res.status_code} {res.text[:300]}")
            raise HTTPException(status_code=502, detail="사진 업로드에 실패했어요. 잠시 후 다시 시도해주세요.")

    def public_storage_url(self, bucket: str, path: str) -> str:
        return f"{self.storage}/object/public/{bucket}/{path}"


def _auth(authorization: Optional[str]) -> tuple[str, Supabase]:
    """로그인 토큰을 Supabase Auth에 확인하고 (사용자 id, 그 토큰으로 호출하는 클라이언트)를 돌려준다."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="로그인이 필요해요.")
    token = authorization.removeprefix("Bearer ")
    res = _http.get(
        _supabase_url() + "/auth/v1/user",
        headers={"apikey": _anon_key(), "Authorization": f"Bearer {token}"},
    )
    if res.status_code != 200 or not res.json().get("id"):
        raise HTTPException(status_code=401, detail="로그인이 만료됐어요. 다시 로그인해주세요.")
    return res.json()["id"], Supabase(token)


def _encode(value: str) -> str:
    return quote(value, safe="")


def _sanitize(value: str) -> str:
    """PostgREST or()/and() 문법과 충돌하는 문자를 제거한다(JobController.java/AdminJobs.jsx와 동일)."""
    for ch in "%,()*":
        value = value.replace(ch, "")
    return value


def _first(rows: list) -> dict:
    return rows[0] if rows else {}


app = FastAPI(title="Future Drive Core API")


@app.exception_handler(RuntimeError)
def _config_error(_request: Request, exc: RuntimeError) -> JSONResponse:
    print(f"[설정 오류] {exc}")
    return JSONResponse(status_code=500, content={"detail": f"서버 설정 오류: {exc}"})


@app.get("/api/core/ping")
def ping() -> dict:
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# User API (UserController.java)
# ---------------------------------------------------------------------------
@app.get("/api/core/user/me")
def user_me(authorization: Optional[str] = Header(None)) -> dict:
    uid, db = _auth(authorization)
    return _first(db.get(f"/user?id=eq.{uid}&select=*"))


@app.get("/api/core/user/summary")
def user_summary(authorization: Optional[str] = Header(None)) -> dict:
    """대시보드 사이드바(내 스펙/자격증/프로젝트/커리어) — 기준 이력서는 is_default, 없으면 가장 먼저 만든 것."""
    uid, db = _auth(authorization)

    tech_rows = db.get(f"/usertech?select=techstack(name)&user_id=eq.{uid}")
    skills = [r["techstack"]["name"] for r in tech_rows if r.get("techstack") and r["techstack"].get("name")]

    projects = db.get(f"/project?select=title,description,start_date,end_date&user_id=eq.{uid}&order=id")

    cert_rows = db.get(f"/usercertificate?select=grade,certificate(name)&user_id=eq.{uid}")
    certs = [
        {"name": r["certificate"]["name"], "grade": r.get("grade")}
        for r in cert_rows
        if r.get("certificate") and r["certificate"].get("name")
    ]

    resume_rows = db.get(f"/resume?select=parsed_data&user_id=eq.{uid}&order=is_default.desc,id.asc&limit=1")
    career = []
    if resume_rows:
        parsed = resume_rows[0].get("parsed_data")
        if isinstance(parsed, dict) and isinstance(parsed.get("career"), list):
            career = parsed["career"]

    return {"skills": skills, "projects": projects, "certs": certs, "career": career}


class NameUpdateRequest(BaseModel):
    name: str


@app.patch("/api/core/user/name")
def user_update_name(req: NameUpdateRequest, authorization: Optional[str] = Header(None)) -> dict:
    uid, db = _auth(authorization)
    if not req.name.strip():
        raise HTTPException(status_code=400, detail="이름을 입력해주세요.")
    return _first(db.patch(f"/user?id=eq.{uid}", {"name": req.name}))


@app.put("/api/core/user/profile-image")
async def user_profile_image(request: Request, authorization: Optional[str] = Header(None)) -> dict:
    """MyPage.jsx와 같은 경로 관례: <uid>/avatar 고정 경로에 항상 덮어쓴다. 경로가 같아 브라우저가
    옛날 이미지를 캐시할 수 있어서 URL에 ?v=타임스탬프를 붙인다."""
    uid, db = _auth(authorization)
    content = await request.body()
    content_type = request.headers.get("content-type", "application/octet-stream")
    path = f"{uid}/avatar"
    db.upload_to_storage("avatars", path, content_type, content)
    public_url = f"{db.public_storage_url('avatars', path)}?v={int(time.time() * 1000)}"
    return _first(db.patch(f"/user?id=eq.{uid}", {"avatar_url": public_url}))


# ---------------------------------------------------------------------------
# Job API (JobController.java)
# ---------------------------------------------------------------------------
JOB_LIST_SELECT = (
    "id,title,category,address,salary,career,is_closed,due_date,url,"
    "company(name,industry),jobtech(techstack(name))"
)
JOB_DETAIL_SELECT = (
    "id,title,category,address,salary,description,career,status,is_closed,due_date,url,"
    "company_tags,posted_at,company(name,industry),jobtech(techstack(name))"
)


@app.get("/api/core/jobs")
def jobs_list(
    category: Optional[str] = None,
    address: Optional[str] = None,
    salary: Optional[int] = None,
    keyword: Optional[str] = None,
    page: int = 0,
    size: int = 20,
    authorization: Optional[str] = Header(None),
) -> dict:
    """salary는 "salary IS NULL OR salary >= N" — 연봉 비공개 공고가 대부분이라 곧이곧대로
    거르면 다 사라진다(CLAUDE.md 6번)."""
    _, db = _auth(authorization)

    qs = (
        f"/job?select={JOB_LIST_SELECT}&source=eq.wanted&is_closed=eq.false&order=id.desc"
        f"&limit={size}&offset={page * size}"
    )
    if category and category.strip():
        qs += f"&category=eq.{_encode(_sanitize(category))}"
    if address and address.strip():
        qs += f"&address=ilike.*{_encode(_sanitize(address))}*"

    or_groups = []
    if salary is not None:
        or_groups.append(f"salary.is.null,salary.gte.{salary}")
    if keyword and keyword.strip():
        kw = _encode(_sanitize(keyword))
        # PostgREST or() 안에 조인된 테이블 컬럼(company.name)을 못 넣어서, 회사 id를 먼저 찾는다.
        companies = db.get(f"/company?select=id&name=ilike.*{kw}*")
        expr = f"title.ilike.*{kw}*"
        if companies:
            expr += ",company_id.in.(" + ",".join(str(c["id"]) for c in companies) + ")"
        or_groups.append(expr)
    if len(or_groups) == 1:
        qs += f"&or=({or_groups[0]})"
    elif len(or_groups) > 1:
        qs += "&and=(" + ",".join(f"or({g})" for g in or_groups) + ")"

    items, total = db.get_paged(qs)
    return {"items": items, "total": total, "page": page, "size": size}


@app.get("/api/core/jobs/{job_id}")
def jobs_detail(job_id: int, authorization: Optional[str] = Header(None)) -> dict:
    _, db = _auth(authorization)
    return _first(db.get(f"/job?select={JOB_DETAIL_SELECT}&id=eq.{job_id}"))


# ---------------------------------------------------------------------------
# Resume API (ResumeController.java) — "마스터 풀 + 부분집합" 구조(CLAUDE.md 6번)
# ---------------------------------------------------------------------------
class Entry(BaseModel):
    period: Optional[str] = ""
    periodSub: Optional[str] = ""
    title: Optional[str] = ""
    note: Optional[str] = ""


class ResumeSaveRequest(BaseModel):
    personal: Optional[dict] = None
    education: Optional[list] = None
    career: Optional[list] = None
    project: list[Entry] = []
    license: list[Entry] = []
    skills: list[Entry] = []


def _s(value: Optional[str]) -> str:
    return value or ""


def _blank_to_none(value: Optional[str]) -> Optional[str]:
    return value if value and value.strip() else None


def _entry(period: Any, period_sub: Any, title: Any, note: Any) -> dict:
    return {
        "period": period if period is not None else "",
        "periodSub": period_sub if period_sub is not None else "",
        "title": title if title is not None else "",
        "note": note if note is not None else "",
    }


def _dedupe(items: list[Entry], key_fn) -> list[Entry]:
    """같은 키가 두 번 들어오면 upsert가 같은 행을 두 번 건드려서 Postgres가 통째로 에러를 낸다
    ("ON CONFLICT DO UPDATE command cannot affect row a second time") — 먼저 하나만 남긴다."""
    seen, out = set(), []
    for e in items:
        key = key_fn(e)
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(e)
    return out


def _quote_for_in(value: str) -> str:
    """PostgREST in.() 필터는 값에 쉼표/괄호가 섞이면 깨질 수 있어 큰따옴표로 감싼다."""
    return _encode('"' + value.replace('"', '\\"') + '"')


def _get_or_create_ids(db: Supabase, table: str, raw_names: list[str]) -> dict[str, int]:
    """공유 어휘 테이블(techstack/certificate)은 update 권한이 없어 upsert 금지 — 있으면 재사용, 없으면 insert만."""
    names = list(dict.fromkeys(n.strip() for n in raw_names if n and n.strip()))
    if not names:
        return {}
    in_list = ",".join(_quote_for_in(n) for n in names)
    id_by_name = {r["name"]: r["id"] for r in db.get(f"/{table}?select=id,name&name=in.({in_list})")}
    missing = [n for n in names if n not in id_by_name]
    if missing:
        for r in db.insert_returning(f"/{table}?select=id,name", [{"name": n} for n in missing]):
            id_by_name[r["name"]] = r["id"]
    return id_by_name


def _save_projects(db: Supabase, uid: str, resume_id: int, entries: list[Entry]) -> None:
    """project 자체가 마스터 풀 — (user_id, title)로 upsert하고, 이 이력서의 포함 목록(resume_project)만
    교체한다. 다른 이력서가 같은 프로젝트를 쓸 수 있어서 project 자체는 지우지 않는다."""
    rows = [
        {
            "user_id": uid,
            "title": _s(e.title).strip(),
            "description": _s(e.note),
            "start_date": _s(e.period),
            "end_date": _s(e.periodSub),
        }
        for e in entries
    ]
    project_ids = []
    if rows:
        upserted = db.upsert("/project?on_conflict=user_id,title&select=id,title", rows)
        project_ids = [r["id"] for r in upserted]
    db.delete(f"/resume_project?resume_id=eq.{resume_id}")
    if project_ids:
        db.insert(
            "/resume_project",
            [{"resume_id": resume_id, "project_id": pid, "user_id": uid} for pid in project_ids],
        )


def _save_licenses(db: Supabase, uid: str, resume_id: int, entries: list[Entry]) -> None:
    cert_ids = _get_or_create_ids(db, "certificate", [_s(e.title) for e in entries])
    kept = [e for e in entries if _s(e.title).strip() in cert_ids]
    detail_rows = [
        {
            "user_id": uid,
            "certificate_id": cert_ids[_s(e.title).strip()],
            "acquired_date": _blank_to_none(e.period),
            "issuer": _blank_to_none(e.periodSub),
            "grade": _blank_to_none(e.note),
        }
        for e in kept
    ]
    if detail_rows:
        db.upsert("/usercertificate?on_conflict=user_id,certificate_id", detail_rows)
    db.delete(f"/resume_usercertificate?resume_id=eq.{resume_id}")
    if kept:
        db.insert(
            "/resume_usercertificate",
            [
                {"resume_id": resume_id, "certificate_id": cert_ids[_s(e.title).strip()], "user_id": uid}
                for e in kept
            ],
        )


def _save_skills(db: Supabase, uid: str, resume_id: int, entries: list[Entry]) -> None:
    """skills는 simple 섹션이라 기술명이 title이 아니라 period 자리에 들어간다(Resume.jsx와 같은 관례).
    "자바"→"Java" 같은 별칭 정규화는 프론트(techAliases.js)가 미리 해서 보낸다."""
    tech_ids = _get_or_create_ids(db, "techstack", [_s(e.period) for e in entries])
    kept = [e for e in entries if _s(e.period).strip() in tech_ids]
    detail_rows = [
        {"user_id": uid, "techstack_id": tech_ids[_s(e.period).strip()], "level": _blank_to_none(e.title)}
        for e in kept
    ]
    if detail_rows:
        db.upsert("/usertech?on_conflict=user_id,techstack_id", detail_rows)
    db.delete(f"/resume_usertech?resume_id=eq.{resume_id}")
    if kept:
        db.insert(
            "/resume_usertech",
            [
                {"resume_id": resume_id, "techstack_id": tech_ids[_s(e.period).strip()], "user_id": uid}
                for e in kept
            ],
        )


def _resume_detail(db: Supabase, uid: str, resume_id: int) -> dict:
    resume_rows = db.get(f"/resume?select=title,parsed_data&id=eq.{resume_id}")
    if not resume_rows:
        return {}
    resume_row = resume_rows[0]

    project_links = db.get(
        f"/resume_project?select=project(title,description,start_date,end_date)&resume_id=eq.{resume_id}"
    )
    project = [
        _entry(p.get("start_date"), p.get("end_date"), p.get("title"), p.get("description"))
        for p in ((row.get("project") or {}) for row in project_links)
    ]

    cert_links = db.get(f"/resume_usercertificate?select=certificate_id,certificate(name)&resume_id=eq.{resume_id}")
    cert_detail = {}
    if cert_links:
        ids = ",".join(str(r["certificate_id"]) for r in cert_links)
        cert_detail = {
            r["certificate_id"]: r
            for r in db.get(
                f"/usercertificate?select=certificate_id,acquired_date,issuer,grade"
                f"&user_id=eq.{uid}&certificate_id=in.({ids})"
            )
        }
    license_ = []
    for row in cert_links:
        detail = cert_detail.get(row["certificate_id"], {})
        name = (row.get("certificate") or {}).get("name")
        license_.append(_entry(detail.get("acquired_date"), detail.get("issuer"), name, detail.get("grade")))

    tech_links = db.get(f"/resume_usertech?select=techstack_id,techstack(name)&resume_id=eq.{resume_id}")
    tech_detail = {}
    if tech_links:
        ids = ",".join(str(r["techstack_id"]) for r in tech_links)
        tech_detail = {
            r["techstack_id"]: r
            for r in db.get(f"/usertech?select=techstack_id,level&user_id=eq.{uid}&techstack_id=in.({ids})")
        }
    # skills: 기술명이 period 자리, "수준/설명"이 title 자리(Resume.jsx toSkillEntry와 같은 관례).
    skills = [
        _entry((row.get("techstack") or {}).get("name"), "", tech_detail.get(row["techstack_id"], {}).get("level"), "")
        for row in tech_links
    ]

    parsed = resume_row.get("parsed_data")
    pd = parsed if isinstance(parsed, dict) else {}
    return {
        "title": resume_row.get("title"),
        "personal": pd.get("personal", {}),
        "education": pd.get("education", []),
        "career": pd.get("career", []),
        "project": project,
        "license": license_,
        "skills": skills,
    }


@app.get("/api/core/resume")
def resume_list(authorization: Optional[str] = Header(None)) -> list:
    uid, db = _auth(authorization)
    return db.get(f"/resume?select=id,title,is_default&user_id=eq.{uid}&order=id.asc")


@app.get("/api/core/resume/{resume_id}")
def resume_detail(resume_id: int, authorization: Optional[str] = Header(None)) -> dict:
    uid, db = _auth(authorization)
    return _resume_detail(db, uid, resume_id)


@app.put("/api/core/resume/{resume_id}")
def resume_save(resume_id: int, req: ResumeSaveRequest, authorization: Optional[str] = Header(None)) -> dict:
    uid, db = _auth(authorization)
    # 내 이력서인지 먼저 확인(사용자 토큰이라 RLS로 남의 이력서는 안 보인다). 연결 테이블(resume_project 등)의 RLS는
    # "행 주인 = 나"만 봐서, 확인 없이 진행하면 남의 이력서 id로 내 행이 연결돼 저장됐다(2026-10-25 통합테스트에서 발견).
    if not db.get(f"/resume?select=id&id=eq.{resume_id}"):
        raise HTTPException(status_code=404, detail="이력서를 찾을 수 없어요.")

    # 기본정보/학력/경력은 이 이력서만의 값이라 parsed_data 스냅샷에만 저장. project/license/skills는
    # 마스터 풀 테이블이 진짜 소스라 여기 안 넣는다(중복 저장 방지).
    db.patch(
        f"/resume?id=eq.{resume_id}",
        {"parsed_data": {"personal": req.personal, "education": req.education, "career": req.career}},
    )

    _save_projects(db, uid, resume_id, _dedupe(req.project, lambda e: _s(e.title).strip()))
    _save_licenses(db, uid, resume_id, _dedupe(req.license, lambda e: _s(e.title).strip()))
    _save_skills(db, uid, resume_id, _dedupe(req.skills, lambda e: _s(e.period).strip()))

    return _resume_detail(db, uid, resume_id)


# ---------------------------------------------------------------------------
# Roadmap API (RoadmapController.java) — 생성은 roadmap.py(POST /api/roadmap)가 맡는다
# ---------------------------------------------------------------------------
@app.get("/api/core/roadmap/jobs")
def roadmap_jobs(authorization: Optional[str] = Header(None)) -> list:
    """로드맵을 만들어둔 공고 목록 + 공고별 완료/전체 스텝 수(실제 집계값), 최근 만든 공고 먼저."""
    uid, db = _auth(authorization)
    rows = db.get(f"/roadmap?select=job_id,is_completed,job(title,company(name))&user_id=eq.{uid}&order=id.desc")
    by_job: dict = {}
    for row in rows:
        entry = by_job.get(row["job_id"])
        if entry is None:
            job = row.get("job") or {}
            entry = by_job[row["job_id"]] = {
                "jobId": row["job_id"],
                "title": job.get("title"),
                "companyName": (job.get("company") or {}).get("name"),
                "total": 0,
                "completed": 0,
            }
        entry["total"] += 1
        if row.get("is_completed") is True:
            entry["completed"] += 1
    return list(by_job.values())


@app.get("/api/core/roadmap/{job_id}")
def roadmap_steps(job_id: int, authorization: Optional[str] = Header(None)) -> list:
    uid, db = _auth(authorization)
    return db.get(
        f"/roadmap?select=id,step_order,is_completed,techstack(name)"
        f"&user_id=eq.{uid}&job_id=eq.{job_id}&order=step_order.asc.nullslast"
    )


class CompleteRequest(BaseModel):
    completed: bool


@app.patch("/api/core/roadmap/{step_id}/complete")
def roadmap_complete(step_id: int, req: CompleteRequest, authorization: Optional[str] = Header(None)) -> dict:
    uid, db = _auth(authorization)
    return _first(db.patch(f"/roadmap?id=eq.{step_id}&user_id=eq.{uid}", {"is_completed": req.completed}))


@app.delete("/api/core/roadmap/{job_id}")
def roadmap_delete(job_id: int, authorization: Optional[str] = Header(None)) -> Response:
    uid, db = _auth(authorization)
    # 추천학습 할 일도 같이 지운다 — 캘린더 학습 일정은 learning_todo_id가 on delete cascade라 따라서 지워진다.
    # 예전엔 roadmap만 지워서 목표기업·추천학습 목록에선 사라졌는데 할 일과 캘린더 일정이 그대로 남았다(2026-10-25 사용자 보고).
    db.delete(f"/learning_todo?job_id=eq.{job_id}&user_id=eq.{uid}")
    # 비교분석에서 세운 기술별 공부 계획(docs/supabase_schema.sql 29번)도 — 할 일·캘린더 일정은 cascade로 따라 지워진다.
    # 29번이 없는 DB(study_plan.job_id 없음)에선 이 요청이 실패하는데 지울 계획도 없어서, 실패해도 목표기업 삭제는 계속한다
    # (_send가 원인을 로그로 남김).
    try:
        db.delete(f"/study_plan?job_id=eq.{job_id}&user_id=eq.{uid}")
    except HTTPException:
        pass
    db.delete(f"/roadmap?job_id=eq.{job_id}&user_id=eq.{uid}")
    # 분석 코멘트도 — 예전엔 남아서 지운 목표기업의 분석이 DB에 계속 있었다(2026-11-02 시스템 테스트로 발견).
    # 본인 행 삭제 권한은 docs/supabase_schema.sql 30번(그 전 DB에선 0행 삭제로 조용히 넘어감).
    db.delete(f"/roadmap_summary?job_id=eq.{job_id}&user_id=eq.{uid}")
    return Response(status_code=200)


# ---------------------------------------------------------------------------
# 회원 탈퇴 (2026-11-08, 사용자 요청) — Spring Boot엔 없는 core.py 전용 API
# ---------------------------------------------------------------------------
class WithdrawRequest(BaseModel):
    password: str


def _service_headers() -> dict:
    # Auth 계정 삭제는 관리자 API라 service_role 키가 필요하다(chat.py·roadmap.py와 같은 환경 변수). 브라우저엔 절대 안 보낸다.
    key = _require_env("SUPABASE_SERVICE_KEY")
    return {"apikey": key, "Authorization": f"Bearer {key}"}


@app.delete("/api/core/user/me")
def user_withdraw(req: WithdrawRequest, authorization: Optional[str] = Header(None)) -> Response:
    """로그인 토큰 + 비밀번호를 다시 확인하고 Supabase Auth 계정을 지운다.

    public.user가 auth.users를 on delete cascade로 참조하고, 개인 테이블(이력서·마스터 풀·로드맵·추천학습·채팅·캘린더·공부 계획 등)은
    전부 user를 on delete cascade로 참조해서(docs/supabase_schema.sql) 계정 하나만 지우면 개인 데이터가 같이 지워진다.
    공유 사전(techstack/certificate)·공고·회사 가치 분석(acceptedprofile)은 개인 데이터가 아니라 남는다.
    Storage는 DB cascade 대상이 아니라 프로필 사진(avatars/<uid>/avatar)을 먼저 따로 지운다.
    """
    uid, _db = _auth(authorization)
    token = authorization.removeprefix("Bearer ")
    me = _http.get(_supabase_url() + "/auth/v1/user", headers={"apikey": _anon_key(), "Authorization": f"Bearer {token}"}).json()
    email = me.get("email")
    if not email or not req.password:
        raise HTTPException(status_code=400, detail="비밀번호를 입력해주세요.")

    # 토큰만으로 지우면 잠깐 자리를 비운 사이 누가 눌러도 탈퇴된다 — 비밀번호를 한 번 더 확인한다.
    check = _http.post(
        _supabase_url() + "/auth/v1/token?grant_type=password",
        json={"email": email, "password": req.password},
        headers={"apikey": _anon_key()},
    )
    if check.status_code != 200 or check.json().get("user", {}).get("id") != uid:
        raise HTTPException(status_code=403, detail="비밀번호가 맞지 않아요.")

    service = _service_headers()
    photo = _http.request(
        "DELETE", f"{_supabase_url()}/storage/v1/object/avatars", json={"prefixes": [f"{uid}/avatar"]}, headers=service
    )
    if photo.status_code >= 400:  # 사진이 없거나 버킷 문제 — 탈퇴 자체는 계속한다
        print(f"[탈퇴 사진 삭제 실패] {photo.status_code} {photo.text[:200]}")

    res = _http.delete(f"{_supabase_url()}/auth/v1/admin/users/{uid}", headers=service)
    if res.status_code >= 400:
        print(f"[탈퇴 실패] {res.status_code} {res.text[:300]}")
        raise HTTPException(status_code=502, detail="탈퇴 처리에 실패했어요. 잠시 후 다시 시도해주세요.")
    return Response(status_code=200)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8004)
