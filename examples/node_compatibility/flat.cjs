// Synthetic qualification only. Fixed contract lives separately in contract.json.
const { test, describe } = require('node:test');
const assert = require('node:assert/strict');
const mode = process.env.TRX_NODE_CASE || 'full';
if (mode === 'nested') {
  describe('suite', () => { test('alpha', () => assert.equal(1, 1)); test('beta', () => assert.equal(2, 2)); });
} else {
  test('alpha', () => assert.equal(1, 1));
  if (mode !== 'omit') {
    test(mode === 'unexpected' ? 'gamma' : mode === 'duplicate' ? 'alpha' : 'beta',
      { skip: mode === 'skip', todo: mode === 'todo' }, () => assert.equal(2, mode === 'fail' ? 3 : 2));
  }
}
