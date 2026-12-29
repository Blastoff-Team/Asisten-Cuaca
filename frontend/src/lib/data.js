import { buatPenjaga } from './penjaga.js';
import { app, warnOf } from './state.svelte.js';

export async function api(path) {
  const r = await fetch(path, { headers: { Accept: 'application/json' } });
  if (!r.ok) throw new Error(`${path}: HTTP ${r.status}`);
  return r.json();
}

const perSlug = (daftar) => Object.fromEntries(daftar.map((r) => [r.slug, r]));
const mintaPrakiraan = buatPenjaga(), mintaSungai = buatPenjaga();

export async function muatSemua() {
  try {
    // Indeks risiko, peluang hujan, dan peringatan boleh gagal tanpa menjatuhkan dasbor.
    const [cities, status, risk, rain, warn] = await Promise.all([
      api('/api/cities'), api('/api/status'),
      api('/api/risk').catch(() => null), api('/api/rain-outlook').catch(() => null), api('/api/warnings').catch(() => null),
    ]);
    Object.assign(app, { cities, status, warn });
    if (risk) { app.risk = perSlug(risk.cities); app.riskAt = risk.computed_at; }
    if (rain && rain.cities.length) { app.rain = perSlug(rain.cities); app.rainMeta = rain; }
    await pilihKota(app.sel || Math.max(0, cities.findIndex((c) => c.slug === 'jakarta')));
  } catch (e) { app.error = 'Gagal memuat data dari API: ' + e.message; }
  try { app.floods = await api('/api/floods'); } catch (e) { app.error = 'Gagal memuat laporan banjir: ' + e.message; }
}

export async function pilihKota(i) {
  const kota = app.cities[i];
  if (!kota) return;
  app.sel = i;
  const masihBerlaku = mintaPrakiraan();
  let f;
  try { f = await api(`/api/forecast/${kota.slug}`); } catch (e) {
    if (masihBerlaku()) app.error = 'Gagal memuat prakiraan: ' + e.message;
    return;
  }
  if (!masihBerlaku()) return; // pengguna sudah pindah kota
  app.forecast = f;
  app.intensity = Math.min(1.4, 0.12 + (f.summary?.total_mm || 0) / 45);
  muatSungai(kota.slug);
}

async function muatSungai(slug) {
  const masihBerlaku = mintaSungai();
  app.river = null;
  app.riverError = false;
  try {
    const rv = await api(`/api/river/${slug}?days=45`);
    if (masihBerlaku()) app.river = rv;
  } catch {
    if (masihBerlaku()) app.riverError = true;
  }
}

// ?mock=flood: data tiruan untuk menguji tampilan. ?mock=flood-bmkg menambah contoh peringatan BMKG.
const MOCK = new URLSearchParams(location.search).get('mock') || '';
function banjirTiruan() {
  const d = new Date(Date.now() + 864e5).toLocaleDateString('en-CA', { timeZone: 'Asia/Jakarta' });
  return { stale: false, target_date: d, cities: [{ location: 'jakarta', city: 'Jakarta', date: d, probability: 0.68, level: 'Tinggi', warning: true, drivers: [] }] };
}

export async function muatPrediksiBanjir() {
  try {
    const tiruan = MOCK.startsWith('flood');
    const data = tiruan ? banjirTiruan() : await api('/api/flood-outlook');
    // Baris Model B di Info teknis hanya berubah oleh data asli, bukan data tiruan.
    if (!tiruan && data.cities.length) app.outlook = data;
    app.floodDate = data.target_date;
    app.floodHit = data.stale ? [] : data.cities.filter((c) => c.warning);
  } catch { app.floodHit = []; }
}

// Peringatan dini resmi BMKG didahulukan daripada perkiraan model.
export function resmiUntuk(slug) {
  if (MOCK === 'flood-bmkg' && slug === 'jakarta') return 'CONTOH data tiruan, hujan lebat';
  const w = warnOf(slug);
  return w ? [...new Set(w.alerts.map((a) => a.event || a.headline))].join(', ') : '';
}

export function segarkan() {
  api('/api/status').then((st) => { app.status = st; }).catch(() => {});
  api('/api/warnings').then((w) => { app.warn = w; }).catch(() => {});
  muatPrediksiBanjir();
}
