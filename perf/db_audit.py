"""DB 데이터 품질 점검 (2026-10-24) — 읽기 전용, 아무것도 고치지 않는다.

발단: 비교분석의 부족한 기술에 "제작자", "수출" 같은 값이 섞여 있었고, 추천학습엔 "현금 흐름 표" 같은
할 일까지 생겼다. 원인을 찾다 보니 요구 기술(jobtech)뿐 아니라 공유 사전·공고·사용자 데이터 전반을
한 번 점검할 필요가 있어서 만든 스크립트. 결과는 docs/db-audit.md에 저장한다.
개인정보(이메일·이름 등)는 보고서에 넣지 않는다 — 개수만.

실행 (프로젝트 루트): python perf/db_audit.py
필요: .env의 SUPABASE_URL, SUPABASE_SERVICE_KEY (전 테이블을 읽어야 해서 service_role)
"""

import collections
import re
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "frontend" / "api"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import roadmap  # noqa: E402  (_db: service_role 클라이언트, _tech_key: 기술명 비교 키)

OUT = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "docs/db-audit.md")  # 다른 파일로 저장하려면 경로를 인자로
REQ_SECTIONS = ("main_tasks", "requirements", "preferred_points")
db = roadmap._db()
report: list[str] = []


def get_all(table, select, **filters):
    rows, offset = [], 0
    while True:
        q = db.table(table).select(select)
        for col, val in filters.items():
            q = q.eq(col, val)
        batch = q.range(offset, offset + 999).execute().data or []
        rows += batch
        offset += 1000
        if len(batch) < 1000:
            return rows


def h(title):
    report.append(f"\n## {title}\n")
    print(f"\n== {title}")


def line(text):
    report.append(text)
    print(text)


def found(name, text):
    """backfill_jobtech.py와 같은 대조 규칙(영문/숫자 경계만 확인)."""
    return bool(text) and re.search(
        r"(?<![A-Za-z0-9])" + re.escape(name) + r"(?![A-Za-z0-9])", text, re.IGNORECASE
    ) is not None


def looks_like_junk(name: str) -> bool:
    """테스트하다 들어간 값으로 보이는 이름 — 숫자만, 키보드 막 친 영문 소문자, '이름' 같은 자리표시."""
    n = name.strip()
    return (
        not n
        or n.isdigit()
        or bool(re.fullmatch(r"(asd|qwe|sda|zxc|test|테스트|ㅁㄴㅇ)[a-z]*", n, re.IGNORECASE))
        or n in {"이름", "test", "테스트", "현중관리사 1급"}
    )


