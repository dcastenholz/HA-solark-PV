
import { defineConfig } from "vite";
import { fileURLToPath } from "node:url";
import { resolve } from "node:path";

const configDir = fileURLToPath(new URL(".", import.meta.url));

export default defineConfig({
  build: {
    lib: {
      entry: {
        "solark-panel": resolve(configDir, "src/solark-panel.ts"),
      },
      formats: ["es"],
      fileName: (_format, entryName) => `${entryName}.js`,
    },
    outDir: resolve(
      configDir,
      "../custom_components/solark/ui"
    ),
    emptyOutDir: true,
    sourcemap: true,
  },
});
