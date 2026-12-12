function record(db, id, rev, text, retired) {
  db.prepare('INSERT INTO doc VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET rev=excluded.rev,body=excluded.body,retired=excluded.retired')
    .run(id, rev, text, retired);
  db.prepare('INSERT INTO revision VALUES(?,?,?,?)').run(id, rev, text, retired);
}
module.exports = { record };
