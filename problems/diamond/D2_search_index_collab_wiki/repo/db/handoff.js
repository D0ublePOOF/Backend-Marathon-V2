function getHandoff(db, ticket) {
  return db.prepare('SELECT ticket, doc, revision AS rev, dialect, state FROM index_handoff WHERE ticket=?').get(ticket);
}

function revision(db, doc, rev) {
  return db.prepare('SELECT body, retired FROM revision WHERE doc=? AND rev=?').get(doc, rev);
}

function reserveHandoff(db, ticket, doc, rev, dialect) {
  db.prepare('INSERT INTO index_handoff(ticket,doc,revision,dialect) VALUES(?,?,?,?)').run(ticket, doc, rev, dialect);
  return getHandoff(db, ticket);
}

function completeHandoff(db, ticket, state) {
  db.prepare("UPDATE index_handoff SET state=? WHERE ticket=? AND state='pending'").run(state, ticket);
  return getHandoff(db, ticket);
}

module.exports = { getHandoff, revision, reserveHandoff, completeHandoff };
