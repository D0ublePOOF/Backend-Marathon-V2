const { quotaHeaders } = require('../services/slidingWindow');
const { clientOf } = require('../compat/client');
function forward(channel, now, upstream, tariff, legacy, pipeline = ctx => ctx, _timeoutMs, rates) {
  return async (req, res, next) => {
    try {
      const at = now();
      const weight = rates.weight(tariff.service, req, legacy, at);
      const ctx = pipeline({ route: req.path, identity: clientOf(req, legacy), now: at, weight }, req.path, legacy);
      const [decision, left, value] = await channel.ask(['A', ctx.identity, ctx.now, ctx.weight]);
      quotaHeaders(res, left, decision === 'LIMIT' ? Number(value) : 0);
      if (decision === 'LIMIT') return res.status(429).json({ error: 'RATE_LIMITED', retryAfterMs: Number(value) });
      if (decision !== 'SEND') return res.status(503).json({ error: 'CIRCUIT_OPEN' });
      res.locals.delivery = { units: weight, copies: 1 };
      let reply;
      try { reply = await upstream(ctx.route, req); }
      catch { reply = { status: 502, body: { error: 'UPSTREAM_ERROR' } }; }
      await channel.ask(['F', value, now(), Number(reply.status) || 502]);
      return res.status(reply.status).json(reply.body);
    } catch (err) { next(err); }
  };
}
module.exports = { forward };
