const aliases = {
  v1: {account:'tenant', folio:'book', slip:'ticket', minor:'amount'},
  v2: {namespace:'tenant', binder:'book', voucher:'ticket', paid:'amount'},
  v3: {},
};
const operations = new Set(['open','post','return','copy','view','bridge']);

function mountTrust(app, channel) {
  app.post('/trust/:version/:op', async (req,res,next) => {
    const {version,op} = req.params;
    if (!Object.hasOwn(aliases,version) || !operations.has(op)) {
      return res.status(404).json({error:'operation'});
    }
    const body = Object.create(null);
    if (!req.body || typeof req.body !== 'object' || Array.isArray(req.body)) {
      return res.status(422).json({error:'trust_packet'});
    }
    for (const [key,value] of Object.entries(req.body)) {
      const field = Object.hasOwn(aliases[version],key) ? aliases[version][key] : key;
      if (Object.hasOwn(body,field)) return res.status(422).json({error:'trust_packet'});
      body[field] = value;
    }
    if (typeof body.tenant !== 'string' || !body.tenant.length) {
      return res.status(422).json({error:'trust_packet'});
    }
    try {
      const [status, reply] = await channel.call('trust_'+op,body);
      res.status(status).json(reply);
    } catch (error) { next(error); }
  });
}
module.exports = {mountTrust};
