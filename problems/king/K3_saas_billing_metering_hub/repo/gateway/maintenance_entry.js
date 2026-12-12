const { decode } = require('./maintenance_packet');
const { present } = require('./money_wire');
const sheets = require('../imports/review-aliases.json');

function install(app, channel) {
  app.post('/maintenance/:version/:operation', async (req, res, next) => {
    try {
      const fields = sheets[req.params.version];
      if (!fields) return res.status(404).json({error:'version'});
      const body = {...req.body};
      for (const [current, historical] of Object.entries(fields)) {
        if (Object.hasOwn(body, historical)) body[current] = body[historical];
      }
      const op = req.params.operation;
      const [status, reply] = await channel.call(op, decode(op, body));
      res.status(status).json(present(reply, true));
    } catch (err) { next(err); }
  });
}
module.exports = { install };
