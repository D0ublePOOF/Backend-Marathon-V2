const { present } = require('./money_wire');
const names = require('../imports/night-aliases.json');
const operations = new Set(['submit','show','claim','tick']);

function translate(fields, incoming) {
  return Object.fromEntries(Object.entries(fields).filter(([k]) => k !== 'step')
    .map(([key, alias]) => [key, incoming[alias] ?? incoming[key]]));
}

function installNight(app, channel) {
  app.post('/night/:version/:operation', async (req, res, next) => {
    try {
      const sheet = names[req.params.version];
      const op = req.params.operation;
      if (!sheet || !operations.has(op)) return res.status(404).json({error:'operation'});
      const packet = translate(sheet, req.body);
      if (packet.steps) packet.steps = packet.steps.map(step => translate(sheet.step, step));
      if (req.params.version === 'v1') packet.run = String(Number(packet.run));
      const [status, payload] = await channel.call('night_' + op, packet);
      res.status(status).json(present(payload, true));
    } catch (error) { next(error); }
  });
}
module.exports = { installNight };
