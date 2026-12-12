const express = require('express');
const { createApp } = require('../src/app');
const scope = express();

function fresh() {
  const state = { now: 0, held: new Map(), visits: 0 };
  state.app = createApp({
    nowFn: () => state.now,
    upstreamTimeoutMs: 1200,
    contractedCustomers: ['Office'],
    limiterConfig: { windowMs: 1000, maxWeight: 10 },
    breakerConfig: { failureThreshold: 2, cooldownMs: 50, successThreshold: 2, halfOpenMaxProbes: 1 },
    upstreamHandler: async (_path, req, context) => {
      state.visits++;
      const hold = req.get('x-fixture-ticket');
      if (hold) await new Promise(resolve => state.held.set(hold, resolve));
      return { status: Number(req.get('x-fixture-code') || 200), body: { delivered: true, station: context?.station } };
    },
  });
  return state;
}

let current = fresh();
scope.use(express.json());
scope.get('/control', (_req, res) => res.json({ visits: current.visits, held: [...current.held.keys()] }));
scope.post('/control', (req, res) => {
  if (req.body.reset) {
    for (const resolve of current.held.values()) resolve();
    current.app.locals.close();
    current = fresh();
    return res.json({});
  }
  current.now = req.body.now ?? current.now;
  const id = req.body.release;
  if (current.held.has(id)) {
    const resolve = current.held.get(id);
    current.held.delete(id);
    resolve();
  }
  return res.json({});
});
scope.use((req, res, next) => current.app(req, res, next));
const server = scope.listen(0, '127.0.0.1', () => console.log('PORT ' + server.address().port));
