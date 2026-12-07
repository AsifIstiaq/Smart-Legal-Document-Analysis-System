import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Dev server proxies /api (and the legacy endpoints) to Flask, so no CORS setup is needed during development.
export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      "/api": {
        target: process.env.VITE_PROXY_TARGET || "http://127.0.0.1:5001",
        changeOrigin: true,
      },
    },
  },
  preview: {
    port: 5173,
    proxy: {
      "/api": {
        target: process.env.VITE_PROXY_TARGET || "http://127.0.0.1:5001",
        changeOrigin: true,
      },
    },
  },
});
