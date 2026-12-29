// Isi popup Leaflet berupa string HTML, jadi setiap teks dari API wajib lewat esc().
import { chanceWord } from './cuaca.js';
import { esc, fmt, hhmm, shortDate } from './format.js';

export function popupKota(c, jam, rain, risk) {
  const h = jam || {};
  const kategori = c.category ? ` (${c.category === 'tidak hujan' ? '' : 'hujan '}${esc(c.category)})` : '';
  return `<h4>${esc(c.city)}</h4>` +
    `<b>${fmt(c.total_24h_mm)} mm</b> dalam 24 jam${kategori}<br>` +
    `Pukul ${esc(hhmm(h.valid_at))} ${esc(c.tz_abbr)} · Laju hujan: ${fmt(h.precip_mm)} mm/jam${h.precip_prob_pct != null ? `, peluang ${Math.round(h.precip_prob_pct)}%` : ''}<br>` +
    `<span style="color:var(--src-resmi)">BMKG sekarang:</span> ${esc(c.bmkg_now || '–')}<br>` +
    (rain ? `<span style="color:var(--src-pred)">Hujan sedang–lebat besok:</span> ${esc(chanceWord(rain.level).toLowerCase())}<br>` : '') +
    (risk?.level ? `<span style="color:var(--src-pred)">Risiko banjir:</span> ${esc(risk.level.toLowerCase())}<br>` : '') +
    `<button class="pbtn" type="button" data-slug="${esc(c.slug)}">Buka di dasbor</button>`;
}

export const popupLaporan = (rp) =>
  `<b>${esc(shortDate(rp.created_at))}, ${esc(hhmm(rp.created_at))} WIB</b> · ${esc(rp.region)}<br>` +
  `${esc((rp.text || 'Tanpa keterangan').slice(0, 200))}${rp.flood_depth_cm != null ? `<br>Kedalaman ${esc(rp.flood_depth_cm)} cm` : ''}<br>` +
  '<span style="color:var(--src-warga)">Laporan warga, belum terverifikasi</span>';

export const popupPeringatan = (p) => `<b>${esc(p.headline || p.event)}</b><br>` +
  `<span style="color:var(--src-resmi)">Resmi BMKG</span> · berlaku s.d. ${esc(hhmm(p.expires_at))}`;
