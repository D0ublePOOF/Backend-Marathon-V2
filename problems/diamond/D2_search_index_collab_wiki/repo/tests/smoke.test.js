const { test } = require('node:test');
const assert = require('node:assert/strict');
const { once } = require('node:events');
const { createApp } = require('../gateway/app');

test('create and read through the local service', async (t) => {
  const server = createApp().listen(0, '127.0.0.1');
  t.after(() => { server.closeAllConnections(); return new Promise(resolve => server.close(resolve)); });
  await once(server, 'listening');
  const url = 'http://127.0.0.1:' + server.address().port;
  const reply = await fetch(url + '/write/desk', { method: 'POST', headers: {'content-type':'application/json'},
    body: JSON.stringify({ doc:'front', base:0, action:'replace', text:'City report' }) });
  assert.equal(reply.status, 201);
  const query = await (await fetch(url + '/search?word=city')).json();
  assert.equal(query[0].match, 'City');
});
