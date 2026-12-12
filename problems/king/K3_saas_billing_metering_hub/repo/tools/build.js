const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
function build() {
  const bin = path.resolve('build', process.platform === 'win32' ? 'register.exe' : 'register');
  const sources = ['native/register.cpp', 'native/tariff.cpp', 'native/review.cpp', 'native/seal.cpp', 'native/seal.hpp', 'native/verify-calendar.cpp', 'native/verify-calendar.hpp', 'native/tariff.hpp', 'native/review.hpp'];
  if (!fs.existsSync(bin) || sources.some(p => fs.statSync(p).mtimeMs > fs.statSync(bin).mtimeMs)) {
    fs.mkdirSync(path.dirname(bin), {recursive: true});
    execFileSync('g++', ['-std=c++17', '-O0', '-Inative/vendor', ...sources.filter(file => file.endsWith('.cpp')), '-o', bin], { timeout: 14000, windowsHide: true });
  }
  return bin;
}
if (require.main === module) build();
module.exports = { build };
