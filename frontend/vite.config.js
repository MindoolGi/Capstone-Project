import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    // 로컬 개발용: /api/* 요청을 로컬 Python 서버로 넘긴다. 배포(Vercel)에선 api/ 폴더
    // 안의 파일마다 자동으로 같은 도메인의 /api/* 함수가 되므로 이 프록시가 필요 없다.
    // 로컬에선 파일마다 별도 포트로 띄워야 해서(api/chat.py → 8000, api/roadmap.py → 8001,
    // api/parse-pdf.py → 8002, api/match.py → 8003, api/core.py → 8004) 경로별로 나눠서 프록시한다.
    proxy: {
      '/api/chat': 'http://127.0.0.1:8000',
      '/api/roadmap': 'http://127.0.0.1:8001',
      '/api/parse-pdf': 'http://127.0.0.1:8002',
      '/api/match': 'http://127.0.0.1:8003',
      // 일반 API 13개(User/Job/Resume/Roadmap) — Spring Boot에서 옮겨온 FastAPI(core.py).
      '/api/core': 'http://127.0.0.1:8004',
      // Spring Boot(backend/, 8080) — 지금은 core.py로 대체돼서 안 쓰지만, src/springApi.js의
      // API_BASE를 '/spring'으로 바꾸면 다시 쓸 수 있게 남겨둔다. /spring 접두사로 보내고,
      // 넘길 때 떼어내서 Spring Boot 원래 경로(/user/me 등)로 맞춘다 — src/springApi.js 참고.
      '/spring': {
        target: 'http://127.0.0.1:8080',
        rewrite: (path) => path.replace(/^\/spring/, ''),
      },
    },
  },
})
