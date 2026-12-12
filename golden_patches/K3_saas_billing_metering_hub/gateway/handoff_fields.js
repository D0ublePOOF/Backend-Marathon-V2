const aliases = require('../imports/handoff-aliases.json');

function mapped(source,key,alias) {
  if (Object.hasOwn(source,alias) && Object.hasOwn(source,key) && source[alias] !== source[key]) {
    throw new TypeError('conflicting handoff field');
  }
  return Object.hasOwn(source,alias) ? source[alias] : source[key];
}
function required(value) {
  if (typeof value !== 'string' || !value.length || Buffer.byteLength(value,'utf8') > 512) {
    throw new TypeError('handoff text');
  }
  return value;
}
function translate(version, op, source) {
  if (!Object.hasOwn(aliases,version) || !source || typeof source !== 'object' || Array.isArray(source)) {
    throw new TypeError('handoff version');
  }
  const sheet = aliases[version];
  const output = {tenant:required(mapped(source,'tenant',sheet.tenant)),manifest:required(mapped(source,'manifest',sheet.manifest))};
  if (op === 'export') return output;
  output.schedule = required(mapped(source,'schedule',sheet.schedule));
  output.revision = required(mapped(source,'revision',sheet.revision));
  if (!/^[1-9][0-9]{0,18}$/.test(output.revision) || BigInt(output.revision) > 9223372036854775807n) {
    throw new TypeError('handoff revision');
  }
  const lines = mapped(source,'items',sheet.items);
  if (!Array.isArray(lines) || !lines.length || lines.length > 24) throw new TypeError('handoff lines');
  const periods = new Set();
  const seals = new Set();
  output.items = lines.map(line => {
    if (!line || typeof line !== 'object' || Array.isArray(line)) throw new TypeError('handoff line');
    const period = required(mapped(line,'period',sheet.period));
    const seal = required(mapped(line,'seal',sheet.seal));
    if (!/^[0-9]{4}-(0[1-9]|1[0-2])$/.test(period) || period.startsWith('0000') || periods.has(period) || seals.has(seal)) {
      throw new TypeError('handoff period or repeated document');
    }
    periods.add(period);
    seals.add(seal);
    return {period,seal};
  });
  return output;
}
module.exports = {translate};
