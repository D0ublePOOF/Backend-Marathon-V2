const versions = {
  v1: { account: 'tenant', slip: 'transfer', left: 'fromBook', right: 'toBook', minor: 'amount' },
  v2: { namespace: 'tenant', voucher: 'transfer', origin: 'fromBook', destination: 'toBook', paid: 'amount' },
  v3: {},
};
const operations = new Set(['move', 'copy', 'trace']);

function mountClearing(app, channel) {
  app.post('/clearing/:version/:op', async (req, res, next) => {
    const { version, op } = req.params;
    if (!Object.hasOwn(versions, version) || !operations.has(op)) return res.status(404).json({ error: 'operation' });
    if (!req.body || Array.isArray(req.body) || typeof req.body !== 'object') {
      return res.status(422).json({ error: 'clearing_packet' });
    }
    const body = Object.create(null);
    for (const [field, value] of Object.entries(req.body)) {
      const aliases = versions[version];
      const key = Object.hasOwn(aliases, field) ? aliases[field] : field;
      if (Object.hasOwn(body, key)) return res.status(422).json({ error: 'clearing_packet' });
      body[key] = value;
    }
    if (typeof body.tenant !== 'string' || !body.tenant.length) return res.status(422).json({ error: 'clearing_packet' });
    try {
      const [status, result] = await channel.call('clearing_' + op, body);
      return res.status(status).json(result);
    } catch (error) { return next(error); }
  });
}
module.exports = { mountClearing };
