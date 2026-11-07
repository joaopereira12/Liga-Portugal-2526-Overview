import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// base "./" para os assets carregarem a partir do caminho do componente no Streamlit
export default defineConfig({
  base: "./",
  plugins: [react()],
  build: { outDir: "dist", emptyOutDir: true },
});
