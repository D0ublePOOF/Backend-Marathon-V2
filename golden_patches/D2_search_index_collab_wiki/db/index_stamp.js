const stampStatement = `
  INSERT INTO index_stamp(doc, revision, retired) VALUES(?,?,?)
    ON CONFLICT(doc) DO UPDATE SET revision=excluded.revision, retired=excluded.retired
    WHERE index_stamp.revision <= excluded.revision`;

function stamp(db, doc, revision, retired) {
  const result = db.prepare(stampStatement).run(doc, revision, retired);
  if (result.changes !== 1) throw new Error('Cannot publish an older concordance');
}

function coverage(db, doc) {
  return db.prepare(`
    SELECT d.rev, s.revision AS indexed, d.retired
    FROM doc d LEFT JOIN index_stamp s ON s.doc=d.id
    WHERE d.id=?`).get(doc);
}

module.exports = { stamp, coverage };
