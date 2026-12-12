const { decode } = require('./maintenance_packet');
const { present } = require('./money_wire');
const sheets = require('../imports/review-aliases.json');

function translate(fields, input) {
  if (!input || Array.isArray(input) || typeof input !== 'object') throw new TypeError('review record');
  const body = {};
  for (const [current, historical] of Object.entries(fields)) {
    if (Object.hasOwn(input, current) && Object.hasOwn(input, historical) &&
        input[current] !== input[historical]) throw new TypeError(`conflicting ${current}`);
    if (Object.hasOwn(input, historical)) body[current] = input[historical];
    else if (Object.hasOwn(input, current)) body[current] = input[current];
  }
  return body;
}

function install(app, channel) {
  app.post('/maintenance/:version/:operation', async (req, res, next) => {
    try {
      if (!Object.hasOwn(sheets, req.params.version)) return res.status(404).json({error:'version'});
      const op = req.params.operation;
      const body = translate(sheets[req.params.version], req.body);
      const [status, reply] = await channel.call(op, decode(op, body));
      res.status(status).json(present(reply, true));
    } catch (err) { next(err); }
  });
}
module.exports = { install };
