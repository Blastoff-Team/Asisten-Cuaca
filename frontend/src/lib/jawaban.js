// Markdown sederhana dari jawaban agen: paragraf, daftar, **tebal**, dan [Label] → tag sumber.
// Hasilnya data, bukan HTML, supaya teks dari LLM selalu di-escape Svelte.
const LABEL_CLS = [[/resmi bmkg/i, 't-resmi'], [/panduan/i, 't-resmi'], [/prediksi/i, 't-pred'], [/warga/i, 't-warga'], [/model|open-meteo|glofas/i, 't-model']];
export const labelCls = (t) => (LABEL_CLS.find(([rx]) => rx.test(t)) || [null, 't-model'])[1];

export const TOOL_NAMES = {
  get_weather_forecast: 'prakiraan kota', get_cities_overview: 'ringkasan 8 kota', get_rain_chance_tomorrow: 'kemungkinan hujan besok',
  get_flood_risk: 'risiko banjir', get_river_conditions: 'aliran sungai', get_flood_reports: 'laporan warga',
  get_rain_history: 'riwayat hujan', get_official_warnings: 'peringatan BMKG', get_prediction_accuracy: 'ketepatan prediksi', search_preparedness_guide: 'panduan resmi',
};
export const argText = (a) => Object.entries(a || {}).map(([k, v]) => `${k}=${JSON.stringify(v)}`).join(', ');

function uraiBaris(teks) {
  const parts = [];
  let akhir = 0;
  for (const m of teks.matchAll(/\*\*(.+?)\*\*|\[([^\]\n]{3,90})\]/g)) {
    if (m.index > akhir) parts.push({ type: 'text', text: teks.slice(akhir, m.index) });
    parts.push(m[1] ? { type: 'bold', parts: uraiBaris(m[1]) } : { type: 'label', text: m[2], cls: labelCls(m[2]) });
    akhir = m.index + m[0].length;
  }
  if (akhir < teks.length) parts.push({ type: 'text', text: teks.slice(akhir) });
  return parts;
}

export function uraiJawaban(teks) {
  const blok = [];
  let daftar = null;
  for (const mentah of teks.split('\n')) {
    const baris = mentah.trim();
    const m = baris.match(/^[-*•]\s+(.*)$/) || baris.match(/^\d+[.)]\s+(.*)$/);
    if (m) {
      if (!daftar) { daftar = { type: 'ul', items: [] }; blok.push(daftar); }
      daftar.items.push(uraiBaris(m[1]));
      continue;
    }
    daftar = null;
    if (baris) blok.push({ type: 'p', parts: uraiBaris(baris) });
  }
  return blok;
}
