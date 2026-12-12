const v = require('../contract');

function joined(a,b) {
  if (a.key === null && b.key === null) return true;
  return a.key !== null && a.key === b.key && a.at + 1 === b.at;
}

function runs(marks, begin = 0, end = marks.length) {
  const rows = [];
  let start = begin;
  while (start < end) {
    let stop = start + 1;
    while (stop < end && joined(marks[stop-1],marks[stop])) stop++;
    rows.push([start,stop]);
    start = stop;
  }
  return rows;
}

function sourceMap(edition,raw) {
  v.object(raw);
  const {marks,library} = edition;
  const [lo,hi] = v.interval(marks.map(m=>m.c),raw.begin,raw.end,raw.unit);
  const byKey = new Map(library.map(doc => [JSON.stringify([doc.doc,doc.rev]),doc]));
  const bytes = new Map();
  const rows = runs(marks,lo,hi).map(([a,b]) => {
    const first = marks[a], last = marks[b-1];
    const row = {out:[a,b],source:null};
    if (first.key !== null) {
      const doc = byKey.get(first.key);
      if (!bytes.has(first.key)) bytes.set(first.key,v.offsets(Array.from(doc.body),'byte'));
      const offsets = bytes.get(first.key);
      row.source = {doc:doc.doc,rev:doc.rev,range:[first.at,last.at+1],
                    bytes:[offsets[first.at],offsets[last.at+1]]};
    }
    return row;
  });
  return {issue:edition.receipt.issue,rows};
}

function copies(marks,key,begin,end) {
  const ranges = [];
  for (const [lo,hi] of runs(marks)) {
    const first = marks[lo], last = marks[hi-1];
    if (first.key !== key || first.at > begin || last.at + 1 < end) continue;
    const start = lo + begin - first.at;
    ranges.push([start,start + end - begin]);
  }
  return ranges;
}

function where(edition,raw) {
  v.object(raw);
  const doc = v.name(raw.doc), rev = v.whole(raw.rev,1);
  const source = edition.library.find(row => row.doc === doc && row.rev === rev);
  if (!source) v.stop(404,'revision');
  const [lo,hi] = v.interval(Array.from(source.body),raw.begin,raw.end,raw.unit);
  if (lo === hi) v.stop(422,'range');
  const key = JSON.stringify([doc,rev]);
  return {issue:edition.receipt.issue,ranges:copies(edition.marks,key,lo,hi)};
}

module.exports = {runs,copies,sourceMap,where};
