<script>
  import DaftarKota from '../components/DaftarKota.svelte';
  import HujanPerJam from '../components/HujanPerJam.svelte';
  import Kesegaran from '../components/Kesegaran.svelte';
  import PilihKota from '../components/PilihKota.svelte';
  import Ringkasan from '../components/Ringkasan.svelte';
  import { app } from '../lib/state.svelte.js';
</script>

<div hidden={app.view !== 'dasbor'} style="display:flex; flex-direction:column; gap:40px">
  <div style="display:flex; flex-direction:column; gap:16px">
    <PilihKota />
    <Kesegaran />
  </div>
  <Ringkasan />
  <HujanPerJam />
  <div class="river-head sec-head lead"><h3>Prakiraan hujan di 8 kota</h3><span class="muted">24 jam ke depan · Open-Meteo</span></div>
  <DaftarKota />
</div>
