"""
jobtech가 비어있는 공고를 본문 기준으로 채운다 (2026-10, 1회 실행 + 재실행 가능).

2026-10-24 수정: 본문 전체가 아니라 원티드 상세의 주요 업무·자격 요건·우대 사항 구간만 대조하고, 한글 기술명은
더 긴 단어 속에 묻힌 경우(예: "키워드"의 "워드")를 버린다 — 예전 방식으로 채운 값의 22%가 회사 소개·복지
문구에서 걸린 오매칭이었다(docs/db-audit.md). 이미 채워진 값 정리는 cleanup_db_2026_10_24.py가 했다.

배경: collect_wanted.py는 원티드 API의 skill_tags 필드만 가져오는데, 이 필드는 회사가
아예 안 채운 경우가 많다(전체 12,061건 중 jobtech 있는 건 3,111건뿐, 25.8%) — 본문엔
"Java(Spring boot), MySQL, AWS 사용" 처럼 기술이 명시돼 있어도 skill_tags 자체가
비어있으면 jobtech도 안 생긴다(크롤러 버그 아님, 원티드 응답 자체가 그렇게 옴).

그래서 jobtech가 0건인 공고만 골라서, description 본문에서 기존 techstack 사전(997개,
이미 실제 공고들의 skill_tags로 쌓인 어휘라 신뢰할 만함)과 직접 매칭해 jobtech를 채운다.
**기존에 jobtech가 하나라도 있는 공고는 절대 안 건드린다** — 원티드 원본 skill_tags가
본문엔 없는 내용을 담고 있는 경우가 있어서(반대 방향 불일치도 있음), 본문 매칭으로
덮어쓰면 멀쩡한 데이터를 잃을 위험이 있다는 걸 테스트로 확인했다.

description은 원본 그대로 안 바뀌니까 이 스크립트는 언제든 다시 돌려도 안전(멱등)하다 —
STOPWORDS나 매칭 로직을 고치면 그냥 재실행하면 된다(이미 채워진 공고는 건드리지 않으므로
전에 이 스크립트로 채운 것도 다시 덮어쓰지 않는다 — 완전히 새로 하려면 jobtech에서 해당
행을 수동으로 지우고 재실행).

사용:
    python backfill_jobtech.py --dry-run     # 실제로 안 바꾸고 통계만 출력
    python backfill_jobtech.py --sample 20   # 새로 채워질 예시 20개만 보여주고 종료
    python backfill_jobtech.py               # 실제 적용 (jobtech 0건이던 공고에만 삽입)
"""

import os
import re
import sys
import time

import requests
from dotenv import load_dotenv

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

load_dotenv()

SUPABASE_URL = os.environ["SUPABASE_URL"]
SERVICE_KEY = os.environ["SUPABASE_SERVICE_KEY"]
HEADERS = {"apikey": SERVICE_KEY, "Authorization": f"Bearer {SERVICE_KEY}", "Content-Type": "application/json"}


def get_all(path, select, extra_params=None, page_size=1000, key=None):
    """전부 읽기. key(예: "id")를 주면 그 컬럼 순서로 이어 읽는다(keyset).

    2026-11-08: 공고가 17,000건을 넘자 job 본문(raw)을 offset 11000부터 읽을 때 DB 시간 초과(500)가 났다 —
    offset은 앞의 행을 매번 다시 훑어서 뒤로 갈수록 느려진다. 정렬 없는 offset은 페이지 사이에 행이
    빠지거나 겹칠 수도 있어서, 큰 테이블은 key 순서로 "마지막 값보다 큰 것"을 읽는다.
    """
    rows = []
    offset = 0
    last = None
    while True:
        params = {"select": select, "limit": page_size}
        if key:
            params["order"] = f"{key}.asc"
            if last is not None:
                params[key] = f"gt.{last}"
        else:
            params["offset"] = offset
        if extra_params:
            params.update(extra_params)
        for attempt in range(3):
            r = requests.get(f"{SUPABASE_URL}/rest/v1/{path}", params=params, headers=HEADERS)
            if r.status_code < 500:
                break
            time.sleep(2 * (attempt + 1))
        r.raise_for_status()
        batch = r.json()
        rows.extend(batch)
        if len(batch) < page_size:
            break
        offset += page_size
        if key:
            last = batch[-1][key]
    return rows


