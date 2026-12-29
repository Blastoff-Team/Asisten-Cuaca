<script>
  import TeksJawaban from './TeksJawaban.svelte';
  import Tag from './Tag.svelte';

  let { parts } = $props();
</script>

{#each parts as p}{#if p.type === 'bold'}<b><TeksJawaban parts={p.parts} /></b>{:else if p.type === 'label'}<Tag cls={p.cls} tebal={p.text} />{:else}{p.text}{/if}{/each}
