# 로컬 개발용 서버 5개를 각각 새 PowerShell 창으로 띄운다.
#   - frontend/api/chat.py       (8000) — AI 챗봇
#   - frontend/api/roadmap.py    (8001) — 취업 로드맵 생성
#   - frontend/api/parse-pdf.py  (8002) — 이력서 PDF 분석
#   - frontend/api/match.py      (8003) — 적합도 계산
#   - frontend (vite)            (5173 기본) — 화면
#
# 사용법: 프로젝트 루트에서
#   .\dev-start.ps1
#
# 각 서버는 독립된 창에서 뜨니까, 끄고 싶은 서버만 그 창을 닫으면 된다.
# (.env에 GEMINI_API_KEY/SUPABASE_URL/SUPABASE_SERVICE_KEY가 미리 채워져 있어야 함 —
#  .env.example 참고. 패키지 안 깔려있으면 먼저 `pip install -r frontend/requirements.txt`)

$root = $PSScriptRoot

function Start-DevWindow($title, $workDir, $command) {
    Start-Process powershell -ArgumentList @(
        '-NoExit',
        '-Command',
        "`$host.ui.RawUI.WindowTitle = '$title'; cd '$workDir'; $command"
    )
}

Start-DevWindow "chat.py (8000)"      $root               "python frontend/api/chat.py"
Start-DevWindow "roadmap.py (8001)"   $root               "python frontend/api/roadmap.py"
Start-DevWindow "parse-pdf.py (8002)" $root               "python frontend/api/parse-pdf.py"
Start-DevWindow "match.py (8003)"     $root               "python frontend/api/match.py"
Start-DevWindow "vite (frontend)"     (Join-Path $root 'frontend') "npm run dev"

Write-Host "5개 서버를 새 창 5개로 띄웠어 — 각 창을 닫으면 그 서버만 꺼져."
