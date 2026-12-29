import { hhmm } from './format.js';

export const SHADE = [.16, .32, .52, .74, .95];
export const LEVEL_VAR = { Rendah: '--low', Sedang: '--mid', Tinggi: '--high' };
export const MONTHS = ['', 'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'];
export const CHANCE_NOTE = {
  Rendah: 'saat diuji, sekitar 1 dari 70 hari seperti ini benar-benar hujan sedang atau lebat',
  Sedang: 'saat diuji, sekitar 1 dari 5 hari seperti ini benar-benar hujan sedang atau lebat',
  Tinggi: 'saat diuji, sekitar 1 dari 2 hari seperti ini benar-benar hujan sedang atau lebat',
};
export const RISK_MEANING = {
  Rendah: 'Saat ini belum ada tanda kuat akan banjir. Tetap cek lagi bila hujan turun lama.',
  Sedang: 'Ada tanda yang perlu diwaspadai. Pantau cuaca dan info dari BMKG atau BPBD.',
  Tinggi: 'Banyak tanda mengarah ke banjir. Siapkan barang penting dan ikuti arahan BPBD.',
};
export const COMP_NAME = {
  rain_72h: 'Hujan 3 hari terakhir', forecast: 'Prakiraan hujan 24 jam ke depan', river: 'Aliran sungai', flood_freq: 'Seberapa sering dilaporkan banjir',
};

const BATAS = [0.5, 20, 50, 100, 150, 250];
// Posisi 0–1 di skala kategori BMKG; tiap kategori selebar 1/5.
export function scalePos(mm) {
  if (mm == null || mm < 0.5) return 0;
  for (let i = 0; i < 5; i++) if (mm < BATAS[i + 1]) return (i + (mm - BATAS[i]) / (BATAS[i + 1] - BATAS[i])) / 5;
  return 1;
}

export const chanceWord = (level) => ({ Rendah: 'Kecil kemungkinannya', Sedang: 'Ada kemungkinan', Tinggi: 'Cukup mungkin' }[level] || level);
export const rainWord = (kategori) => !kategori ? 'Belum ada data' : kategori === 'tidak hujan' ? 'Tidak hujan' : 'Hujan ' + kategori;

export function headline(kota, f) {
  const s = f.summary;
  if (!s || s.total_mm == null) return `Prakiraan ${kota.city} belum tersedia.`;
  if (s.category === 'tidak hujan') return `${kota.city} diprakirakan tidak hujan dalam 24 jam ke depan.`;
  const cat = 'hujan ' + s.category;
  const peak = s.peak_at ? `, paling deras sekitar ${hhmm(s.peak_at)} ${f.tz_abbr}` : '';
  if (!s.rain_start_at) return `${kota.city} diprakirakan ${cat} sesekali${peak}.`;
  if (s.rain_start_at === f.window_start) return `${kota.city} sedang ${cat}${peak}.`;
  return `${kota.city} diprakirakan ${cat} mulai pukul ${hhmm(s.rain_start_at)}${peak}.`;
}

// poin = sumbangan ke skor 0–100 (bobot × skor komponen), jadi komponen berbobot kecil tidak tampak "menambah banyak".
export const effect = (poin) => poin < 1 ? 'Tidak menambah risiko' : poin < 10 ? 'Menambah sedikit' : poin < 20 ? 'Menambah cukup banyak' : 'Menambah banyak';
export const addText = (n, max) => n ? `Menambah skor risiko ${n} (paling banyak ${max})` : `Tidak menambah skor risiko (paling banyak ${max})`;

const BULAN_PENJANG = Object.fromEntries(MONTHS.slice(1).map((m) => [m === 'Agustus' ? 'Agu' : m.slice(0, 3), m]));
export const plainPct = (teks) => teks.replace(/persentil (\d+) untuk (?:3 hari di )?bulan (\w+)/,
  (_, n, m) => `persentil ${n} (lebih tinggi dari ${n}% catatan bulan ${BULAN_PENJANG[m] || m})`);

export const namaSungai = (teks) => (/^(Kali|Sungai) /.test(teks) ? '' : 'Sungai ') + teks.replace(/\((?!hulu\))/, '(sekitar ');
