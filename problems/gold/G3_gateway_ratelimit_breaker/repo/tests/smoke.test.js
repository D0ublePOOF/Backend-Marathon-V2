const { test } = require('node:test');
const assert = require('node:assert/strict');
const { once } = require('node:events');
const { createApp } = require('../src/app');

test('create and read through the local service', async (t) => {
  const app = createApp();
  t.after(() => app.locals.close());
  const server = app.listen(0, '127.0.0.1');
  t.after(() => { server.closeAllConnections(); return new Promise(resolve => server.close(resolve)); });
  await once(server, 'listening');
  const url = 'http://127.0.0.1:' + server.address().port;
  const r = await fetch(url + '/proxy/light', { headers: { 'x-api-key': 'paper' } });
  assert.equal(r.status, 200);
  assert.equal((await r.json()).ok, true);
  assert.equal(r.headers.get('x-ratelimit-remaining'), '9');
});
