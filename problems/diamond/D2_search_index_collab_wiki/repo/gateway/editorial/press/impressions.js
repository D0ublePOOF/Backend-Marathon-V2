const v = require('../contract');
const { write } = require('../../../db/commit');

function normalize(raw) {
  v.object(raw);
  const cards = v.array(raw.cards).map(card => {
    v.object(card);
    const lines = v.array(card.lines).map(line => {
      v.object(line);
      let source = null;
      if (line.source !== null) {
        v.object(line.source);
        source = {
          doc:v.name(line.source.doc), rev:v.whole(line.source.rev,1),
          byte:v.whole(line.source.byte),
        };
      }
      return {count:v.whole(line.count,1),source};
    });
    return {leaf:v.whole(card.leaf,1),body:v.string(card.body),lines};
  });
  cards.sort((a,b) => a.leaf-b.leaf);
  if (cards.some((card,i) => card.leaf !== i+1)) v.stop(422,'leaves');
  return {proof:v.name(raw.proof),cards};
}

function recover(cards) {
  const marks = [];
  for (const card of cards) {
    const chars = Array.from(card.body);
    let cursor = 0;
    for (const line of card.lines) {
      if (cursor + line.count > chars.length) v.stop(422,'coverage');
      let byte = line.source?.byte;
      for (let i = 0; i < line.count; i++) {
        const char = chars[cursor++];
        if (line.source === null) {
          marks.push({c:char,key:null,byte:null});
        } else {
          marks.push({c:char,key:JSON.stringify([line.source.doc,line.source.rev]),byte});
          byte += Buffer.byteLength(char);
        }
      }
    }
    if (cursor !== chars.length) v.stop(422,'coverage');
  }
  return marks;
}

function paperMarks(edition) {
  const bytes = new Map();
  for (const source of edition.library) {
    bytes.set(JSON.stringify([source.doc,source.rev]),v.offsets(Array.from(source.body),'byte'));
  }
  return edition.marks.map(mark => ({
    c:mark.c,key:mark.key,byte:mark.key === null ? null : bytes.get(mark.key)[mark.at],
  }));
}

function discrepancy(wanted,actual) {
  if (!wanted) return ['extra'];
  if (!actual) return ['missing'];
  const reasons = [];
  if (wanted.c !== actual.c) reasons.push('ink');
  if (wanted.key !== actual.key || wanted.byte !== actual.byte) reasons.push('origin');
  return reasons;
}

function inspect(edition,actual,proof) {
  const wanted = paperMarks(edition);
  const differences = [];
  for (let at = 0; at < Math.max(wanted.length,actual.length); at++) {
    const reasons = discrepancy(wanted[at],actual[at]);
    if (reasons.length === 0) continue;
    const prior = differences.at(-1);
    if (prior && prior.end === at && prior.reasons.join(',') === reasons.join(',')) {
      prior.end++;
    } else {
      differences.push({begin:at,end:at+1,reasons});
    }
  }
  return {
    issue:edition.receipt.issue,proof,
    expected:wanted.length,received:actual.length,
    state:differences.length ? 'differences':'verified',differences,
  };
}

function registerProof(db,edition,raw) {
  const issue = edition.receipt.issue;
  const packet = normalize(raw);
  const actual = recover(packet.cards);
  const identity = JSON.stringify(actual);
  const known = db.prepare(
    'SELECT evidence,receipt FROM press_impression WHERE issue=? AND proof=?'
  ).get(issue,packet.proof);
  if (known) {
    if (known.evidence !== identity) v.stop(409,'conflict');
    return [200,JSON.parse(known.receipt)];
  }
  const result = inspect(edition,actual,packet.proof);
  db.prepare('INSERT INTO press_impression(issue,proof,evidence,receipt) VALUES(?,?,?,?)')
    .run(issue,packet.proof,identity,JSON.stringify(result));
  return [201,result];
}
function attachImpressions(app,db,loadEdition) {
  app.post('/press/editions/:issue/impressions',(req,res,next) => {
    try {
      const [status,receipt] = write(db,() =>
        registerProof(db,loadEdition(db,req.params.issue),req.body));
      res.status(status).json(receipt);
    } catch (error) {
      if (error instanceof v.Refusal) return res.status(error.status).json({error:error.message});
      next(error);
    }
  });
}
module.exports = {attachImpressions};
