const fs = require('node:fs');
const path = require('node:path');
const reportDir = path.join(__dirname, '../reporting');

function reports() {
  const names = fs.readdirSync(reportDir).filter(file => file.endsWith('.sql')).sort();
  return names.map(file => [path.basename(file, '.sql'), fs.readFileSync(path.join(reportDir, file), 'utf8')]);
}
module.exports = { reports };
