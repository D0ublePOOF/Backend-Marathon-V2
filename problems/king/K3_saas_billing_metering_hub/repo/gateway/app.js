const express = require('express');
const { Channel } = require('./channel');
const { formats, read } = require('./formats');
const { StatementDesk } = require('./statement');
const { present } = require('./money_wire');
const { install } = require('./maintenance_entry');
const { installNight } = require('./night_entries');
const { installSeal } = require('./seal_entries');
const { mountCalendar } = require('./calendar_entry');
const { mountCollections } = require('./collection_entry');
const { mountClearing } = require('./clearing_entry');
const { mountTrust } = require('./trust_entry');
const { mountHandoff } = require('./handoff_entry');

function createApp(db = process.env.BILLING_DB || ':memory:') {
  const app = express(), channel = new Channel(db), desk = new StatementDesk(channel), sheets = formats();
  app.use(express.json());
  install(app, channel);
  installNight(app, channel);
  installSeal(app, channel);
  mountCalendar(app, channel);
  mountHandoff(app, channel);
  mountCollections(app, channel);
  mountTrust(app, channel);
  mountClearing(app, channel);
  async function handle(op, data, res) {
    const [status, reply] = op === 'quote' ? await desk.quote(data) : await channel.call(op, data);
    if (status < 300 && !['quote','book'].includes(op)) desk.changed(data);
    res.status(status).json(present(reply, false));
  }
  app.post('/counter/:op', (req,res,next) => {
    handle(req.params.op, req.body, res).catch(next);
  });
  app.post('/batch/:format', (req,res,next) => {
    const layout = sheets.get(req.params.format);
    if (!layout) return res.status(404).json({error:'layout'});
    handle('usage', read(layout, req.body), res).catch(next);
  });
  app.use((err,req,res,next) => res.status(err instanceof TypeError ? 422 : 503).json({error:'handoff'}));
  app.locals.close = () => channel.close();
  return app;
}
module.exports = { createApp };
