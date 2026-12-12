const {parse,render} = require('./handoff_yaml');
const {translate} = require('./handoff_fields');

function mountHandoff(app, channel) {
  app.post('/handoff/:version/:operation', async (req,res,next) => {
    try {
      const {version,operation} = req.params;
      if (!['import','export'].includes(operation)) return res.status(404).json({error:'operation'});
      const source = req.body.document === undefined ? req.body : parse(req.body.document);
      const [status,reply] = await channel.call('handoff_'+operation,translate(version,operation,source));
      if (operation === 'export' && req.body.format === 'yaml' && status === 200) {
        return res.status(200).json({document:render(reply)});
      }
      res.status(status).json(reply);
    } catch (error) { next(error); }
  });
}
module.exports = {mountHandoff};
