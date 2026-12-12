const express = require('express');
const { clientOf } = require('../compat/client');
const { quotaHeaders, reject } = require('../services/slidingWindow');
const { currentRows, legacyRows } = require('./inputs');
const { index, plan } = require('./catalog');
const { response } = require('./response');
const { reserve } = require('./admission');
const { deliver } = require('./delivery');

function mountBatch(app, channel, upstream, clock, tariffs, rates, timeoutMs) {
  const fees = index(tariffs);
  for (const [path, legacy] of [['/gateway/batches', false], ['/legacy/print-batch', true]]) {
    app.post(path, express.json({ limit: '32kb' }), async (req, res, next) => {
      try {
        const rows = plan((legacy ? legacyRows : currentRows)(req.body), fees, legacy);
        if (!rows) return res.status(400).json({ error: 'INVALID_BATCH' });
        const at = clock();
        for (const row of rows) row.weight = rates.weight(row.service, req, legacy, at);
        const booking = await reserve(channel, clientOf(req, legacy), () => at, rows);
        quotaHeaders(res, booking.remaining ?? 0, booking.waitMs ?? 0);
        if (booking.decision !== 'SEND') return reject(res, booking.decision, booking.waitMs);
        res.locals.delivery = {
          units: rows.reduce((n, row) => n + row.weight * row.quantity, 0),
          copies: rows.reduce((n, row) => n + row.quantity, 0),
        };
        const lines = await deliver(channel, upstream, req, rows, booking, clock, timeoutMs, legacy);
        res.locals.delivery.failed = lines.some(row => row.statuses.some(status => status >= 500));
        return res.status(207).json(response(legacy, lines));
      } catch (error) {
        if (error.type === "entity.parse.failed") return res.status(400).json({ error: "INVALID_BATCH" });
        return next(error);
      }
    });
  }
}
module.exports = { mountBatch };
