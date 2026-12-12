function snapshot(db) {
  return db.prepare('SELECT id,rev,body FROM current_corpus ORDER BY id').all();
}
module.exports = {snapshot};
