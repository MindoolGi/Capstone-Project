# 단위테스트 실행 기록

"테스트를 실제로 돌렸다"는 근거를 남겨두는 폴더. 숫자만 적지 않고 원본 출력을 그대로 저장한다.

| 파일 | 내용 |
|---|---|
| `단위테스트_보고서.md` | **먼저 볼 것** — 어떤 방식으로 테스트했고 어떤 결과가 나왔는지 상세 정리 |
| `streaming.md` | 스트리밍 적용 전후 첫 내용 표시 시간 (`perf/streaming_ttft.py`) |
| `speed-improvement.md` | AI API 속도 개선 전후 비교 (`perf/speed_ab.py`, 같은 시간에 번갈아 측정) |
| `api-latency.md` | API 19개 응답 시간 — 지금 코드 기준(2026-11-03 재측정, `perf/api_latency.py`, 실제 DB·Gemini 호출) |
| `api-latency-before.md` | 같은 측정을 속도 개선 전(2026-10-24)에 한 결과 — 비교용 보관 |
| `ai-quality-review.md` | AI 생성물(비교분석 코멘트·추천학습) 품질 점검 — 문제 유형별 수정 전후 |
| `시스템테스트_결과서.md` | **시스템 테스트 결과서** — 서비스 전체(화면 + API 5개 + 실제 DB + 실제 Gemini) 시나리오 22개 + 수동 3개, 개수/진행률, 찾은 버그 2건 |
| `system-before-sql25.txt` | 시스템 테스트 1차 전체 실행 원본 출력 (21/22 — 목표기업 삭제 후 분석 코멘트가 남는 문제로 S20 실패, DB 권한 30번 적용 전 — 파일명의 25는 조원 작업과 합치기 전 번호) |
| `system.txt` | 시스템 테스트 재실행 원본 출력 (2026-11-04, DB 권한 30번 적용 후 **22/22**, 1분 51초) |
| `e2e.txt` | E2E 4개(실제 브라우저 + 실제 DB) 통과 원본 출력 + 버그 재주입 확인 메모 |
| `integration.txt` | 통합테스트 28개(일반 API 15 + AI 서버 13, Gemini만 가짜) 전부 통과 원본 출력 + 커버리지. 커버리지: 단위만 69%, 단위+통합 87% |
| `integration-before-sql24.txt` | 통합테스트 15개(실제 Supabase, 임시 계정 2개) 첫 실행 — 이력서 권한 구멍을 찾아 1개 실패한 원본 출력 |
| `pytest.txt` | Python 단위테스트 192개(+통합 28·E2E 4개는 skip), 테스트 이름마다 PASSED가 찍힌 원본 출력 + 파일별 커버리지 |
| `vitest.txt` | 프론트 단위테스트 41개 원본 출력 |
| `bug-injection.md` | 고쳤던 버그를 복사본 코드에 일부러 다시 넣었을 때 테스트가 실패하는지 확인한 기록 |

자동 실행 기록(제3자 증거): GitHub 저장소 **Actions 탭 → `tests` 워크플로**.
`main`에 올릴 때마다 GitHub 서버가 `.github/workflows/tests.yml`대로 다시 돌리고, 날짜·커밋·로그와 함께 성공/실패가 남는다.

직접 재현:
```
pip install -r frontend/requirements.txt -r tests/requirements.txt
python -m pytest tests -v
cd frontend && npm install && npm test
```
