const { Router } = require('express');
const { fromScanner } = require('../compat/casePick');
const { dispatchTicket } = require('../compat/dispatchTicket');
const { stockCard } = require('../compat/stockCard');

function counter(view, pool) {
  const router = Router();
  router.post('/picks', async (req, res) => {
    let form;
    try { form = fromScanner(req.body); }
    catch (error) { return res.status(422).json({ detail: error.message }); }
    const result = await pool.execute('reserve', form);
    res.status(result.status).json(result.status === 201 ? dispatchTicket(result.body) : result.body);
  });
  router.get('/stock/:sku', (req, res) => {
    const row = view.get(req.params.sku);
    return row ? res.json(stockCard(row)) : res.status(404).json({detail: 'Unknown SKU'});
  });
  return router;
}
module.exports = { counter };
