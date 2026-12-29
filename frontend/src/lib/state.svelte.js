// State bersama seluruh halaman. Yang mengubahnya hanya data.js dan routing di App.svelte.
export const app = $state({
  view: 'dasbor',
  error: '',
  cities: [], sel: 0,
  risk: {}, riskAt: null,
  rain: {}, rainMeta: null,
  warn: null, status: null, forecast: null,
  river: null, riverError: false,
  floods: null,
  outlook: null, floodHit: [], floodDate: null,
  intensity: 0.4,
});

// Kota yang prakiraannya sedang tampil. Selama respons kota baru ditunggu, ini masih kota sebelumnya,
// jadi semua bagian dasbor berganti bersamaan.
export const kotaTampil = () => app.forecast && app.cities.find((c) => c.slug === app.forecast.slug);

export function warnOf(slug) {
  return (app.warn && app.warn.cities.find((c) => c.slug === slug)) || null;
}
