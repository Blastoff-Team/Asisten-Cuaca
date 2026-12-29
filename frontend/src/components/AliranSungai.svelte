<script>
  // Debit sungai: riwayat + prakiraan, dengan pita kisaran normal bulan berjalan.
  import { MONTHS, namaSungai } from '../lib/cuaca.js';
  import { fmt, hariTanggal } from '../lib/format.js';
  import { geometriSungai } from '../lib/grafik.js';
  import { app } from '../lib/state.svelte.js';
  import Tag from './Tag.svelte';

  let lebar = $state(0);
  const rv = $derived(app.river);
  const g = $derived(rv && geometriSungai(rv, lebar));
  const terakhir = $derived(rv && rv.days.filter((d) => !d.is_forecast).pop());

  let sorot = $state(-1);
  const titik = $derived(g?.points[sorot]);

  function gerak(e) {
    const kotak = e.currentTarget.getBoundingClientRect();
    const i = Math.round((e.clientX - kotak.left) / kotak.width * (g.points.length - 1));
    sorot = Math.max(0, Math.min(g.points.length - 1, i));
  }
  const banding = (v) => !rv.month_p50_m3s ? '' : v >= rv.month_p90_m3s ? ' · jauh lebih besar dari biasanya'
    : v >= rv.month_p50_m3s ? ' · agak lebih besar dari biasanya' : ' · tidak lebih besar dari biasanya';
</script>

<div class="river-box">
  <div class="river-head">
    <h3 id="riverTitle">{rv ? `Aliran air ${namaSungai(rv.river)}` : 'Aliran sungai'}</h3>
    <Tag cls="t-model" tebal="GloFAS" teks={rv ? `${terakhir ? `s.d. ${hariTanggal(terakhir.date)} ` : ''}+ prakiraan` : ''} />
  </div>
  <div class="readout" id="riverReadout">
    {#if titik}
      {hariTanggal(titik.day.date)}: {fmt(titik.day.discharge_m3s)} m³/detik{titik.day.is_forecast ? ' (prakiraan)' : ''}{banding(titik.day.discharge_m3s)}
    {:else if g}
      Sentuh atau arahkan kursor ke grafik untuk angka per hari.
    {/if}
  </div>
  <div id="river" bind:clientWidth={lebar}>
    {#if g}
      <svg viewBox="0 0 {g.W} {g.H}" role="img" aria-label="Debit harian {rv.river}, {rv.days.length} hari termasuk prakiraan">
        {#each g.grid as { v, y }}
          <line x1={g.L} x2={g.W - g.R} y1={y} y2={y} stroke="var(--ink)" stroke-opacity={v === 0 ? .25 : .07} />
          <text x={g.L - 8} y={y + 4} text-anchor="end" font-size="12" fill="var(--ink-3)">{v}</text>
        {/each}
        <text x={g.L - 8} y={g.T - 12} text-anchor="end" font-size="11" fill="var(--ink-3)">m³/detik</text>
        {#if g.band}
          <rect x={g.L} y={g.band.y} width={g.W - g.L - g.R} height={g.band.height} fill="var(--rain)" fill-opacity=".1" />
          <line x1={g.L} x2={g.W - g.R} y1={g.band.yMedian} y2={g.band.yMedian} stroke="var(--rain)" stroke-opacity=".35" stroke-dasharray="2 4" />
          <text x={g.L + 6} y={g.band.y - 6} font-size="12" fill="var(--ink-2)">kisaran biasa bulan {MONTHS[new Date().getMonth() + 1]}</text>
        {/if}
        {#if g.splitX != null}
          <line x1={g.splitX} x2={g.splitX} y1={g.T} y2={g.H - g.B} stroke="var(--ink-2)" stroke-opacity=".5" />
          <text x={g.splitX - 5} y={g.T - 8} text-anchor="end" font-size="12" fill="var(--ink-2)">prakiraan →</text>
        {/if}
        {#if g.histPath}<path d={g.histPath} fill="none" stroke="var(--rain)" stroke-width="2" stroke-linejoin="round" />{/if}
        {#if g.forecastPath}<path d={g.forecastPath} fill="none" stroke="var(--rain)" stroke-width="2" stroke-dasharray="5 4" stroke-linejoin="round" />{/if}
        {#each g.ticks as t}<text x={t.x} y={g.H - 6} text-anchor={t.anchor} font-size="12" fill="var(--ink-3)">{hariTanggal(t.date)}</text>{/each}
        {#if titik}
          <line x1={titik.x} x2={titik.x} y1={g.T} y2={g.H - g.B} stroke="var(--ink)" stroke-opacity=".35" />
          <circle cx={titik.x} cy={titik.y} r="4.5" fill="var(--rain)" stroke="var(--water)" stroke-width="2" />
        {/if}
        <rect role="presentation" x={g.L} y="0" width={g.W - g.L - g.R} height={g.H} fill="transparent" onmousemove={gerak} onmouseleave={() => { sorot = -1; }} />
      </svg>
    {/if}
  </div>
  <p class="river-note" id="riverNote" title={rv ? `Sel ${fmt(rv.lat, 3)}, ${fmt(rv.lon, 3)}. ${rv.note || ''}` : undefined}>
    {#if rv}Makin tinggi garisnya, makin banyak air mengalir. Ini perkiraan komputer, bukan hasil ukur di pintu air.{:else if app.riverError}Data aliran sungai belum tersedia.{/if}
  </p>
</div>
