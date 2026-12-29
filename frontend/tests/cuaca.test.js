import assert from 'node:assert/strict';
import { test } from 'node:test';
import { addText, chanceWord, effect, headline, namaSungai, plainPct, rainWord, scalePos } from '../src/lib/cuaca.js';

const kota = { city: 'Jakarta' };
const prakiraan = (summary) => ({ tz_abbr: 'WIB', window_start: '2026-12-29T07:00:00+07:00', summary });
const hujan = { total_mm: 30, category: 'sedang', peak_at: '2026-12-29T15:00:00+07:00' };

test('skala hujan', () => {
  assert.equal(scalePos(null), 0);
  assert.equal(scalePos(0.4), 0);
  assert.equal(scalePos(20), 0.2);
  assert.equal(scalePos(999), 1);
});

test('kata untuk kategori dan peluang', () => {
  assert.equal(rainWord(null), 'Belum ada data');
  assert.equal(rainWord('tidak hujan'), 'Tidak hujan');
  assert.equal(rainWord('lebat'), 'Hujan lebat');
  assert.equal(chanceWord('Tinggi'), 'Cukup mungkin');
});

test('judul: prakiraan belum tersedia', () => {
  assert.equal(headline(kota, prakiraan(null)), 'Prakiraan Jakarta belum tersedia.');
  assert.equal(headline(kota, prakiraan({ total_mm: null })), 'Prakiraan Jakarta belum tersedia.');
});
test('judul: tidak hujan', () => assert.equal(headline(kota, prakiraan({ total_mm: 0, category: 'tidak hujan' })),
  'Jakarta diprakirakan tidak hujan dalam 24 jam ke depan.'));
test('judul: hujan sesekali', () => assert.equal(headline(kota, prakiraan({ ...hujan, rain_start_at: null })),
  'Jakarta diprakirakan hujan sedang sesekali, paling deras sekitar 15.00 WIB.'));
test('judul: sedang hujan', () => assert.equal(
  headline(kota, prakiraan({ ...hujan, rain_start_at: '2026-12-29T07:00:00+07:00' })),
  'Jakarta sedang hujan sedang, paling deras sekitar 15.00 WIB.'));
test('judul: mulai pukul', () => assert.equal(
  headline(kota, prakiraan({ ...hujan, rain_start_at: '2026-12-29T13:00:00+07:00' })),
  'Jakarta diprakirakan hujan sedang mulai pukul 13.00, paling deras sekitar 15.00 WIB.'));

test('sumbangan ke skor risiko', () => {
  assert.equal(effect(0), 'Tidak menambah risiko');
  assert.equal(effect(9), 'Menambah sedikit');
  assert.equal(effect(19), 'Menambah cukup banyak');
  assert.equal(effect(20), 'Menambah banyak');
  assert.equal(addText(0, 30), 'Tidak menambah skor risiko (paling banyak 30)');
  assert.equal(addText(12, 30), 'Menambah skor risiko 12 (paling banyak 30)');
});

test('persentil dijelaskan dengan bahasa awam', () => {
  assert.equal(plainPct('20 mm, persentil 48 untuk 3 hari di bulan Des'),
    '20 mm, persentil 48 (lebih tinggi dari 48% catatan bulan Desember)');
  assert.equal(plainPct('tanpa angka'), 'tanpa angka');
});

test('nama sungai', () => {
  assert.equal(namaSungai('Ciliwung (Manggarai)'), 'Sungai Ciliwung (sekitar Manggarai)');
  assert.equal(namaSungai('Kali Garang (hulu)'), 'Kali Garang (hulu)');
});
