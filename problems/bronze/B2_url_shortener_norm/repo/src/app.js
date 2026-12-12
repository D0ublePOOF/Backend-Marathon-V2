const express = require('express');
const { createBook } = require('./store/book');
const { catalog } = require('./routes/catalog');
const { redirects } = require('./routes/redirects');
const { reports } = require('./routes/reports');
const { proofs } = require('./routes/proofs');
const { clock } = require('./config/clock');

function createApp() {
  const app = express();
  const book = createBook();
  app.use(express.json(), express.urlencoded({ extended: false }), catalog(book), redirects(book, clock()), reports(book), proofs(book, clock()));
  app.use((err, req, res, next) => res.status(400).json({ error: 'invalid_request' }));
  return app;
}
module.exports = { createApp };
