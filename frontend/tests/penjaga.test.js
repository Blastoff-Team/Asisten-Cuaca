import assert from 'node:assert/strict';
import { test } from 'node:test';
import { buatPenjaga } from '../src/lib/penjaga.js';

test('permintaan lama gugur begitu ada yang baru', () => {
  const mulai = buatPenjaga();
  const lama = mulai();
  assert.equal(lama(), true);
  const baru = mulai();
  assert.equal(lama(), false);
  assert.equal(baru(), true);
});
