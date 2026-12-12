const { Router } = require('express');
const { proofRequest } = require('../print/request');
const { compose } = require('../print/compose');
const { fromSheet, toSheet } = require('../compat/proof_sheet');

function proofs(book, clock) {
  const routes = Router();
  routes.post('/api/print/proof', (req, res) => {
    const form = proofRequest(req.body, clock);
    res.json(compose(book, form));
  });
  routes.post('/v1/proof-sheet', (req, res) => {
    const form = proofRequest(fromSheet(req.body), clock);
    res.json(toSheet(compose(book, form)));
  });
  routes.post('/api/print/changes', (req, res) => {
    const { changes } = require('../print/changes');
    res.json(changes(book, req.body, clock));
  });
  return routes;
}
module.exports = { proofs };
