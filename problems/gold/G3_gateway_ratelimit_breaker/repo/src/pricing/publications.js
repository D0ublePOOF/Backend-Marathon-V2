const { load } = require('./files');
const { commitment } = require('./commitments');
const { offices } = require('./offices');
const { window } = require('./windows');

function publication(tariff) {
  const service = tariff.service;
  const rates = commitment(load(service, 'commitment'), service);
  if (rates.standard !== tariff.weight) throw new Error(`published base tariff differs for ${service}`);
  return Object.freeze({ ...rates, ...window(load(service, 'window'), service),
    ...offices(load(service, 'office'), service) });
}
module.exports = { publication };
