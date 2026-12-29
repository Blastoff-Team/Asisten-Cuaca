<script>
  import { dm, fmt, hhmm } from '../lib/format.js';
  import { app, kotaTampil, warnOf } from '../lib/state.svelte.js';
  import Tag from './Tag.svelte';

  const kota = $derived(kotaTampil());
  const alerts = $derived(kota ? warnOf(kota.slug)?.alerts ?? [] : []);
  const urlAman = (url) => /^https?:\/\//.test(url || '');
</script>

<div class="warn-box" id="warnBox" role="status" hidden={!alerts.length}>
  {#if alerts.length}
    <Tag cls="t-resmi" tebal="Resmi BMKG" teks="Peringatan dini cuaca · dibaca {hhmm(app.warn.last_fetch_at)} WIB" />
    {#each alerts as a (a.identifier)}
      <div class="w-item">
        <span class="w-ev">{a.event || a.headline}</span>
        <span class="w-meta">Berlaku {hhmm(a.effective_at)}–{hhmm(a.expires_at)} {app.forecast.tz_abbr} · {a.distance_km < 0.5 ? 'titik kota di dalam wilayah' : `±${fmt(a.distance_km)} km dari titik kota`}</span>
        <span class="w-meta">{a.places.slice(0, 8).join(', ')}{a.n_places > 8 ? ` dan ${a.n_places - 8} kecamatan lain` : ''}{#if urlAman(a.infographic_url)}{' · '}<a href={a.infographic_url} target="_blank" rel="noopener">infografis BMKG</a>{/if}</span>
      </div>
    {/each}
  {/if}
</div>
{#if app.warn && kota && !alerts.length}
  <p class="warn-none" id="warnNone">Tidak ada peringatan dini cuaca BMKG di sekitar {kota.city} (dibaca {dm(app.warn.last_fetch_at)} WIB{app.warn.stale ? ', mungkin sudah berubah' : ''}).</p>
{/if}
