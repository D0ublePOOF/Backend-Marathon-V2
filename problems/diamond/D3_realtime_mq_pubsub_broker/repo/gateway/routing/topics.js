const {text, InputError} = require('../validation');
function segments(raw, wildcards) {
  const parts = text(raw).split('.');
  for (const [index, label] of parts.entries()) {
    if (wildcards && label === '*') continue;
    if (wildcards && label === '#' && index === parts.length - 1) continue;
    if (!/^[A-Za-z0-9_-]+$/.test(label)) throw new InputError();
  }
  return raw;
}
module.exports = {segments};
