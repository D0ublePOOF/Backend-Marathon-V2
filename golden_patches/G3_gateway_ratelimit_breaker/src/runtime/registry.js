'use strict';

function run(ctx) {
  const path = ctx.publishedPath ?? ctx.route;
  if (!path?.startsWith('/') || !/^(?:[0-9a-f]{2})+$/.test(ctx.identity)) {
    throw new TypeError('request does not have a route and customer key');
  }
  if (!Number.isSafeInteger(ctx.weight) || ctx.weight <= 0 || !Number.isSafeInteger(ctx.now)) {
    throw new TypeError('invalid tariff or gateway clock');
  }
  return {
    route: path,
    station: ctx.station ?? (ctx.channel === 'legacy' ? 'print' : 'web'),
    identity: ctx.identity,
    now: ctx.now,
    weight: ctx.weight,
    admit: ['A', ctx.identity, ctx.now, ctx.weight],
  };
}

module.exports = { run };

