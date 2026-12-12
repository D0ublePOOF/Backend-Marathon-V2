const { test } = require('node:test');
const assert = require('node:assert/strict');
const { once } = require('node:events');
const { createApp } = require('../gateway/app');

async function startCounter(t, tenant) {
  const app = createApp();
  t.after(() => app.locals.close());
  const server = app.listen(0, '127.0.0.1');
  t.after(() => { server.closeAllConnections(); return new Promise(resolve => server.close(resolve)); });
  await once(server, 'listening');
  const url = 'http://127.0.0.1:' + server.address().port;
  return async function post(op, data, status = 200) {
    const res = await fetch(url + (op.startsWith('/') ? op : '/counter/' + op), { method:'POST', headers:{'content-type':'application/json'}, body:JSON.stringify({tenant,...data}) });
    assert.equal(res.status, status, op);
    return res.json();
  };
}

test('create and read through the local service', async (t) => {
  const post = await startCounter(t, 'press');
  await post('enroll', {plan:'Field'}, 201);
  await post('usage', {id:'42',qty:2,at:'2025-01-03T20:00:00Z'}, 201);
  assert.equal((await post('issue',{id:'inv1',period:'2025-01'}, 201)).cents,20);
  assert.equal((await post('book',{})).balance,20);
});

test('read the field meter after midnight and reprint the signed ticket', async (t) => {
  const post = await startCounter(t, 'daily-meter');
  await post('enroll', {plan:'Field'}, 201);
  const old = {meter:'aisle/04', ticket:'0007', at:'2025-03-31T23:59:59Z', value:9999};
  const next = {...old, ticket:'0008', at:'2025-04-01T01:00:00+01:00', value:1};
  const receipt = {ticket:'0008', meter:'aisle/04'};
  await post('reading', old, 201);
  assert.equal((await post('quote', {period:'2025-03'})).plan, null);
  assert.deepEqual(await post('reading', next, 201), receipt);
  const quote = await post('quote', {period:'2025-04'});
  assert.deepEqual([quote.units, quote.covered, quote.plan], [2, 0, 'Field']);
  assert.equal((await post('issue', {id:'apr', period:'2025-04'}, 201)).cents, 20);
  assert.deepEqual(await post('reading', {...next, at:'2025-04-01T00:00:00Z'}), receipt);
});

test('preview one installment against a posted invoice and a saved calendar', async (t) => {
  const post = await startCounter(t, 'collection');
  await post('enroll', {plan: 'Field'}, 201);
  await post('usage', {id: 'meter', qty: 3, at: '2025-05-02T12:00:00Z'}, 201);
  await post('issue', {id: 'May', period: '2025-05'}, 201);
  await post('/calendar/v3/save', {
    schedule: 'terms', start: '2025-05', count: 1, day: 15, hour: 12, offset: 0, expect: '0'
  }, 201);
  const sheet = await post('/collections/v3/preview', {
    invoice: 'May', schedule: 'terms', revision: '1', start: '2025-05', convention: 'none', weights: ['1']
  });
  assert.deepEqual(sheet.installments, [
    {period: '2025-05', date: '2025-05-15', due: Date.UTC(2025, 4, 15, 12) / 1000, minor: '30'}
  ]);
});
