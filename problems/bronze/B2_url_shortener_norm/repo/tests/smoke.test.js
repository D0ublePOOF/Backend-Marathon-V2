const { test } = require('node:test');
const assert = require('node:assert/strict');
const { once } = require('node:events');
const { createApp } = require('../src/app');

test('create and read through the local service', async (t) => {
  const server = createApp().listen(0, '127.0.0.1');
  t.after(() => { server.closeAllConnections(); return new Promise(resolve => server.close(resolve)); });
  await once(server, 'listening');
  const url = 'http://127.0.0.1:' + server.address().port;
  const reply = await fetch(url + '/api/links', { method: 'POST', headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ target: 'https://example.test/desk', alias: 'daily' }) });
  assert.equal(reply.status, 201);
  const visit = await fetch(url + '/r/daily', { redirect: 'manual' });
  assert.equal(visit.status, 302);
  assert.equal(visit.headers.get('location'), 'https://example.test/desk');
});
