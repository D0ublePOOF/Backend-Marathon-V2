const {text} = require('../validation');
const {canonical} = require('./bankRevision');
const {InputError} = require('../validation');

function certificate(raw) {
  const batch = text(raw.batch);
  if (raw.op === 'closingCertificate') return {op:raw.op, batch};
  const stamp = text(raw.seal, 64);
  if (!/^[0-9a-f]{64}$/.test(stamp)) throw new InputError();
  return {op:'verifyCertificate', batch, revision:canonical(raw.revision), seal:stamp};
}
module.exports = {certificate};
