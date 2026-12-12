const { coveringHit } = require('./currentHit');

function map(db, doc, req) {
  const { from=1, to=from, at=0, unit='scalar', bias='right', word=null } = req;
  const first = db.prepare('SELECT * FROM revision WHERE doc=? AND rev=?').get(doc,Number(from)||0);
  const last = db.prepare('SELECT * FROM doc WHERE id=?').get(doc);
  if (!first || !last) return [200,{doc,from,to,at,unit,bias,mapped:at,deleted:false,steps:[],hit:null}];
  const { step } = require('./step');
  const mapped = step(first.body,last.body,Number(at)).mapped;
  const hit = coveringHit(db,doc,to,Array.from(last.body),mapped,word);
  return [200,{doc,from,to,at,unit,bias,mapped,deleted:false,steps:[],hit}];
}
module.exports = { map };
