import assert from 'node:assert/strict';
import { test } from 'node:test';
import { popupKota, popupLaporan, popupPeringatan } from '../src/lib/popup.js';

const JAHAT = '<img src=x onerror=alert(1)>';
const kota = { slug: 'bogor', city: 'Bogor', tz_abbr: 'WIB', total_24h_mm: 6.1, category: 'ringan', bmkg_now: 'Berawan' };
const jam = { valid_at: '2026-12-29T17:00:00+07:00', precip_mm: 2.4, precip_prob_pct: 71.6 };

test('popup kota memuat angka, prediksi, dan tombol dasbor', () => {
  const html = popupKota(kota, jam, { level: 'Sedang' }, { level: 'Rendah' });
  assert.ok(html.includes('<b>6,1 mm</b> dalam 24 jam (hujan ringan)'));
  assert.ok(html.includes('Pukul 17.00 WIB · Laju hujan: 2,4 mm/jam, peluang 72%'));
  assert.ok(html.includes('ada kemungkinan') && html.includes('rendah'));
  assert.ok(html.includes('data-slug="bogor"'));
});

test('popup kota tanpa data jam dan prediksi', () => {
  const html = popupKota({ ...kota, category: null, total_24h_mm: null }, undefined, undefined, undefined);
  assert.ok(html.includes('Pukul – WIB · Laju hujan: – mm/jam'));
  assert.ok(!html.includes('undefined') && !html.includes('Risiko banjir'));
});

test('teks dari luar selalu di-escape', () => {
  const laporan = { created_at: jam.valid_at, region: JAHAT, text: JAHAT, flood_depth_cm: 30 };
  for (const html of [popupKota({ ...kota, city: JAHAT, bmkg_now: JAHAT }, jam), popupLaporan(laporan), popupPeringatan({ headline: JAHAT, expires_at: jam.valid_at })]) {
    assert.ok(!html.includes('<img') && html.includes('&lt;img'));
  }
  assert.ok(popupLaporan(laporan).includes('Kedalaman 30 cm'));
});
