function selection(query, compare) {
  return { station:query.station || 'all', count:Number(compare ? query.span || 1 : query.buckets || 6) };
}
module.exports = { selection };
