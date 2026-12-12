const { index, plan } = require('../batch/catalog');
const { legacyRows, currentRows } = require('../batch/inputs');

function tariffDesk(tariffs, rates) {
  const catalog = index(tariffs);
  function rowsFor(body, legacy) {
    const items = legacy ? legacyRows(body) : currentRows(body);
    return plan(items, catalog, legacy);
  }
  function priced(rows, req, legacy, at) {
    return rows.map(row => ({...row, weight:rates.weight(row.service, req, legacy, at)}));
  }
  return {rowsFor, priced};
}
module.exports = { tariffDesk };
