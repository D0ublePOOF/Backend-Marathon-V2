const { stop,interval } = require('../contract');
const { sources } = require('./archive');
const { cut } = require('./select');
const { runs } = require('./ranges');

function render(db,packet) {
  const library = sources(db,packet.nodes);
  const byId = new Map(packet.nodes.map(node => [node.id,node]));
  const cached = new Map(), active = new Set();

  function assemble(id) {
    if (cached.has(id)) return cached.get(id);
    if (active.has(id)) stop(409,'cycle');
    const node = byId.get(id);
    if (!node) stop(404,'part');
    active.add(id);
    let marks;
    switch (node.type) {
      case 'ink':
        marks = Array.from(node.text,c=>({c,key:null,at:null}));
        break;
      case 'cut':
      case 'quote':
        marks = cut(node,library);
        break;
      case 'join':
        marks = [];
        for (const part of node.parts) {
          const source = assemble(part.use);
          const [lo,hi] = interval(source.map(m=>m.c),part.begin,part.end,part.unit,true);
          for (const mark of source.slice(lo,hi)) marks.push(mark);
        }
        break;
    }
    active.delete(id);
    cached.set(id,marks);
    return marks;
  }
  for (const id of byId.keys()) assemble(id);
  const marks = assemble(packet.root);
  const body = marks.map(m=>m.c).join('');
  const receipt = {
    issue:packet.issue, root:packet.root, body,
    scalars:marks.length, bytes:Buffer.byteLength(body), runs:runs(marks).length,
  };
  return {receipt,library:Array.from(library.values()),marks};
}

function deposit(db,packet) {
  const request = JSON.stringify(packet);
  const old = db.prepare('SELECT request,data FROM press_edition WHERE issue=?').get(packet.issue);
  if (old) {
    if (old.request !== request) stop(409,'conflict');
    return [200,JSON.parse(old.data).receipt];
  }
  const data = render(db,packet);
  db.prepare('INSERT INTO press_edition(issue,request,data) VALUES(?,?,?)')
    .run(packet.issue,request,JSON.stringify(data));
  return [201,data.receipt];
}
module.exports = {deposit};
