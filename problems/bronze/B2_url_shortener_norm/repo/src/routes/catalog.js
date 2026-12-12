const { Router } = require('express');
const { register } = require('../services/directory');
const { importLine, exportLine } = require('../compat/catalog');

function catalog(book) {
  const routes = Router();
  routes.post('/api/links', (req, res) => {
    const [status, link] = register(book, req.body);
    res.status(status).json(link);
  });
  routes.post('/v1/cards', (req, res) => {
    const [status, link] = register(book, importLine(req.body));
    res.status(status).json(status < 300 ? exportLine(link) : link);
  });
  return routes;
}
module.exports = { catalog };
