<script>
  import { hhmm } from '../lib/format.js';
  import { app } from '../lib/state.svelte.js';
  import Tag from './Tag.svelte';

  const bmkg = $derived(app.forecast?.bmkg);
</script>

<div class="river-head sec-head">
  <h3 id="bmkgTitle">Prakiraan BMKG{bmkg ? ` untuk ${bmkg.area}` : ''}</h3>
  <Tag cls="t-resmi" tebal="Resmi" teks={bmkg ? `dibuat pukul ${hhmm(bmkg.analysis_at)} ${app.forecast.tz_abbr}` : app.forecast ? 'belum tersedia' : ''} />
</div>
<div class="bmkg" id="bmkg">
  {#each bmkg?.blocks.slice(0, 8) ?? [] as b}
    <div><span>{hhmm(b.valid_at)}</span><b class={{ wet: /hujan|petir/i.test(b.weather_desc || '') }}>{b.weather_desc || '–'}</b></div>
  {/each}
</div>
