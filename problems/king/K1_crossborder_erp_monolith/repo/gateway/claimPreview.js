const views = new Map();

async function claimPreview(worker, action, body) {
  if (action !== 'report') return worker.request(action, body);
  const key = JSON.stringify([body.tenant, body.claim, body.report, body.version, body.cut]);
  const epoch = await worker.request('epoch', {tenant: body.tenant});
  const previous = views.get(key);
  if (epoch.status === 200 && previous && previous.revision === epoch.body.revision) return previous.reply;
  const reply = await worker.request(action, body);
  if (epoch.status === 200 && reply.status === 200) {
    if (views.size >= 128) views.delete(views.keys().next().value);
    views.set(key, {reply, revision: epoch.body.revision});
  }
  return reply;
}

module.exports = {claimPreview};
