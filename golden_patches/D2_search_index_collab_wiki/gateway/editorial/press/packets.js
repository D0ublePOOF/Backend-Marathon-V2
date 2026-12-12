const v = require('../contract');

function ref(raw) {
  v.object(raw);
  const result = {doc:v.name(raw.doc),rev:v.whole(raw.rev,1)};
  if (raw.tape !== undefined) result.tape = v.name(raw.tape);
  return result;
}

function tape(raw) {
  v.object(raw);
  const seen = new Set();
  const rows = v.array(raw.rows).map(row => {
    v.object(row);
    const doc = v.name(row.doc), rev = v.whole(row.rev,1);
    const key = JSON.stringify([doc,rev]);
    if (seen.has(key) || typeof row.retired !== 'boolean') v.stop(422,'packet');
    seen.add(key);
    return {doc,rev,body:v.string(row.body),retired:row.retired};
  });
  rows.sort((a,b) => v.cmp(a.doc,b.doc) || a.rev-b.rev);
  return {tape:v.name(raw.tape),rows};
}

function part(raw) {
  v.object(raw);
  const result = {use:v.name(raw.use),unit:v.unit(raw.unit)};
  for (const key of ['begin','end']) {
    if (raw[key] !== undefined) result[key] = v.whole(raw[key]);
  }
  return result;
}

function node(raw) {
  v.object(raw);
  const header = {id:v.name(raw.id),type:raw.type};
  switch (raw.type) {
    case 'ink': return {...header,text:v.string(raw.text)};
    case 'cut': return {...header,source:ref(raw.source),unit:v.unit(raw.unit),
                        begin:v.whole(raw.begin),end:v.whole(raw.end)};
    case 'quote': {
      const exact = v.string(raw.exact);
      if (!exact.length) v.stop(422,'packet');
      return {...header,source:ref(raw.source),exact,
              prefix:v.string(raw.prefix ?? ''),suffix:v.string(raw.suffix ?? '')};
    }
    case 'join': return {...header,parts:v.array(raw.parts).map(part)};
    default: v.stop(422,'packet');
  }
}

function edition(raw) {
  v.object(raw);
  const nodes = v.array(raw.nodes).map(node).sort((a,b) => v.cmp(a.id,b.id));
  if (new Set(nodes.map(n=>n.id)).size !== nodes.length) v.stop(422,'packet');
  return {issue:v.name(raw.issue),root:v.name(raw.root),nodes};
}
module.exports = {tape,edition};
