import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    // /api/* 요청을 로컬 챗봇 서버(chatbot.py, FastAPI)로 넘긴다 — 같은 출처로 보이게 해서 CORS 설정 불필요
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
