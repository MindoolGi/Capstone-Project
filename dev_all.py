"""로컬 개발 서버 6개를 창 하나에서 같이 띄운다(2026-11-08, 사용자 "명령어 창 여러 개를 하나로").

dev-start.ps1이 기본으로 이걸 실행한다. 각 서버 출력 줄 앞에 [chat]·[core]처럼 이름을 붙여 한 창에 섞어 보여 주고,
Ctrl+C 한 번이면 전부 끈다. 서버 하나가 죽으면 그 사실만 알리고 나머지는 계속 돈다.

    python dev_all.py            (보통은 .\\dev-start.ps1 로 실행)
    python dev_all.py chat core  (이름을 주면 그것만)
"""

import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable  # dev-start.ps1이 찾은(또는 지금 켠 conda 환경의) Python 그대로
NPM = shutil.which("npm.cmd") or shutil.which("npm") or "npm"

# 이름, 포트(표시용), 명령, 작업 폴더 — 포트는 frontend/vite.config.js의 프록시와 같아야 한다
SERVERS = [
    ("chat", 8000, [PY, "frontend/api/chat.py"], ROOT),
    ("roadmap", 8001, [PY, "frontend/api/roadmap.py"], ROOT),
    ("pdf", 8002, [PY, "frontend/api/parse-pdf.py"], ROOT),
    ("match", 8003, [PY, "frontend/api/match.py"], ROOT),
    ("core", 8004, [PY, "frontend/api/core.py"], ROOT),
    ("vite", 5173, [NPM, "run", "dev"], ROOT / "frontend"),
]
COLORS = ["36", "35", "33", "32", "34", "96"]  # 서버마다 이름표 색
WIDTH = max(len(s[0]) for s in SERVERS)

_print_lock = threading.Lock()


def say(name, color, line):
    with _print_lock:
        sys.stdout.write(f"\x1b[{color}m[{name:<{WIDTH}}]\x1b[0m {line}\n")
        sys.stdout.flush()


def pump(name, color, proc):
    for raw in iter(proc.stdout.readline, b""):
        say(name, color, raw.decode("utf-8", errors="replace").rstrip())
    say(name, color, f"\x1b[31m꺼짐 (종료 코드 {proc.wait()})\x1b[0m")


def stop(proc):
    if proc.poll() is not None:
        return
    if os.name == "nt":  # npm은 cmd → node로 한 번 더 띄워서 자식까지 같이 끈다
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        proc.terminate()


def main():
    if os.name == "nt":
        os.system("")  # Windows 콘솔에서 색 코드(ANSI) 켜기
        for stream in (sys.stdout, sys.stderr):
            stream.reconfigure(encoding="utf-8")
    wanted = set(sys.argv[1:])
    env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8", "FORCE_COLOR": "1"}

    procs = []
    for (name, port, cmd, cwd), color in zip(SERVERS, COLORS):
        if wanted and name not in wanted:
            continue
        say(name, color, f"시작 — {' '.join(Path(c).name if i == 0 else c for i, c in enumerate(cmd))} (포트 {port})")
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        threading.Thread(target=pump, args=(name, color, proc), daemon=True).start()
        procs.append(proc)

    print(f"\n서버 {len(procs)}개 실행 중 — 화면은 http://localhost:5173 · 전부 끄려면 Ctrl+C\n", flush=True)
    try:
        while any(p.poll() is None for p in procs):
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\n끄는 중...", flush=True)
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN)  # 끄는 도중 Ctrl+C를 또 눌러도 정리는 끝까지
        for p in procs:
            stop(p)
        print("전부 껐어요.", flush=True)


if __name__ == "__main__":
    main()
