const {closeoutAliases, lineAliases} = require('./closeout/aliases');
const {normalizeFields} = require('./closeout/fields');
const {normalizeRate} = require('./closeout/rates');
const {reference} = require('./closeout/refs');

function closeout(version, action, raw) {
  if (!action.startsWith('closeout-')) return raw;
  const body = normalizeFields(raw, closeoutAliases(version));
  body.closeout = reference(body.closeout);
  if (action === 'closeout-commit') {
    if (!Number.isSafeInteger(body.revision) || body.revision < 0) throw new Error('invalid closeout revision');
    if (!Array.isArray(body.dispatches) || body.dispatches.length < 1 || body.dispatches.length > 100) {
      throw new Error('invalid closeout rows');
    }
    body.dispatches = body.dispatches.map(item => {
      const row = normalizeFields(item, lineAliases(version));
      return {return_ref:reference(row.return_ref), destination:reference(row.destination), rate:normalizeRate(row.rate)};
    });
  }
  body.wire_version = version;
  return body;
}
module.exports = {closeout};
