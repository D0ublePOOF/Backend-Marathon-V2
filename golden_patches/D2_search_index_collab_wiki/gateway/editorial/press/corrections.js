const v = require('../contract');
const { runs,copies } = require('./ranges');
const { readEdition } = require('./archive');

function extract(edition, edit) {
  v.object(edit);
  const chars = edition.marks.map(mark => mark.c);
  const [lo,hi] = v.interval(chars,edit.begin,edit.end,edit.unit);
  if (lo === hi) v.stop(422,'range');
  const was = v.string(edit.was), replacement = v.string(edit.replacement);
  if (was !== chars.slice(lo,hi).join('')) v.stop(409,'stale');
  const marks = edition.marks.slice(lo,hi), first = marks[0], last = marks.at(-1);
  if (!first.key || runs(marks).length !== 1) v.stop(409,'seam');
  const [doc,rev] = JSON.parse(first.key);
  return {doc,rev,begin:first.at,end:last.at+1,was,replacement};
}

function merge(edition, edits) {
  const ordered = edits.map(edit => extract(edition,edit)).sort(
    (a,b) => v.cmp(a.doc,b.doc) || a.rev-b.rev || a.begin-b.begin || a.end-b.end
  );
  if (ordered.length === 0) v.stop(422,'packet');
  const result = [];
  for (const next of ordered) {
    const old = result.at(-1);
    if (old && old.doc === next.doc && old.rev === next.rev && next.begin < old.end) {
      if (old.begin === next.begin && old.end === next.end && old.replacement === next.replacement) continue;
      v.stop(409,'overlap');
    }
    result.push(next);
  }
  return result;
}

function mirrors(edition,patch) {
  const {marks} = edition;
  const key = JSON.stringify([patch.doc,patch.rev]);
  const full = copies(marks,key,patch.begin,patch.end);
  const covered = new Set();
  for (const [lo,hi] of full) for (let i = lo; i < hi; i++) covered.add(i);
  for (let i = 0; i < marks.length; i++) {
    const m = marks[i];
    if (m.key === key && m.at >= patch.begin && m.at < patch.end && !covered.has(i)) {
      v.stop(409,'clipped');
    }
  }
  return full;
}

function preview(edition,patches,ticket) {
  const changes = [];
  const printed = patches.map(patch => {
    const copies = mirrors(edition,patch);
    for (const [lo,hi] of copies) changes.push({lo,hi,text:patch.replacement});
    return {...patch,copies};
  });
  changes.sort((a,b) => a.lo-b.lo);
  const chars = edition.marks.map(mark => mark.c);
  const parts = [];
  let current = 0;
  for (const change of changes) {
    parts.push(chars.slice(current,change.lo).join(''),change.text);
    current = change.hi;
  }
  parts.push(chars.slice(current).join(''));
  return {issue:edition.receipt.issue,ticket,body:parts.join(''),patches:printed};
}

function correct(db,issue,raw) {
  v.object(raw);
  const ticket = v.name(raw.ticket);
  const edition = readEdition(db,issue);
  const patches = merge(edition,v.array(raw.edits));
  const request = JSON.stringify(patches);
  const old = db.prepare('SELECT request,receipt FROM press_correction WHERE issue=? AND ticket=?')
    .get(issue,ticket);
  if (old) {
    if (old.request !== request) v.stop(409,'conflict');
    return [200,JSON.parse(old.receipt)];
  }
  const result = preview(edition,patches,ticket);
  db.prepare('INSERT INTO press_correction(issue,ticket,request,receipt) VALUES(?,?,?,?)')
    .run(issue,ticket,request,JSON.stringify(result));
  return [201,result];
}

function readCorrection(db,issue,ticket) {
  const row = db.prepare('SELECT receipt FROM press_correction WHERE issue=? AND ticket=?')
    .get(issue,ticket);
  if (!row) v.stop(404,'ticket');
  return JSON.parse(row.receipt);
}
module.exports = {correct,readCorrection};
