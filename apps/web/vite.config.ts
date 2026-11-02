import { cpSync, createReadStream, existsSync, readdirSync, statSync } from 'node:fs'
import { join, normalize, resolve, sep } from 'node:path'
import { fileURLToPath } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import type { Plugin } from 'vite'

/** Saída do ETL. O site a publica em `/dados/` sem copiar nada para dentro de `public/`. */
const CARDS_DIR = fileURLToPath(new URL('../../data/cards', import.meta.url))

/** Legislaturas com cartas geradas. Lista vazia = clone sem coleta: o site usa os mocks. */
function legislaturas(): number[] {
  if (!existsSync(CARDS_DIR)) return []
  return readdirSync(CARDS_DIR)
    .filter((d) => /^\d+$/.test(d) && existsSync(join(CARDS_DIR, d, 'index.json')))
    .map(Number)
    .sort((a, b) => a - b)
}

function cartasDoEtl(): Plugin[] {
  const define = () => ({ define: { __LEGISLATURAS__: JSON.stringify(legislaturas()) } })
  let outDir = ''
  return [
    {
      name: 'cartas-do-etl:dev',
      apply: 'serve',
      config: define,
      configureServer(server) {
        server.middlewares.use(`${server.config.base}dados`, (req, res) => {
          const caminho = normalize(join(CARDS_DIR, decodeURIComponent(new URL(req.url ?? '/', 'http://x').pathname)))
          // Sem isso, arquivo inexistente cairia no fallback da SPA e voltaria index.html com 200.
          if (!caminho.startsWith(CARDS_DIR + sep) || !existsSync(caminho) || !statSync(caminho).isFile()) {
            res.statusCode = 404
            res.end()
            return
          }
          res.setHeader('Content-Type', 'application/json; charset=utf-8')
          createReadStream(caminho).pipe(res)
        })
      },
    },
    {
      name: 'cartas-do-etl:build',
      apply: 'build',
      config: define,
      configResolved(config) {
        outDir = resolve(config.root, config.build.outDir)
      },
      writeBundle() {
        for (const leg of legislaturas()) {
          cpSync(join(CARDS_DIR, String(leg)), join(outDir, 'dados', String(leg)), { recursive: true })
        }
      },
    },
  ]
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss(), cartasDoEtl()],
})
