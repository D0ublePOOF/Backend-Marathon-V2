function describe(parts) {
  return parts.map(part => ({
    type: part.added ? 'added' : part.removed ? 'removed' : 'unchanged',
    text: Array.isArray(part.value) ? part.value.join('') : part.value,
  }));
}
module.exports = {describe};
