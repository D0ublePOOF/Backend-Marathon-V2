const { Router } = require('express');

function dock(pool) {
  const router = Router();
  for (const kind of ['manifest', 'inspect', 'release', 'balance']) {
    const route = '/api/dock/:sku/:bag/' + kind;
    router[kind === 'balance' ? 'get' : 'post'](route, async (req, res) => {
      const result = await pool.execute('dock', { ...req.body, ...req.params, kind });
      res.status(result.status).json(result.body);
    });
  }
  return router;
}
module.exports = { dock };
