const { accounts, enrolled } = require('./accounts');
const { publication } = require('./publications');
const { units } = require('./quote');
const { row } = require('./report');

function catalog(tariffs, contractedCustomers) {
  const agreements = accounts(contractedCustomers);
  const records = new Map(tariffs.map(tariff => [tariff.service, publication(tariff)]));
  function weight(service, req, legacy, now) {
    return units(records.get(service), legacy, now, enrolled(agreements, req, legacy));
  }
  function directory(req, legacy, now) {
    return tariffs.map(tariff => row(tariff, records.get(tariff.service), weight(tariff.service, req, legacy, now), legacy, now));
  }
  return { weight, directory };
}
module.exports = { catalog };
