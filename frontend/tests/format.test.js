import assert from 'node:assert/strict';
import { test } from 'node:test';
import { ago, cap, dm, esc, fmt, hariTanggal, hhmm, longDate, pct, shortDate } from '../src/lib/format.js';

test('angka memakai koma, data kosong jadi strip', () => {
  assert.equal(fmt(12.34), '12,3');
  assert.equal(fmt(-6.2, 3), '-6,200');
  assert.equal(fmt(null), '–');
});

test('persen: di bawah 1% tidak dibulatkan jadi 0', () => {
  assert.equal(pct(0.004), '<1%');
  assert.equal(pct(0.68), '68%');
  assert.equal(pct(null), '–');
});

test('jam dan tanggal diambil dari teks ISO lokal', () => {
  assert.equal(hhmm('2026-12-29T07:05:00+07:00'), '07.05');
  assert.equal(hhmm(null), '–');
  assert.equal(dm('2026-12-09T07:05:00+07:00'), '9 Des 07.05');
  assert.equal(dm(null), '–');
});

test('tanggal ditampilkan di zona waktu Indonesia', () => {
  assert.equal(shortDate('2026-12-28T20:00:00Z'), '29 Des');
  assert.equal(hariTanggal('2026-12-29'), '29 Des');
  assert.equal(longDate('2026-12-28T16:30:00Z', 'WITA'), 'Selasa, 29 Desember 2026');
});

test('ago', () => {
  const now = Date.parse('2026-12-29T12:00:00Z');
  assert.equal(ago('2026-12-29T11:59:50Z', now), 'baru saja');
  assert.equal(ago('2026-12-29T11:30:00Z', now), '30 menit lalu');
  assert.equal(ago('2026-12-29T09:00:00Z', now), '3 jam lalu');
  assert.equal(ago('2026-12-26T12:00:00Z', now), '3 hari lalu');
  assert.equal(ago(null, now), 'belum ada');
});

test('esc menutup semua karakter HTML', () => {
  assert.equal(esc(`<img src="x" onerror='a&b'>`), '&lt;img src=&quot;x&quot; onerror=&#39;a&amp;b&#39;&gt;');
  assert.equal(esc(null), '');
});

test('cap', () => assert.equal(cap('hujan ringan'), 'Hujan ringan'));
