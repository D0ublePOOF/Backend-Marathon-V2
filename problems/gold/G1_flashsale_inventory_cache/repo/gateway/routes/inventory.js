const { Router } = require('express');

function inventory(view, pool) {
  const router = Router();
  router.post('/inventory', async (req, res) => {
    const result = await pool.execute('register', req.body);
    res.status(result.status).json(result.body);
  });
  router.get('/inventory/:sku', (req, res) => {
    const row = view.get(req.params.sku);
    if (!row) return res.status(404).json({ detail: 'Unknown SKU' });
    res.json({ ...row, display_tag: row.sku + ':stock' });
  });
  return router;
}
module.exports = { inventory };
