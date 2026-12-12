const { Router } = require('express');
const { fromCounter } = require('../compat/shiftSheet');

function handover(pool) {
  const router = Router();
  router.post('/api/handovers/:sku', async (req, res) => {
    const result = await pool.execute('handover', { ...req.body, sku: req.params.sku, station: 'web' });
    res.status(result.status).json(result.body);
  });
  router.post('/counter/v1/handovers/:sku', async (req, res) => {
    let payload;
    try { payload = fromCounter(req.params.sku, req.body);
      payload.station = 'counter';
      if (req.body.at !== undefined) payload.now = req.body.at; }
    catch (error) { return res.status(422).json({ detail: error.message }); }
    const result = await pool.execute('handover', payload);
    res.status(result.status).json(result.body);
  });
  return router;
}

module.exports = { handover };
