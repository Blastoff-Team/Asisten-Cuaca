<script>
  let { cls, tebal, teks = '', title = undefined, id = undefined } = $props();
</script>

<span class="tag {cls}" {title} {id}><b>{tebal}</b>{teks ? ` ${teks}` : ''}</span>
