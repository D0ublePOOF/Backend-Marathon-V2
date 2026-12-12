function write(db, fn) {
  db.exec('BEGIN IMMEDIATE');
  try { const reply = fn(); db.exec('COMMIT'); return reply; }
  catch (error) { db.exec('ROLLBACK'); throw error; }
}
module.exports = { write };
