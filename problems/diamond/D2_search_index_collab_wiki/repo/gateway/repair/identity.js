function identity(rows) {
  return JSON.stringify(rows.map(row => [row.doc, row.revision]));
}
module.exports = { identity };
