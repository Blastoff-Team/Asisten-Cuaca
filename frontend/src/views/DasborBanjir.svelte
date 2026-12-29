<script>
  import LaporanWarga from '../components/LaporanWarga.svelte';
  import PetaLaporan from '../components/PetaLaporan.svelte';
  import RisikoBanjir from '../components/RisikoBanjir.svelte';
  import Tag from '../components/Tag.svelte';
  import { app } from '../lib/state.svelte.js';

  const fl = $derived(app.floods);
  const hitungan = $derived(fl ? [
    [fl.n_used, 'laporan banjir dipakai, 12 bulan', 'var(--src-warga)'],
    [fl.n_last_7d, '7 hari terakhir', 'var(--ink)'],
    [fl.n_excluded, 'tidak dihitung (latihan, uji coba, atau kiriman berulang)', 'var(--ink-3)'],
  ] : []);
  const teratas = $derived(fl?.regions.slice(0, 6) ?? []);
  const maks = $derived(Math.max(1, ...teratas.map((r) => r.n)));
  const total = $derived(fl?.regions.reduce((a, r) => a + r.n, 0) || 1);
</script>

<section class="below" hidden={app.view !== 'dasbor'}>
  <RisikoBanjir />

  <div class="flood-head">
    <div>
      <h2>Banjir di Jabodetabek menurut laporan warga</h2>
      <p>Seberapa sering warga melaporkan banjir di tiap wilayah dalam 12 bulan terakhir. Catatan ini ikut dipakai menilai risiko banjir Jakarta dan Bogor.</p>
    </div>
    <div class="count" id="floodCount">
      {#each hitungan as [n, label, warna]}<div style:--cc={warna}><strong>{n.toLocaleString('id-ID')}</strong><span>{label}</span></div>{/each}
    </div>
  </div>

  <div class="flood-grid">
    <div>
      <PetaLaporan />
      <p class="map-note">Tiap kotak = satu daerah seluas sekitar 5,5 km. Makin terang warna cokelatnya, makin sering daerah itu dilaporkan banjir. Titik kuning = laporan terbaru. Garis sungai Ciliwung dan Cisadane disederhanakan. <Tag cls="t-warga" tebal="PetaBencana" teks="belum terverifikasi" /></p>
    </div>
    <div>
      <div class="ranking-head"><h3>Laporan banjir terbanyak</h3><Tag cls="t-warga" tebal="Laporan warga" teks="12 bulan terakhir" /></div>
      <div id="regions">
        {#each teratas as r}
          <div class="rk"><span class="sc">{r.n}</span><span class="nm">{r.name}</span><span class="lv">{Math.round(r.n / total * 100)}% laporan</span><span class="bar"><i style:width="{r.n / maks * 100}%"></i></span></div>
        {:else}
          {#if fl}<p class="muted">Belum ada laporan dalam 12 bulan terakhir.</p>{/if}
        {/each}
      </div>
      <p class="formula" id="floodFilter">{#if fl}Hanya laporan banjir di Jabodetabek. Laporan latihan, uji coba, dan kiriman berulang tidak dihitung; dalam 12 bulan terakhir ada {fl.n_excluded.toLocaleString('id-ID')} laporan seperti itu.{/if}</p>
    </div>
  </div>

  <LaporanWarga />
</section>
