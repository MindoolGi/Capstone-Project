"""DB 데이터 정리 (2026-10-24) — docs/db-audit.md 점검 결과 중 1·3·4·5·6번을 고친다.

1. 요구 기술(jobtech) 오매칭: 원티드 원본 태그가 비어 본문 대조로 채웠던 공고만, 업무·자격·우대 구간 기준으로
   다시 대조해서 그 구간에 없는 연결을 지운다(원티드 원본 태그 공고는 손대지 않음). 대조 규칙은
   backfill_jobtech.py와 같은 함수(match_sections)를 쓴다.
3. 경력 "None년 이상"/"None~N년": 원티드가 최소 경력을 비워 보낸 공고 — 0년으로 보고 "0년 이상"/"0~N년"으로.
4. 사용자 비교분석·추천학습에 남은, 이제 요구 기술이 아닌 기술의 체크리스트/할 일 정리.
   (비교분석 설명은 입력 지문이 바뀌어 다음에 열 때 자동으로 다시 만들어진다.)
5. 공유 사전의 테스트 쓰레기 값(기술·자격증) 삭제 — 어디서도 안 쓰는 것만.
6. 표기만 다른 기술 중복(Node.js/NodeJS 등)을 하나로 합침 — 쓰는 곳의 연결을 옮긴 뒤 중복 행 삭제.
2번(마감일 지난 공고 정리)은 다시 크롤링할 때 같이 하기로 해서 여기선 안 한다.

안전장치: 실행할 때마다 바꿀 수 있는 테이블 전체를 backups/<시각>/*.json으로 먼저 저장한다(저장소엔 안 올림).
기본은 미리보기(아무것도 안 바꾸고 숫자만), --apply를 붙여야 실제로 반영한다.

실행 (프로젝트 루트):
    python "Claude Code Files/cleanup_db_2026_10_24.py"            # 미리보기
    python "Claude Code Files/cleanup_db_2026_10_24.py" --apply    # 백업 후 반영
"""

import collections
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "frontend" / "api"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

import roadmap  # noqa: E402  (service_role 클라이언트, _tech_key)
from backfill_jobtech import build_matcher, match_sections  # noqa: E402

APPLY = "--apply" in sys.argv
db = roadmap._db()

JUNK_TECH = {"asd", "asdas", "asdasasdasd", "이름", "현중관리사 1급", "감ㄴ"}
JUNK_CERT = {"1", "123", "sda", "이름"}


def get_all(table, select):
    rows, offset = [], 0
    while True:
        batch = db.table(table).select(select).range(offset, offset + 999).execute().data or []
        rows += batch
        offset += 1000
        if len(batch) < 1000:
            return rows


def chunks(items, size=150):
    items = list(items)
    for i in range(0, len(items), size):
        yield items[i : i + size]


