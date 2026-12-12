const { Router } = require('express');

function reservations(pool) {
  const router = Router();
  function post(path, action) {
    router.post(path, async (req, res) => {
      const body = { ...req.body, ...req.params };
      const result = await pool.execute(action, body);
      res.status(result.status).json(result.body);
    });
  }
  post('/', 'reserve');
  post('/expire', 'expire');
  post('/:reservation_id/confirm', 'confirm');
  post('/:reservation_id/cancel', 'cancel');
  return router;
}
module.exports = { reservations };
