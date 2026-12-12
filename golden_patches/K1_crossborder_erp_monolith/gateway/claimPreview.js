const copies = new Map();

async function claimPreview(worker, action, body) {
  if (action !== 'recall-copy') return worker.request(action, body);
  const key = JSON.stringify([body.tenant, body.claim, body.edition]);
  const simple = Object.keys(body).length === 3;
  if (simple && copies.has(key)) return copies.get(key);
  const reply = await worker.request(action, body);
  if (simple && reply.status === 200) {
    if (copies.size >= 128) copies.delete(copies.keys().next().value);
    copies.set(key, reply);
  }
  return reply;
}

module.exports = {claimPreview};
