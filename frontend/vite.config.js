import { svelte } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [svelte()],
  // web/ disajikan FastAPI (StaticFiles di api/main.py) dan CDN Vercel.
  build: { outDir: '../web', emptyOutDir: true },
  server: { proxy: { '/api': 'http://localhost:8010' } },
});
