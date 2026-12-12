const { test } = require('node:test');
const assert = require('node:assert/strict');
const { closingSheet } = require('../ops/closing-sheet');
test('roll print-desk traffic into a single charge', () => {
  const paper = [{ customer: 'Print', path: '/legacy/export', sent: true }];
  const web = [{ customer: 'Print', path: '/proxy/export', sent: true }];
  assert.deepEqual(closingSheet([paper, web]), [{ customer: 'Print', service: 'export', units: 10 }]);
});
