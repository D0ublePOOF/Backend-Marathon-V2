function readRank(query, policy) {
  if (typeof query.q !== 'string' || !query.q.trim() || query.q.length > 200 || !query.q.isWellFormed()) return null;
  if (query.limit !== undefined && (typeof query.limit !== 'string' || !/^[1-9][0-9]?$/.test(query.limit))) return null;
  const limit = Number(query.limit ?? Math.min(10, policy.maxRows));
  return limit <= policy.maxRows ? {query:query.q,limit,policy} : null;
}
module.exports = {readRank};
