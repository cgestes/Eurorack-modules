// Put engine.js and kits.js into page.html, so the playable page is one offline file. --check only compares.
import { readFileSync, writeFileSync } from 'node:fs';
const at = f => new URL(f, import.meta.url), read = f => readFileSync(at(f), 'utf8'), out = '../../fonderie.html';
const part = f => read(f).split('\n').filter(l => !l.startsWith('if (typeof module')).join('\n').trimEnd();
const page = read('page.html').replace('/*ENGINE*/', () => part('engine.js')).replace('/*KITS*/', () => part('kits.js'));
if (!process.argv.includes('--check')) writeFileSync(at(out), page);
else if (read(out) !== page) { console.error('Run node percussion/prototypes/src/fonderie/build.mjs to refresh fonderie.html'); process.exit(1); }
console.log('Fonderie page, ' + Buffer.byteLength(page) + ' bytes');
