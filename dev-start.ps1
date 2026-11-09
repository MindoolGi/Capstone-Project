# 로컬 개발용 서버 6개를 띄운다. 기본은 창 하나(dev_all.py — 줄 앞에 [chat]·[core] 이름표, Ctrl+C로 전부 끔, 2026-11-08).
# 예전처럼 서버마다 창을 따로 띄우려면: .\dev-start.ps1 -Separate
# ⚠️ 이 파일은 "UTF-8 with BOM"으로 저장해야 한다 — Windows PowerShell 5.1은 BOM이 없으면 한글을
#    깨뜨려 읽어서 "The string is missing the terminator" 파싱 에러가 난다(2026-10-28 실제 발생).
#   - frontend/api/chat.py       (8000) — AI 챗봇
#   - frontend/api/roadmap.py    (8001) — 취업 로드맵 생성
#   - frontend/api/parse-pdf.py  (8002) — 이력서 PDF 분석
#   - frontend/api/match.py      (8003) — 적합도 계산
#   - frontend/api/core.py       (8004) — User/Job/Resume/Roadmap API 13개
#     (원래 Spring Boot(backend/, 8080)였는데 Vercel 배포 때문에 FastAPI로 옮김 — Spring Boot는
#      코드만 남아 있고 기본으로는 안 띄운다. 되돌리려면 frontend/src/springApi.js의 API_BASE를
#      '/spring'으로 바꾸고 아래 Spring Boot 줄의 주석(#)을 풀면 된다.)
#   - frontend (vite)            (5173 기본) — 화면
#
# 사용법: 프로젝트 루트에서
#   .\dev-start.ps1
#   conda 가상환경을 쓰려면 먼저 켜고 실행: conda activate py310; .\dev-start.ps1
#   (또는 경로를 직접 지정: $env:FD_PYTHON = "C:\...\envs\py310\python.exe"; .\dev-start.ps1)
#
# Python은 이 창에서 한 번 찾은 절대 경로를 새 창에 넘긴다 — 새 창에서 "python"을 다시 찾으면 PowerShell
# 프로필의 conda 자동 실행이 base 환경을 켜서 다른 Python이 잡힐 수 있기 때문(2026-10-28).
#
# -Separate면 각 서버가 독립된 창에서 뜨니까, 끄고 싶은 서버만 그 창을 닫으면 된다.
# (.env에 GEMINI_API_KEY/SUPABASE_URL/SUPABASE_SERVICE_KEY가 미리 채워져 있어야 함 —
#  .env.example 참고. 패키지 안 깔려있으면 먼저 `pip install -r frontend/requirements.txt`)

param([switch]$Separate)

$root = $PSScriptRoot

$python = if ($env:FD_PYTHON) { $env:FD_PYTHON } else { (Get-Command python -ErrorAction SilentlyContinue).Source }
if (-not $python -or -not (Test-Path $python)) {
    Write-Host "Python을 찾지 못했어 — conda activate py310 으로 환경을 켜거나 `$env:FD_PYTHON 에 python.exe 경로를 넣어줘."
    exit 1
}
Write-Host "사용할 Python: $python"

if (-not $Separate) {
    # 창 하나 — 서버 목록을 바꾸면 dev_all.py의 SERVERS도 같이 바꿀 것
    & $python (Join-Path $root 'dev_all.py')
    exit $LASTEXITCODE
}

function Start-DevWindow($title, $workDir, $command) {
    Start-Process powershell -ArgumentList @(
        '-NoExit',
        '-Command',
        "`$host.ui.RawUI.WindowTitle = '$title'; cd '$workDir'; $command"
    )
}

Start-DevWindow "chat.py (8000)"      $root               "& '$python' frontend/api/chat.py"
Start-DevWindow "roadmap.py (8001)"   $root               "& '$python' frontend/api/roadmap.py"
Start-DevWindow "parse-pdf.py (8002)" $root               "& '$python' frontend/api/parse-pdf.py"
Start-DevWindow "match.py (8003)"     $root               "& '$python' frontend/api/match.py"
Start-DevWindow "core.py (8004)"      $root               "& '$python' frontend/api/core.py"
# spring-boot:run은 프로젝트 경로에 한글(캡스톤디자인_프로젝트)이 있으면 Java에 넘기는 클래스
# 경로가 깨져서 "기본 클래스 BackendApplication을 찾거나 로드할 수 없습니다"로 실패한다
# (2026-10 실제 발생). jar로 묶은 뒤 java -jar로 바로 실행하면 이 문제가 없다.
# Start-DevWindow "Spring Boot (8080)"  (Join-Path $root 'backend') ".\mvnw.cmd -q package -DskipTests; if (`$?) { java -jar target\backend-0.1.0.jar }"
Start-DevWindow "vite (frontend)"     (Join-Path $root 'frontend') "npm run dev"

Write-Host "6개 서버를 새 창 6개로 띄웠어 — 각 창을 닫으면 그 서버만 꺼져."
