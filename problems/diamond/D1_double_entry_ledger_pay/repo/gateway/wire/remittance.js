const { InputError } = require('../validation');
const operations = new Set([
  'legacyRemitTape','remitMandate', 'remitArchive', 'remitApply', 'remitRead',
  'remitTrace', 'remitCompare','remitAdvice', 'legacyRemit',
]);

function paper(raw) {
  const hasBatch = raw.folio !== undefined && raw.folio !== null;
  const hasTape = raw.cassette !== undefined && raw.cassette !== null;
  if (hasBatch === hasTape || !Array.isArray(raw.lines)) throw new InputError();
  const routes = raw.lines.map(row => {
    if (!row || typeof row !== 'object') throw new InputError();
    return {payer:row.drawer, pool:row.tray};
  });
  return {
    op:'remitApply', roll:raw.sheet, plan:raw.contract, parent:raw.previous ?? null,
    source:hasBatch ? {batch:raw.folio} : {tape:raw.cassette},
    routes,
  };
}
function packet(raw) {
  if (raw.op === 'legacyRemitTape') return require('./cashTape').cashTape(raw);
  return raw.op === 'legacyRemit' ? paper(raw) : raw;
}
module.exports = {operations,packet};
