const { execFileSync } = require('node:child_process');
const { mkdirSync } = require('node:fs');
const path = require('node:path');
let cached;
function compile() {
  if (cached) return cached;
  const dest = path.resolve('build');
  mkdirSync(dest, { recursive: true });
  const bin = path.join(dest, process.platform === 'win32' ? 'traffic.exe' : 'traffic');
  execFileSync('rustc', ['--edition=2021', 'core/main.rs', '-o', bin], { timeout: 14000, windowsHide: true });
  cached = bin;
  return bin;
}
module.exports = { compile };
