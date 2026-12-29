<script>
  // Modal untuk kota pilihan, sekali sehari per kota. Ditutup dengan cara apa pun = sudah dilihat.
  import { tick } from 'svelte';
  import { resmiUntuk } from '../lib/data.js';
  import { longDate } from '../lib/format.js';
  import { catatanHarian } from '../lib/harian.js';
  import { app } from '../lib/state.svelte.js';

  const catatan = catatanHarian(() => window.localStorage);
  const ditutup = new Set(); // selama tab terbuka tidak muncul lagi, walau hari berganti
  let dialog;
  let kota = $state.raw(null);
  const resmi = $derived(kota && resmiUntuk(kota.location));

  $effect(() => {
    const slug = app.cities[app.sel]?.slug;
    const c = app.floodHit.find((h) => h.location === slug);
    if (!c || dialog.open || ditutup.has(slug) || catatan.sudah('floodSeen:' + slug)) return;
    kota = c;
    tick().then(() => { if (!dialog.open) dialog.showModal(); });
  });

  function tandaiDilihat() {
    ditutup.add(kota.location);
    catatan.tandai('floodSeen:' + kota.location);
  }
</script>

<dialog class="flood-modal" id="floodModal" aria-labelledby="fmTitle" bind:this={dialog} onclose={tandaiDilihat}>
  <!-- svelte-ignore a11y_autofocus -->
  <h2 id="fmTitle" tabindex="-1" autofocus>{kota ? `Kemungkinan laporan banjir: ${kota.city}` : ''}</h2>
  <p class="fm-resmi" id="fmResmi" hidden={!resmi}>Resmi BMKG, peringatan dini cuaca: {resmi}.</p>
  <p id="fmText">{#if kota && app.floodDate}Pada {longDate(app.floodDate + 'T12:00:00+07:00', 'WIB')}, kemungkinan besar ada laporan banjir dari warga (peluang {Math.round(kota.probability * 100)}%).{/if}</p>
  <p class="fm-note">Ini perkiraan SIAGA NUSA, bukan peringatan resmi.</p>
  <ul class="fm-links">
    <li><a href="#laporan-warga" id="fmLaporan" onclick={() => dialog.close()}>Lihat laporan banjir dari warga</a></li>
    <li><a href="https://www.bmkg.go.id" target="_blank" rel="noopener">Info BMKG</a></li>
    <li><a href="https://bpbd.jakarta.go.id" target="_blank" rel="noopener">Info BPBD</a></li>
  </ul>
  <div class="fm-actions">
    <button type="button" class="utama" id="fmSudah" onclick={() => dialog.close()}>OK</button>
  </div>
</dialog>
