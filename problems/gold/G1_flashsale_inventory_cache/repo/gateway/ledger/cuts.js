const { integer, select } = require('./filters');
const { entityTag } = require('../vendor/etag');
const fresh = require('fresh');

function reject(status, message) { throw Object.assign(new Error(message), { status }); }

function serve(req, res, body) {
  const wire = Buffer.from(JSON.stringify(body));
  const tag = entityTag(wire);
  res.set({ ETag: tag, 'Cache-Control': 'private, no-cache' });
  if (fresh(req.headers, { etag: tag })) return res.status(304).end();
  return res.type('application/json').end(wire);
}

function cuts(router, db) {
  const path = '/api/ledgers/:sku/cuts/:cut';
  const lookup = db.prepare('SELECT sku,cut,kind,through FROM ledger_cut WHERE sku=? AND cut=?');
  const exists = db.prepare('SELECT 1 FROM inventory WHERE sku=?');
  const end = db.prepare('SELECT COALESCE(MAX(sequence),0) AS seq FROM posting_ledger WHERE sku=?');
  const insert = db.prepare('INSERT OR IGNORE INTO ledger_cut(sku,cut,kind,through) VALUES(?,?,?,?)');
  const page = db.prepare(`SELECT sequence,kind,subject,detail FROM posting_ledger
    WHERE sku=? AND sequence>? AND sequence<=? AND (? IS NULL OR kind=?)
    ORDER BY sequence LIMIT ?`);

  router.post(path, (req, res) => {
    const { sku, cut } = req.params;
    const kind = select({ kind: req.body?.kind }).kind;
    if (!exists.get(sku)) reject(404, 'Unknown SKU');
    db.exec('BEGIN IMMEDIATE');
    try {
      const changed = insert.run(sku, cut, kind, end.get(sku).seq).changes;
      const row = lookup.get(sku, cut);
      if (row.kind !== kind) reject(409, 'Cut is already filed under another category');
      db.exec('COMMIT');
      return res.status(changed ? 201 : 200).json(row);
    } catch (error) {
      if (db.isTransaction) db.exec('ROLLBACK');
      throw error;
    }
  });

  router.get(path, (req, res) => {
    const row = lookup.get(req.params.sku, req.params.cut);
    if (!row) reject(404, 'Unknown cut');
    const after = integer(req.query.after ?? '0', 0, Number.MAX_SAFE_INTEGER, 'cursor');
    const limit = integer(req.query.limit ?? '25', 1, 100, 'page size');
    const records = page.all(row.sku, after, row.through, row.kind, row.kind, limit + 1);
    const rows = records.slice(0, limit).map(r => ({ ...r, detail: JSON.parse(r.detail) }));
    return serve(req, res, { ...row, rows, cursor: rows.at(-1)?.sequence ?? after, more: records.length > limit });
  });
}
module.exports = { cuts };
