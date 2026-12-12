const modes = new Set(['words','lines','sentences','characters','patch']);
function readProof(id, query) {
  const {from,to,mode='words'} = query;
  if (!id || !id.isWellFormed() || !modes.has(mode)) return null;
  if (![from,to].every(value => typeof value === 'string' && /^[1-9][0-9]*$/.test(value))) return null;
  if (![from,to].every(value => Number.isSafeInteger(Number(value)))) return null;
  return {id,from:Number(from),to:Number(to),mode};
}
module.exports = {readProof};
