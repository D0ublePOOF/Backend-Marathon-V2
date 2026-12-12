const { quotaHeaders, readAdmission } = require('../services/slidingWindow');
const { clientOf } = require('../compat/client');
const { dispatch } = require('./delivery');

function forward(channel, now, upstream, tariff, legacy, pipeline, upstreamTimeoutMs, rates) {
  return async (req, res, next) => {
    try {
      const at = now();
      const weight = rates.weight(tariff.service, req, legacy, at);
      const ctx = pipeline({ identity: clientOf(req, legacy), now: at, weight }, req.path, legacy);
      const admission = readAdmission(await channel.ask(ctx.admit ?? ['A', ctx.identity, ctx.now, ctx.weight]));
      quotaHeaders(res, admission.remaining, admission.waitMs);
      if (admission.decision === 'LIMIT') {
        return res.status(429).json({ error: 'RATE_LIMITED', retryAfterMs: admission.waitMs });
      }
      if (admission.decision === 'OPEN') {
        return res.status(503).json({ error: 'CIRCUIT_OPEN' });
      }
      res.locals.delivery = { units: weight, copies: 1 };
      const reply = await dispatch(upstream, ctx, req, upstreamTimeoutMs);
      const receipt = await channel.ask(['F', admission.ticket, now(), reply.status]);
      if (receipt.length !== 1 || receipt[0] !== 'OK') throw new Error('invalid traffic receipt');
      return res.status(reply.status).json(reply.body);
    } catch (error) {
      next(error);
    }
  };
}

module.exports = { forward };
