<script>
  import { addText, COMP_NAME, effect, plainPct, RISK_MEANING } from '../lib/cuaca.js';
  import { hhmm } from '../lib/format.js';
  import { app, kotaTampil } from '../lib/state.svelte.js';
  import AliranSungai from './AliranSungai.svelte';
  import PapanDuga from './PapanDuga.svelte';
  import Tag from './Tag.svelte';

  const TAG_CLS = { 'DATA MODEL CUACA': 't-model', 'LAPORAN WARGA': 't-warga' };
  const TAG_TEKS = { rain_72h: 'Open-Meteo', forecast: 'Open-Meteo', river: 'GloFAS', flood_freq: 'PetaBencana' };

  const kota = $derived(kotaTampil());
  const r = $derived(kota && app.risk[kota.slug]);
  const arti = $derived(!kota ? 'Memuat…' : RISK_MEANING[r?.level] || 'Data belum cukup untuk menilai risiko banjir.');
</script>

<div>
  <div class="risk-head">
    <div>
      <h2 id="riskTitle">Risiko banjir {kota?.city ?? ''}</h2>
      <p id="riskMeaning">{arti}</p>
      <p><b>Ini perkiraan SIAGA NUSA, bukan status siaga resmi</b> BMKG atau BPBD. <a href="#tanya">Tanya apa yang perlu disiapkan</a></p>
    </div>
    <Tag cls="t-pred" tebal="Perkiraan SIAGA NUSA" title={r ? `Indeks risiko rule-based ${r.method_version.replace('risk-', '')}` : undefined} />
  </div>
  <div class="risk" id="risk">
    <div class="gauge-wrap">
      <div class="gauge" id="gauge">{#if kota}<PapanDuga score={r?.score ?? null} />{/if}</div>
      <div class="score">
        <strong id="riskScore">{r?.score ?? '–'}</strong>
        <span class="lvl {r?.level ? `lv-${r.level}` : ''}" id="riskLevel">{!kota ? 'Memuat…' : r?.level || 'Belum tersedia'}</span>
        <small id="riskWhen">{#if r}nilai dari 100{app.riskAt ? ` · dihitung ${hhmm(app.riskAt)} WIB` : ''}{/if}</small>
      </div>
    </div>
    <div id="riskComps">
      {#key kota}
        {#each r?.components ?? [] as k (k.key)}
          {const max = $derived(Math.round(k.weight * 100))}
          {const poin = $derived(Math.round(k.weight * k.score * 100))}
          <div class={['comp', { off: !k.available }]}>
            <span class="cl">{COMP_NAME[k.key] || k.label} <Tag cls={TAG_CLS[k.source] || ''} tebal={TAG_TEKS[k.key] || ''} /></span>
            {#if k.available}
              <span class="pts"><small>{effect(poin)}</small></span>
              <span class="track" role="img" aria-label="{effect(poin)}: {addText(poin, max)}"><i style:width="{k.score * 100}%"></i></span>
              <details><summary>Lihat angkanya</summary><p>{addText(poin, max)}. {plainPct(k.detail)}</p></details>
            {:else}
              <span class="pts">belum ada data</span>
            {/if}
          </div>
        {/each}
      {/key}
      {#if kota && !r}<p class="muted">Risiko banjir belum bisa dihitung.</p>{/if}
    </div>
    <AliranSungai />
  </div>
  <details class="how"><summary>Metode penghitungan</summary>
    <p>Skor risiko dihitung dari hujan 3 hari terakhir, prakiraan hujan 24 jam, aliran sungai, dan seringnya laporan banjir dari warga.</p>
    <p><b>Persentil</b> menunjukkan posisi nilai sekarang dibanding catatan bulan yang sama di tahun-tahun sebelumnya. Contoh: persentil 48 berarti lebih tinggi dari sekitar 48% catatan. Untuk hujan 3 hari terakhir dan aliran sungai, skor risiko baru bertambah jika persentilnya di atas 50.</p>
    <p>Rendah: di bawah 40 · Sedang: 40–69 · Tinggi: 70 ke atas. Data yang tidak tersedia tidak ikut dihitung.</p>
    <p>Uji ke belakang (Jakarta 2017–2025): hari berskor Tinggi 6× lebih sering disertai banjir luas daripada hari Rendah, tetapi banyak banjir lokal tidak tertangkap.</p>
  </details>
</div>
