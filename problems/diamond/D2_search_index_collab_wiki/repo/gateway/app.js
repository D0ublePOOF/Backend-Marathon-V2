const express = require('express');
const { build } = require('../tools/build');
const { connect } = require('../db/connect');
const { profiles, decode } = require('./profiles');
const { save } = require('./save');
const { search } = require('./search');
const { registerIndexRoutes } = require('./index_routes');
const { attachRepair } = require('./repair/router');
const { attachEditorial } = require('./editorial/routes');
function createApp(file = process.env.WIKI_DB || ':memory:') {
  const app = express(), db = connect(file), binary = process.env.WIKI_INDEXER || build(), formats = profiles();
  app.use(express.json());
  registerIndexRoutes(app, db, binary, formats);
  attachRepair(app, db, binary, formats);
  attachEditorial(app, db, formats);
  require('./editorial/press/routes').attachPress(app,db,binary);
  require('./editorial/anchor/routes').attachAnchors(app,db);
  app.post('/write/:desk', (req, res) => {
    const format = formats.get(req.params.desk);
    if (!format) return res.status(404).json({error:'desk'});
    const packet = decode(format, req.body);
    if (!packet) return res.status(422).json({error:'packet'});
    const [status, reply] = save(db, binary, packet);
    res.status(status).json(reply);
  });
  app.get('/search', (req, res) => res.json(search(db, String(req.query.word || ''))));
  app.get('/history/:doc', (req, res) => res.json(db.prepare('SELECT rev,body,retired FROM revision WHERE doc=? ORDER BY rev').all(req.params.doc)));
  app.locals.close = () => db.close();
  return app;
}
module.exports = { createApp };
