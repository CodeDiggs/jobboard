import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { "/agreement": "http://127.0.0.1:5000", "/terms": "http://127.0.0.1:5000", "/faq": "http://127.0.0.1:5000", "/privacy": "http://127.0.0.1:5000", "/api": "http://127.0.0.1:5000", "/boards": "http://127.0.0.1:5000", "/health": "http://127.0.0.1:5000" },
  },
});
