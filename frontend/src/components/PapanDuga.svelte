<script>
  // Papan duga (peilschaal) 0–100: air naik sampai skor, pita level di sisi kanan.
  let { score } = $props();

  const W = 96, H = 280, TEPI = 8, X0 = 30, SW = 30;
  const Y = (v) => TEPI + (100 - v) / 100 * (H - 2 * TEPI);
  const GARIS = Array.from({ length: 21 }, (_, i) => i * 5);
  const PITA = [[0, 40, '--low'], [40, 70, '--mid'], [70, 100, '--high']];
  const XA = 2, XB = X0 + SW + 2;

  // Permukaan air bergelombang tipis di skor.
  function air(y) {
    let d = `M${XA},${y}`;
    for (let x = XA; x <= XB; x += 4) d += ` L${x},${y + Math.sin(x / 4) * 1.6}`;
    return `${d} L${XB},${Y(0)} L${XA},${Y(0)} Z`;
  }
</script>

<svg width={W} height={H} viewBox="0 0 {W} {H}" role="img" aria-label={score == null ? 'Indeks risiko belum tersedia' : `Papan duga indeks risiko: ${score} dari 100`}>
  <rect x={X0} y={Y(100)} width={SW} height={Y(0) - Y(100)} fill="var(--paper)" fill-opacity=".1" rx="2" />
  {#each GARIS as v}
    {const besar = $derived(v % 10 === 0)}
    <rect x={X0} y={Y(v) - 1} width={besar ? SW : SW * .55} height="2" fill="var(--ink)" fill-opacity={besar ? .55 : .3} />
    {#if besar}<text x={X0 - 6} y={Y(v) + 4} text-anchor="end" font-size="11" fill="var(--ink-3)">{v}</text>{/if}
  {/each}
  {#each PITA as [a, b, warna]}<rect x={X0 + SW + 3} y={Y(b) + 1} width="5" height={Y(a) - Y(b) - 2} fill="var({warna})" rx="2" />{/each}
  {#each [[Y(40) + 4, 'Sedang'], [Y(70) + 4, 'Tinggi'], [Y(0) - 2, 'Rendah']] as [y, nama]}
    <text x={X0 + SW + 12} {y} font-size="11" fill="var(--ink-2)">{nama}</text>
  {/each}
  {#if score != null}
    <path d={air(Y(score))} fill="var(--rain)" fill-opacity=".32" />
    <line x1={XA} x2={XB} y1={Y(score)} y2={Y(score)} stroke="var(--rain)" stroke-width="2" />
  {/if}
</svg>
