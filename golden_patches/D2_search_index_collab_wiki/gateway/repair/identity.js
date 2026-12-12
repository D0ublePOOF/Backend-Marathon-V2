function compareDocuments(a, b) {
  return Buffer.compare(Buffer.from(a.doc, 'utf8'), Buffer.from(b.doc, 'utf8'));
}

function identity(rows) {
  // The first accepted row order is retained for paging. A retransmission may sort its copy.
  const canonical = [...rows].sort(compareDocuments);
  return JSON.stringify(canonical.map(({ doc, revision }) => [doc, revision]));
}

module.exports = { identity };
