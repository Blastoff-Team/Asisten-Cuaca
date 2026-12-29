<script>
  import { untrack } from 'svelte';
  import { api, pilihKota } from '../lib/data.js';
  import { hhmm } from '../lib/format.js';
  import { buatPeta } from '../lib/peta.js';
  import { radar } from '../lib/petaState.svelte.js';
  import { app } from '../lib/state.svelte.js';

  const PLAY = 'M4 2.5v11l9-5.5z', PAUSE = 'M4 2.5h3v11H4zM9 2.5h3v11H9z';
  const LAPISAN = [['kota', 'lyrCities', 'Prakiraan kota'], ['radar', 'lyrRadar', 'Radar hujan'], ['banjir', 'lyrFloods', 'Laporan banjir'], ['peringatan', 'lyrWarn', 'Peringatan BMKG']];

  let elemen;
  let peta = $state.raw(null);
  let kota = $state.raw([]);
  let jam = $state(0);
  let berputar = $state(false);
  const nyala = $state({ kota: true, radar: true, banjir: true, peringatan: true });

  const acuan = $derived((kota.find((c) => c.slug === 'jakarta') || kota[0])?.hours ?? []);
  const jumlahJam = $derived(kota.length ? Math.max(1, acuan.length) : 24);
  const kini = $derived(acuan[jam]);
  const namaHari = (iso) => new Intl.DateTimeFormat('id-ID', { weekday: 'long', timeZone: 'Asia/Jakarta' }).format(new Date(iso));

  function aturJam(i) { jam = i; peta.aturJam(i); }

  async function mulai() {
    peta = buatPeta(elemen, {
      prediksi: (slug) => ({ rain: app.rain[slug], risk: app.risk[slug] }),
      onPilihKota(slug) {
        pilihKota(app.cities.findIndex((c) => c.slug === slug));
        location.hash = '#dasbor';
        window.scrollTo({ top: 0 });
      },
    });
    peta.muatRadar().then((pukul) => { radar.jam = pukul; }).catch(() => { radar.gagal = true; nyala.radar = false; });
    try {
      const [m, fl] = await Promise.all([api('/api/map'), api('/api/floods?recent=30')]);
      kota = m.cities;
      peta.isiKota(kota);
      aturJam(0);
      peta.isiBanjir(fl.recent);
    } catch (e) { app.error = 'Gagal memuat data peta: ' + e.message; }
  }

  // Leaflet butuh elemen yang sudah tampil, jadi peta baru dibuat saat halamannya pertama dibuka.
  $effect(() => {
    if (app.view !== 'peta') { berputar = false; return; }
    untrack(() => peta ? peta.segarkanUkuran() : mulai());
  });
  $effect(() => { if (peta && app.warn) peta.isiPeringatan(app.warn.geojson); });
  $effect(() => {
    if (!berputar) return;
    const putaran = setInterval(() => aturJam((jam + 1) % jumlahJam), 750);
    return () => clearInterval(putaran);
  });
</script>

<div hidden={app.view !== 'peta'} style="display:flex; flex-direction:column; gap:18px">
  <div class="map-head">
    <div>
      <h1>Peta cuaca</h1>
      <p>Hujan per jam di 8 kota yang kami pantau untuk 24 jam ke depan. Geser waktunya atau putar animasinya; klik kota untuk detail.</p>
    </div>
    <div class="layers" role="group" aria-label="Lapisan peta">
      {#each LAPISAN as [nama, id, label]}
        <label class="layer"><input type="checkbox" {id} bind:checked={nyala[nama]} disabled={nama === 'radar' && radar.gagal} onchange={() => peta?.aturLapisan(nama, nyala[nama])}> {label}</label>
      {/each}
    </div>
  </div>
  <div id="wxmap" role="region" aria-label="Peta cuaca interaktif" bind:this={elemen}></div>
  <div>
    <div class="timebar">
      <button class="play" id="playBtn" type="button" aria-label="Putar animasi hujan per jam" disabled={!kota.length} onclick={() => { berputar = !berputar; }}>
        <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d={berputar ? PAUSE : PLAY} fill="currentColor" /></svg>
      </button>
      <input type="range" id="hourSlider" min="0" max={Math.max(0, jumlahJam - 1)} step="1" aria-label="Jam prakiraan" disabled={!kota.length} value={jam} oninput={(e) => aturJam(+e.currentTarget.value)}>
      <div class="time-label" id="timeLabel">{#if kota.length}{hhmm(kini?.valid_at)} WIB<small>{jam === 0 ? 'jam ini' : `+${jam} jam`} · {kini ? namaHari(kini.valid_at) : ''}</small>{:else}–<small>&nbsp;</small>{/if}</div>
    </div>
    <div class="ticks" id="ticks">{#each kota.length ? [0, 6, 12, 18, jumlahJam - 1] : [] as i}<span>{acuan[i] ? hhmm(acuan[i].valid_at) : ''}</span>{/each}</div>
  </div>
</div>
