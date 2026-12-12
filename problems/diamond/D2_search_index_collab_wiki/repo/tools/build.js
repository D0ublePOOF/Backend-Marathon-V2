const fs = require('node:fs');
const path = require('node:path');
const cp = require('node:child_process');
function build() {
  const out = path.resolve('build', process.platform === 'win32' ? 'folio.exe' : 'folio');
  const sources = fs.readdirSync('indexer').filter(n => n.endsWith('.rs'));
  if (!fs.existsSync(out) || sources.some(n => fs.statSync(path.join('indexer', n)).mtimeMs > fs.statSync(out).mtimeMs)) {
    fs.mkdirSync(path.dirname(out), { recursive: true });
    cp.execFileSync('rustc', ['--edition=2021', 'indexer/main.rs', '-o', out], { timeout: 13000, windowsHide: true });
  }
  return out;
}
if (require.main === module) build();
module.exports = { build };
