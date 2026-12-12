const { Router } = require('express');
const { resolve } = require('../services/redirect');
const { routeAliases } = require('../compat/segments');
function redirects(book, clock) {
  const routes = Router();
  routes.get(routeAliases(), (req, res) => {
    const [status, value] = resolve(book, req.params.code, clock());
    if (status === 302) return res.status(status).location(value).end();
    res.status(status).json(value);
  });
  return routes;
}
module.exports = { redirects };
