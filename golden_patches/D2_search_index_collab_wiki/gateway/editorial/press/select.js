const { stop,interval } = require('../contract');

function matches(chars,offset,needle) {
  if (offset < 0 || offset + needle.length > chars.length) return false;
  return needle.every((c,i) => chars[offset+i] === c);
}

function quotation(chars,node) {
  const exact = Array.from(node.exact);
  const left = Array.from(node.prefix), right = Array.from(node.suffix);
  let hit = null;
  for (let i = 0; i + exact.length <= chars.length; i++) {
    if (!matches(chars,i,exact) || !matches(chars,i-left.length,left)) continue;
    if (!matches(chars,i+exact.length,right)) continue;
    if (hit !== null) stop(409,'ambiguous');
    hit = i;
  }
  if (hit === null) stop(404,'quote');
  return [hit,hit + exact.length];
}

function cut(node, library) {
  const key = JSON.stringify([node.source.doc,node.source.rev]);
  const chars = Array.from(library.get(key).body);
  const [start,end] = node.type === 'quote'
    ? quotation(chars,node) : interval(chars,node.begin,node.end,node.unit);
  return chars.slice(start,end).map((c,i)=>({c,key,at:start+i}));
}

module.exports = {cut};
