import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

const apiTarget = process.env.YBOOKS_API_ORIGIN ?? ["http:", "", "[::1]", "8000"].join("/");

export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { "/api": { target: apiTarget, changeOrigin: true } } },
  preview: { port: 4173, proxy: { "/api": { target: apiTarget, changeOrigin: true } } },
  test: { environment: "node", include: ["src/**/*.test.ts"] },
});
