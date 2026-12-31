import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname } from 'node:path'
import { build } from 'esbuild'

const read = path => readFileSync(path, 'utf8')
const hash = bytes => createHash('sha256').update(bytes)
const output = '../src/bluedesk/ui/resources/overview.html'

// Installed directly from bilalgursen/liquid-glass. Keep local UI work outside this directory.
for (const line of read('liquid-glass.sha256').trim().split(/\r?\n/)) {
  const [digest, file] = line.split('  ')
  if (hash(readFileSync(file)).digest('hex') !== digest) throw Error(`Modified upstream file: ${file}`)
}

// Tailwind scans the app and the installed controls. esbuild handles the other CSS
// imports and embeds local images so WKWebView needs no access to the filesystem.
const { outputFiles } = await build({
  entryPoints: ['src/main.tsx'],
  write: false,
  outdir: 'out',
  bundle: true,
  minify: true,
  charset: 'utf8',
  target: 'es2022',
  define: { 'process.env.NODE_ENV': '"production"' },
  loader: { '.svg': 'dataurl', '.webp': 'dataurl', '.png': 'dataurl', '.jpg': 'dataurl' },
  plugins: [{
    name: 'tailwind',
    setup(builder) {
      builder.onLoad({ filter: /[\\/]base\.css$/ }, () => ({
        loader: 'css',
        contents: execFileSync(process.execPath, [
          'node_modules/@tailwindcss/cli/dist/index.mjs', '-i', 'src/base.css', '-o', '-', '-m'
        ])
      }))
    }
  }]
})
if (outputFiles.length !== 2) throw Error('Expected an offline script and stylesheet')
const js = outputFiles.find(file => file.path.endsWith('.js')).text
const css = outputFiles.find(file => file.path.endsWith('.css')).text
const scriptHash = hash(js).digest('base64')
const csp = `default-src 'none'; script-src 'sha256-${scriptHash}'; style-src 'unsafe-inline'; img-src data: blob:; base-uri 'none'; form-action 'none'`

const notices = [
  ['Liquid Glass UI', 'LICENSE.liquid-glass'],
  ['React, React DOM, Scheduler', 'node_modules/react/LICENSE'],
  ['UI SDK Core and React', 'node_modules/@ui-sdk/core/LICENSE'],
  ['Hugeicons React and Core Free Icons', 'node_modules/@hugeicons/react/LICENSE.md'],
  ['Tailwind CSS', 'node_modules/tailwindcss/LICENSE']
].map(([name, path]) => `${name}\n${read(path).trim()}`).join('\n\n')
  .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('\r\n', '\n')
const html = `<!doctype html>
<html lang="en"><head><meta charset="UTF-8">
<meta http-equiv="Content-Security-Policy" content="${csp}">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BlueDesk</title>
<style>${css}</style></head>
<body><div id="root"></div>
<template id="third-party-notices"><pre>${notices}</pre></template>
<script>${js}</script></body></html>
`

if (process.argv.includes('--verify')) {
  if (read(output).replaceAll('\r\n', '\n') !== html) throw Error('Rebuild the overview with npm run build')
  console.log('Verified upstream sources and offline bundle')
} else {
  mkdirSync(dirname(output), { recursive: true })
  writeFileSync(output, html)
  console.log(`Wrote ${output} (${Buffer.byteLength(html)} bytes)`)
}
