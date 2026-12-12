const { Router } = require('express');
const { endpoints } = require('./dispatch');
const { handover } = require('./handover');
const { desk } = require('../services/desk');
function directory(config, cache) {
  const routes = Router();
  async function load(req, res, next) {
    try {
      req.directory = await desk(config, cache, req.actor);
      if (!req.directory) return res.status(404).json({ error: 'no_assignment' });
      next();
    } catch (err) { next(err); }
  }
  endpoints(routes, load);
  handover(routes, config);
  require('./worklist').worklist(routes, config);
  return routes;
}
module.exports = { directory };
