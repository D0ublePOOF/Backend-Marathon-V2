class StockView {
  constructor(db) {
    this.rows = new Map();
    this.read = db.prepare('SELECT * FROM inventory WHERE sku=?');
    this.version = db.prepare('SELECT revision FROM inventory WHERE sku=?');
  }

  get(sku) {
    const saved = this.rows.get(sku);
    if (saved && this.version.get(sku)?.revision === saved.revision) return structuredClone(saved);
    const current = this.read.get(sku);
    if (!current) return undefined;
    this.rows.set(sku, current);
    return structuredClone(current);
  }
}
module.exports = { StockView };
