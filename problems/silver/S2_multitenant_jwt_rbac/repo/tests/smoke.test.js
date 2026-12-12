const { test } = require('node:test');
const assert = require('node:assert/strict');
const { once } = require('node:events');
const { createApp } = require('../src/app');

test('create and read through the local service', async (t) => {
  const key = require('node:crypto').randomBytes(32).toString('hex');
  process.env.DIRECTORY_SIGNING_KEY = key;
  const server = createApp().listen(0, '127.0.0.1');
  t.after(() => { server.closeAllConnections(); return new Promise(resolve => server.close(resolve)); });
  await once(server, 'listening');
  const url = 'http://127.0.0.1:' + server.address().port;
  const token = require('jsonwebtoken').sign({ sub: 'ann', tenant: 'east' }, key,
    { issuer: 'staff-directory', audience: 'desk' });
  const response = await fetch(url + '/desk/v2', { headers: { Authorization: 'Bearer ' + token } });
  assert.equal(response.status, 200);
  assert.deepEqual((await response.json()).actions, ['draft']);
});
