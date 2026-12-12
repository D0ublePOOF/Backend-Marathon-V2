function stamp(db, doc, rev, retired) {
  db.prepare('INSERT OR IGNORE INTO index_stamp VALUES(?,?,?)').run(doc, rev, retired);
}
function coverage(db, doc) {
  return db.prepare('SELECT d.rev, s.revision AS indexed, d.retired FROM doc d LEFT JOIN index_stamp s ON s.doc=d.id WHERE d.id=?').get(doc);
}
module.exports = { stamp, coverage };
