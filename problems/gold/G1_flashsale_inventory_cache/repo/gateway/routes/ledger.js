const { Router } = require('express');
const { select } = require('../ledger/filters');
const { ledgerReader } = require('../ledger/reader');
const { fromCounter, present } = require('../ledger/legacy');
const { write } = require('../ledger/writePage');

function ledgers(db) {
  const router = Router();
  const read = ledgerReader(db);
  require('../ledger/cuts').cuts(router, db);
  router.get('/api/ledgers/:sku', (req, res) => write(res, read(req.params.sku, select(req.query))));
  router.get('/counter/v1/activity/:sku', (req, res) => write(res, present(read(req.params.sku, fromCounter(req.query)))));
  return router;
}

module.exports = { ledgers };
