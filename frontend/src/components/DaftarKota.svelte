<script>
  import { chanceWord, LEVEL_VAR, rainWord, scalePos, SHADE } from '../lib/cuaca.js';
  import { pilihKota } from '../lib/data.js';
  import { fmt, hhmm } from '../lib/format.js';
  import { app } from '../lib/state.svelte.js';

  function buka(i) {
    pilihKota(i);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
</script>

<div class="others" id="others">
  {#each app.cities as c, i (c.slug)}
    {const rain = $derived(app.rain[c.slug])}
    {const risk = $derived(app.risk[c.slug])}
    <button type="button" class="city-row" aria-label="{c.city}, {fmt(c.total_24h_mm)} mm" aria-pressed={i === app.sel} onclick={() => buka(i)}>
      <span class="cn">{c.city}</span><span class="mm">{fmt(c.total_24h_mm)}<small>mm hujan</small></span>
      <span class="mini">{#each SHADE as o}<i style:opacity={o * .5}></i>{/each}<span class="dot" style:left="{scalePos(c.total_24h_mm) * 100}%"></span></span>
      <span class="sub">{rainWord(c.category)}{c.peak_at ? ` · puncak ${hhmm(c.peak_at)} ${c.tz_abbr}` : ''}</span>
      {#if rain}<span class="sub"><span class="rl" style:--lv="var({LEVEL_VAR[rain.level]})">Hujan sedang–lebat besok: {chanceWord(rain.level).toLowerCase()}</span></span>{/if}
      {#if risk?.level}<span class="sub"><span class="rl" style:--lv="var({LEVEL_VAR[risk.level]})">Risiko banjir {risk.level.toLowerCase()}</span></span>{/if}
    </button>
  {/each}
</div>
