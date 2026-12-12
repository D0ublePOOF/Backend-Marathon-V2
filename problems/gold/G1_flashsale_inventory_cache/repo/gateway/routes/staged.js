const { Router } = require('express');
const { stageCard, applyCard } = require('../compat/shiftSheet');
const { parseCounter, post } = require('../handovers/http');
const { write } = require('../ledger/writePage');
const { stageView } = require('../handovers/view');

function staged(db, pool) {
  const router = Router();
  const notebook = stageView(db);
  const web = '/api/handovers/:sku/staged';
  const counter = '/counter/v1/handovers/:sku/staged';

  router.post(web, (req, res) => post(pool, 'stage_handover', { ...req.body, sku: req.params.sku, station: 'web' }, res));
  router.post(web + '/recover', (req, res) => post(pool, 'recover_handover', { ...req.body, sku: req.params.sku }, res));
  router.post(web + '/:sheet/close', (req, res) => post(pool, 'apply_handover', {
    ...req.body, ...req.params, station: 'web',
  }, res));
  router.post(counter, (req, res) => post(pool, 'stage_handover', parseCounter(() => stageCard(req.params.sku, req.body)), res));
  router.post(counter + '/:sheet/close', (req, res) => post(pool, 'apply_handover', parseCounter(() => (
    applyCard(req.params.sku, req.params.sheet, req.body)
  )), res));
  router.get(web + '/:sheet', (req, res) => write(res, notebook.read(req.params.sku, req.params.sheet)));
  router.get(web + '/:sheet/timeline', (req, res) => res.json(notebook.history(req.params.sku, req.params.sheet)));
  return router;
}

module.exports = { staged };
