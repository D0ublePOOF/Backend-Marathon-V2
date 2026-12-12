const fs = require('node:fs');
const path = require('node:path');
function tariffs(dir = path.resolve(__dirname, '../../tariffs')) {
  return fs.readdirSync(dir).filter(name => name.endsWith('.json')).sort()
    .map(name => JSON.parse(fs.readFileSync(path.join(dir, name), 'utf8')));
}
module.exports = { tariffs };
