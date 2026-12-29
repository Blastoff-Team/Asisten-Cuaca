<script>
  // Adegan langit: awan, hujan, garis air, riak, dan kilat. Derasnya mengikuti app.intensity.
  import { onMount } from 'svelte';
  import { cssVar } from '../lib/format.js';
  import { app } from '../lib/state.svelte.js';

  let cv;

  onMount(() => {
    const host = cv.parentElement, ctx = cv.getContext('2d');
    const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
    let W = 0, H = 0, drops = [], ripples = [], clouds = [], t = 0, raf, flash = 0, nextFlash = 14;
    const WAVE = 64;
    const surf = (x) => H - WAVE + 18 + Math.sin(x / 90 + t * 1.3) * 5 + Math.sin(x / 37 - t * 2.1) * 2.2;
    function size() {
      const r = host.getBoundingClientRect(), dpr = Math.min(2, window.devicePixelRatio || 1);
      W = r.width; H = r.height; cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      drops = Array.from({ length: Math.round(W * H / 1700) }, () => ({ x: Math.random() * (W + 80), y: Math.random() * H, l: 9 + Math.random() * 15, v: 6 + Math.random() * 6, a: .18 + Math.random() * .5 }));
      clouds = Array.from({ length: Math.max(5, Math.round(W / 220)) }, () => ({ x: Math.random() * W, y: Math.random() * Math.min(260, H * .3), rx: 180 + Math.random() * 260, ry: 50 + Math.random() * 60, v: .08 + Math.random() * .18, a: .06 + Math.random() * .08 }));
    }
    function frame() {
      const { intensity } = app;
      const rain = cssVar('--rain'), water = cssVar('--water'), ink = cssVar('--ink');
      ctx.clearRect(0, 0, W, H);
      for (const c of clouds) {
        const g = ctx.createRadialGradient(c.x, c.y, 0, c.x, c.y, c.rx);
        g.addColorStop(0, `rgba(170,190,205,${c.a + flash * .25})`); g.addColorStop(1, 'rgba(170,190,205,0)');
        ctx.save(); ctx.translate(c.x, c.y); ctx.scale(1, c.ry / c.rx); ctx.translate(-c.x, -c.y);
        ctx.fillStyle = g; ctx.beginPath(); ctx.arc(c.x, c.y, c.rx, 0, Math.PI * 2); ctx.fill(); ctx.restore();
        if (!reduce) { c.x += c.v; if (c.x - c.rx > W) c.x = -c.rx; }
      }
      const active = Math.round(drops.length * Math.min(1, intensity));
      ctx.strokeStyle = rain; ctx.lineWidth = 1;
      for (let k = 0; k < active; k++) {
        const d = drops[k];
        ctx.globalAlpha = d.a; ctx.beginPath(); ctx.moveTo(d.x, d.y); ctx.lineTo(d.x - d.l * .22, d.y + d.l); ctx.stroke();
        if (!reduce) {
          const sp = d.v * (0.8 + intensity * .3);
          d.y += sp; d.x -= sp * .22;
          if (d.y + d.l > surf(d.x)) { if (Math.random() < .35) ripples.push({ x: d.x, y: surf(d.x), r: 1, a: .7 }); d.y = -d.l - Math.random() * 60; d.x = Math.random() * (W + 80); }
        }
      }
      ctx.globalAlpha = 1; ctx.fillStyle = water; ctx.beginPath(); ctx.moveTo(0, H);
      for (let x = 0; x <= W; x += 8) ctx.lineTo(x, surf(x));
      ctx.lineTo(W, H); ctx.closePath(); ctx.fill();
      ctx.strokeStyle = rain; ctx.globalAlpha = .55; ctx.lineWidth = 1.5; ctx.beginPath();
      for (let x = 0; x <= W; x += 8) x === 0 ? ctx.moveTo(x, surf(x)) : ctx.lineTo(x, surf(x));
      ctx.stroke();
      ctx.lineWidth = 1; ctx.strokeStyle = ink;
      ripples = ripples.filter((p) => p.a > .02);
      for (const p of ripples) { ctx.globalAlpha = p.a * .6; ctx.beginPath(); ctx.ellipse(p.x, p.y + 2, p.r * 1.8, p.r * .45, 0, 0, Math.PI * 2); ctx.stroke(); if (!reduce) { p.r += .45; p.a *= .93; } }
      ctx.globalAlpha = 1;
      if (!reduce) {
        t += 1 / 60;
        if (intensity > .9 && t > nextFlash) { flash = Math.min(1, flash + .08); if (flash >= 1) nextFlash = t + 16 + Math.random() * 14; }
        else flash *= .95;
        raf = requestAnimationFrame(frame);
      }
    }
    size(); frame();
    const pengamat = new ResizeObserver(() => { cancelAnimationFrame(raf); size(); frame(); });
    pengamat.observe(host);
    return () => { cancelAnimationFrame(raf); pengamat.disconnect(); };
  });
</script>

<canvas id="sky" aria-hidden="true" bind:this={cv}></canvas>
