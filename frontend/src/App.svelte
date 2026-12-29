<script>
  let kota = $state([]);
  fetch('/api/cities').then((r) => r.json()).then((d) => { kota = d; });
</script>

<p>{kota.length} kota</p>
