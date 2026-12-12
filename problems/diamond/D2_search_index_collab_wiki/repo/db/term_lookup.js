const query = `SELECT d.id,d.rev,d.body,t.start,t.stop
  FROM term t JOIN doc d ON t.doc=d.id WHERE d.retired=0 AND t.word=? ORDER BY d.id,t.start,t.stop`;

function matching(db, word) {
  return db.prepare(query).all(word);
}

module.exports = { matching };
