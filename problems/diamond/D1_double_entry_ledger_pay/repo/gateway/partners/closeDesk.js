const { InputError, text } = require('../validation');
const maxRevision = 9223372036854775807n;

function stamp(value) {
  if (typeof value !== 'string' || !/^\d{1,19}$/.test(value)) throw new InputError();
  const revision = BigInt(value);
  if (revision > maxRevision) throw new InputError();
  return revision.toString();
}

function packet(request) {
  if (request.op === 'legacyClose') {
    return { op: 'closingCommit', batch: text(request.sheet), revision: stamp(request.serial) };
  }
  const result = { op: request.op, batch: text(request.batch) };
  if (request.op === 'closingCommit') result.revision = stamp(request.revision);
  return result;
}

module.exports = { packet };
