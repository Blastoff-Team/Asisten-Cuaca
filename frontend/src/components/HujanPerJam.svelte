<script>
  // Tirai hujan: batang menggantung dari awan, makin panjang makin deras.
  import { fmt, hhmm } from '../lib/format.js';
  import { geometriHujan } from '../lib/grafik.js';
  import { app, kotaTampil } from '../lib/state.svelte.js';
  import PrakiraanBmkg from './PrakiraanBmkg.svelte';
  import Tag from './Tag.svelte';

  const f = $derived(app.forecast);
  const s = $derived(f?.summary ?? {});
  const g = $derived(f && geometriHujan(f.latest, f.previous));
  const bisaDibandingkan = $derived(f?.previous && s.previous_total_mm != null && s.total_mm != null);
  const selisih = $derived(s.total_mm - s.previous_total_mm);

  let disorot = $state(-1);
  // Angka terakhir tetap terbaca setelah kursor pergi, sampai prakiraan berganti.
  let dibaca = $state.raw({ f: null, bar: null });
  const terbaca = $derived(dibaca.f === f ? dibaca.bar : null);
  function baca(i) { disorot = i; dibaca = { f, bar: g.bars[i] }; }
</script>

<div class="curtain">
  <div class="curtain-head">
    <h2 id="curtainTitle">{f ? `Hujan per jam di ${kotaTampil().city}` : 'Hujan per jam'}</h2>
    <Tag cls="t-model" tebal="Open-Meteo" teks={f?.latest ? `diambil ${hhmm(f.latest.issued_at)} ${f.tz_abbr}` : ''} />
  </div>
  <p class="change" id="change">
    {#if bisaDibandingkan}
      Prakiraan hujan 24 jam ke depan
      <em>{Math.abs(selisih) < 0.05 ? `tetap ${fmt(s.total_mm)} mm` : `${selisih > 0 ? 'naik' : 'turun'} dari ${fmt(s.previous_total_mm)} menjadi ${fmt(s.total_mm)} mm`}</em>
      (dibanding prakiraan pukul {hhmm(f.previous.issued_at)}){#if s.peak_at && s.previous_peak_at && s.peak_at !== s.previous_peak_at}. Jam paling deras <em>berubah dari {hhmm(s.previous_peak_at)} menjadi {hhmm(s.peak_at)}</em>{/if}.
    {:else if f}
      Belum ada prakiraan sebelumnya untuk dibandingkan.
    {/if}
  </p>
  <div class="readout" id="readout" aria-live="polite">
    {#if terbaca}
      {hhmm(terbaca.hour.valid_at)} {f.tz_abbr}: {fmt(terbaca.hour.precip_mm)} mm{terbaca.hour.precip_prob_pct != null ? ` (peluang ${Math.round(terbaca.hour.precip_prob_pct)}%)` : ''}{f.previous ? `, prakiraan sebelumnya ${terbaca.prev == null ? '–' : `${fmt(terbaca.prev)} mm`}` : ''}
    {:else if f}
      {g ? 'Arahkan kursor ke batang untuk angka per jam.' : 'Belum ada prakiraan per jam.'}
    {/if}
  </div>
  <div id="curtain">
    {#if g}
      <svg viewBox="0 0 {g.W} {g.H}" role="img" aria-label="Hujan per jam, 24 jam ke depan">
        <defs><linearGradient id="drip" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="var(--rain)" stop-opacity=".95" /><stop offset="1" stop-color="var(--rain)" stop-opacity=".3" />
        </linearGradient></defs>
        {#each g.grid as { v, y }}
          <line x1="0" x2={g.W} y1={y} y2={y} stroke="var(--ink)" stroke-opacity=".07" />
          <text x={g.W} y={y - 4} text-anchor="end" font-size="12" fill="var(--ink-3)">{v} mm/jam</text>
        {/each}
        <line x1="0" x2={g.W} y1={g.T} y2={g.T} stroke="var(--ink-2)" stroke-width="1.5" />
        {#each g.bars as b, i}
          {#if i % 3 === 0}
            <text x={b.x + 2} y={g.T - 12} font-size="13" fill="var(--ink-2)">{hhmm(b.hour.valid_at)}</text>
            <line x1={b.x + 1} x2={b.x + 1} y1={g.T - 6} y2={g.T} stroke="var(--ink-2)" />
          {/if}
          {#if b.latest > 0}
            <rect x={b.x + b.bw * .22} y={g.T + 1} width={b.bw * .56} height={Math.max(2, b.latestLen)} fill="url(#drip)" rx={Math.min(b.bw * .28, Math.max(1, b.latestLen / 2))} />
          {/if}
          {#if b.prev > 0}
            <line x1={b.x + b.bw * .12} x2={b.x + b.bw * .88} y1={g.T + b.prevLen} y2={g.T + b.prevLen} stroke="var(--ink)" stroke-width="2" />
          {/if}
        {/each}
        {#if g.peak}
          <text x={g.peak.x + g.peak.bw / 2} y={g.T + g.peak.latestLen + 18} text-anchor="middle" font-size="15" font-weight="700" fill="var(--ink)" stroke="var(--sky)" stroke-width="5" paint-order="stroke">{fmt(g.peak.latest)} mm</text>
        {/if}
        {#each g.bars as b, i}
          <rect role="presentation" x={b.x} y="0" width={b.bw} height={g.H} fill={disorot === i ? 'rgba(231,237,240,.05)' : 'transparent'}
            onmouseenter={() => baca(i)} onmouseleave={() => { disorot = -1; }} />
        {/each}
      </svg>
    {/if}
  </div>
  <div class="legend">
    <span><svg class="key" width="14" height="18" aria-hidden="true"><rect x="2" y="0" width="10" height="18" rx="5" fill="var(--rain)" opacity=".8" /></svg><span>Prakiraan terbaru{f?.latest ? ` (${hhmm(f.latest.issued_at)})` : ''}</span></span>
    <span><svg class="key" width="18" height="10" aria-hidden="true"><line x1="0" y1="5" x2="18" y2="5" stroke="var(--ink)" stroke-width="2" /></svg><span>{!f ? 'Prakiraan sebelumnya' : f.previous ? `Prakiraan sebelumnya (${hhmm(f.previous.issued_at)})` : 'Belum ada prakiraan sebelumnya'}</span></span>
    <span>Batang makin panjang = hujan makin deras</span>
  </div>
  <PrakiraanBmkg />
</div>
