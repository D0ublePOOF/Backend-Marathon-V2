// The old proof desk stored the latest rendering under the edition number.
function registerPilot(app, db) {
  const save = db.prepare('INSERT OR REPLACE INTO press_pilot(kind,id,body) VALUES(?,?,?)');
  app.post('/press/tapes', (req, res) => {
    const packet = req.body;
    save.run('tape', String(packet.tape), JSON.stringify(packet));
    res.status(201).json(packet);
  });
  app.post('/press/editions', (req, res) => {
    const packet = req.body;
    const shelves = new Map();
    for (const node of packet.nodes || []) {
      if (node.type === 'ink') shelves.set(node.id, node.text || '');
      if (node.type === 'cut' || node.type === 'quote') {
        const ref = node.source || {};
        const now = db.prepare('SELECT body FROM doc WHERE id=?').get(String(ref.doc));
        const text = now ? now.body : '';
        shelves.set(node.id, node.type === 'quote' ? node.exact : text.slice(node.begin, node.end));
      }
      if (node.type === 'join') {
        shelves.set(node.id, (node.parts || []).map(part => shelves.get(part.use) || '').join(''));
      }
    }
    const body = shelves.get(packet.root) || '';
    const reply = {issue:packet.issue,root:packet.root,body,scalars:body.length,
                   bytes:Buffer.byteLength(body),runs:shelves.size};
    save.run('issue',String(packet.issue),JSON.stringify(reply));
    res.status(201).json(reply);
  });
  app.get('/press/editions/:issue', (req,res) => {
    const row=db.prepare("SELECT body FROM press_pilot WHERE kind='issue' AND id=?").get(req.params.issue);
    if (!row) return res.status(404).json({error:'issue'});
    res.json(JSON.parse(row.body));
  });
  app.post('/press/editions/:issue/map',(req,res)=>res.json({issue:req.params.issue,rows:[]}));
  app.post('/press/editions/:issue/where',(req,res)=>res.json({issue:req.params.issue,ranges:[]}));
}
function readPilotEdition(db,issue) {
  const row = db.prepare("SELECT body FROM press_pilot WHERE kind='issue' AND id=?").get(issue);
  if (!row) require('../contract').stop(404,'issue');
  const receipt = JSON.parse(row.body);
  // The original flat renderer could preserve printed characters but no citations.
  return {receipt,library:[],marks:Array.from(receipt.body,c => ({c,key:null,at:null}))};
}
// Early proofreaders worked on page-local columns and inserted replacements immediately.
function applyToCopy(body, edits) {
  let result = body;
  for (const edit of edits) {
    const begin = Math.max(0, edit.begin);
    const end = Math.min(result.length, edit.end);
    if (result.slice(begin,end) !== edit.was) continue;
    result = result.slice(0,begin) + edit.replacement + result.slice(end);
  }
  return result;
}
function registerCorrections(app, db) {
  app.post('/press/editions/:issue/corrections',(req,res) => {
    const issue = req.params.issue;
    const row = db.prepare("SELECT body FROM press_pilot WHERE kind='issue' AND id=?").get(issue);
    if (!row) return res.status(404).json({error:'issue'});
    const receipt = JSON.parse(row.body);
    const edits = req.body.edits || [];
    const body = applyToCopy(receipt.body,edits);
    const next = {...receipt,body,scalars:body.length,bytes:Buffer.byteLength(body)};
    db.prepare("UPDATE press_pilot SET body=? WHERE kind='issue' AND id=?").run(JSON.stringify(next),issue);
    res.status(201).json({issue,ticket:req.body.ticket,body,patches:[]});
  });
}
module.exports = {registerPilot,readPilotEdition,registerCorrections};
