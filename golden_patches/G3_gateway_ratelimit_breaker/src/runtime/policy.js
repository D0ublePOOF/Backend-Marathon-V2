'use strict';

function bind(ctx, route, legacy) {
  return {
    identity: ctx.identity,
    route,
    publishedPath: route,
    channel: legacy ? 'legacy' : 'current',
    station: legacy ? 'print' : 'web',
    weight: ctx.weight,
    now: ctx.now,
  };
}

module.exports = { bind };

