const fs = require('node:fs');
const path = require('node:path');
const directory = path.resolve(__dirname, '../../reference/rates');
function load(service, record) {
  return JSON.parse(fs.readFileSync(path.join(directory, service, record + '.json'), 'utf8'));
}
module.exports = { load };
