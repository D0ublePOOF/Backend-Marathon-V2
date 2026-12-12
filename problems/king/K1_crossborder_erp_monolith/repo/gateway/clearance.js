const aliases = new Map([
  ['v1', { packet: 'envelope', revision: 'cutoff', digest: 'seal', after: 'cursor', limit: 'max' }],
  ['v2', { packet: 'packet_id', revision: 'book_revision', digest: 'checksum', after: 'bookmark', limit: 'page_size' }],
  ['v3', {}],
]);

function clearance(version, action, input) {
  if (!action.startsWith('clearance-')) return input;
  if (action === 'clearance-evidence' && input.after != null &&
      (typeof input.after !== 'string' || input.after.length > 4096)) throw new Error('invalid evidence page cursor');
  const view = { ...input, wire_version: version };
  if (version !== 'v3' && action === 'clearance-draft' && Array.isArray(view.recall_slips)) {
    const byCase = new Map(view.recall_slips.map(slip => [slip?.claim, slip]));
    view.recall_slips = Array.from(byCase.values());
  }
  for (const [field, alias] of Object.entries(aliases.get(version) ?? {})) {
    if (view[field] != null && view[alias] != null && view[field] !== view[alias]) {
      throw new Error('ambiguous clearance fields');
    }
    if (view[field] == null && view[alias] != null) view[field] = view[alias];
    delete view[alias];
  }
  return view;
}
module.exports = { clearance };
