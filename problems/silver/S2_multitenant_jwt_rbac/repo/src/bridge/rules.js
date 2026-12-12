const { execFile } = require('node:child_process');
function evaluate(config, packet) {
  return new Promise((resolve, reject) => {
    const proc = execFile(config.python, ['-X', 'utf8', config.worker], { encoding: 'utf8', timeout: 2400, windowsHide: true },
      (err, out) => {
        if (err) return reject(err);
        try { resolve(JSON.parse(out)); } catch (e) { reject(e); }
      });
    proc.stdin.on('error', reject);
    proc.stdin.end(JSON.stringify(packet));
  });
}
module.exports = { evaluate };
