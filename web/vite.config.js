import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

export default defineConfig({
  base: './', // GitHub Pages hutumia /<repo>/
  plugins: [react()],
  build: { outDir: '../dist', emptyOutDir: false },
});
