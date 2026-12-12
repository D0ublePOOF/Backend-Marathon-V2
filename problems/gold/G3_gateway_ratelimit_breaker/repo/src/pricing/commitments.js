const { positiveUnits } = require('./amount');
function commitment(record, service) {
  if (record.service !== service || typeof record.standard !== 'number') throw new Error(`invalid commitment for ${service}`);
  return Object.freeze({ standard: positiveUnits(record.standard, service),
    negotiated: positiveUnits(record.negotiated, service) });
}
module.exports = { commitment };
