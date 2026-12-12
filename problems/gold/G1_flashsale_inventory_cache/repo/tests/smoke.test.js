const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { createGateway } = require('../gateway/app');

test('new stock, a pick and a confirmed shipment appear on the dispatch report', async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'stock-smoke-'));
  const gateway = createGateway(path.join(dir, 'stock.sqlite'));
  const server = gateway.app.listen(0, '127.0.0.1');
  await new Promise(resolve => server.once('listening', resolve));
  const base = 'http://127.0.0.1:' + server.address().port;
  function post(route, body) {
    return fetch(base + route, { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body) });
  }
  try {
    assert.equal((await post('/api/inventory', {sku: 'JACKET', total_stock: 12})).status, 201);
    const response = await post('/api/reservations', {sku: 'JACKET', user_id: 'shop', qty: 2});
    assert.equal(response.status, 201);
    const ticket = await response.json();
    assert.equal((await post('/api/reservations/' + ticket.reservation_id + '/confirm', {})).status, 200);
    const balance = await (await fetch(base + '/reports/balance/JACKET')).json();
    assert.deepEqual([balance[0].available, balance[0].sold], [10, 2]);
  } finally {
    server.closeAllConnections();
    await new Promise(resolve => server.close(resolve));
    await gateway.close();
    fs.rmSync(dir, { recursive: true, force: true, maxRetries: 15, retryDelay: 40 });
  }
});
