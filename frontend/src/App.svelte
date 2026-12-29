<script>
  import { onMount, tick } from 'svelte';
  import BannerBanjir from './components/BannerBanjir.svelte';
  import Langit from './components/Langit.svelte';
  import ModalBanjir from './components/ModalBanjir.svelte';
  import Tooltip from './components/Tooltip.svelte';
  import { muatPrediksiBanjir, muatSemua, segarkan } from './lib/data.js';
  import { app } from './lib/state.svelte.js';
  import { sembunyikanTip } from './lib/tip.svelte.js';
  import DasborBanjir from './views/DasborBanjir.svelte';
  import DasborLangit from './views/DasborLangit.svelte';
  import PetaKeterangan from './views/PetaKeterangan.svelte';
  import PetaLangit from './views/PetaLangit.svelte';
  import Status from './views/Status.svelte';
  import Tanya from './views/Tanya.svelte';

  const NAV = [['dasbor', 'Dasbor'], ['tanya', 'Tanya'], ['peta', 'Peta']];

  async function route() {
    const v = location.hash.slice(1);
    app.view = ['dasbor', 'tanya', 'peta', 'status'].includes(v) ? v : 'dasbor';
    sembunyikanTip();
    // Tautan dari banner: dasbor ditampilkan dulu, baru digulir ke daftar laporan.
    if (v === 'laporan-warga') { await tick(); document.getElementById(v).scrollIntoView(); }
  }
  route();

  onMount(() => {
    muatSemua();
    muatPrediksiBanjir();
    const jadwal = setInterval(segarkan, 5 * 60 * 1000);
    return () => clearInterval(jadwal);
  });
</script>

<svelte:window onhashchange={route} />

<BannerBanjir />
<ModalBanjir />
<header id="storm" class={['storm', { short: app.view === 'status' || app.view === 'tanya', asking: app.view === 'tanya' }]}>
  <Langit />
  <div class="wrap">
    <div class="storm-inner">
      <div class="topbar">
        <a class="brand" href="#dasbor">SIAGA NUSA<small>Cuaca dan risiko banjir, dijawab dari data</small></a>
        <nav class="nav" aria-label="Menu utama">
          {#each NAV as [view, nama]}
            <a href="#{view}" aria-current={app.view === view ? 'page' : undefined}>{nama}</a>
          {/each}
        </nav>
      </div>
      <div class="alert" id="loadError" hidden={!app.error}>{app.error}</div>

      <DasborLangit />
      <PetaLangit />
      <div class="page-title" hidden={app.view !== 'tanya'}>
        <h1>Tanya SIAGA NUSA</h1>
        <p>Tanyakan soal hujan, banjir, atau apa yang perlu disiapkan, pakai bahasa sehari-hari.</p>
      </div>
      <div class="page-title" hidden={app.view !== 'status'}>
        <h1>Info teknis data</h1>
        <p>Halaman untuk pengelola: kapan data terakhir masuk dan hasil pemrosesannya.</p>
      </div>
    </div>
  </div>
</header>

<main class="wrap">
  <DasborBanjir />
  <PetaKeterangan />
  <Status />
  <Tanya />
  <footer>
    <span>Kelompok Blast Off · Final Project AI Engineer, Digital Skola × Microsoft Azure</span>
    <span>Data: BMKG · Open-Meteo (CC BY 4.0) · GloFAS/Copernicus · PetaBencana.id · Bukan sistem peringatan dini resmi · <a href="#status">Info teknis data</a></span>
  </footer>
</main>
<Tooltip />

<a class="ask-fab" id="askFab" href="#tanya" hidden={app.view === 'tanya'}>
  <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3h11A2.5 2.5 0 0 1 20 5.5v8a2.5 2.5 0 0 1-2.5 2.5H10l-4.5 4v-4h0A2.5 2.5 0 0 1 4 13.5z" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"/><path d="M12 6.5c1.6 2 2.4 3.3 2.4 4.3a2.4 2.4 0 0 1-4.8 0c0-1 .8-2.3 2.4-4.3z" fill="var(--rain)"/></svg>
  <span>Tanya SIAGA NUSA</span>
</a>
