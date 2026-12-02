import react from "@vitejs/plugin-react"
import { defineConfig, loadEnv } from "vite"

export default defineConfig(({ mode }) => {
  const e = loadEnv(mode, process.cwd(), "")
  return {
    // served from /app/ on the main domain (see deploy/nginx.conf.example)
    base: "/app/",
    plugins: [react()],
    server: {
      host: "0.0.0.0",
      port: 5173,
      proxy: {
        "/api": {
          target: e.API_ORIGIN || "http://127.0.0.1:8080",
          changeOrigin: true,
        },
      },
    },
  }
})
