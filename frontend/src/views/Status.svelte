<script>
  import { ago, hariTanggal, hhmm, shortDate } from '../lib/format.js';
  import { app } from '../lib/state.svelte.js';

  const NAMA_SUMBER = { bmkg: 'BMKG prakiraan', 'open-meteo': 'Open-Meteo prakiraan' };
  const angka = (n) => n.toLocaleString('id-ID');
  const waktu = (iso) => `${shortDate(iso)}, ${hhmm(iso)}`;
  const tanggal = (d) => d ? hariTanggal(d) : '–';

  // Tiap baris: status, nama, data terakhir, keterangan kecil, lokasi berhasil, gagal 24 jam, catatan.
  const sumber = $derived.by(() => {
    if (!app.status) return [];
    const { sources, ranges: r } = app.status, { warn } = app;
    const at = warn && warn.last_fetch_at;
    return [
      ...sources.map((s) => ({
        st: s.n_locations_ok_last === s.n_locations && (Date.now() - new Date(s.last_fetched_at)) < 6 * 3600000 ? 'st-ok' : 'st-warn',
        nama: NAMA_SUMBER[s.source] || s.source,
        data: s.last_fetched_at ? `${waktu(s.last_fetched_at)} WIB` : '–', kecil: ago(s.last_fetched_at),
        lokasi: `${s.n_locations_ok_last} dari ${s.n_locations}`, gagal: s.n_failed_24h, catatan: 'Snapshot tiap 3 jam lewat GitHub Actions',
      })),
      { st: 'st-ok', nama: 'ERA5 harian', data: `s.d. ${tanggal(r.era5_last_date)}`, lokasi: '8 dari 8', gagal: '–', catatan: 'Reanalysis, normal tertinggal ±5 hari' },
      { st: r.river_last_date ? 'st-ok' : 'st-warn', nama: 'GloFAS debit sungai', data: `s.d. ${tanggal(r.river_last_date)}`, lokasi: '8 titik', gagal: '–', catatan: 'Model hidrologi harian (hari UTC) + prakiraan 7 hari, lewat Open-Meteo Flood API' },
      { st: r.flood_last_report_at ? 'st-ok' : 'st-warn', nama: 'PetaBencana', data: r.flood_last_report_at ? `${waktu(r.flood_last_report_at)} WIB` : '–', kecil: 'laporan banjir Jabodetabek terakhir', lokasi: '–', gagal: '–', catatan: `${angka(r.flood_reports_used)} dipakai, ${angka(r.flood_reports_excluded)} disaring (2016–sekarang)` },
      // Status mengikuti /api/warnings (data yang sama dengan dasbor dan peta).
      { st: !at ? 'st-off' : warn.stale ? 'st-warn' : 'st-ok', nama: 'BMKG peringatan dini', data: at ? `${waktu(at)} WIB` : '–', kecil: at ? ago(at) : '', lokasi: '–', gagal: '–', catatan: !at ? 'Belum ada data' : `Tersambung · ${warn.n_active_national} peringatan aktif se-Indonesia${warn.stale ? ' · pembacaan terakhir sudah lama' : ''}` },
    ];
  });
  const stJob = (status) => status === 'ok' ? 'st-ok' : status === 'running' ? 'st-warn' : 'st-bad';
</script>

<section class="below" hidden={app.view !== 'status'}>
  <div>
    <h3 class="h3">Sumber data</h3>
    <div class="table-scroll"><table>
      <thead><tr><th>Sumber</th><th>Data terakhir</th><th class="r">Lokasi berhasil</th><th class="r">Gagal 24 jam</th><th>Catatan</th></tr></thead>
      <tbody id="srcBody">
        {#each sumber as s (s.nama)}
          <tr>
            <td><span class="state {s.st}"></span>{s.nama}</td>
            <td>{s.data}{#if s.kecil}<br><small class="muted">{s.kecil}</small>{/if}</td>
            <td class="r">{s.lokasi}</td><td class="r">{s.gagal}</td><td class="muted">{s.catatan}</td>
          </tr>
        {/each}
      </tbody>
    </table></div>
  </div>
  <div>
    <h3 class="h3">Job pipeline terakhir</h3>
    <div class="table-scroll"><table>
      <thead><tr><th>Job</th><th>Selesai</th><th class="r">Dibaca</th><th class="r">Masuk</th><th class="r">Ditolak</th><th>Keterangan</th></tr></thead>
      <tbody id="jobBody">
        {#each app.status?.jobs ?? [] as j}
          <tr>
            <td><span class="state {stJob(j.status)}"></span>{j.job}</td>
            <td>{j.finished_at ? waktu(j.finished_at) : 'berjalan'}</td>
            <td class="r">{angka(j.rows_read)}</td><td class="r">{angka(j.rows_loaded)}</td><td class="r">{angka(j.rows_rejected)}</td>
            <td class="muted">{j.detail || ''}</td>
          </tr>
        {/each}
      </tbody>
    </table></div>
  </div>
  <div class="two">
    <div>
      <h3 class="h3">Karantina</h3>
      <ul class="qlist" id="qList">
        {#each app.status?.quarantine ?? [] as q}
          <li><strong>{q.n}</strong><span>{q.reason.split(': HTTPSConnectionPool')[0]}<small>{q.job}</small></span></li>
        {:else}
          {#if app.status}<li><strong>0</strong><span>Belum ada baris yang ditolak</span></li>{/if}
        {/each}
      </ul>
    </div>
    <div>
      <h3 class="h3">Model</h3>
      <ul class="qlist">
        <li><strong style="color:var(--src-pred)">A</strong><span>Peluang hujan ≥20 mm besok<small>Aktif. Regresi logistik terkalibrasi, siaganusa-hujan@champion. Uji 2026: PR-AUC 0,40 vs aturan prakiraan 0,32.</small></span></li>
        <li><strong style:color={app.outlook ? 'var(--src-pred)' : 'var(--ink-3)'}>B</strong><span>Peluang ada laporan banjir besok, per kota<small>{#if app.outlook}Aktif{app.outlook.stale ? ', tetapi prediksi belum diperbarui' : ''}. Regresi logistik, siaganusa-banjir@champion. Uji: PR-AUC 0,136 vs tebakan dari kota dan bulan 0,123.{:else}Belum aktif di server ini.{/if}</small></span></li>
        <li><strong style="color:var(--src-pred)">R</strong><span>Indeks risiko banjir rule-based v1<small>Aktif. Empat komponen berbobot, tanpa ML. Rumus di pipeline/risk.py.</small></span></li>
      </ul>
    </div>
  </div>
</section>
