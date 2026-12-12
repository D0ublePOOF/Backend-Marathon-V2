const express = require('express');
const { Channel, decodeStatus } = require('./runtime/channel');
const { settings } = require('./config/settings');
const { tariffs } = require('./config/tariffs');
const { forward } = require('./proxy/forward');
const { bind } = require('./runtime/policy');
const { run } = require('./runtime/registry');
const { mountBatch } = require('./batch/routes');
const { catalog } = require('./pricing/catalog');
const { mountDirectory } = require('./pricing/endpoints');

function createApp({ upstreamHandler, limiterConfig, breakerConfig, upstreamTimeoutMs = 2000, nowFn = Date.now, contractedCustomers = [] } = {}) {
  const app = express();
  const channel = new Channel(settings(limiterConfig, breakerConfig));
  const upstream = upstreamHandler || (async path => ({ status: 200, body: { ok: true, path } }));
  const activeTariffs = tariffs();
  const rates = catalog(activeTariffs, contractedCustomers);
  const post = require('./traffic/rolling').mountTraffic(app, nowFn, activeTariffs);
  require('./spool/routes').mountSpool(app, { tariffs: activeTariffs, rates, channel, upstream, now: nowFn, timeout: upstreamTimeoutMs, post });
  for (const tariff of activeTariffs) {
    app.get(tariff.route, forward(channel, nowFn, upstream, tariff, false, pipeline, upstreamTimeoutMs, rates));
    app.get(tariff.legacy, forward(channel, nowFn, upstream, tariff, true, pipeline, upstreamTimeoutMs, rates));
  }
  mountDirectory(app, rates, nowFn);
  mountBatch(app, channel, upstream, nowFn, activeTariffs, rates, upstreamTimeoutMs);
  app.get('/gateway/status', async (req, res, next) => {
    try { res.json(decodeStatus(await channel.ask(['S', nowFn()]))); }
    catch (err) { next(err); }
  });
  app.use((error, req, res, next) => {
    if (res.headersSent) return next(error);
    return res.status(503).json({ error: 'TRAFFIC_WORKER_UNAVAILABLE' });
  });
  app.locals.close = () => channel.close();
  return app;
}

function pipeline(ctx, route, legacy) { return run(bind(ctx, route, legacy)); }

module.exports = { createApp };