# techstack 997개 중 너무 일반적인 단어(거의 모든 공고에 다 걸림)나 업종명(기술 아님),
# 테스트하다 들어간 쓰레기 데이터를 걸러낸다. 전체 목록(all_techstack.txt)을 직접 눈으로
# 훑어서 고른 것 — 기계적 규칙(예: "한글이면 제외")으로는 "데이터베이스"/"클라우드 컴퓨팅"
# 같은 진짜 기술까지 같이 빠져서 직접 골랐다.
STOPWORDS = {
    # 테스트 중 들어간 쓰레기 데이터
    "asd", "asdas", "asdasasdasd", "이름", "현중관리사 1급",
    # 모든 직군에 다 걸리는 범용 동사/명사
    "개발", "운영", "관리", "교육", "구매", "설계", "디자인", "검증", "실험", "평가",
    "분석", "전략", "계약", "감독", "감사", "협력", "홍보", "투자", "회계", "법무",
    "영업", "보상", "진단", "소싱", "연구", "조명", "합성", "채용", "컨설팅", "인터뷰",
    "서류 준비", "사무직", "사무행정", "비품", "외국어", "통역",
    # 기술/스킬이 아니라 업종(산업 분야) 이름
    "금융", "패션", "반도체", "제약", "건설", "농업", "조선", "선박", "부동산", "은행업",
    "수의사", "화장품", "엔터테인먼트", "바이오", "의료 기기", "의료 산업", "게임 산업",
    "뷰티 산업", "음악 산업", "음악 제작", "소프트웨어 산업", "카지노", "해양", "건축",
    # 너무 짧아서 일반 영단어/다른 약어와 겹치는 것들 — "IP"(지적재산권과 혼동),
    # "Go"(영어 동사 go), "CAN"(조동사 can), "C"(알파벳/목록 항목), "IR"(투자자 관계),
    # "FX"(외환), "GC"(다른 의미多), "AV"(다른 의미多), "AR"(매출채권 등과 혼동) 등
    # 본문 매칭에서 엉뚱하게 걸리는 게 샘플 테스트로 확인돼서 제외.
    "IP", "Go", "CAN", "C", "R", "ML", "IR", "FX", "GC", "AV", "AR",
    # 2차 샘플에서도 너무 광범위하게 걸린 것들 — 특정 기술이 아니라 거의 모든 공고의
    # 복지/안내 문구 등에서 우연히 걸리는 일반 단어
    "기계", "이벤트", "인프라", "유지보수", "구조 분석", "EMR", "전기",
    # 2026-11-08 공고 최신화 때 원티드 기술 태그로 사전에 새로 들어온 일반 단어 — 본문 대조 미리보기에서
    # "협업"이 새 공고 3,864건 중 1,938건에 걸리는 등 거의 모든 공고에 나와서 요구 기술로 볼 수 없었다.
    "협업", "문제 해결", "행동", "규정", "예산", "세금", "통계", "공장", "배송", "PC", "Flow", "Layout",
    "네트워킹", "법학", "경영학", "도매",
}


def build_matcher(techstack_rows):
    techstack_rows = [r for r in techstack_rows if r["name"] not in STOPWORDS]
    # 긴 이름부터 시도해야 "Spring Boot"가 "Spring"보다 먼저 매칭된다(alternation은 앞에서부터 시도).
    sorted_rows = sorted(techstack_rows, key=lambda r: -len(r["name"]))
    names = [r["name"] for r in sorted_rows]
    ids = [r["id"] for r in sorted_rows]
    alternation = "|".join(re.escape(n) for n in names)
    # 영문/숫자가 앞뒤로 이어지면 다른 단어의 일부로 보고 제외(JavaScript 안의 Java 같은 오매칭 방지).
    # 한글은 조사가 바로 붙는 경우가 흔해서(예: "Spring으로") 경계 검사에서 뺀다.
    pattern = re.compile(r"(?<![A-Za-z0-9])(" + alternation + r")(?![A-Za-z0-9])", re.IGNORECASE)
    name_to_id = {n.lower(): i for n, i in zip(names, ids)}
    return pattern, name_to_id


HANGUL = re.compile(r"[가-힣]")

# 원티드 원본 응답(job.raw.job.detail)의 구간 중 "이 공고가 요구하는 기술"이 실제로 적히는 곳만 본다.
# 2026-10-24 점검: 예전엔 본문 전체(회사 소개·복지 포함)를 대조해서, 보정한 연결의 22.1%가 회사 소개
# ("아티스트와 제작자의 권리를…" → '제작자', "211개국에 수출" → '수출')나 복지("급여", "맥북 지급" →
# 'Mac')에서만 걸린 값이었다(docs/db-audit.md).
REQUIREMENT_SECTIONS = ("main_tasks", "requirements", "preferred_points")


def extract_tech_ids(text, pattern, name_to_id):
    if not text:
        return set()
    found = set()
    for m in pattern.finditer(text):
        name = m.group(1)
        # 한글 기술명은 앞 글자가 한글이면 더 긴 단어의 일부라 버린다 — "키워드"의 "워드", "사업 기회로"의
        # "회로", "운영상"의 "영상", "제약사항"의 "약사" 같은 오매칭(2026-10-24 점검). 뒤에 붙는 한글은
        # 조사("Spring으로", "보안을")라 허용한다.
        if HANGUL.match(name) and m.start() > 0 and HANGUL.match(text[m.start() - 1]):
            continue
        found.add(name_to_id[name.lower()])
    return found


