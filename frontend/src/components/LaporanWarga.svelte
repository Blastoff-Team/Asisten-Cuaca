<script>
  import { ago, hhmm, shortDate } from '../lib/format.js';
  import { app } from '../lib/state.svelte.js';
  import Tag from './Tag.svelte';

  const terakhir = $derived(app.floods?.latest_report_at);
</script>

<div>
  <div class="feed-head" id="laporan-warga">
    <h3>Laporan warga terbaru</h3>
    <Tag id="feedTag" cls="t-warga" tebal="PetaBencana" teks={app.floods ? `${terakhir ? `terakhir ${shortDate(terakhir)} · ${ago(terakhir)}` : ''} · belum terverifikasi` : ''} />
  </div>
  <div class="feed" id="feed">
    {#each app.floods?.recent.slice(0, 9) ?? [] as rp}
      <div>
        <time>{shortDate(rp.created_at)}<br>{hhmm(rp.created_at)}</time>
        <span>{(rp.text || 'Tanpa keterangan').slice(0, 120)}{(rp.text || '').length > 120 ? '…' : ''}<small>{rp.region}{rp.flood_depth_cm != null ? ` · kedalaman ${rp.flood_depth_cm} cm` : ''}</small></span>
      </div>
    {/each}
  </div>
</div>
