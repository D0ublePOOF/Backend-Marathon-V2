const { packet } = require('./seal_packet');
const { statement } = require('./seal_presenter');

function installSeal(app, channel) {
  app.post('/seals/:version/:operation', async (req, res, next) => {
    try {
      const {version, operation} = req.params;
      if (!['fetch','post'].includes(operation)) return res.status(404).json({error:'operation'});
      const payload = packet(version, operation, req.body);
      const [status, reply] = await channel.call('seal_' + operation, payload);
      statement(res, req, status, reply, operation === 'fetch');
    } catch (error) { next(error); }
  });
}
module.exports = { installSeal };
