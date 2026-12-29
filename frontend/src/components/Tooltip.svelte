<script>
  import { tip } from '../lib/tip.svelte.js';

  let lebar = $state(0);
  // Tidak boleh keluar dari sisi kanan layar.
  const kiri = $derived(Math.min(tip.x + 14, window.scrollX + document.documentElement.clientWidth - lebar - 8));
</script>

<div class="tip" id="tip" hidden={!tip.tampil} bind:offsetWidth={lebar} style:left="{kiri}px" style:top="{tip.y + 14}px">
  <b>{tip.tebal}</b> {tip.lanjutan}{#each tip.baris as baris}<br>{baris}{/each}
</div>
