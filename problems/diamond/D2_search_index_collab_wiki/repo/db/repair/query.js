const { readFileSync } = require('node:fs');
const path = require('node:path');

const names = ['batch', 'insert_batch', 'insert_item', 'summary', 'page', 'item', 'candidates', 'lease', 'finish'];
const sql = Object.fromEntries(names.map(name => [name, readFileSync(path.join(__dirname, 'sql', name + '.sql'), 'utf8')]));

function statement(db, name) {
  const command = db.prepare(sql[name]);
  command.setAllowUnknownNamedParameters(true);
  return command;
}

module.exports = { statement };
