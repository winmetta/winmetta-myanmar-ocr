// Batch Unicode <-> Zawgyi <-> Win Innwa conversion with winmetta-platform's own converter
// (packages/myanmar-convert), so the benchmark converts text exactly as the web app does.
// Input on stdin: {"from": "unicode", "to": "zawgyi", "texts": ["...", ...]}
// Output on stdout: [{"text": "...", "notes": [...]}, ...]
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const platform = process.env.WINMETTA_PLATFORM;
if (!platform) throw new Error('WINMETTA_PLATFORM is not set');
const entry = path.join(platform, 'packages/myanmar-convert/src/index.ts');
const { convert } = await import(pathToFileURL(entry).href);

let input = '';
for await (const chunk of process.stdin) input += chunk;
const { from, to, texts } = JSON.parse(input);
const out = texts.map((t) => {
  const r = convert(t, from, to);
  return { text: r.text, notes: r.notes };
});
process.stdout.write(JSON.stringify(out));
