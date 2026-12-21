import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// En développement, le site parle au serveur local d'inspection (defects-web).
export default defineConfig({
  plugins: [react()],
  server: { host: "127.0.0.1", port: 5173, proxy: { "/api": "http://127.0.0.1:8765" } },
  build: { outDir: "dist", sourcemap: false },
  test: { environment: "node", include: ["src/**/*.test.ts"] },
});
