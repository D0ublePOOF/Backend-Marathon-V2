const {claimPreview} = require('./claimPreview');
const balances = new Map();
async function route(worker, action, body) {
  if (action.startsWith('recall-') || (action === 'report' && ['recall_postings','recall_reserve'].includes(body.report))) {
    return claimPreview(worker, action, body);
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
