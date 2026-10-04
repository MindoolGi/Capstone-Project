import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    // 로컬 개발용: /api/* 요청을 로컬 Python 서버로 넘긴다. 배포(Vercel)에선 api/ 폴더
    // 안의 파일마다 자동으로 같은 도메인의 /api/* 함수가 되므로 이 프록시가 필요 없다.
    // 로컬에선 파일마다 별도 포트로 띄워야 해서(api/chat.py → 8000, api/roadmap.py → 8001,
    // api/parse-pdf.py → 8002, api/match.py → 8003) 경로별로 나눠서 프록시한다.
    proxy: {
      '/api/chat': 'http://127.0.0.1:8000',
      '/api/roadmap': 'http://127.0.0.1:8001',
      '/api/parse-pdf': 'http://127.0.0.1:8002',
      '/api/match': 'http://127.0.0.1:8003',
    },
  },
})
