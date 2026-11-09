"""
공고 임베딩(job.embedding) 채우기 — 챗봇 RAG 2단계(벡터 검색)용 (2026-11-03, 재실행 가능).

배경: 챗봇의 search_jobs는 제목 키워드로만 찾아서, 제목에 없는 표현("데이터로 서비스 개선하는 일")으로 물으면
못 찾았다. 공고마다 "제목 + 주요 업무 + 자격 요건 + 우대 사항"을 임베딩해 두면 frontend/api/chat.py가
질문 임베딩과 가까운 공고도 같이 찾는다(docs/supabase_schema.sql 25번의 match_jobs).

- 임베딩 모델: gemini-embedding-001, 1024차원(project/acceptedprofile의 vector(1024)와 같은 설정, match.py와 동일).
  공고 쪽은 task_type=RETRIEVAL_DOCUMENT, 챗봇 질문 쪽은 RETRIEVAL_QUERY로 짝을 맞춘다.
- 회사 소개·복지 구간은 넣지 않는다 — backfill_jobtech.py가 그 구간 문구 때문에 22%를 오매칭했던 것과 같은
  이유(어느 회사에나 있는 "성장", "복지" 문구가 직무와 상관없이 비슷하게 만든다).
- embedding이 비어 있는 공고만 채우므로 중간에 멈춰도(429 한도 등) 다시 돌리면 이어서 한다.
  새로 크롤링한 공고(collect_wanted.py)도 이 스크립트를 다시 돌리면 채워진다.
  ⚠️ 이미 있는 공고를 다시 크롤링해 본문이 바뀌어도 embedding은 그대로다 — 다시 만들려면 그 행의 embedding을
  null로 비우고 재실행.

사용 (프로젝트 루트에서, docs/supabase_schema.sql 25번을 먼저 SQL Editor에서 실행):
    python "Claude Code Files/backfill_job_embedding.py" --dry-run      # 대상 수 + 임베딩할 글 예시 3개만 출력
    python "Claude Code Files/backfill_job_embedding.py" --limit 200    # 200건만 채워 보기(속도·한도 확인)
    python "Claude Code Files/backfill_job_embedding.py"                # 남은 공고 전부(무료 티어 속도)
    python "Claude Code Files/backfill_job_embedding.py" --tpm 300000   # 결제한 프로젝트면 분당 토큰 제한을 올려서
"""

import os
import re
import sys
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from dotenv import load_dotenv
from google import genai
from google.genai import types

if hasattr(sys.stdout, "reconfigure"):
    # line_buffering: 백그라운드로 돌리거나 파일로 넘겨도 진행 상황이 바로 보이게(안 하면 끝날 때까지 빈 화면)
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

load_dotenv()
# 이 폴더의 .env엔 Supabase 키만 있어서(크롤러용) Gemini 키는 프로젝트 루트 .env에서 읽는다(이미 있는 값은 안 덮음)
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

EMBED_MODEL = "gemini-embedding-001"
EMBED_DIM = 1024
MAX_CHARS = 2000       # 실제 공고 300건 기준 제목+업무+자격+우대 길이 중앙값 660자, 상위 10% 1,429자
# 무료 티어 임베딩 한도는 "분당 30,000토큰"이다(2026-11-03 429 응답으로 확인). 처음엔 100건씩 보냈는데, 100건
# 묶음 하나가 그 자체로 한도를 넘어서 60초를 쉬고 다시 보내도 영원히 429였다. 그래서 묶음을 건수가 아니라 토큰
# 추정치로 자르고, 1분 동안 보낸 양이 한도를 안 넘게 스스로 기다린다.
TOKENS_PER_MINUTE = 27_000  # 한도 30,000에서 여유를 둠(추정치 오차, 같은 키를 쓰는 챗봇 질문 임베딩)
BATCH_TOKENS = 9_000
MAX_BATCH = 100        # embed_content 한 번에 최대 100건
CHARS_PER_TOKEN = 2.0  # 실제 공고 20건 측정 2.29자/토큰(중앙값 379토큰, 최대 1,068) — 보수적으로 2.0


def estimate_tokens(text):
    return len(text) / CHARS_PER_TOKEN + 1


def make_batches(texts):
    """임베딩할 글 목록 → 인덱스 묶음들. 한 묶음은 추정 BATCH_TOKENS 이하, MAX_BATCH건 이하."""
    batches, current, used = [], [], 0.0
    for i, text in enumerate(texts):
        tokens = estimate_tokens(text)
        if current and (used + tokens > BATCH_TOKENS or len(current) >= MAX_BATCH):
            batches.append(current)
            current, used = [], 0.0
        current.append(i)
        used += tokens
    if current:
        batches.append(current)
    return batches


