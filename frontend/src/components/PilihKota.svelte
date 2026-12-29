<script>
  import { pilihKota } from '../lib/data.js';
  import { app, warnOf } from '../lib/state.svelte.js';

  const jumlahPeringatan = (slug) => warnOf(slug)?.alerts.length ?? 0;
</script>

<div class="cities" id="cityTabs" role="group" aria-label="Pilih kota">
  {#each app.cities as c, i (c.slug)}
    {const n = $derived(jumlahPeringatan(c.slug))}
    <button type="button" class={{ 'has-warn': n > 0 }} aria-pressed={i === app.sel} onclick={() => pilihKota(i)}
      title={n ? `Ada ${n} peringatan dini BMKG di sekitar ${c.city}` : undefined}>{c.city}</button>
  {/each}
</div>
<p class="muted warn-legend" hidden={!app.cities.some((c) => jumlahPeringatan(c.slug))}><span style="color:var(--mid)" aria-hidden="true">●</span> = ada peringatan dini cuaca BMKG di sekitar kota ini</p>
