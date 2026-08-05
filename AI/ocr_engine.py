"""캡처한 채용공고 이미지에서 한글 텍스트를 추출한다.

사용:
    python AI/ocr_engine.py    # Captures 의 이미지를 전부 처리하고 지운다
                               # 결과는 프로젝트 루트의 results.txt 에 쌓인다

    from ocr_engine import process_all
    process_all()

PaddleOCR 초기화는 import 시점에 한 번만 일어난다.
"""

from datetime import datetime
from pathlib import Path

import cv2
from paddleocr import PaddleOCR

# 이 파일은 AI/ 안에 있고 데이터는 프로젝트 루트에 둔다
BASE = Path(__file__).resolve().parent.parent
CAPTURE_DIR = BASE / "Captures"
RESULT_FILE = BASE / "results.txt"

ocr = PaddleOCR(
    lang="korean",
    enable_mkldnn=False,                 # oneDNN 버그 우회
    use_textline_orientation=False,      # 스크린샷은 글자가 똑바로 서 있음
    use_doc_orientation_classify=False,  # 종이 촬영용 보정이라 스크린샷엔 불필요
    use_doc_unwarping=False,             # 종이 휘어짐 보정이라 스크린샷엔 불필요
)


def preprocess(image_path: str):
    # 브라우저가 렌더링한 스크린샷은 이미 선명해서 확대/노이즈제거가 손해다.
    # 2배 확대해도 PaddleOCR이 4000 이하로 되돌리는데, 그 사이 검출 모델이
    # 4배 픽셀로 돌면서 메모리를 폭증시킨다.
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"이미지를 못 읽었어: {image_path}")
    return img


def extract_korean(image_path: str, min_confidence: float = 0.5) -> str:
    processed = preprocess(image_path)
    result = ocr.predict(processed)

    if not result:
        return "텍스트를 찾지 못했어."

    lines = []
    for res in result:
        texts = res["rec_texts"]
        scores = res["rec_scores"]
        for text, score in zip(texts, scores):
            if score >= min_confidence:
                lines.append(text)

    if not lines:
        return "텍스트를 찾지 못했어."

    return "\n".join(lines)


def _sorted_images(directory: Path) -> list:
    """1, 2, 10 순서가 되도록 숫자 파일명은 숫자로 정렬한다."""
    return sorted(
        directory.glob("*.jpg"),
        key=lambda p: (0, int(p.stem)) if p.stem.isdigit() else (1, p.stem),
    )


def process_all(capture_dir: Path = CAPTURE_DIR,
                result_file: Path = RESULT_FILE) -> int:
    """Captures 의 이미지를 전부 OCR 해서 results.txt 에 이어 붙이고 이미지를 지운다.

    파일명은 삭제 후 1부터 다시 매겨지므로, 구분을 위해 실행 시각을 함께 기록한다.
    반환값은 처리한 이미지 수.
    """
    images = _sorted_images(capture_dir)
    if not images:
        print(f"처리할 이미지가 없어: {capture_dir}")
        return 0

    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with result_file.open("a", encoding="utf-8") as f:
        for img in images:
            try:
                text = extract_korean(str(img))
            except Exception as e:  # 한 장이 실패해도 나머지는 계속 처리한다
                text = f"[추출 실패] {type(e).__name__}: {e}"
            f.write(f"\n{'=' * 70}\n{img.name}  ({stamp})\n{'=' * 70}\n{text}\n")
            print(f"\n{'=' * 70}\n{img.name}  ({len(text)}자)\n{'=' * 70}")
            print(text)

    for img in images:  # 성공 여부와 무관하게 전부 삭제
        img.unlink()

    print(f"이미지 {len(images)}장 처리 후 삭제. 결과: {result_file}")
    return len(images)


if __name__ == "__main__":
    process_all()
