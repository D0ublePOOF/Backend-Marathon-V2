const {text, InputError} = require('../validation');
const {bankAmount} = require('../money/bankAmount');
const {rowsFrom} = require('../wire/bankRows');
const {canonical} = require('../wire/bankRevision');

function readIdentity(raw, legacy) {
  const fields = legacy ? ['sheet', 'tape'] : ['batch', 'upload'];
  return {batch: text(raw[fields[0]]), upload: text(raw[fields[1]])};
}

function packet(raw) {
  const legacy = raw.op === 'legacyBankStage';
  const identity = readIdentity(raw, legacy);
  if (raw.op === 'bankRead') return {...identity, op: 'bankRead'};
  if (raw.op === 'bankPublish') {
    return {...identity, op:'bankPublish', revision: canonical(raw.revision)};
  }
  if (raw.op !== 'bankStage' && !legacy) throw new InputError();
  return {...identity, op:'bankStage', rows:rowsFrom(raw, legacy, bankAmount)};
}
module.exports = {packet};
