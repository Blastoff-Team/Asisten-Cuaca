import assert from 'node:assert/strict';
import { test } from 'node:test';
import { argText, labelCls, uraiJawaban } from '../src/lib/jawaban.js';

const text = (t) => ({ type: 'text', text: t });

test('jawaban diurai jadi data, HTML tetap teks', () => {
  assert.deepEqual(uraiJawaban('Halo **deras** [Resmi BMKG]\n- satu\n- <b>dua</b>'), [
    { type: 'p', parts: [text('Halo '), { type: 'bold', parts: [text('deras')] }, text(' '),
      { type: 'label', text: 'Resmi BMKG', cls: 't-resmi' }] },
    { type: 'ul', items: [[text('satu')], [text('<b>dua</b>')]] },
  ]);
});

test('daftar bernomor, baris kosong memisahkan daftar', () => {
  assert.deepEqual(uraiJawaban('1. a\n2) b\n\n• c').map((b) => b.items.length), [2, 1]);
});

test('label di dalam tebal tetap label', () =>
  assert.equal(uraiJawaban('**[Resmi BMKG]**')[0].parts[0].parts[0].type, 'label'));

test('kurung siku pendek bukan label', () =>
  assert.deepEqual(uraiJawaban('nilai [1] saja')[0].parts, [text('nilai [1] saja')]));

test('warna label mengikuti sumber', () => {
  assert.equal(labelCls('Prediksi SIAGA NUSA'), 't-pred');
  assert.equal(labelCls('Laporan warga'), 't-warga');
  assert.equal(labelCls('Panduan resmi'), 't-resmi');
  assert.equal(labelCls('lain'), 't-model');
});

test('argumen tool', () => {
  assert.equal(argText({ city: 'bogor', days: 2 }), 'city="bogor", days=2');
  assert.equal(argText(null), '');
});
