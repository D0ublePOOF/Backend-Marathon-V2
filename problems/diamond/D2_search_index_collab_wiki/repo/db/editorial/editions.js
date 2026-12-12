function editions(db, id, former, current) {
  const fetch = db.prepare('SELECT doc,rev,body,retired FROM revision WHERE doc=? AND rev=?');
  return [fetch.get(id, former), fetch.get(id, current)];
}
module.exports = {editions};
