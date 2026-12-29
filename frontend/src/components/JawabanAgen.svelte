<script>
  import { fmt } from '../lib/format.js';
  import { argText, TOOL_NAMES, uraiJawaban } from '../lib/jawaban.js';
  import TeksJawaban from './TeksJawaban.svelte';

  let { respons: r } = $props();

  const SIAPA = { fallback: 'SIAGA NUSA · jawaban ringkas otomatis', cached: 'SIAGA NUSA · dari jawaban sebelumnya' };
  // Mode hemat: baris pertama jawaban adalah pemberitahuan, bukan isi.
  const batas = $derived(r.status === 'fallback' ? r.answer.indexOf('\n') : -1);
  const blok = $derived(uraiJawaban(batas > 0 ? r.answer.slice(batas + 1) : r.answer));
  const checks = $derived(r.checks || {});
</script>

<span class="who">{SIAPA[r.status] || 'SIAGA NUSA'}</span>
{#if batas > 0}<p class="warn">{r.answer.slice(0, batas)}</p>{/if}
{#each blok as b}
  {#if b.type === 'ul'}
    <ul>{#each b.items as parts}<li><TeksJawaban {parts} /></li>{/each}</ul>
  {:else}
    <p><TeksJawaban parts={b.parts} /></p>
  {/if}
{/each}
{#if r.sources?.length}
  <div class="src-list"><b>Panduan yang dirujuk</b>{#each r.sources as s}<br>{s.title} ({s.publisher} {s.year || ''}, hlm. {s.pages}){/each}</div>
{/if}
{#if checks.unsupported_numbers?.length}<p class="warn">Angka {checks.unsupported_numbers.join(', ')} belum bisa dipastikan. Cek lagi di dasbor.</p>{/if}
{#if checks.status_terms?.length}<p class="warn">Status Waspada/Siaga/Awas hanya ditetapkan BMKG atau BPBD, bukan SIAGA NUSA.</p>{/if}
{#if checks.unsupported_labels?.length}<p class="warn">Sumber {checks.unsupported_labels.join(', ')} belum bisa dipastikan. Cek lagi di dasbor.</p>{/if}
{#if r.steps?.length}
  <details class="steps">
    <summary>Lihat langkah agen: {r.steps.length} data dicek ({fmt(r.duration_ms / 1000)} detik)</summary>
    <ol>{#each r.steps as s}<li class={{ fail: !s.ok }}><span>{s.ok ? '' : 'Gagal mengambil: '}{TOOL_NAMES[s.tool] || s.tool}</span><code>{s.tool}({argText(s.args)})</code></li>{/each}</ol>
  </details>
{/if}
