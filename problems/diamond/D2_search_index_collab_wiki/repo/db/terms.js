function replaceTerms(db, doc, rows) {
  if (!rows.length) db.prepare('DELETE FROM term WHERE doc=?').run(doc);
  const insert = db.prepare('INSERT OR IGNORE INTO term(doc,word,start,stop) VALUES(?,?,?,?)');
  for (const row of rows) insert.run(doc, row.word, row.start, row.end);
}
module.exports = { replaceTerms };
