const fs = require('node:fs');
const path = require('node:path');

function schemaFiles() {
  const directory = path.join(__dirname, 'schema');
  return [path.join(__dirname, 'schema.sql'), ...fs.readdirSync(directory)
    .filter(name => /^[0-9]+-[a-z-]+\.sql$/.test(name))
    .sort()
    .map(name => path.join(directory, name))];
}

function install(db) {
  for (const filename of schemaFiles()) db.exec(fs.readFileSync(filename, 'utf8'));
}

module.exports = { install };
