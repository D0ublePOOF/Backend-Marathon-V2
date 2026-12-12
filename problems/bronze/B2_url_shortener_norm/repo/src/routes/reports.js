const { Router } = require('express');
const { edition } = require('../reports/editions');
function reports(book) {
  const routes = Router();
  routes.get('/api/stats/:code', (req, res) => {
    const report = edition(book, req.params.code);
    res.status(report ? 200 : 404).json(report || { error: 'missing' });
  });
  return routes;
}
module.exports = { reports };
