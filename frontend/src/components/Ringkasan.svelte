<script>
  import { headline, rainWord, scalePos, SHADE } from '../lib/cuaca.js';
  import { fmt, hhmm, longDate } from '../lib/format.js';
  import { app, kotaTampil } from '../lib/state.svelte.js';
  import PeluangHujan from './PeluangHujan.svelte';
  import PeringatanBmkg from './PeringatanBmkg.svelte';
  import Tag from './Tag.svelte';

  const f = $derived(app.forecast);
  const s = $derived(f?.summary ?? {});
</script>

<div class="hero">
  <div>
    <p class="when" id="when">{#if f}{longDate(f.window_start, f.tz_abbr)}, {hhmm(f.window_start)} {f.tz_abbr}{:else}&nbsp;{/if}</p>
    <h1 id="headline">{f ? headline(kotaTampil(), f) : 'Memuat prakiraan…'}</h1>
    <p class="hero-src" id="heroSrc">{#if f?.latest}Dari prakiraan per jam <b>Open-Meteo</b> {hhmm(f.latest.issued_at)} {f.tz_abbr}{/if}</p>
    <PeringatanBmkg />
  </div>
  <div class="total">
    <div class="total-num total-word" id="totalNum">{f ? rainWord(s.category) : '–'}</div>
    <p class="total-cap"><span id="totalCap">{s.total_mm == null ? 'prakiraan hujan 24 jam ke depan' : `prakiraan 24 jam ke depan (${fmt(s.total_mm)} mm)`}</span><Tag cls="t-model" tebal="Open-Meteo" teks={!f ? '' : f.latest ? `diambil ${hhmm(f.latest.issued_at)}` : 'belum ada'} /></p>
    <div>
      <div class="scale">{#each SHADE as opacity}<i style:opacity></i>{/each}<span class="marker" id="marker" style:left="{scalePos(s.total_mm) * 100}%"></span></div>
      <div class="scale-labels"><span><b>Ringan</b>0,5–20</span><span><b>Sedang</b>20–50</span><span><b>Lebat</b>50–100</span><span><b>Sangat lebat</b>100–150</span><span><b>Ekstrem</b>&gt;150 mm</span></div>
      <p class="muted note-sm">Milimeter (mm) = tinggi air hujan yang terkumpul. Total di sini untuk 24 jam.</p>
    </div>
    <PeluangHujan />
  </div>
</div>
