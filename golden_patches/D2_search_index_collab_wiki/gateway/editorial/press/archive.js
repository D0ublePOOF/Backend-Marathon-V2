const { stop } = require('../contract');

function shelf(db,name) {
  const row = db.prepare("SELECT body FROM press_pilot WHERE kind='tape' AND id=?").get(name);
  if (!row) stop(404,'tape');
  return JSON.parse(row.body);
}

function register(db,packet) {
  const serialized = JSON.stringify(packet);
  const known = db.prepare("SELECT body FROM press_pilot WHERE kind='tape' AND id=?").get(packet.tape);
  if (known) {
    if (known.body !== serialized) stop(409,'conflict');
    return [200,packet];
  }
  db.prepare("INSERT INTO press_pilot(kind,id,body) VALUES('tape',?,?)").run(packet.tape,serialized);
  return [201,packet];
}

function witness(db, source) {
  if (source.tape === undefined) {
    const row = db.prepare('SELECT body,retired FROM revision WHERE doc=? AND rev=?')
      .get(source.doc,source.rev);
    if (!row) stop(404,'revision');
    return {body:row.body,retired:Boolean(row.retired)};
  }
  const result = shelf(db,source.tape).rows.find(row => row.doc === source.doc && row.rev === source.rev);
  if (!result) stop(404,'revision');
  return {body:result.body,retired:result.retired};
}

function sources(db,nodes) {
  const found = new Map();
  for (const node of nodes) {
    if (!node.source) continue;
    const src = node.source;
    const key = JSON.stringify([src.doc,src.rev]);
    const value = witness(db,src);
    const old = found.get(key);
    if (old && (old.body !== value.body || old.retired !== value.retired)) stop(409,'witness');
    found.set(key,{doc:src.doc,rev:src.rev,...value});
  }
  for (const value of found.values()) {
    if (value.retired) stop(409,'retired');
  }
  return found;
}

function readEdition(db,issue) {
  const row = db.prepare('SELECT data FROM press_edition WHERE issue=?').get(issue);
  if (!row) stop(404,'issue');
  return JSON.parse(row.data);
}

module.exports = {register,sources,readEdition};
