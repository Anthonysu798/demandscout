import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { resolve } from "node:path";

export default defineConfig({
  base: "./",
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": resolve(import.meta.dirname, "src") } },
  build: {
    rollupOptions: { input: { main: resolve(import.meta.dirname, "index.html"), film: resolve(import.meta.dirname, "film/index.html") } },
  },
  server: { port: 8800, host: "127.0.0.1" },
  preview: { host: "127.0.0.1" },
});
