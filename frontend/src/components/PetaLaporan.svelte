<script>
  // Peta kepadatan laporan banjir Jabodetabek: tiap kotak 0,05° (±5,5 km).
  import { hhmm, shortDate } from '../lib/format.js';
  import { app } from '../lib/state.svelte.js';
  import { sembunyikanTip, tampilkanTip } from '../lib/tip.svelte.js';

  const BBOX = { lonMin: 106.45, lonMax: 107.2, latMin: -6.75, latMax: -6.0 };
  const SUNGAI = [
    [[106.87, -6.70], [106.83, -6.56], [106.82, -6.40], [106.84, -6.30], [106.86, -6.23], [106.84, -6.17], [106.81, -6.11]], // Ciliwung
    [[106.75, -6.70], [106.72, -6.52], [106.67, -6.35], [106.64, -6.22], [106.63, -6.10], [106.61, -6.02]], // Cisadane
  ];
  const TEMPAT = [[106.83, -6.19, 'Jakarta'], [106.80, -6.595, 'Bogor'], [106.82, -6.40, 'Depok'], [106.63, -6.175, 'Tangerang'], [107.00, -6.24, 'Bekasi']];
  const CS = 30, KOLOM = Math.round((BBOX.lonMax - BBOX.lonMin) / .05), BARIS = Math.round((BBOX.latMax - BBOX.latMin) / .05);
  const W = KOLOM * CS, H = BARIS * CS;
  const X = (lon) => (lon - BBOX.lonMin) / (BBOX.lonMax - BBOX.lonMin) * W;
  const Y = (lat) => (BBOX.latMax - lat) / (BBOX.latMax - BBOX.latMin) * H;
  const LATAR = Array.from({ length: KOLOM * BARIS }, (_, i) => [Math.floor(i / BARIS) * CS, i % BARIS * CS]);
  const diDalam = (p) => p.lon >= BBOX.lonMin && p.lon <= BBOX.lonMax && p.lat >= BBOX.latMin && p.lat <= BBOX.latMax;

  const fl = $derived(app.floods);
  const maks = $derived(Math.max(1, ...(fl?.cells ?? []).map((k) => k.n)));
  // Latar peta gelap: makin banyak laporan = makin terang (kontras ±1,6:1 sampai 4,8:1).
  const pekat = (n) => (0.3 + 0.65 * Math.sqrt(n / maks)).toFixed(2);
</script>

<div class="map" id="map">
  {#if fl}
    <svg viewBox="0 0 {W} {H}" role="img" aria-label="Peta kepadatan laporan banjir warga Jabodetabek">
      {#each LATAR as [x, y]}<rect x={x + 1.5} y={y + 1.5} width={CS - 3} height={CS - 3} rx="3" fill="var(--ink)" fill-opacity=".035" />{/each}
      <text x="6" y="18" font-size="12.5" fill="var(--ink-3)" font-style="italic">Teluk Jakarta</text>
      {#each fl.cells.filter(diDalam) as k}
        <rect role="presentation" class="cell" x={X(k.lon - .025) + 1.5} y={Y(k.lat + .025) + 1.5} width={CS - 3} height={CS - 3} rx="3" fill="var(--mud)" fill-opacity={pekat(k.n)}
          onmousemove={(e) => tampilkanTip(e, `${k.n} laporan`, 'dalam 12 bulan')} onmouseleave={sembunyikanTip} />
      {/each}
      {#each SUNGAI as titik}
        <path d="M{titik.map(([lon, lat]) => `${X(lon)},${Y(lat)}`).join(' L')}" fill="none" stroke="var(--rain)" stroke-width="3" stroke-linejoin="round" stroke-linecap="round" opacity=".85" />
      {/each}
      {#each fl.recent.filter(diDalam) as rp}
        <circle cx={X(rp.lon)} cy={Y(rp.lat)} r="3.5" fill="var(--src-warga)" stroke="var(--water)" stroke-width="1.5" />
        <!-- area sentuh -->
        <circle role="presentation" cx={X(rp.lon)} cy={Y(rp.lat)} r="10" fill="transparent" style="cursor:pointer"
          onmousemove={(e) => tampilkanTip(e, `${shortDate(rp.created_at)}, ${hhmm(rp.created_at)}`, `· ${rp.region}`, [(rp.text || '').slice(0, 140), 'Laporan warga, belum terverifikasi'])} onmouseleave={sembunyikanTip} />
      {/each}
      <!-- Nama kota digambar terakhir (di atas titik) dan diberi jarak dari pusatnya. -->
      {#each TEMPAT as [lon, lat, nama]}
        <text x={X(lon) + 22} y={Y(lat) - 12} font-size="13" font-weight="700" fill="var(--ink)" stroke="var(--water)" stroke-width="4" paint-order="stroke" pointer-events="none">{nama}</text>
      {/each}
    </svg>
  {/if}
</div>
