const readline = require('node:readline');
const express = require('express');
const { createGateway } = require('../gateway/app');
const host = express();
let active;
host.use(express.json());
host.post('/fixture/reset', async (req, res) => {
  if (active) await active.close();
  active = undefined;
  if (req.body.database) active = createGateway(req.body.database);
  res.json({ ready: Boolean(active) });
});
host.use((req, res, next) => {
  if (!active) return res.status(503).json({ detail: 'Station has no assigned database' });
  return active.app(req, res, next);
});
const server = host.listen(0, '127.0.0.1', () => console.log(JSON.stringify({ port: server.address().port })));
const control = readline.createInterface({ input: process.stdin });
control.once('close', () => {
  server.closeAllConnections();
  server.close(async () => { if (active) await active.close(); });
});