def main():
    started = datetime.now().strftime("%Y-%m-%d %H:%M")
    print("데이터 불러오는 중...")
    techstack = {r["id"]: r["name"] for r in get_all("techstack", "id,name")}
    certificate = {r["id"]: r["name"] for r in get_all("certificate", "id,name")}
    companies = get_all("company", "id,name,industry")
    jobs = get_all(
        "job",
        "id,company_id,title,category,address,salary,description,source,external_id,career,status,"
        "is_closed,due_date,url,company_tags,raw->job->skill_tags,raw->job->detail",
    )
    jobtech = get_all("jobtech", "job_id,techstack_id")
    usertech = get_all("usertech", "user_id,techstack_id")
    usercert = get_all("usercertificate", "user_id,certificate_id")
    resume_ut = get_all("resume_usertech", "resume_id,techstack_id,user_id")
    resume_uc = get_all("resume_usercertificate", "resume_id,certificate_id,user_id")
    resumes = get_all("resume", "id,user_id")
    roadmaps = get_all("roadmap", "id,user_id,job_id,tech_id")
    summaries = get_all("roadmap_summary", "user_id,job_id")
    todos = get_all("learning_todo", "id,user_id,job_id,tech_id,category")
    profiles = get_all("acceptedprofile", "id,job_id,content")
    matches = get_all("matchresult", "user_id,job_id")
    users = get_all("user", "id")
    jobs_by_id = {j["id"]: j for j in jobs}

    report.extend([
        "# DB 데이터 품질 점검 결과",
        "",
        f"- 점검 시각: {started} · `perf/db_audit.py` (읽기 전용, 아무것도 수정하지 않음)",
        f"- 규모: 공고 {len(jobs):,} · 회사 {len(companies):,} · 기술 사전 {len(techstack):,} · 요구 기술 연결 {len(jobtech):,} · "
        f"자격증 사전 {len(certificate)} · 사용자 {len(users)}",
    ])

    # ------------------------------------------------------------------
    h("1. 공고의 요구 기술(jobtech) — 본문 대조로 잘못 붙은 값")
    by_job = collections.defaultdict(set)
    for r in jobtech:
        by_job[r["job_id"]].add(r["techstack_id"])
    original_jobs = {j["id"] for j in jobs if j.get("skill_tags")}
    backfilled = [jid for jid in by_job if jid not in original_jobs]
    bad_links = set()  # (job_id, techstack_id) — 업무·자격·우대 구간 밖에서만 걸린 것
    where = collections.Counter()
    for jid in backfilled:
        detail = jobs_by_id.get(jid, {}).get("detail") or {}
        req = "\n".join(detail.get(k) or "" for k in REQ_SECTIONS)
        for tid in by_job[jid]:
            if not found(techstack[tid], req):
                bad_links.add((jid, tid))
                where["회사 소개" if found(techstack[tid], detail.get("intro") or "") else "복지 등 기타"] += 1
    bf_rows = sum(len(by_job[j]) for j in backfilled)
    bad_jobs = {j for j, _ in bad_links}
    dev_backfilled = [j for j in backfilled if jobs_by_id.get(j, {}).get("category") == "518"]
    line(f"- 원티드 원본 기술 태그로 들어온 연결: 공고 {len(original_jobs & set(by_job)):,}개 / "
         f"{sum(len(by_job[j]) for j in by_job if j in original_jobs):,}개 — 원본이라 손대지 않음")
    line(f"- 본문 대조로 보정된 연결: 공고 {len(backfilled):,}개 / {bf_rows:,}개")
    line(f"- **그중 업무·자격·우대 구간에 안 나오는 연결: {len(bad_links):,}개 ({len(bad_links) / bf_rows:.1%})** — "
         f"{', '.join(f'{k} {v:,}' for k, v in where.most_common())}")
    line(f"- 잘못 붙은 기술이 1개 이상인 공고: {len(bad_jobs):,}개 (보정 공고의 {len(bad_jobs) / len(backfilled):.0%}), "
         f"개발 직군 {len(bad_jobs & set(dev_backfilled)):,}/{len(dev_backfilled):,}개")
    top = collections.Counter(techstack[t] for _, t in bad_links).most_common(20)
    line("- 가장 많이 잘못 붙은 이름: " + ", ".join(f"{n}({c})" for n, c in top))

    # ------------------------------------------------------------------
    h("2. 공유 사전 — 기술(techstack)·자격증(certificate)")
    used_tech = {r["techstack_id"] for r in jobtech} | {r["techstack_id"] for r in usertech} | {
        r["techstack_id"] for r in resume_ut}
    junk_tech = sorted(n for n in techstack.values() if looks_like_junk(n))
    unused = sorted(techstack[t] for t in techstack if t not in used_tech)
    line(f"- 테스트 쓰레기로 보이는 기술 이름: {len(junk_tech)}개 — {', '.join(junk_tech) or '없음'}")
    line(f"- 어디서도 안 쓰이는 기술 이름: {len(unused)}개" + (f" — {', '.join(unused[:30])}" if unused else ""))
    groups = collections.defaultdict(list)
    for tid, name in techstack.items():
        groups[roadmap._tech_key(name)].append(name)
    dup = [names for names in groups.values() if len(names) > 1]
    line(f"- 표기만 다른 중복(대소문자·공백·점 차이): {len(dup)}묶음" + (
        f" — {'; '.join(' / '.join(n) for n in dup[:15])}" if dup else ""))
    used_cert = {r["certificate_id"] for r in usercert} | {r["certificate_id"] for r in resume_uc}
    junk_cert = sorted(certificate[c] for c in certificate if looks_like_junk(certificate[c]))
    line(f"- 테스트 쓰레기로 보이는 자격증 이름: {len(junk_cert)}개 — {', '.join(repr(c) for c in junk_cert) or '없음'} "
         f"(그중 사용자 데이터가 쓰는 것 {sum(1 for c in certificate if certificate[c] in junk_cert and c in used_cert)}개)")

    # ------------------------------------------------------------------
    h("3. 공고·회사(job, company)")
    today = date.today().isoformat()
    missing = {
        "제목 없음": sum(1 for j in jobs if not (j.get("title") or "").strip()),
        "본문 없음": sum(1 for j in jobs if not (j.get("description") or "").strip()),
        "URL 없음": sum(1 for j in jobs if not j.get("url")),
        "회사 연결 없음": sum(1 for j in jobs if not j.get("company_id")),
        "경력 정보 없음": sum(1 for j in jobs if not (j.get("career") or "").strip()),
        "주소 없음": sum(1 for j in jobs if not (j.get("address") or "").strip()),
        "요구 기술 0개": sum(1 for j in jobs if j["id"] not in by_job),
    }
    line("- 비어 있는 값: " + ", ".join(f"{k} {v:,}" for k, v in missing.items()))
    line(f"- 연봉 공개: {sum(1 for j in jobs if j.get('salary')):,}개 ({sum(1 for j in jobs if j.get('salary')) / len(jobs):.1%}) — "
         "대부분 비공개라 필터는 NULL 포함으로 처리 중(CLAUDE.md 6번)")
    ext = collections.Counter((j.get("source"), j.get("external_id")) for j in jobs if j.get("external_id"))
    line(f"- 같은 원티드 공고가 두 번 저장된 것(source+external_id 중복): {sum(1 for c in ext.values() if c > 1)}건")
    closed = sum(1 for j in jobs if j.get("is_closed"))
    expired_open = sum(1 for j in jobs if not j.get("is_closed") and j.get("due_date") and str(j["due_date"])[:10] < today)
    line(f"- 마감 표시: {closed:,}개 / 마감일이 지났는데 진행 중으로 남은 공고: **{expired_open:,}개**")
    career_kinds = collections.Counter(
        re.sub(r"\d+", "N", (j.get("career") or "").strip()) for j in jobs)
    line("- 경력 문구 형태: " + ", ".join(f"'{k}' {v:,}" for k, v in career_kinds.most_common(8)))
    cats = collections.Counter(j.get("category") for j in jobs)
    line("- 직군(category) 상위: " + ", ".join(f"{k} {v:,}" for k, v in cats.most_common(8)) + " (518 = 개발)")
    name_groups = collections.defaultdict(list)
    for c in companies:
        name_groups[re.sub(r"[\s()（）]", "", (c["name"] or "")).lower()].append(c["name"])
    dup_c = [v for v in name_groups.values() if len(v) > 1]
    line(f"- 이름이 사실상 같은 회사 중복: {len(dup_c)}묶음" + (f" — {'; '.join(' / '.join(v) for v in dup_c[:10])}" if dup_c else ""))
    jobs_per_company = collections.Counter(j.get("company_id") for j in jobs)
    line(f"- 공고가 하나도 없는 회사: {sum(1 for c in companies if c['id'] not in jobs_per_company):,}개")

    # ------------------------------------------------------------------
    h("4. 사용자 데이터 연결 상태 (개수만)")
    pool_tech = {(r["user_id"], r["techstack_id"]) for r in usertech}
    pool_cert = {(r["user_id"], r["certificate_id"]) for r in usercert}
    resume_ids = {r["id"] for r in resumes}
    line(f"- 이력서에 있는데 마스터 풀(경력 수정)에 없는 기술 연결: "
         f"{sum(1 for r in resume_ut if (r['user_id'], r['techstack_id']) not in pool_tech)}개 / {len(resume_ut)}개")
    line(f"- 이력서에 있는데 마스터 풀에 없는 자격증 연결: "
         f"{sum(1 for r in resume_uc if (r['user_id'], r['certificate_id']) not in pool_cert)}개 / {len(resume_uc)}개")
    line(f"- 없는 이력서를 가리키는 연결: {sum(1 for r in resume_ut + resume_uc if r['resume_id'] not in resume_ids)}개")
    line(f"- 사용자 스펙에 들어간 쓰레기 값: 기술 {sum(1 for r in usertech if techstack.get(r['techstack_id']) in junk_tech)}개, "
         f"자격증 {sum(1 for r in usercert if certificate.get(r['certificate_id']) in junk_cert)}개")
    bad_roadmap = [r for r in roadmaps if (r["job_id"], r["tech_id"]) in bad_links]
    line(f"- **비교분석 '부족한 기술' 중 잘못 붙은 요구 기술에서 온 것: {len(bad_roadmap)}개 / {len(roadmaps)}개** "
         f"({', '.join(sorted({techstack[r['tech_id']] for r in bad_roadmap}))})")
    bad_todo = [t for t in todos if t.get("tech_id") and (t["job_id"], t["tech_id"]) in bad_links]
    line(f"- 추천학습 할 일 중 그런 기술로 만들어진 것: {len(bad_todo)}개 / {sum(1 for t in todos if t.get('tech_id'))}개")
    roadmap_keys = {(r["user_id"], r["job_id"], r["tech_id"]) for r in roadmaps}
    stale_todo = [t for t in todos if t.get("tech_id") and (t["user_id"], t["job_id"], t["tech_id"]) not in roadmap_keys]
    line(f"- 추천학습 할 일 중 지금 비교분석엔 없는 기술(재분석 후 남은 옛 계획): {len(stale_todo)}개")
    line(f"- 비교분석 체크리스트 없이 설명만 남은 목표기업(roadmap_summary): "
         f"{sum(1 for s in summaries if not any(r['user_id'] == s['user_id'] and r['job_id'] == s['job_id'] for r in roadmaps))}개 / {len(summaries)}개")
    per_job = collections.Counter(p["job_id"] for p in profiles)
    line(f"- 회사 가치 분석(acceptedprofile): {len(profiles)}개, 같은 공고 중복 {sum(1 for c in per_job.values() if c > 1)}건, "
         f"내용 빈 것 {sum(1 for p in profiles if not (p.get('content') or '').strip())}개")
    line(f"- 추천 공고 결과(matchresult) 중 마감된 공고: "
         f"{sum(1 for m in matches if jobs_by_id.get(m['job_id'], {}).get('is_closed'))}개 / {len(matches)}개")

    OUT.write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"\n저장: {OUT}")


if __name__ == "__main__":
    main()
