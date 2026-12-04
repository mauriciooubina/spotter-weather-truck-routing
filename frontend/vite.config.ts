import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import react from '@vitejs/plugin-react'
import { defineConfig, type Plugin } from 'vite'

const require = createRequire(import.meta.url)

/**
 * MapLibre resolves its web worker as a sibling file of the main bundle
 * (new URL('maplibre-gl-worker.mjs', import.meta.url)). Bundling moves the main
 * code into assets/index-*.js, so emit the worker (and its shared chunk) next to it.
 */
function maplibreWorker(): Plugin {
  return {
    name: 'maplibre-worker',
    apply: 'build',
    generateBundle() {
      for (const file of ['maplibre-gl-worker.mjs', 'maplibre-gl-shared.mjs']) {
        const source = readFileSync(require.resolve(`maplibre-gl/dist/${file}`))
        this.emitFile({ type: 'asset', fileName: `assets/${file}`, source })
      }
    },
  }
}

export default defineConfig({
  plugins: [react(), maplibreWorker()],
  // In dev the worker is also loaded by relative URL, so skip pre-bundling MapLibre.
  optimizeDeps: { exclude: ['maplibre-gl'] },
  // In dev, /api is proxied to Django so no CORS or env setup is needed.
  server: { proxy: { '/api': 'http://localhost:8000' } },
})
