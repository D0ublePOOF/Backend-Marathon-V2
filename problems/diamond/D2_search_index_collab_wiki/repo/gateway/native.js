const { execFileSync } = require('node:child_process');
function indexBody(binary, text) {
  const out = execFileSync(binary, [], { input: text, encoding: 'utf8', timeout: 2200, windowsHide: true });
  return out.trim().split('\n').filter(Boolean).map(line => {
    const [hex, start, end] = line.split('\t');
    return { word: Buffer.from(hex, 'hex').toString('utf8'), start: Number(start), end: Number(end) };
  });
}
function indexRecovery(binary, text, revision, dialect) {
  const out = execFileSync(binary, ['--recovery', String(revision), dialect],
    { input: text, encoding: 'utf8', timeout: 2200, windowsHide: true });
  return out.trim().split('\n').slice(1).filter(Boolean).map(line => {
    const [hex, start, end] = line.split('\t');
    return { word: Buffer.from(hex, 'hex').toString('utf8'), start: Number(start), end: Number(end) };
  });
}
module.exports = { indexBody, indexRecovery };
