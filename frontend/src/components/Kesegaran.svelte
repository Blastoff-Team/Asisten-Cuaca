<script>
  import { ago, hariTanggal, hhmm, shortDate } from '../lib/format.js';
  import { app } from '../lib/state.svelte.js';

  const umurJam = (iso) => iso ? (Date.now() - new Date(iso)) / 3600000 : Infinity;

  const lencana = $derived.by(() => {
    if (!app.status) return [];
    const { sources, ranges: r } = app.status, { warn } = app;
    const daftar = [['bmkg', 'BMKG'], ['open-meteo', 'Open-Meteo']].map(([key, nama]) => {
      const s = sources.find((k) => k.source === key);
      if (!s) return { nama, nilai: 'belum ada data', cls: 'off' };
      const sebagian = s.n_locations_ok_last < s.n_locations;
      return {
        nama, cls: umurJam(s.last_fetched_at) > 6 || sebagian ? 'stale' : '',
        nilai: `${hhmm(s.last_fetched_at)} · ${ago(s.last_fetched_at)}${sebagian ? ` · ${s.n_locations_ok_last} dari ${s.n_locations} kota` : ''}`,
      };
    });
    daftar.push(
      { nama: 'Riwayat hujan', nilai: r.era5_last_date ? `sampai ${hariTanggal(r.era5_last_date)}` : 'belum ada', cls: '', title: 'Reanalysis; dipakai untuk akumulasi hujan dan label Model A' },
      { nama: 'Aliran sungai', nilai: r.river_last_date ? `sampai ${hariTanggal(r.river_last_date)}` : 'belum ada', cls: r.river_last_date ? '' : 'off', title: 'Debit sungai harian (model), komponen indeks risiko' },
      { nama: 'Laporan warga', nilai: r.flood_last_report_at ? `terakhir ${shortDate(r.flood_last_report_at)}` : 'belum ada', cls: umurJam(r.flood_last_report_at) > 72 ? 'stale' : '' },
      !warn ? { nama: 'Peringatan dini BMKG', nilai: 'belum ada data', cls: 'off' }
        : { nama: 'Peringatan dini BMKG', nilai: `${hhmm(warn.last_fetch_at)} · ${warn.n_active_national} aktif se-Indonesia`, cls: warn.stale ? 'stale' : 'official', title: 'Nowcast BMKG, diperiksa tiap 15 menit' },
    );
    return daftar;
  });
  const terbaru = $derived(app.status && app.status.sources.map((s) => s.last_fetched_at).filter(Boolean).sort().pop());
</script>

<div class="fresh" id="fresh" aria-label="Kesegaran data">
  {#if app.status}
    <details>
      <summary>{terbaru ? `Data diperbarui ${ago(terbaru)}` : 'Data belum tersedia'} · lihat sumber</summary>
      <div class="fresh">
        {#each lencana as l (l.nama)}<span class="badge {l.cls}" title={l.title}><b>{l.nama}</b><span>{l.nilai}</span></span>{/each}
      </div>
    </details>
  {:else}
    <span class="fresh-label">Memuat data…</span>
  {/if}
</div>
