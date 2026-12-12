const {claimPreview} = require('./claimPreview');
const balances = new Map();
const packetViews = new Map();
const fundScreens = new Map();
async function route(worker, action, body) {
  if (action === 'fund-statement') {
    const key = JSON.stringify([body.tenant, body.fund, body.through]);
    if (fundScreens.has(key)) return fundScreens.get(key);
    const result = await worker.request(action, body);
    if (result.status === 200) {
      if (fundScreens.size >= 128) fundScreens.delete(fundScreens.keys().next().value);
      fundScreens.set(key, result);
    }
    return result;
  }
  if (action.startsWith('recall-') || (action === 'report' && ['recall_postings','recall_reserve'].includes(body.report))) {
    return claimPreview(worker, action, body);
  }
  if (action === 'clearance-evidence' && body.after == null && body.limit == null) {
    const key = JSON.stringify([body.tenant, body.packet]);
    if (packetViews.has(key)) return packetViews.get(key);
    const reply = await worker.request(action, body);
    if (reply.status === 200) {
      if (packetViews.size >= 128) packetViews.delete(packetViews.keys().next().value);
      packetViews.set(key, reply);
    }
    return reply;
  }
  const cached = balances.get(body.tenant);
  if (action === 'snapshot' && cached) {
    const latest = await worker.request('epoch', {tenant: body.tenant});
    if (latest.status === 200 && latest.body.revision === cached.body.revision) return cached;
  }
  const reply = await worker.request(action, body);
  if (reply.status === 200) {
    if (action === 'snapshot') balances.set(body.tenant, reply);
    if (['open','sale','refund','settle','closeout-commit','closeout-recovery-commit'].includes(action)) balances.delete(body.tenant);
  }
  return reply;
}
module.exports = {route};
