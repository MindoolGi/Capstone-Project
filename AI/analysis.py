"""results.txt 의 채용공고 텍스트를 Gemini 로 정제한다.

취업 컨설턴트 역할로 자격요건/우대사항을 순서대로 정리하고,
기업이 원하는 스킬과 준비하면 좋을 프로젝트를 뽑아준다.

준비:
    pip install google-genai python-dotenv

    프로젝트 루트(AI 폴더 바깥)의 .env 파일에 API 키를 넣는다:
        GEMINI_API_KEY=여기에_키
        GEMINI_MODEL=gemini-3.1-flash-lite   # 선택, 기본값과 동일

사용:
    python AI/analysis.py      # 루트의 results.txt 를 읽어 analysis.md 에 쓴다

    from analysis import analyze_all
    analyze_all()
"""

import os
import re
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

# 이 파일은 AI/ 안에 있고 데이터(.env 포함)는 프로젝트 루트에 둔다
BASE = Path(__file__).resolve().parent.parent
RESULT_FILE = BASE / "results.txt"
ANALYSIS_FILE = BASE / "analysis.md"

# ocr_engine.py 가 '=' 70개 줄로 블록을 구분해서 기록한다
SEPARATOR = re.compile(r"^={70}$\n", re.M)

SYSTEM_PROMPT = """당신은 취업 컨설턴트 전문가입니다.
채용공고에서 OCR로 추출한 텍스트를 받아, 지원자가 한눈에 보기 좋게 정리해 줍니다.

OCR 특성상 띄어쓰기가 붙어 있거나(예: '네트워크엔지니어') 숫자와 알파벳이
헷갈리게 인식된 부분(예: '2O00')이 있습니다. 문맥으로 교정해서 읽으세요."""

USER_TEMPLATE = """다음은 채용공고에서 추출한 텍스트야.

--- 공고 원문 시작 ---
{body}
--- 공고 원문 끝 ---

아래 형식의 마크다운으로 정리해줘.

## 자격요건
공고에 나온 순서 그대로, 번호를 매겨 정리.

## 우대사항
공고에 나온 순서 그대로, 번호를 매겨 정리.

## 기업이 원하는 능력 (스킬)
공고 전체에서 읽어낼 수 있는 핵심 역량. 항목마다 왜 필요한지 한 줄 근거를 붙여줘.

## 갖고 있으면 좋을 프로젝트 (경험)
이 공고에 지원할 때 어필이 될 구체적인 프로젝트. 항목마다 위의 어떤
자격요건이나 우대사항과 연결되는지 밝혀줘.

원문에 없는 내용은 지어내지 마. 공고에서 확인되지 않는 항목은
'공고에 명시되지 않음'이라고 적어줘."""


def load_blocks(path: Path = RESULT_FILE) -> list:
    """results.txt 를 (헤더, 본문) 목록으로 나눈다.

    기록 형식이 '구분선 / 헤더 / 구분선 / 본문' 이라서,
    구분선으로 자르면 헤더와 본문이 번갈아 나온다.
    """
    if not path.exists():
        raise FileNotFoundError(f"{path} 가 없어. ocr_engine.py 를 먼저 실행해줘.")

    chunks = SEPARATOR.split(path.read_text(encoding="utf-8"))
    blocks = []
    for i in range(1, len(chunks) - 1, 2):
        header, body = chunks[i].strip(), chunks[i + 1].strip()
        if body:
            blocks.append((header, body))
    return blocks


def _client() -> genai.Client:
    load_dotenv(BASE / ".env")
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise SystemExit(
            ".env 에 GEMINI_API_KEY 가 없어.\n"
            f"{BASE / '.env'} 파일을 만들고 아래 한 줄을 넣어줘:\n"
            "GEMINI_API_KEY=발급받은_키"
        )
    return genai.Client(api_key=api_key)


def analyze(body: str, client: genai.Client = None) -> str:
    """공고 본문 하나를 Gemini 로 정제해서 마크다운으로 돌려준다."""
    client = client or _client()
    model = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
    response = client.models.generate_content(
        model=model,
        contents=USER_TEMPLATE.format(body=body),
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
    )
    return response.text


def analyze_all(result_file: Path = RESULT_FILE,
                out_file: Path = ANALYSIS_FILE) -> int:
    """results.txt 의 모든 공고를 정제해서 analysis.md 에 이어 붙인다."""
    blocks = load_blocks(result_file)
    if not blocks:
        print(f"정리할 공고가 없어: {result_file}")
        return 0

    client = _client()
    with out_file.open("a", encoding="utf-8") as f:
        for header, body in blocks:
            print(f"\n{'=' * 70}\n{header}\n{'=' * 70}")
            result = analyze(body, client)
            print(result)
            f.write(f"\n\n# {header}\n\n{result}\n")

    print(f"\n공고 {len(blocks)}건 정리 완료. 결과: {out_file}")
    return len(blocks)


if __name__ == "__main__":
    analyze_all()
