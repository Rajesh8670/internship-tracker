import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { defineConfig } from "vite";

const localInternshipsPath = fileURLToPath(new URL("../internships.json", import.meta.url));

function localInternshipsFallback() {
  return {
    name: "local-internships-fallback",
    configureServer(server) {
      server.middlewares.use("/internships.json", async (_request, response, next) => {
        try {
          const data = await readFile(localInternshipsPath, "utf8");
          response.setHeader("Content-Type", "application/json; charset=utf-8");
          response.end(data);
        } catch (error) {
          next(error);
        }
      });
    },
    async generateBundle() {
      const data = await readFile(localInternshipsPath, "utf8");
      this.emitFile({
        type: "asset",
        fileName: "internships.json",
        source: data,
      });
    },
  };
}

export default defineConfig({
  plugins: [react(), tailwindcss(), localInternshipsFallback()],
});
