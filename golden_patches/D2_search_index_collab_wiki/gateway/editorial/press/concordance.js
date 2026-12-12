const { indexRecovery } = require('../../native');
const { copies } = require('./ranges');
const { stop,object,string,offsets,cmp } = require('../contract');

function lexicon(binary,source) {
  try {
    return indexRecovery(binary,source.body,source.rev,'byte');
  } catch {
    stop(503,'indexer');
  }
}

function wordKey(raw) {
  const word = string(raw);
  if (word.length === 0) stop(422,'packet');
  return word.replace(/[A-Z]/g, c => c.toLowerCase());
}

function indexProof(binary,edition,request) {
  object(request);
  const word = wordKey(request.word);
  const hits = [];
  const printedBytes = offsets(edition.marks.map(m=>m.c),'byte');
  for (const source of edition.library) {
    const chars = Array.from(source.body);
    const bounds = offsets(chars,'byte');
    const key = JSON.stringify([source.doc,source.rev]);
    for (const term of lexicon(binary,source)) {
      if (term.word !== word) continue;
      const first = bounds.indexOf(term.start);
      const last = bounds.indexOf(term.end);
      if (first < 0 || last <= first) stop(503,'indexer');
      const ranges = copies(edition.marks,key,first,last);
      if (ranges.length === 0) continue;
      hits.push({
        doc:source.doc,
        rev:source.rev,
        match:chars.slice(first,last).join(''),
        bytes:[term.start,term.end],
        printed:ranges.map(([lo,hi]) => [printedBytes[lo],printedBytes[hi]]),
      });
    }
  }
  hits.sort((a,b) => vFirst(a)-vFirst(b) || cmp(a.doc,b.doc) || a.rev-b.rev || a.bytes[0]-b.bytes[0]);
  return {issue:edition.receipt.issue,word,hits};
}

function vFirst(row) {
  return row.printed[0][0];
}
module.exports = {indexProof};
