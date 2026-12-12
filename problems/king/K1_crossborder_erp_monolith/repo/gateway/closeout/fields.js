function normalizeFields(raw, aliases) {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) throw new Error('invalid closeout object');
  const fields = {...raw};
  for (const [main, alias] of Object.entries(aliases)) {
    if (fields[main] != null && fields[alias] != null && JSON.stringify(fields[main]) !== JSON.stringify(fields[alias])) {
      throw new Error('ambiguous closeout fields');
    }
    if (fields[main] == null && fields[alias] != null) fields[main] = fields[alias];
    delete fields[alias];
  }
  return fields;
}
module.exports = {normalizeFields};
