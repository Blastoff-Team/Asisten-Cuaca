<script>
  import { tick } from 'svelte';
  import JawabanAgen from '../components/JawabanAgen.svelte';
  import { app } from '../lib/state.svelte.js';

  const CONTOH = ['Daerah mana yang paling rawan banjir besok?', 'Nanti malam Jakarta hujan lebat nggak?', 'Apa yang harus disiapkan sebelum banjir?', 'Kalau rumah mulai kebanjiran, apa yang harus dilakukan?'];

  let percakapan = $state([]); // [{tanya, respons | tolak}]; belum ada keduanya = masih menunggu
  let isian = $state('');
  let menunggu = $state(false);
  let badan, kotak;
  const riwayat = []; // [{role: 'user'|'model', text, sig}], dikirim ulang ke /api/chat (maks 8); sig = tanda tangan server

  $effect(() => {
    if (app.view === 'tanya' && matchMedia('(pointer: fine)').matches) kotak.focus({ preventScroll: true });
  });

  async function gulirKeBawah() { await tick(); badan.scrollTop = badan.scrollHeight; }

  async function kirim(message) {
    const r = await fetch('/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message, history: riwayat.slice(-8) }) });
    const isi = await r.json().catch(() => ({}));
    // Balasan terpotong atau bukan JSON (mis. halaman proxy) juga berstatus 200, jadi isinya ikut dicek.
    if (!r.ok || typeof isi.answer !== 'string') return { tolak: typeof isi.detail === 'string' ? isi.detail : 'Pertanyaan tidak bisa diproses.' };
    if (isi.status === 'ok' || isi.status === 'cached') riwayat.push({ role: 'user', text: message }, { role: 'model', text: isi.answer, sig: isi.sig });
    return { respons: isi };
  }

  async function tanya(teks) {
    const message = teks.trim();
    if (!message || menunggu) return;
    percakapan.push({ tanya: message });
    const giliran = percakapan.at(-1);
    isian = '';
    menunggu = true;
    gulirKeBawah();
    try { Object.assign(giliran, await kirim(message)); } catch (e) { giliran.tolak = `Gagal menghubungi server: ${e.message}`; }
    menunggu = false;
    if (app.view === 'tanya') { await gulirKeBawah(); kotak.focus(); }
  }
</script>

<section class="ask-panel" id="askPanel" aria-label="Percakapan dengan SIAGA NUSA" hidden={app.view !== 'tanya'}>
  <div class="ask-top">
    <a class="ask-back" href="#dasbor">&larr; Kembali ke dasbor</a>
  </div>
  <div class="ask-body" id="askBody" aria-live="polite" bind:this={badan}>
    <p class="ask-note">Jawaban disusun dari data SIAGA NUSA dan panduan resmi BNPB/BMKG/BPBD. Ini bukan peringatan resmi: saat cuaca ekstrem, ikuti BMKG dan BPBD setempat. Darurat: 112.</p>
    <div class="suggest" id="askSuggest" role="group" aria-label="Contoh pertanyaan" hidden={percakapan.length > 0}>
      {#each CONTOH as c}<button type="button" onclick={() => tanya(c)}>{c}</button>{/each}
    </div>
    {#each percakapan as g}
      <p class="q">{g.tanya}</p>
      <div class="a">
        {#if g.respons}
          <JawabanAgen respons={g.respons} />
        {:else}
          <span class="who">SIAGA NUSA</span>
          {#if g.tolak}<p class="decline">{g.tolak}</p>{:else}<span class="thinking"><i></i><i></i><i></i> Mengambil data…</span>{/if}
        {/if}
      </div>
    {/each}
  </div>
  <form class="ask-foot" id="askForm" onsubmit={(e) => { e.preventDefault(); tanya(isian); }}>
    <label for="ask" style="position:absolute; left:-9999px">Pertanyaan</label>
    <input id="ask" type="text" placeholder="Tanya soal hujan, banjir, atau kesiapsiagaan" autocomplete="off" maxlength="500" bind:value={isian} bind:this={kotak} disabled={menunggu}>
    <button class="btn" type="submit" id="askSend" disabled={menunggu}>Kirim</button>
  </form>
</section>
