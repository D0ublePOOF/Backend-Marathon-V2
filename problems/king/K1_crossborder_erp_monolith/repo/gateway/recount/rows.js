const {lineMapping} = require('./aliases');
const {translate} = require('./fields');
const {code} = require('./references');
const {units} = require('./units');
function decodeRows(values, version) {
  if (!Array.isArray(values) || values.length > 512) throw new Error('invalid recount manifest');
  const names = new Set();
  return values.map(value => {
    const row = translate(value,lineMapping(version));
    const warehouse = code(row.warehouse);
    if (names.has(warehouse)) throw new Error('repeated warehouse');
    names.add(warehouse);
    return {warehouse,units:units(row.units)};
  });
}
module.exports = {decodeRows};
