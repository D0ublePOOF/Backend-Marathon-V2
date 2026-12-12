const aliases = {
  v1: {account:'tenant', bill:'invoice', book:'schedule', edition:'revision', sheet:'plan',
       parts:'weights', closed:'holidays', roll:'convention', first:'start', remittance:'payment', tender:'minor'},
  v2: {namespace:'tenant', document:'invoice', calendar:'schedule', version:'revision', batch:'plan',
       shares:'weights', closures:'holidays', adjustment:'convention', cycle:'start', voucher:'payment', paid:'minor'},
  v3: {},
};
const operations = new Set(['preview','issue','show','post','reverse','statement']);

function mountCollections(app, channel) {
  app.post('/collections/:version/:op', async (req,res,next) => {
    const {version,op} = req.params;
    if (!Object.hasOwn(aliases,version) || !operations.has(op)) return res.status(404).json({error:'operation'});
    const body = {};
    for (const [field,value] of Object.entries(req.body)) {
      const canonical = Object.hasOwn(aliases[version],field) ? aliases[version][field] : field;
      if (Object.hasOwn(body,canonical)) return res.status(422).json({error:'collection_packet'});
      body[canonical] = value;
    }
    try {
      const [status, result] = await channel.call('collection_'+op,body);
      res.status(status).json(result);
    } catch (error) { next(error); }
  });
}
module.exports = {mountCollections};
