"""원티드(wanted.co.kr) 채용공고 크롤러.

사용법:
    python test.py                                   # 실행 후 URL 입력
    python test.py https://www.wanted.co.kr/wd/387634
    python test.py https://www.wanted.co.kr/wd/387634 --json result.json
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.request

API_URL = "https://www.wanted.co.kr/api/v4/jobs/{job_id}"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept": "application/json",
    "Referer": "https://www.wanted.co.kr/",
}


def extract_job_id(url: str) -> str:
    """https://www.wanted.co.kr/wd/387634 형태의 URL(또는 숫자 ID)에서 공고 ID를 추출한다."""
    url = url.strip()
    if url.isdigit():
        return url
    match = re.search(r"wanted\.co\.kr/wd/(\d+)", url)
    if not match:
        raise ValueError(f"원티드 채용공고 URL이 아닙니다: {url}")
    return match.group(1)


def fetch_job(job_id: str) -> dict:
    """원티드 API에서 공고 원본 JSON을 가져온다."""
    request = urllib.request.Request(API_URL.format(job_id=job_id), headers=HEADERS)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise RuntimeError(f"공고를 찾을 수 없습니다 (ID: {job_id})") from e
        raise RuntimeError(f"요청 실패: HTTP {e.code}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"네트워크 오류: {e.reason}") from e

    if "job" not in data:
        raise RuntimeError("응답에 공고 정보가 없습니다.")
    return data["job"]


def parse_job(job: dict) -> dict:
    """필요한 필드만 뽑아 정리한다."""
    detail = job.get("detail") or {}
    company = job.get("company") or {}
    address = job.get("address") or {}

    annual_from, annual_to = job.get("annual_from"), job.get("annual_to")
    if annual_from == 0 and annual_to in (0, None):
        career = "신입"
    elif annual_to is None or annual_to >= 100:
        career = f"{annual_from}년 이상"
    else:
        career = f"{annual_from}~{annual_to}년"

    return {
        "id": job.get("id"),
        "url": f"https://www.wanted.co.kr/wd/{job.get('id')}",
        "status": job.get("status"),
        "position": job.get("position"),
        "company": company.get("name"),
        "industry": company.get("industry_name"),
        "location": address.get("full_location") or address.get("location"),
        "career": career,
        "due_time": job.get("due_time") or "상시채용",
        "skills": [t.get("title") or t.get("text") for t in job.get("skill_tags") or []],
        "company_tags": [t.get("title") for t in job.get("company_tags") or []],
        "intro": detail.get("intro"),
        "main_tasks": detail.get("main_tasks"),
        "requirements": detail.get("requirements"),
        "preferred_points": detail.get("preferred_points"),
        "benefits": detail.get("benefits"),
    }


def print_job(info: dict) -> None:
    line = "=" * 60
    print(line)
    print(f"[{info['company']}] {info['position']}")
    print(line)
    print(f"URL      : {info['url']}")
    print(f"상태     : {info['status']}")
    print(f"산업     : {info['industry']}")
    print(f"근무지   : {info['location']}")
    print(f"경력     : {info['career']}")
    print(f"마감일   : {info['due_time']}")
    if info["skills"]:
        print(f"기술스택 : {', '.join(info['skills'])}")
    if info["company_tags"]:
        print(f"회사태그 : {', '.join(info['company_tags'])}")

    sections = [
        ("회사 소개", "intro"),
        ("주요 업무", "main_tasks"),
        ("자격 요건", "requirements"),
        ("우대 사항", "preferred_points"),
        ("혜택 및 복지", "benefits"),
    ]
    for title, key in sections:
        if info[key]:
            print(f"\n■ {title}\n{info[key]}")


def main() -> None:
    # Windows 콘솔에서 한글이 깨지지 않도록
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="원티드 채용공고 크롤러")
    parser.add_argument("url", nargs="?", help="원티드 채용공고 URL (예: https://www.wanted.co.kr/wd/387634)")
    parser.add_argument("--json", metavar="FILE", help="결과를 JSON 파일로 저장")
    args = parser.parse_args()

    url = args.url or input("원티드 채용공고 URL을 입력하세요: ")

    try:
        job_id = extract_job_id(url)
        info = parse_job(fetch_job(job_id))
    except (ValueError, RuntimeError) as e:
        print(f"오류: {e}", file=sys.stderr)
        sys.exit(1)

    print_job(info)

    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(info, f, ensure_ascii=False, indent=2)
        print(f"\nJSON 저장 완료: {args.json}")


if __name__ == "__main__":
    main()
