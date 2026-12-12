const cache = new Map();
async function route(worker, action, body) {
  const tenant = body.tenant;
  let values = cache.get(tenant);
  if (!values) { values = new Map(); cache.set(tenant, values); }
  const slot = JSON.stringify([body.environment, body.application, body.subject]);
  if (action === 'resolve' && values.has(slot)) {
    const previous = values.get(slot);
    return previous;
  }
  const reply = await worker.request(action, body);
  if (reply.status === 200) {
    if (action === 'resolve') values.set(slot, reply);
    if (['publish','rollout','rollback'].includes(action)) values.clear();
  }
  return reply;
}
module.exports = {route};
