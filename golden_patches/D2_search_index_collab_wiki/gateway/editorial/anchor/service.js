const { toScalar, fromScalar } = require('../contract');
const { step } = require('./step');
const { coveringHit } = require('./currentHit');

function map(db, doc, req) {
  const { from, to, at, word = null, unit = 'scalar', bias = 'right' } = req;
  if (![from,to,at].every(Number.isSafeInteger) || from < 1 || to < from || at < 0 ||
      !['scalar','utf16','byte'].includes(unit) || !['left','right'].includes(bias) ||
      (word !== null && typeof word !== 'string')) return [422,{error:'packet'}];
  const revisions = db.prepare('SELECT rev,body,retired FROM revision WHERE doc=? AND rev BETWEEN ? AND ? ORDER BY rev')
    .all(doc,from,to);
  if (revisions.length !== to - from + 1) return [404,{error:'revision'}];
  const withdrawn = revisions.find(row => row.retired);
  if (withdrawn) return [409,{error:'retired',rev:withdrawn.rev}];
  let old = Array.from(revisions[0].body), pos = toScalar(old,at,unit), deleted = false;
  if (pos === null) return [422,{error:'range'}];
  const steps = [];
  for (const snapshot of revisions.slice(1)) {
    const current = Array.from(snapshot.body);
    const change = step(old,current,pos,bias);
    steps.push({rev:snapshot.rev,...change});
    pos = change.mapped;
    deleted ||= change.deleted;
    old = current;
  }
  const mapped = fromScalar(old,pos,unit);
  const hit = coveringHit(db,doc,to,old,pos,word);
  return [200,{doc,from,to,at,unit,bias,mapped,deleted,steps,hit}];
}
module.exports = { map };
