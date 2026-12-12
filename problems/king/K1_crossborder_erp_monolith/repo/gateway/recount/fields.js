function translate(input, aliases) {
  if (!input || typeof input !== 'object' || Array.isArray(input)) throw new Error('invalid recount row');
  const output = {...input};
  for (const [field, alias] of Object.entries(aliases)) {
    if (output[field] != null && output[alias] != null && JSON.stringify(output[field]) !== JSON.stringify(output[alias])) {
      throw new Error('conflicting recount fields');
    }
    if (output[field] == null) output[field] = output[alias];
    delete output[alias];
  }
  return output;
}
module.exports = {translate};
