const fs = require('node:fs');
const { tariffs } = require('../src/config/tariffs');
function totals(rows) {
  const table = new Map(tariffs().flatMap(t => [[t.route, t], [t.legacy, t]]));
  const result = {};
  for (const row of rows) {
    const rule = table.get(row.path);
    if (!rule || !row.sent) continue;
    const key = JSON.stringify([row.customer, rule.service]);
    result[key] = (result[key] || 0) + rule.weight;
  }
  return result;
}
if (require.main === module) console.log(JSON.stringify(totals(JSON.parse(fs.readFileSync(process.argv[2], 'utf8')))));
module.exports = { totals };
