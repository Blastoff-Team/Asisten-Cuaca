<script>
  // Banner kemungkinan laporan banjir besok (Model B). Peringatan resmi BMKG selalu ditulis lebih dulu.
  import { tick } from 'svelte';
  import { pilihKota, resmiUntuk } from '../lib/data.js';
  import { longDate } from '../lib/format.js';
  import { catatanHarian } from '../lib/harian.js';
  import { app } from '../lib/state.svelte.js';

  const catatan = catatanHarian(() => window.localStorage);
  let tombol = $state();
  // Diringkas berlaku untuk hari ini saja, jadi dicek ulang tiap prediksi dimuat; besok tampil penuh lagi.
  let ringkas = $state(false);
  $effect(() => { if (app.floodHit) ringkas = catatan.sudah('floodMini'); });

  const resmi = $derived(app.floodHit.filter((c) => resmiUntuk(c.location)));
  const hari = $derived(app.floodDate && longDate(app.floodDate + 'T12:00:00+07:00', 'WIB'));
  const diMana = (daftar) => daftar.length === 1 ? daftar[0].city : `${daftar.length} kota`;

  async function aturRingkas(nyala) {
    if (nyala) catatan.tandai('floodMini'); else catatan.hapus('floodMini');
    ringkas = nyala;
    await tick();
    tombol.focus();
  }
  function bukaKota(e, slug) {
    e.preventDefault();
    const i = app.cities.findIndex((c) => c.slug === slug);
    if (i < 0) return;
    location.hash = 'dasbor';
    pilihKota(i);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
</script>

<div class="flood-banner" id="floodBanner" role="alert" hidden={!app.floodHit.length}>
  {#if app.floodHit.length}
    <div class="wrap">
      {#if ringkas}
        <div class="fb-mini">
          <span>{resmi.length ? `BMKG: peringatan di ${diMana(resmi)} · ` : ''}Kemungkinan laporan banjir di {diMana(app.floodHit)}</span>
          <button type="button" class="fb-btn" bind:this={tombol} onclick={() => aturRingkas(false)}>Lihat</button>
        </div>
      {:else}
        <button type="button" class="fb-btn" bind:this={tombol} onclick={() => aturRingkas(true)}>Ringkas</button>
        {#if resmi.length}
          <p class="fb-resmi"><b>Resmi BMKG:</b> peringatan dini cuaca di {#each resmi as c, i}{i ? ', ' : ''}<a href="#dasbor" onclick={(e) => bukaKota(e, c.location)}>{c.city}</a>{/each}.</p>
        {/if}
        <p class="fb-title">Kemungkinan ada laporan banjir dari warga besok, {hari}</p>
        <ul class="fb-kota">
          {#each app.floodHit as c}<li><a href="#dasbor" onclick={(e) => bukaKota(e, c.location)}>{c.city} <span>peluang {Math.round(c.probability * 100)}%</span></a></li>{/each}
        </ul>
        <p class="fb-foot"><span>Perkiraan SIAGA NUSA, bukan peringatan resmi.</span><a href="#laporan-warga">Lihat laporan banjir dari warga</a><a href="https://www.bmkg.go.id" target="_blank" rel="noopener">Info BMKG</a><a href="https://bpbd.jakarta.go.id" target="_blank" rel="noopener">Info BPBD</a></p>
      {/if}
    </div>
  {/if}
</div>
