const express = require('express');
const { openDatabase } = require('./database');
const { PostingPool } = require('./postingPool');
const { StockView } = require('./stockView');
const { inventory } = require('./routes/inventory');
const { counter } = require('./routes/counter');
const { reservations } = require('./routes/reservations');
const { reporting } = require('./routes/reporting');
const { handover } = require('./routes/handover');
const { staged } = require('./routes/staged');
const { ledgers } = require('./routes/ledger');

function createGateway(filename) {
  const db = openDatabase(filename);
  const pool = new PostingPool(filename);
  const view = new StockView(db);
  const app = express();
  app.use(express.json({ limit: '128kb' }));
  app.use(require('./routes/dock').dock(pool));
  app.use(handover(pool));
  app.use(staged(db, pool));
  app.use(ledgers(db));
  app.use('/api', inventory(view, pool));
  app.use('/api/reservations', reservations(pool));
  app.use('/counter/v1', counter(view, pool));
  app.use('/reports', reporting(db));
  app.use((error, req, res, next) => {
    res.status(error.status || 503).json({ detail: error.message });
  });
  return { app, async close() { await pool.close(); db.close(); } };
}
module.exports = { createGateway };
