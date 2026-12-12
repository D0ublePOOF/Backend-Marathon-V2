const express = require('express');
const { session } = require('./middleware/session');
const { settings } = require('./config');
const { directory } = require('./routes/directory');
const { DeskCache } = require('./presentation/cache');
function createApp() {
  const config = settings();
  const app = express();
  app.use(session(config), directory(config, new DeskCache()));
  app.use((err, req, res, next) => res.status(503).json({ error: 'directory_unavailable' }));
  return app;
}
module.exports = { createApp };
