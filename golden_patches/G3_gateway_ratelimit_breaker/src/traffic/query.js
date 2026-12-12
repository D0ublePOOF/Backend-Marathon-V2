function selection(query, compare) {
  const station = query.station ?? 'all';
  const raw = compare ? query.span ?? '1' : query.buckets ?? '6';
  const bound = compare ? /^[1-3]$/ : /^[1-6]$/;
  if (!['all','web','print'].includes(station) || typeof raw !== 'string' || !bound.test(raw)) return null;
  return { station, count:Number(raw) };
}
module.exports = { selection };