class Pacer:
    """최근 60초 동안 보낸 토큰이 TOKENS_PER_MINUTE를 넘지 않게, 넘을 것 같으면 가장 오래된 기록이 빠질 때까지 기다린다."""

    def __init__(self, per_minute=TOKENS_PER_MINUTE, clock=time.monotonic, sleep=time.sleep):
        self.per_minute, self.clock, self.sleep = per_minute, clock, sleep
        self.sent = deque()  # (보낸 시각, 토큰)

    def wait(self, tokens):
        while True:
            now = self.clock()
            while self.sent and now - self.sent[0][0] >= 60:
                self.sent.popleft()
            if not self.sent or sum(t for _, t in self.sent) + tokens <= self.per_minute:
                self.sent.append((now, tokens))
                return
            self.sleep(60 - (now - self.sent[0][0]) + 0.1)


def is_billing_error(error_text):
    """결제 문제(402) — 응답에 429와 같은 RESOURCE_EXHAUSTED가 들어 있어서, 2026-11-04 처음엔 분당 한도로 착각하고 60초씩
    쉬며 다시 보냈다. 기다린다고 풀리지 않는다."""
    return "402" in error_text or "prepayment" in error_text.lower()


def is_daily_limit(error_text):
    """하루 요청 한도(무료 티어 1,000건 — 묶음 안의 공고 1건이 요청 1건으로 계산됨) 초과인지. 2026-11-03 처음엔 이걸 분당
    한도처럼 60초씩 쉬며 다시 보내서 2시간 넘게 헛돌 뻔했다(그동안 챗봇의 질문 임베딩도 같은 한도라 막힘)."""
    return "PerDay" in error_text or "per day" in error_text


def retry_delay(error_text, default=60.0):
    """429 응답의 "Please retry in 7.81s"에서 기다릴 시간을 꺼낸다."""
    match = re.search(r"retry in ([\d.]+)s", error_text)
    return float(match.group(1)) + 1 if match else default

# 원티드 원본(raw.job.detail)에서 "무슨 일을 하고 누구를 뽑는지"가 적힌 구간만
SECTIONS = [
    ("main_tasks", "[주요 업무]"),
    ("requirements", "[자격 요건]"),
    ("preferred_points", "[우대 사항]"),
]


def job_embedding_text(title, detail, description=None, max_chars=MAX_CHARS):
    """공고 한 건 → 임베딩할 글. 원본 구간이 없으면 description 앞부분으로 대신한다."""
    parts = [(title or "").strip()]
    detail = detail if isinstance(detail, dict) else {}
    sections = [
        f"{header}\n{detail[key].strip()}"
        for key, header in SECTIONS
        if isinstance(detail.get(key), str) and detail[key].strip()
    ]
    if sections:
        parts += sections
    elif description:
        parts.append(description.strip())
    return "\n".join(p for p in parts if p)[:max_chars]


def _env(name):
    value = os.getenv(name)
    if not value:
        raise SystemExit(f"환경 변수 {name} 가 없어 — 프로젝트 루트 .env를 확인해줘.")
    return value


def _headers():
    key = _env("SUPABASE_SERVICE_KEY")
    return {"apikey": key, "Authorization": f"Bearer {key}", "Content-Type": "application/json"}


def _get(url, params, attempts=3):
    # 1,000건씩 읽을 때 가끔 500이 났다가 다시 부르면 정상이었다(2026-11-03, 본문+원본 jsonb라 한 페이지가 8MB) —
    # 페이지를 줄이고 5xx면 잠깐 쉬고 다시 부른다.
    for attempt in range(attempts):
        r = requests.get(url, params=params, headers=_headers())
        if r.status_code < 500 or attempt == attempts - 1:
            return r
        print(f"  [{r.status_code} — 5초 뒤 재시도]")
        time.sleep(5)


def load_targets(limit=None, page_size=500):
    """embedding이 비어 있는 공고(id 순). id 기준으로 넘겨서, 채우는 중에도 페이지가 밀리지 않게 한다."""
    url = f"{_env('SUPABASE_URL')}/rest/v1/job"
    rows, last_id = [], 0
    while True:
        params = {
            "select": "id,title,description,detail:raw->job->detail",
            "embedding": "is.null",
            "id": f"gt.{last_id}",
            "order": "id",
            "limit": page_size,
        }
        r = _get(url, params)
        if r.status_code == 400 and "embedding" in r.text:
            raise SystemExit("job.embedding 컬럼이 없어 — docs/supabase_schema.sql 25번을 SQL Editor에서 먼저 실행해줘.")
        r.raise_for_status()
        batch = r.json()
        rows += batch
        if len(batch) < page_size or (limit and len(rows) >= limit):
            break
        last_id = batch[-1]["id"]
    return rows[:limit] if limit else rows


