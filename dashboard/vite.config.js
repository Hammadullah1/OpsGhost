import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The dashboard runs on :3000 and calls the FastAPI server on :8000.
// We proxy the API paths so the browser sees same-origin requests (no CORS surprises,
// and the public ngrok URL of the dashboard also exposes the API).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      "/events": "http://localhost:8000",
      "/status": "http://localhost:8000",
      "/inject-anomaly": "http://localhost:8000",
      "/clear": "http://localhost:8000",
      "/inventory": "http://localhost:8000",
      "/stats": "http://localhost:8000",
      "/onboard": "http://localhost:8000",
      "/validate-sheet": "http://localhost:8000",
      "/businesses": "http://localhost:8000",
    },
  },
});