def main():
    print("불러오는 중...")
    techstack = get_all("techstack", "id,name")
    tech_name = {r["id"]: r["name"] for r in techstack}
    certificate = get_all("certificate", "id,name")
    jobs = get_all("job", "id,career,raw->job->skill_tags,raw->job->detail,raw->job->annual_from,raw->job->annual_to")
    jobtech = get_all("jobtech", "job_id,techstack_id")
    usertech = get_all("usertech", "user_id,techstack_id,level")
    resume_ut = get_all("resume_usertech", "resume_id,techstack_id,user_id")
    usercert = get_all("usercertificate", "user_id,certificate_id")
    resume_uc = get_all("resume_usercertificate", "resume_id,certificate_id,user_id")
    roadmaps = get_all("roadmap", "id,user_id,job_id,tech_id,step_order,is_completed")
    todos = get_all("learning_todo", "id,user_id,job_id,tech_id,category")

    if APPLY:
        folder = ROOT / "backups" / datetime.now().strftime("%Y%m%d-%H%M%S")
        folder.mkdir(parents=True, exist_ok=True)
        for name, rows in {
            "techstack": techstack, "certificate": certificate, "jobtech": jobtech, "usertech": usertech,
            "resume_usertech": resume_ut, "usercertificate": usercert, "resume_usercertificate": resume_uc,
            "roadmap": roadmaps, "learning_todo": todos,
            "job_career": [{"id": j["id"], "career": j["career"]} for j in jobs],
        }.items():
            (folder / f"{name}.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        print(f"백업 저장: {folder}")

    # ------------------------------------------------------------------ 6. 중복 기술 합치기
    groups = collections.defaultdict(list)
    for r in techstack:
        if r["name"] not in JUNK_TECH:
            groups[roadmap._tech_key(r["name"])].append(r)
    usage = collections.Counter(r["techstack_id"] for r in jobtech)
    merge = {}  # 중복 id → 남길 id
    for rows in groups.values():
        if len(rows) < 2:
            continue
        keep = max(rows, key=lambda r: (usage[r["id"]], "." in r["name"] or " " in r["name"]))
        for r in rows:
            if r["id"] != keep["id"]:
                merge[r["id"]] = keep["id"]
    print(f"\n[6] 중복 기술 합치기: {len(merge)}개 → " + ", ".join(
        f"{tech_name[d]}→{tech_name[k]}" for d, k in merge.items()))

    # ------------------------------------------------------------------ 1. 요구 기술 다시 대조
    pattern, name_to_id = build_matcher(techstack)
    by_job = collections.defaultdict(set)
    for r in jobtech:
        by_job[r["job_id"]].add(r["techstack_id"])
    remove_links = []  # (job_id, techstack_id)
    add_links = []
    became_empty = 0
    for j in jobs:
        if j.get("skill_tags") or j["id"] not in by_job:
            continue  # 원티드 원본 태그 공고 / 원래 비어 있던 공고는 손대지 않음
        new = {merge.get(t, t) for t in match_sections(j.get("detail") or {}, pattern, name_to_id)}
        old = {merge.get(t, t) for t in by_job[j["id"]]}
        remove_links += [(j["id"], t) for t in by_job[j["id"]] if merge.get(t, t) not in new]
        add_links += [(j["id"], t) for t in new - old]
        if not new:
            became_empty += 1
    print(f"[1] 요구 기술: 지울 연결 {len(remove_links):,}개, 새로 생길 연결 {len(add_links):,}개, "
          f"요구 기술 0개가 되는 공고 {became_empty}개")
    top = collections.Counter(tech_name[t] for _, t in remove_links).most_common(15)
    print("    많이 지워지는 이름: " + ", ".join(f"{n}({c})" for n, c in top))

    # ------------------------------------------------------------------ 3. 경력 None
    career_fix = []
    for j in jobs:
        if not (j.get("career") or "").startswith("None"):
            continue
        frm = j.get("annual_from") if j.get("annual_from") is not None else 0
        to = j.get("annual_to")
        career = f"{frm}년 이상" if to is None or to >= 100 else f"{frm}~{to}년"
        career_fix.append((j["id"], j["career"], career))
    print(f"[3] 경력 고칠 공고: {len(career_fix)}개 — 예: " + ", ".join(
        f"'{a}'→'{b}'" for _, a, b in career_fix[:3]))

    # ------------------------------------------------------------------ 4. 사용자 비교분석/추천학습
    final_links = {(j, merge.get(t, t)) for j, t in ((r["job_id"], r["techstack_id"]) for r in jobtech)}
    final_links -= {(j, merge.get(t, t)) for j, t in remove_links}
    final_links |= {(j, t) for j, t in add_links}
    stale_roadmap = [r for r in roadmaps if (r["job_id"], merge.get(r["tech_id"], r["tech_id"])) not in final_links]
    remaining_roadmap = {(r["user_id"], r["job_id"], merge.get(r["tech_id"], r["tech_id"]))
                         for r in roadmaps if r not in stale_roadmap}
    stale_todo = [t for t in todos if t.get("category", "tech") == "tech" and t.get("tech_id")
                  and (t["user_id"], t["job_id"], merge.get(t["tech_id"], t["tech_id"])) not in remaining_roadmap]
    print(f"[4] 사용자 비교분석 체크리스트에서 지울 항목 {len(stale_roadmap)}개 "
          f"({', '.join(sorted({tech_name[r['tech_id']] for r in stale_roadmap}))}), 추천학습 옛 할 일 {len(stale_todo)}개")

    # ------------------------------------------------------------------ 5. 쓰레기 값
    junk_tech_ids = [r["id"] for r in techstack if r["name"] in JUNK_TECH]
    used_tech = ({r["techstack_id"] for r in jobtech} | {r["techstack_id"] for r in usertech}
                 | {r["techstack_id"] for r in resume_ut} | {r["tech_id"] for r in roadmaps}
                 | {t["tech_id"] for t in todos if t.get("tech_id")})
    junk_cert_ids = [r["id"] for r in certificate if r["name"] in JUNK_CERT]
    used_cert = {r["certificate_id"] for r in usercert} | {r["certificate_id"] for r in resume_uc}
    blocked = [tech_name[i] for i in junk_tech_ids if i in used_tech] + [
        c["name"] for c in certificate if c["id"] in junk_cert_ids and c["id"] in used_cert]
    print(f"[5] 지울 쓰레기 값: 기술 {len(junk_tech_ids)}개, 자격증 {len(junk_cert_ids)}개"
          + (f" — 쓰는 곳이 있어서 건너뜀: {blocked}" if blocked else ""))
    junk_tech_ids = [i for i in junk_tech_ids if i not in used_tech]
    junk_cert_ids = [i for i in junk_cert_ids if i not in used_cert]

    if not APPLY:
        print("\n미리보기라 아무것도 안 바꿈. 반영하려면 --apply")
        return

    print("\n반영 시작...")
    # 4 먼저(사용자 데이터) — 지울 체크리스트/할 일
    for ids in chunks([r["id"] for r in stale_roadmap]):
        db.table("roadmap").delete().in_("id", ids).execute()
    for ids in chunks([t["id"] for t in stale_todo]):
        db.table("learning_todo").delete().in_("id", ids).execute()
    print(f"  [4] 체크리스트 {len(stale_roadmap)}개, 할 일 {len(stale_todo)}개 삭제")

    # 1 요구 기술 연결 삭제/추가 — 기술별로 묶어서 지운다
    by_tech = collections.defaultdict(list)
    for job_id, tid in remove_links:
        by_tech[tid].append(job_id)
    done = 0
    for tid, job_ids in by_tech.items():
        for part in chunks(job_ids):
            db.table("jobtech").delete().eq("techstack_id", tid).in_("job_id", part).execute()
            done += len(part)
    for part in chunks([{"job_id": j, "techstack_id": t} for j, t in add_links], 500):
        db.table("jobtech").upsert(part, on_conflict="job_id,techstack_id").execute()
    print(f"  [1] 요구 기술 연결 {done:,}개 삭제, {len(add_links)}개 추가")

    # 6 중복 기술 합치기 — 연결을 남길 id로 옮기고(이미 있으면 중복 행만 삭제) 중복 기술 삭제
    for dup, keep in merge.items():
        for table, key, extra in (
            ("jobtech", "job_id", ()), ("usertech", "user_id", ()), ("resume_usertech", "resume_id", ()),
        ):
            rows = db.table(table).select("*").eq("techstack_id", dup).execute().data or []
            for row in rows:
                exists = db.table(table).select(key).eq(key, row[key]).eq("techstack_id", keep).execute().data
                if not exists:
                    db.table(table).insert({**row, "techstack_id": keep}).execute()
                db.table(table).delete().eq(key, row[key]).eq("techstack_id", dup).execute()
        db.table("roadmap").update({"tech_id": keep}).eq("tech_id", dup).execute()
        db.table("learning_todo").update({"tech_id": keep}).eq("tech_id", dup).execute()
        db.table("techstack").delete().eq("id", dup).execute()
    print(f"  [6] 중복 기술 {len(merge)}개 합침")

    # 3 경력
    for job_id, _old, career in career_fix:
        db.table("job").update({"career": career}).eq("id", job_id).execute()
    print(f"  [3] 경력 {len(career_fix)}개 수정")

    # 5 쓰레기 값
    if junk_tech_ids:
        db.table("techstack").delete().in_("id", junk_tech_ids).execute()
    if junk_cert_ids:
        db.table("certificate").delete().in_("id", junk_cert_ids).execute()
    print(f"  [5] 기술 {len(junk_tech_ids)}개, 자격증 {len(junk_cert_ids)}개 삭제")
    print("완료. python perf/db_audit.py 로 다시 점검해서 전후를 비교할 것.")


if __name__ == "__main__":
    main()
