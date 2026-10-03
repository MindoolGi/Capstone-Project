import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    // 로컬 개발용: /api/* 요청을 로컬 챗봇 서버(api/chat.py)로 넘긴다. 배포(Vercel)에선
    // api/ 폴더가 그대로 같은 도메인의 /api/* 함수가 되므로 이 프록시가 필요 없다.
    proxy: {
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
