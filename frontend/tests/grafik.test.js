import assert from 'node:assert/strict';
import { test } from 'node:test';
import { geometriHujan, geometriSungai } from '../src/lib/grafik.js';

const jam = (h, precip_mm) => ({ valid_at: `2026-12-29T0${h}:00:00+07:00`, precip_mm, precip_prob_pct: null });
const hari = (d, discharge_m3s, is_forecast) => ({ date: `2026-12-${d}`, discharge_m3s, is_forecast });
const adaNaN = (o) => /NaN|null/.test(JSON.stringify(o));

test('hujan: nilai kosong digambar 0, tanpa prakiraan sebelumnya', () => {
  const g = geometriHujan({ hours: [jam(7, null), jam(8, 3)] }, null);
  assert.equal(g.bars[0].latest, 0);
  assert.equal(g.bars[1].prev, null);
  assert.equal(adaNaN(g.bars.map((b) => [b.x, b.bw, b.latestLen, b.prevLen])), false);
  assert.equal(g.peak, g.bars[1]);
});

test('hujan: skala mencakup prakiraan sebelumnya yang lebih deras', () => {
  const g = geometriHujan({ hours: [jam(7, 1)] }, { hours: [jam(7, 9)] });
  assert.deepEqual(g.grid.map((k) => k.v), [2, 4, 6, 8, 10]);
  assert.equal(g.bars[0].prev, 9);
});

test('hujan: semua kering, tanpa puncak', () => assert.equal(geometriHujan({ hours: [jam(7, 0)] }, null).peak, null));

test('hujan: tanpa data', () => {
  assert.equal(geometriHujan({ hours: [] }, null), null);
  assert.equal(geometriHujan(null, null), null);
});

test('sungai: tanpa kisaran normal, satu hari, lebar belum diketahui', () => {
  const g = geometriSungai({ days: [hari(29, 4, false)], month_p50_m3s: null, month_p90_m3s: null }, 0);
  assert.equal(g.W, 440);
  assert.equal(g.band, null);
  assert.equal(g.splitX, null);
  assert.equal(g.forecastPath, '');
  assert.equal(adaNaN([g.histPath, g.points.map((p) => [p.x, p.y])]), false);
});

test('sungai: garis prakiraan menyambung dari hari riwayat terakhir', () => {
  const g = geometriSungai({ days: [hari(27, 4, false), hari(28, 5, false), hari(29, 6, true)],
    month_p50_m3s: 3, month_p90_m3s: 8 }, 600);
  assert.equal(g.W, 600);
  assert.equal(g.splitX, g.points[2].x);
  assert.ok(g.forecastPath.startsWith(`M${g.points[1].x.toFixed(1)},`));
  assert.ok(g.band.height > 0);
});

test('sungai: tanpa data', () => assert.equal(geometriSungai({ days: [] }, 400), null));
