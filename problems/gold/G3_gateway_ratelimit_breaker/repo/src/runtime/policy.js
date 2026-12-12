'use strict';
function bind(ctx, route, legacy) { ctx.route = String(route || '/'); ctx.channel = legacy ? 'legacy' : 'current'; return ctx; }
module.exports = { bind };
