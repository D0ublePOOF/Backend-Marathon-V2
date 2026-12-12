const express = require('express');
const { clientOf } = require('../compat/client');
const { makeSpool } = require('./service');

function mountSpool(app, options) {
  const spool = makeSpool(options);
  for (const [base, legacy] of [['/gateway/spool', false], ['/legacy/spool', true]]) {
    for (const action of ['deposit', 'run', 'void', 'read']) {
      const method = action === 'read' ? 'get' : 'post';
      const path = base + (action === 'read' ? '/jobs/:ref' : '/' + action);
      app[method](path, express.json({ limit: '32kb' }), async (req, res, next) => {
        try {
          const [status, result] = await spool[action](clientOf(req, legacy), req, legacy);
          res.status(status).json(result);
        } catch (error) {
          if (error.code === 'SPOOL_FORM') return res.status(error.status).json({error:error.message});
          next(error);
        }
      });
    }
  }
}
module.exports = { mountSpool };