def match_sections(detail, pattern, name_to_id):
    """원티드 공고 상세(detail)에서 주요 업무·자격 요건·우대 사항 구간만 대조한다."""
    text = "\n".join((detail or {}).get(k) or "" for k in REQUIREMENT_SECTIONS)
    return extract_tech_ids(text, pattern, name_to_id)


def main():
    dry_run = "--dry-run" in sys.argv
    sample_n = None
    if "--sample" in sys.argv:
        idx = sys.argv.index("--sample")
        sample_n = int(sys.argv[idx + 1])

    print("techstack 사전 로딩...")
    techstack_rows = get_all("techstack", "id,name")
    print(f"  {len(techstack_rows)}개")

    pattern, name_to_id = build_matcher(techstack_rows)

    print("job 전체 로딩(description 포함)...")
    t0 = time.time()
    jobs = get_all("job", "id,title,raw->job->detail", page_size=500, key="id")
    print(f"  {len(jobs)}건, {time.time() - t0:.1f}초")

    print("기존 jobtech 로딩(이전/이후 비교용)...")
    # 정렬을 정해 둬야 offset 페이지 사이에 행이 빠지거나 겹치지 않는다
    existing_links = get_all("jobtech", "job_id,techstack_id", {"order": "job_id.asc,techstack_id.asc"})
    existing_by_job = {}
    for row in existing_links:
        existing_by_job.setdefault(row["job_id"], set()).add(row["techstack_id"])
    print(f"  기존 jobtech 행: {len(existing_links)}건, 공고 {len(existing_by_job)}개에 분포")

    # 기존에 jobtech가 하나라도 있는 공고는 절대 건드리지 않는다 — 원티드 원본 skill_tags가
    # description에 없는 내용을 담고 있는 경우가 있어서(예: "AWS/Docker/MySQL"이 실제
    # skill_tags엔 있는데 본문엔 안 적힌 경우), 본문 매칭으로 덮어쓰면 멀쩡한 데이터를
    # 잃을 수 있다는 걸 샘플 테스트로 확인함 — 그래서 완전히 비어있던 공고에만 적용한다.
    empty_jobs = [j for j in jobs if j["id"] not in existing_by_job]
    print(f"\n기존 jobtech가 0건인 공고(이번에 채울 대상): {len(empty_jobs)} / {len(jobs)}건")

    print("매칭 실행 중...")
    t0 = time.time()
    new_by_job = {}
    for j in empty_jobs:
        ids = match_sections(j.get("detail"), pattern, name_to_id)
        if ids:
            new_by_job[j["id"]] = ids
    print(f"  완료, {time.time() - t0:.1f}초. 기술 매칭된 공고: {len(new_by_job)} / {len(empty_jobs)}건")

    # ---- 통계 ----
    after_count = sum(len(v) for v in new_by_job.values())
    print(f"\n새로 추가되는 jobtech 링크: {after_count}건")
    print(f"여전히 매칭 안 되는 공고(본문에도 아는 기술명이 없음): {len(empty_jobs) - len(new_by_job)}건")

    id_to_name = {r["id"]: r["name"] for r in techstack_rows}

    if sample_n:
        print(f"\n--- 새로 채워지는 예시 {sample_n}건 ---")
        shown = 0
        for j in empty_jobs:
            jid = j["id"]
            new = new_by_job.get(jid)
            if not new:
                continue
            new_names = sorted(id_to_name.get(i, "?") for i in new)
            print(f"\nid={jid} title={j['title']}")
            print(f"  신규: {new_names}")
            shown += 1
            if shown >= sample_n:
                break
        return

    if dry_run:
        print("\n--dry-run 이라 실제 반영은 안 함.")
        return

    print("\n실제 반영 시작: 기존 jobtech는 그대로 두고, 비어있던 공고에만 새로 삽입...")

    rows = []
    for jid, tech_ids in new_by_job.items():
        for tid in tech_ids:
            rows.append({"job_id": jid, "techstack_id": tid})
    print(f"  삽입할 행: {len(rows)}건")

    batch_size = 2000
    for i in range(0, len(rows), batch_size):
        batch = rows[i : i + batch_size]
        r = requests.post(
            f"{SUPABASE_URL}/rest/v1/jobtech",
            headers={**HEADERS, "Prefer": "resolution=merge-duplicates"},
            params={"on_conflict": "job_id,techstack_id"},
            json=batch,
        )
        if r.status_code >= 300:
            print(f"  [실패] batch {i}: {r.status_code} {r.text[:300]}")
        else:
            print(f"  삽입 {i + len(batch)}/{len(rows)}")

    print("\n완료.")


if __name__ == "__main__":
    main()
