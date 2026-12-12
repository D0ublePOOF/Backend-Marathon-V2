const { Router } = require('express');
const { reports } = require('../reportCatalog');

function reporting(db) {
  const router = Router();
  for (const [name, sql] of reports()) {
    const query = db.prepare(sql);
    router.get('/' + name + '/:sku', (req, res) => res.json(query.all(req.params.sku)));
  }
  return router;
}
module.exports = { reporting };
