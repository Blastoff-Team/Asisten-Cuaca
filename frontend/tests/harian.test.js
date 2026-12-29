import assert from 'node:assert/strict';
import { test } from 'node:test';
import { catatanHarian, todayWib } from '../src/lib/harian.js';

test('hari dihitung menurut WIB', () => assert.equal(todayWib(new Date('2026-12-28T18:00:00Z')), '2026-12-29'));

test('catatan harian tanpa localStorage', () => {
  const c = catatanHarian(() => { throw new Error('diblokir'); });
  assert.equal(c.sudah('floodMini'), false);
  c.tandai('floodMini');
  assert.equal(c.sudah('floodMini'), true);
  c.hapus('floodMini');
  assert.equal(c.sudah('floodMini'), false);
});

test('catatan kemarin tidak berlaku hari ini', () => {
  const isi = new Map([['floodMini', '2020-01-01']]);
  const c = catatanHarian(() => ({ getItem: (k) => isi.get(k) ?? null, setItem: (k, v) => isi.set(k, v) }));
  assert.equal(c.sudah('floodMini'), false);
  c.tandai('floodMini');
  assert.equal(isi.get('floodMini'), todayWib());
  assert.equal(c.sudah('floodMini'), true);
});
