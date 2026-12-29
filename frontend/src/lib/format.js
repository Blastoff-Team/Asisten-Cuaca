const ENTITAS = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
// Hanya untuk string HTML yang diminta Leaflet; di komponen Svelte teks sudah di-escape otomatis.
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ENTITAS[c]);

export const fmt = (n, d = 1) => n == null ? '–' : Number(n).toFixed(d).replace('.', ',');
export const pct = (p) => p == null ? '–' : (p < 0.01 ? '<1' : Math.round(p * 100)) + '%';
export const cap = (s) => s ? s[0].toUpperCase() + s.slice(1) : s;

const IANA = { WIB: 'Asia/Jakarta', WITA: 'Asia/Makassar', WIT: 'Asia/Jayapura' };
const BULAN = ['', 'Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];

// ISO dari API sudah dalam zona lokal lokasi, jadi jam diambil langsung dari teksnya.
export const hhmm = (iso) => iso ? iso.slice(11, 16).replace(':', '.') : '–';
export const dm = (iso) => iso ? `${+iso.slice(8, 10)} ${BULAN[+iso.slice(5, 7)]} ${hhmm(iso)}` : '–';
export const longDate = (iso, abbr) => new Intl.DateTimeFormat('id-ID', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: IANA[abbr] || 'Asia/Jakarta' }).format(new Date(iso));
export const shortDate = (iso) => new Intl.DateTimeFormat('id-ID', { day: 'numeric', month: 'short', timeZone: 'Asia/Jakarta' }).format(new Date(iso));
// Tanggal tanpa jam (YYYY-MM-DD): dipatok tengah hari WIB supaya tidak bergeser.
export const hariTanggal = (tanggal) => shortDate(tanggal + 'T12:00:00+07:00');

export function ago(iso, now = Date.now()) {
  if (!iso) return 'belum ada';
  const m = Math.round((now - new Date(iso)) / 60000);
  if (m < 1) return 'baru saja';
  if (m < 60) return m + ' menit lalu';
  const h = Math.round(m / 60);
  if (h < 48) return h + ' jam lalu';
  return Math.round(h / 24) + ' hari lalu';
}

// Untuk canvas dan Leaflet, yang tidak mengerti var(--nama).
export const cssVar = (nama) => getComputedStyle(document.documentElement).getPropertyValue(nama).trim();
