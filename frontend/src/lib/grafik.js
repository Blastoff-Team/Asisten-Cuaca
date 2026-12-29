// Hitungan koordinat grafik, terpisah dari komponen supaya bisa dites tanpa browser.

export function geometriHujan(latest, previous) {
  if (!latest || !latest.hours.length) return null;
  const { hours } = latest;
  const sebelumnya = Object.fromEntries((previous ? previous.hours : []).map((h) => [h.valid_at, h.precip_mm]));
  const lat = hours.map((h) => h.precip_mm ?? 0), prev = hours.map((h) => sebelumnya[h.valid_at] ?? null);
  const W = 960, H = 230, T = 34, B = 26;
  const maxV = Math.max(2, Math.ceil(Math.max(...lat, ...prev.filter((v) => v != null)) / 2) * 2);
  const step = maxV <= 4 ? 1 : 2;
  const bw = W / hours.length;
  const len = (v) => (v / maxV) * (H - T - B);
  const grid = [];
  for (let v = step; v <= maxV; v += step) grid.push({ v, y: T + len(v) });
  const bars = hours.map((hour, i) => ({ x: i * bw, bw, hour, latest: lat[i], prev: prev[i], latestLen: len(lat[i]), prevLen: len(prev[i] ?? 0) }));
  const puncak = bars[lat.indexOf(Math.max(...lat))];
  return { W, H, T, grid, bars, peak: puncak.latest > 0 ? puncak : null };
}

export function geometriSungai(rv, lebar) {
  const { days } = rv;
  if (!days.length) return null;
  // Lebar viewBox = lebar kolom, supaya teks 12px tetap 12px di layar.
  const W = Math.max(280, Math.round(lebar || 440)), H = 220, L = 40, R = 8, T = 22, B = 26;
  const maxV = Math.max(...days.map((d) => d.discharge_m3s), rv.month_p90_m3s || 0) * 1.12;
  const step = [5, 10, 20, 25, 50, 100, 200, 500].find((st) => maxV / st <= 5) || 1000;
  const yMax = Math.max(step, Math.ceil(maxV / step) * step);
  const X = (i) => L + i / Math.max(1, days.length - 1) * (W - L - R);
  const Y = (v) => T + (1 - v / yMax) * (H - T - B);
  const grid = [];
  for (let v = 0; v <= yMax; v += step) grid.push({ v, y: Y(v) });
  const p50 = rv.month_p50_m3s, p90 = rv.month_p90_m3s;
  const band = p50 != null && p90 != null ? { y: Y(p90), height: Y(p50) - Y(p90), yMedian: Y(p50) } : null;
  const points = days.map((day, i) => ({ x: X(i), y: Y(day.discharge_m3s), day }));
  const path = (pts) => pts.length ? 'M' + pts.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' L') : '';
  const fi = days.findIndex((d) => d.is_forecast);
  const prakiraan = fi >= 0 ? points.slice(Math.max(0, fi - 1)) : [];
  const every = W < 400 ? 14 : W < 560 ? 10 : 7; // ±1 label per 80–90 px
  const akhir = days.length - 1;
  const ticks = points.flatMap((p, i) => {
    // Label terakhir selalu ada; label lain tidak boleh bertumpuk dengannya.
    if (i !== akhir && (i % every !== 0 || akhir - i < every * .6)) return [];
    return [{ x: p.x, date: p.day.date, anchor: i === 0 ? 'start' : i === akhir ? 'end' : 'middle' }];
  });
  return {
    W, H, L, R, T, B, grid, band, points, ticks,
    splitX: fi >= 0 ? X(fi) : null,
    histPath: path(points.filter((p) => !p.day.is_forecast)),
    forecastPath: prakiraan.length > 1 ? path(prakiraan) : '',
  };
}
