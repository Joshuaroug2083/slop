const test = require('node:test');
const assert = require('node:assert/strict');
const { formatInvoice } = require('./format-invoice.cjs');
test('keeps the default and legacy formatting contract', () => {
  assert.equal(formatInvoice(7.5), 'Total: 7.50');
  assert.equal(formatInvoice(7.5, 'preview'), 'Total: 7.50');
  assert.equal(formatInvoice(-1, 'unknown'), 'Total: -1.00');
});
