'use strict';
const stages = [
  ctx => { ctx.route = String(ctx.route || '/'); return ctx; },
  ctx => { ctx.identity = String(ctx.identity || 'anonymous').normalize('NFC'); return ctx; },
  ctx => { ctx.routeClass = ctx.channel === 'legacy' ? 'legacy' : 'current'; return ctx; },
  ctx => { ctx.weight = Number.isSafeInteger(ctx.weight) ? ctx.weight : 0; return ctx; },
  ctx => { ctx.quotaKey = ctx.identity; return ctx; },
  ctx => { ctx.receiptKey = `${ctx.identity}:${ctx.route}:${ctx.now}`; return ctx; },
  ctx => { ctx.auditTrail = `${ctx.routeClass}:${ctx.identity}`; return ctx; },
];
function run(ctx) { return stages.reduce((current, stage) => stage(current), ctx); }
module.exports = { run };
