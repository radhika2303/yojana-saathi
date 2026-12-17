import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    host: true,           // needed in Codespaces so the port can be forwarded
    port: 5173,
    allowedHosts: true,   // dev server only: accept the Codespaces forwarded domain
    proxy: { "/api": "http://localhost:8000" },
  },
});