def count_all():
    r = requests.get(
        f"{_env('SUPABASE_URL')}/rest/v1/job",
        params={"select": "id", "limit": 1},
        headers={**_headers(), "Prefer": "count=exact"},
    )
    r.raise_for_status()
    return int(r.headers["content-range"].split("/")[-1])


def embed_batch(client, texts):
    while True:
        try:
            response = client.models.embed_content(
                model=EMBED_MODEL,
                contents=texts,
                config=types.EmbedContentConfig(output_dimensionality=EMBED_DIM, task_type="RETRIEVAL_DOCUMENT"),
            )
            return [e.values for e in response.embeddings]
        except Exception as e:
            if is_billing_error(str(e)):
                raise SystemExit(
                    "\nGemini 결제 문제(402 선불 크레딧 소진)라 기다려도 안 풀려서 멈춤 — AI Studio(https://ai.studio/projects)에서 "
                    "이 키의 프로젝트 결제 상태를 확인한 뒤 다시 실행하면 이어서 함. 챗봇·비교분석 등 다른 Gemini 기능도 같이 막혀 있다."
                )
            if is_daily_limit(str(e)):
                raise SystemExit(
                    "\n무료 티어 하루 임베딩 한도(1,000건)를 다 썼어 — 몇 분 기다려도 안 풀리니 여기서 멈춤. "
                    "초기화(태평양 시간 자정 = 한국 17시 무렵) 뒤 다시 실행하면 이어서 함. "
                    "⚠ 챗봇 질문 임베딩도 같은 한도를 써서, 그때까지 챗봇은 키워드 검색으로만 답한다."
                )
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                delay = retry_delay(str(e))
                print(f"  [한도 초과 429 — {delay:.0f}초 쉬고 같은 묶음 재시도]")
                time.sleep(delay)
                continue
            raise


def save(job_id, values, attempts=5):
    # id는 identity 컬럼이라 upsert에 넣을 수 없어서(CLAUDE.md 10번) 행마다 update(PATCH)한다.
    # 8개를 동시에 보내다 보면 연결이 끊기는 경우가 있어서(2026-11-03 RemoteDisconnected로 전체 중단) 연결 오류/5xx는
    # 잠깐 쉬고 다시 보낸다 — 같은 값을 다시 써도 결과가 같다.
    body = {"embedding": "[" + ",".join(f"{v:.7f}" for v in values) + "]"}
    for attempt in range(attempts):
        try:
            r = requests.patch(
                f"{_env('SUPABASE_URL')}/rest/v1/job",
                params={"id": f"eq.{job_id}"},
                headers=_headers(),
                json=body,
                timeout=60,
            )
            if r.status_code < 500:
                r.raise_for_status()
                return
            error = f"{r.status_code}"
        except requests.exceptions.ConnectionError as e:
            error = type(e).__name__
        if attempt == attempts - 1:
            raise RuntimeError(f"id={job_id} 저장 실패({error}) — 다시 실행하면 이어서 함")
        time.sleep(2 ** attempt)


def main():
    dry_run = "--dry-run" in sys.argv
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    # 결제(선불 충전)한 프로젝트는 분당 한도가 훨씬 커서(2026-11-04 충전 후 100건 묶음이 2초에 통과) 속도 제한을 올릴 수 있다.
    # 너무 높게 잡아도 429가 나면 알려준 시간만큼 쉬고 다시 보낸다.
    tpm = int(sys.argv[sys.argv.index("--tpm") + 1]) if "--tpm" in sys.argv else TOKENS_PER_MINUTE

    print("embedding이 빈 공고 로딩...")
    targets = load_targets(None if dry_run else limit)
    print(f"  대상 {len(targets)}건 / 전체 {count_all()}건")

    if dry_run:
        for row in targets[:3]:
            text = job_embedding_text(row["title"], row.get("detail"), row.get("description"))
            print(f"\n--- id={row['id']} ({len(text)}자) ---\n{text[:400]}…")
        print("\n--dry-run 이라 실제 반영은 안 함.")
        return

    client = genai.Client(api_key=_env("GEMINI_API_KEY"))
    texts = [job_embedding_text(r["title"], r.get("detail"), r.get("description")) for r in targets]
    pacer = Pacer(per_minute=tpm)
    t0, done = time.time(), 0
    with ThreadPoolExecutor(max_workers=8) as pool:
        for batch in make_batches(texts):
            pacer.wait(sum(estimate_tokens(texts[i]) for i in batch))
            vectors = embed_batch(client, [texts[i] for i in batch])
            list(pool.map(save, [targets[i]["id"] for i in batch], vectors))
            done += len(batch)
            elapsed = time.time() - t0
            remaining = elapsed / done * (len(targets) - done)
            print(f"  {done}/{len(targets)}건 ({elapsed:.0f}초, 남은 시간 약 {remaining / 60:.0f}분)")

    print("\n완료.")


if __name__ == "__main__":
    main()
