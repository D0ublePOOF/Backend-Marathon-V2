const { present } = require('./money_wire');
const names = require('../imports/night-aliases.json');
const { packetFor } = require('./night_validation');

function translate(fields, incoming) {
  if (!incoming || Array.isArray(incoming) || typeof incoming !== 'object') throw new TypeError('shift record');
  const packet = {};
  for (const [key, alias] of Object.entries(fields)) {
    if (key === 'step') continue;
    if (Object.hasOwn(incoming, key) && Object.hasOwn(incoming, alias) && incoming[key] !== incoming[alias]) {
      throw new TypeError(`conflicting ${key}`);
    }
    if (Object.hasOwn(incoming, alias)) packet[key] = incoming[alias];
    else if (Object.hasOwn(incoming, key)) packet[key] = incoming[key];
  }
  return packet;
}

function installNight(app, channel) {
  app.post('/night/:version/:operation', async (req, res, next) => {
    try {
      const {version, operation} = req.params;
      if (!Object.hasOwn(names, version)) return res.status(404).json({error:'operation'});
      const sheet = names[version];
      const body = translate(sheet, req.body);
      if (Array.isArray(body.steps)) body.steps = body.steps.map(step => translate(sheet.step, step));
      const packet = packetFor(operation, body);
      const [status, payload] = await channel.call('night_' + operation, packet);
      res.status(status).json(present(payload, true));
    } catch (error) { next(error); }
  });
}
module.exports = { installNight };
