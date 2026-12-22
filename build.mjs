// npm install && npm run build  ->  writes index.html and packs the pictures from ./webp into ./frames
import { build } from 'esbuild'; import { readFileSync as r, writeFileSync as w, readdirSync, existsSync, mkdirSync, rmSync } from 'node:fs';
// packs: opening frame first, then a rough pass over every sequence, then the frames in between
const b64 = (n) => r(`webp/${n}.webp`).toString('base64'), step = (n) => { const i = +n.slice(1); return i === 0 ? 0 : i % 8 === 0 ? 1 : i % 4 === 0 ? 2 : i % 2 === 0 ? 3 : 4; };
if (existsSync('webp')) { // no ./webp folder? then keep the packs that are already there
  const all = readdirSync('webp').filter(f => f.endsWith('.webp')).map(f => f.slice(0, -5)); mkdirSync('frames', { recursive: true }); for (const f of readdirSync('frames')) try { rmSync('frames/' + f) } catch {}
  for (const [k, list] of [['w', all.filter(n => n[0] !== 't')], ['t', all.filter(n => n[0] === 't')]]) { // first picture alone, then a rough pass over the film, then the frames in between
    list.sort((x, y) => step(x) - step(y) || (x < y ? -1 : 1)); const packs = []; let cur = [], size = 0;
    for (const n of list) { const d = b64(n); cur.push(`${n}:"${d}"`); size += d.length; if (size > (packs.length < 1 ? 1 : 6e5)) { packs.push(cur); cur = []; size = 0; } } if (cur.length) packs.push(cur);
    packs.forEach((p, i) => w(`frames/${k}${String(i).padStart(2, '0')}.js`, `__pack({${p.join(',')}})`)); }
}
const have = readdirSync('frames'), count = { w: have.filter(f => f[0] === 'w').length, t: have.filter(f => f[0] === 't').length };
const out = (await build({ entryPoints: ['src/main.js'], bundle: true, minify: true, format: 'iife', write: false, target: 'es2021', legalComments: 'none' })).outputFiles[0].text.replace('97531', JSON.stringify(count));
const css = `@font-face{font-family:"Hanken Grotesk Variable";font-weight:100 900;font-display:swap;src:url(data:font/woff2;base64,${r('node_modules/@fontsource-variable/hanken-grotesk/files/hanken-grotesk-latin-wght-normal.woff2').toString('base64')}) format("woff2")}@font-face{font-family:"Kalnia Variable";font-weight:100 700;font-display:swap;src:url(data:font/woff2;base64,${r('node_modules/@fontsource-variable/kalnia/files/kalnia-latin-wght-normal.woff2').toString('base64')}) format("woff2")}`;
const h = r('src/index.html', 'utf8').replace('/*FONTS*/', () => css).replace('/*BUNDLE*/', () => out.replace(/<\/script/g, '<\\/script')); w('index.html', h); console.log('index.html', (h.length/1024|0) + ' KB');
