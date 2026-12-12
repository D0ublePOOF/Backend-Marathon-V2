function ledgerReader(db) {
  const exists = db.prepare('SELECT 1 FROM inventory WHERE sku=?');
  const all = db.prepare(`
    SELECT sequence, kind, subject, detail FROM posting_ledger WHERE sku=? AND sequence>?
    ORDER BY sequence LIMIT ?
  `);
  const byCategory = db.prepare(`
    SELECT sequence, kind, subject, detail FROM posting_ledger WHERE sku=? AND sequence>? AND kind=?
    ORDER BY sequence LIMIT ?
  `);
  return (sku, filters) => {
    if (!exists.get(sku)) throw Object.assign(new Error('Unknown SKU'), { status: 404 });
    const { after, kind, limit } = filters;
    const records = kind === null ? all.all(sku, after, limit + 1) : byCategory.all(sku, after, kind, limit + 1);
    const rows = records.slice(0, limit);
    const last = rows.at(-1);
    return {
      cursor: last?.sequence ?? after,
      more: records.length > limit,
      rows: rows.map(row => ({ ...row, detail: JSON.parse(row.detail) })),
    };
  };
}

module.exports = { ledgerReader };
