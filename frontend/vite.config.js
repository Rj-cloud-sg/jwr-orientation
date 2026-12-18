import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// In development the browser talks to Vite (port 5173). Vite forwards these
// paths to FastAPI (port 8000), so the frontend never hardcodes a backend URL.
const API = "http://127.0.0.1:8000";
const proxy = Object.fromEntries(
  ["/login", "/attempts", "/scenarios", "/modules", "/media", "/hr", "/me", "/health"].map((p) => [p, API])
);

export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy },
  test: {
    environment: "jsdom",
    setupFiles: "./src/setupTests.js",
    globals: true,
  },
});
