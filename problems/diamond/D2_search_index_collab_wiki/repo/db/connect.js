const { DatabaseSync } = require('node:sqlite');
const fs = require('node:fs');
function connect(file) {
  const db = new DatabaseSync(file);
  const schema = fs.readdirSync('db/schema').sort()
    .map(name => fs.readFileSync('db/schema/' + name, 'utf8')).join('\n');
  const deadline = Date.now() + 2400;
  db.exec('PRAGMA busy_timeout=80');
  try {
    for (;;) {
      try {
        db.exec('PRAGMA journal_mode=WAL');
        db.exec('BEGIN IMMEDIATE');
        db.exec(schema);
        db.exec('COMMIT');
        break;
      } catch (err) {
        if (db.isTransaction) db.exec('ROLLBACK');
        if (![5, 6].includes(err.errcode & 255) || Date.now() >= deadline) throw err;
        Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 12);
      }
    }
    db.exec('PRAGMA busy_timeout=2500');
  } catch (err) {
    db.close();
    throw err;
  }
  return db;
}
module.exports = { connect };
