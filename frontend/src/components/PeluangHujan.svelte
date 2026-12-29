<script>
  import { CHANCE_NOTE, chanceWord } from '../lib/cuaca.js';
  import { hhmm, pct } from '../lib/format.js';
  import { app } from '../lib/state.svelte.js';
  import Tag from './Tag.svelte';

  const r = $derived(app.forecast && app.rain[app.forecast.slug]);
  const meta = $derived(app.rainMeta);
  const hari = $derived(meta && new Intl.DateTimeFormat('id-ID', { weekday: 'long', day: 'numeric', month: 'short', timeZone: 'Asia/Jakarta' }).format(new Date(meta.target_date + 'T12:00:00+07:00')));
</script>

{#if r}
  <div class="chance" id="chance" title="{chanceWord(r.level)}: {CHANCE_NOTE[r.level]}. Ini bukan kemungkinan turun hujan sama sekali.">
    <strong>{pct(r.prob)}</strong>
    <span class="lvl lv-{r.level}">{chanceWord(r.level)}</span>
    <span class="chance-cap">hujan sedang sampai lebat {meta.stale ? hari : `besok, ${hari}`}</span>
    <Tag cls="t-pred" tebal="Prediksi SIAGA NUSA" teks="dibuat {hhmm(r.issued_at)} WIB{meta.stale ? ' · belum diperbarui untuk besok' : ''}"
      title="Model A v{meta.model_version}: peluang total hujan ≥20 mm (00–24 WIB)" />
  </div>
{:else}
  <div class="chance" id="chance" title="Kemungkinan besok turun hujan sedang sampai lebat. Bukan kemungkinan turun hujan sama sekali.">
    <strong>–</strong>
    <span class="lvl">{app.forecast ? 'Belum ada prediksi' : 'Memuat…'}</span>
    <span class="chance-cap">kemungkinan hujan sedang sampai lebat besok</span>
    <Tag cls="t-pred" tebal="Prediksi SIAGA NUSA" teks={app.forecast ? 'belum tersedia' : ''} />
  </div>
{/if}
