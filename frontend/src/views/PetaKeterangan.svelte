<script>
  import Tag from '../components/Tag.svelte';
  import { radar } from '../lib/petaState.svelte.js';
  import { app } from '../lib/state.svelte.js';
</script>

<section class="below" hidden={app.view !== 'peta'}>
  <div class="layer-notes">
    <div>
      <h3>Prakiraan kota</h3>
      <Tag cls="t-model" tebal="Data model cuaca" teks="Open-Meteo" />
      <p>Lingkaran makin besar dan terang saat hujan per jam makin deras. Angka di bawah nama kota adalah laju hujan (mm/jam) pada jam yang dipilih: makin besar angkanya, makin deras. Ini prakiraan model global, bukan pernyataan resmi.</p>
    </div>
    <div>
      <h3>Radar hujan</h3>
      <Tag cls="t-model" tebal="Observasi radar" teks="RainViewer" />
      <p id="radarNote">{#if radar.gagal}Radar RainViewer tidak bisa dimuat saat ini, jadi lapisan ini dimatikan.{:else}Hujan yang {radar.jam ? `terpantau radar pukul ${radar.jam} WIB` : 'sedang terpantau radar'}, bukan prakiraan. Cakupan radar di Indonesia terbatas, jadi area tanpa warna belum tentu tidak hujan.{/if}</p>
    </div>
    <div>
      <h3>Laporan banjir</h3>
      <Tag cls="t-warga" tebal="Laporan warga" teks="PetaBencana" />
      <p>Laporan banjir terbaru di Jabodetabek, belum terverifikasi. Laporan latihan dan uji sudah disaring.</p>
    </div>
    <div>
      <h3>Peringatan BMKG</h3>
      <Tag cls="t-resmi" tebal="Resmi" teks="BMKG nowcast" />
      <p id="warnNote">Wilayah peringatan dini cuaca BMKG yang sedang berlaku di sekitar kota yang kami pantau (jarak 30 km). Biasanya berlaku 1–3 jam. Ikuti InfoBMKG dan BPBD setempat.</p>
    </div>
  </div>
</section>
