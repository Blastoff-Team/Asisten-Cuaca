# Refactor Dasbor ke Svelte + Vite · Rencana Implementasi

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Dasbor satu file `web/index.html` menjadi komponen Svelte yang mudah dirawat bersama, dengan perilaku yang sama dan tetap dalam satu image Python.

**Architecture:** Kode sumber di `frontend/`; Vite membangun file statis ke `web/`, yang tetap disajikan `StaticFiles` di `api/main.py`. Logika murni ada di `src/lib/*.js` (dites dengan `node --test`), state bersama di `src/lib/state.svelte.js`, dan tampilan di komponen.

**Tech Stack:** Svelte 5.63.0, Vite 8.4.6, @sveltejs/vite-plugin-svelte 7.4.0, Leaflet 1.9.4, Node 24 (hanya saat build), FastAPI.

**Spec:** `docs/superpowers/specs/2026-12-29-frontend-svelte-design.md`

## Global Constraints

- Kode, komentar, dokumen, commit, dan teks antarmuka dalam Bahasa Indonesia. Teks antarmuka disalin persis dari versi lama.
- Commit: `<type>: <apa yang berubah> (#<issue>)`. Branch: `feat/<issue>-frontend-svelte` dari `development`.
- JavaScript biasa. Dependensi npm hanya empat paket di Tech Stack; tanpa router, library state, Tailwind, atau library komponen.
- `api/main.py`, `api/schemas.py`, dan semua endpoint tidak berubah.
- `{@html}` dilarang. String HTML untuk Leaflet wajib memakai `esc()` pada setiap teks dari API.
- CSS lama dipindah utuh ke `src/app.css`. Nama class dan atribut ARIA dipertahankan.
- SVG memakai `fill="var(--rain)"` dan sejenisnya; `cssVar()` hanya untuk canvas dan Leaflet.
- `web/` tidak di-commit, kecuali `web/.gitkeep`.

**Acuan "versi lama"** di seluruh rencana: `git show development:web/index.html`. Nama fungsi yang disebut merujuk ke file itu.

## Review Focus

1. **Pindah kota dengan cepat:** respons kota lama yang datang terlambat tidak boleh menimpa kota yang dipilih, termasuk saat respons itu gagal. → Task 2, `buatPenjaga`.
2. **HTML di jawaban agen atau laporan warga:** tampil sebagai teks, tidak dijalankan. → Task 2, `uraiJawaban` dan `esc`.
3. **Data kosong atau sebagian** (`precip_mm` null, tidak ada prakiraan sebelumnya, tanpa kisaran normal sungai): grafik tetap tergambar tanpa `NaN`. → Task 2, `geometriHujan` dan `geometriSungai`.
4. **localStorage diblokir browser:** banner dan modal tetap jalan, ringkasan diingat selama tab terbuka. → Task 2, `catatanHarian`.
5. **Clone baru tanpa Node dan hasil build:** API dan `pytest` tetap jalan. → Task 1, Step 5.

---

### Task 1: Kerangka, build Docker, dan pembuktian Vercel

**Files:**
- Create: `frontend/{package.json,package-lock.json,vite.config.js,index.html}`, `frontend/public/.gitkeep`, `frontend/src/{main.js,App.svelte}`
- Modify: `.gitignore`, `.dockerignore`, `docker/Dockerfile`, `pyproject.toml`, `vercel.json`, `.github/workflows/image.yml`
- Delete: `web/index.html`

**Interfaces:**
- Produces: `npm run dev`, `npm run build` (menulis ke `web/`), `npm test` (`node --test`), semuanya dijalankan dari `frontend/`.

- [ ] **Step 1: Siapkan branch.** Pastikan nomor issue sudah ada, lalu buat branch dari `development`.
- [ ] **Step 2: Buat kerangka.** Paket dikunci di versi persis. `App.svelte` sementara hanya mengambil `/api/cities` dan menampilkan jumlah kota. `index.html` membawa `<head>` versi lama tanpa tautan Leaflet.

```js
// vite.config.js
export default defineConfig({
  plugins: [svelte()],
  build: { outDir: '../web', emptyOutDir: true },
  server: { proxy: { '/api': 'http://localhost:8010' } },
});
```

- [ ] **Step 3: Abaikan hasil build.** `.gitignore`: `web/*` dan `!web/.gitkeep`. `.dockerignore`: `**/node_modules` dan `web`. Jalankan `git rm web/index.html`.
- [ ] **Step 4: Build.** Run: `npm ci && npm run build` di `frontend/`, lalu `git status --short`.
  Expected: `web/index.html` dan `web/assets/` ada, `web/.gitkeep` tidak terhapus, dan hasil build tidak muncul di git.
- [ ] **Step 5: Buktikan backend tidak butuh Node.** Commit dulu, clone branch ke folder sementara, lalu jalankan `python -m pytest -q` dari clone itu.
  Expected: PASS tanpa menjalankan npm.
- [ ] **Step 6: Ubah Dockerfile.** Tambahkan tahap berikut di atas tahap Python, dan ganti `COPY web ./web`:

```dockerfile
FROM --platform=$BUILDPLATFORM node:24-slim AS web
WORKDIR /src/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend ./
RUN npm run build

# di tahap Python:
COPY --from=web /src/web ./web
```

  Di `image.yml`, ganti filter `web/**` dengan `frontend/**`.
- [ ] **Step 7: Uji image.**
  Run: `docker build -f docker/Dockerfile -t siaga-svelte .` lalu `docker run --rm siaga-svelte sh -c "ls web/index.html && ! command -v node"`
  Expected: build lulus, file ada, exit 0. Kalau `npm ci` gagal di Linux karena binding native, buat ulang lockfile di container `node:24-slim`.
- [ ] **Step 8: Atur Vercel.** Tambahkan `frontend` ke `excludeFiles` di `vercel.json`, dan ini di `pyproject.toml`:

```toml
[tool.vercel.scripts]
build = "cd frontend && npm ci && npm run build"
```

- [ ] **Step 9: Commit**, `feat: kerangka Svelte dan build dua tahap (#<issue>)`.
- [ ] **Step 10: GERBANG, uji preview Vercel.** Minta izin pengguna untuk push, lalu buka preview deploy.
  Expected: `/` menampilkan jumlah kota, `/api/cities` memberi JSON 200, dan aset JS termuat.
  **Kalau gagal, berhenti.** Laporkan log build dan bahas cadangan `vercel deploy --prebuilt` sebelum lanjut ke Task 2.

---

### Task 2: Logika murni dan tesnya

**Files:**
- Create: `frontend/src/lib/{format,cuaca,jawaban,grafik,harian,penjaga}.js`
- Test: `frontend/tests/{format,cuaca,jawaban,grafik,harian,penjaga}.test.js`

**Interfaces (Produces):**
- `format.js`: `esc(s)`, `fmt(n, d = 1)`, `hhmm(iso)`, `longDate(iso, abbr)`, `shortDate(iso)`, `hariTanggal(tanggal)` (`YYYY-MM-DD` → tengah hari WIB → `shortDate`), `dm(iso)`, `ago(iso, now = Date.now())`, `cap(s)`, `pct(p)`, `cssVar(nama)`.
- `cuaca.js`: `scalePos(mm)`, `rainWord(kategori)`, `chanceWord(level)`, `headline(kota, prakiraan)`, `effect(poin)`, `addText(n, max)`, `plainPct(teks)`, `namaSungai(teks)`, serta konstanta `SHADE`, `CHANCE_NOTE`, `RISK_MEANING`, `COMP_NAME`, `LEVEL_VAR`, `MONTHS`.
- `jawaban.js`: `uraiJawaban(teks) → Blok[]`, `labelCls(teks)`, `argText(args)`, `TOOL_NAMES`.
  `Blok = {type:'p', parts} | {type:'ul', items: parts[]}`; `Part = {type:'text', text} | {type:'bold', parts} | {type:'label', text, cls}`.
- `grafik.js`: `geometriHujan(latest, previous) → null | {W,H,T,grid,bars,peak}` dengan `bars: [{x, bw, hour, latest, prev, latestLen, prevLen}]`; `geometriSungai(rv, lebar) → null | {W,H,L,R,T,B,grid,band,splitX,histPath,forecastPath,ticks,points}` dengan `points: [{x, y, day}]`. Tanpa data hasilnya `null`; tanpa kisaran normal `band` = `null`.
- `harian.js`: `todayWib(now = new Date())`, `catatanHarian(ambilStorage) → {sudah(kunci), tandai(kunci), hapus(kunci)}`. Nilai yang disimpan = `todayWib()`; kalau storage melempar error, pakai `Map` di memori.
- `penjaga.js`: `buatPenjaga() → mulai()`; `mulai()` mengembalikan `masihBerlaku() → boolean`, yang menjadi `false` begitu `mulai()` dipanggil lagi.

- [ ] **Step 1: Tulis tes yang gagal** dengan `node:test` dan `node:assert/strict`. Minimal berisi:

```js
test('format angka dan jam', () => {
  assert.equal(fmt(12.34), '12,3'); assert.equal(fmt(null), '–');
  assert.equal(hhmm('2026-12-29T07:05:00+07:00'), '07.05'); assert.equal(hhmm(null), '–');
  assert.equal(pct(0.004), '<1%'); assert.equal(pct(0.68), '68%');
});
test('ago', () => {
  const now = Date.parse('2026-12-29T12:00:00Z');
  assert.equal(ago('2026-12-29T11:30:00Z', now), '30 menit lalu');
  assert.equal(ago('2026-12-29T09:00:00Z', now), '3 jam lalu');
  assert.equal(ago(null, now), 'belum ada');
});
test('esc menutup semua karakter HTML', () =>
  assert.equal(esc(`<img src="x" onerror='a&b'>`), '&lt;img src=&quot;x&quot; onerror=&#39;a&amp;b&#39;&gt;'));
test('skala hujan', () => {
  assert.equal(scalePos(null), 0); assert.equal(scalePos(20), 0.2); assert.equal(scalePos(999), 1);
});
test('jawaban diurai jadi data, HTML tetap teks', () => {
  assert.deepEqual(uraiJawaban('Halo **deras** [Resmi BMKG]\n- satu\n- <b>dua</b>'), [
    { type: 'p', parts: [{ type: 'text', text: 'Halo ' }, { type: 'bold', parts: [{ type: 'text', text: 'deras' }] },
      { type: 'text', text: ' ' }, { type: 'label', text: 'Resmi BMKG', cls: 't-resmi' }] },
    { type: 'ul', items: [[{ type: 'text', text: 'satu' }], [{ type: 'text', text: '<b>dua</b>' }]] },
  ]);
});
test('label di dalam tebal tetap label', () =>
  assert.equal(uraiJawaban('**[Resmi BMKG]**')[0].parts[0].parts[0].type, 'label'));
test('grafik hujan: null, tanpa prakiraan sebelumnya, kosong', () => {
  const jam = (precip_mm) => ({ valid_at: '2026-12-29T07:00:00+07:00', precip_mm, precip_prob_pct: null });
  const g = geometriHujan({ hours: [jam(null), jam(3)] }, null);
  assert.equal(g.bars[0].latest, 0); assert.equal(g.bars[1].prev, null);
  assert.ok(!JSON.stringify(g.bars.map((b) => [b.x, b.latestLen])).includes('null'));
  assert.equal(geometriHujan({ hours: [] }, null), null); assert.equal(geometriHujan(null, null), null);
});
test('grafik sungai tanpa kisaran normal, satu hari', () => {
  const g = geometriSungai({ river: 'Ciliwung', days: [{ date: '2026-12-29', discharge_m3s: 4, is_forecast: false }],
    month_p50_m3s: null, month_p90_m3s: null }, 0);
  assert.equal(g.W, 440); assert.equal(g.band, null); assert.ok(!g.histPath.includes('NaN'));
});
test('catatan harian tanpa localStorage', () => {
  const c = catatanHarian(() => { throw new Error('diblokir'); });
  assert.equal(c.sudah('floodMini'), false); c.tandai('floodMini'); assert.equal(c.sudah('floodMini'), true);
  c.hapus('floodMini'); assert.equal(c.sudah('floodMini'), false);
});
test('penjaga: permintaan lama gugur', () => {
  const mulai = buatPenjaga(); const lama = mulai(), baru = mulai();
  assert.equal(lama(), false); assert.equal(baru(), true);
});
```

  Tambahkan satu tes `headline` per cabang (belum tersedia, tidak hujan, sedang hujan, mulai pukul, sesekali), dengan kalimat harapan disalin dari `headline()` lama.
- [ ] **Step 2:** Run: `npm test`. Expected: FAIL, modul belum ada.
- [ ] **Step 3: Implementasikan** dengan memindahkan rumus dan konstanta lama. Sumber: `drawCurtain` dan `drawRiver` untuk geometri, `renderMd` dan `inline` untuk jawaban, `renderRisk` untuk `plainPct` dan `addText`, `loadRiver` untuk `namaSungai`.
- [ ] **Step 4:** Run: `npm test`. Expected: semua PASS.
- [ ] **Step 5: Commit**, `feat: logika murni dasbor beserta tes (#<issue>)`.

---

### Task 3: State, pemuatan data, dan kerangka halaman

**Files:**
- Create: `frontend/src/app.css`, `frontend/src/lib/{state.svelte,data,tip.svelte}.js`, `frontend/src/components/{Langit,Tooltip,Tag}.svelte`
- Modify: `frontend/src/{main.js,App.svelte}`

**Interfaces:**
- Consumes: Task 2.
- Produces:
  - `state.svelte.js`: `app = $state({ view, cities: [], sel: 0, risk: {}, riskAt: null, rain: {}, rainMeta: null, warn: null, status: null, forecast: null, river: null, riverError: false, floods: null, outlook: null, floodHit: [], intensity: 0.4, error: '' })`, `kotaTerpilih()`, `warnOf(slug)`.
  - `data.js`: `api(path)`, `muatSemua()`, `pilihKota(i)`, `muatPrediksiBanjir()`, `segarkan()`.
  - `tip.svelte.js`: `tip` (`$state`), `tampilkanTip(event, baris: string[])`, `sembunyikanTip()`. `baris[0]` ditebalkan.
  - `Tag.svelte`: props `cls`, `tebal`, `teks = ''`, `title = ''`.

- [ ] **Step 1: Pindahkan CSS** utuh dari `<style>` lama. `main.js` mengimpor `leaflet/dist/leaflet.css` sebelum `app.css`.
- [ ] **Step 2: Tulis state dan data** mengikuti `load`, `selectCity`, `loadRiver`, `refreshWarn`, dan `loadFlood`:
  - `/api/risk`, `/api/rain-outlook`, dan `/api/warnings` yang gagal menjadi `null` tanpa pesan error.
  - Kota awal Jakarta; `pilihKota` memakai satu penjaga untuk prakiraan dan satu untuk sungai, dicek pada hasil sukses **dan** gagal.
  - `intensity = Math.min(1.4, 0.12 + (total_mm || 0) / 45)`.
  - `segarkan()` mengambil status, peringatan, dan prediksi banjir; dipanggil tiap 5 menit.
  - `?mock=flood` dan `?mock=flood-bmkg` memakai `mockFlood()` lama. Data tiruan tidak masuk ke `app.outlook`, supaya baris Model B di halaman Status hanya memakai data asli.
- [ ] **Step 3: Tulis `App.svelte`:** topbar, pesan error, judul halaman, empat slot halaman, footer, dan tombol Tanya. Semua halaman terpasang dan disembunyikan dengan `hidden`, bukan `{#if}`. Aturan `route()` lama tetap berlaku, termasuk `#laporan-warga` dan hash tak dikenal → dasbor.
- [ ] **Step 4: Tulis `Langit.svelte`** dari `scene()`. Bersihkan `requestAnimationFrame` dan `ResizeObserver` saat komponen dilepas.
- [ ] **Step 5: Verifikasi.** Run: `npm test && npm run build`, lalu `npm run dev` dengan API di port 8010.
  Expected: build tanpa error; navigasi, tombol kembali browser, animasi, dan `prefers-reduced-motion` bekerja; API mati menampilkan pesan "Gagal memuat data dari API".
- [ ] **Step 6: Commit**, `feat: kerangka halaman, state, dan langit (#<issue>)`.

---

### Task 4: Halaman Status dan kesegaran data

**Files:**
- Create: `frontend/src/views/Status.svelte`, `frontend/src/components/Kesegaran.svelte`
- Modify: `frontend/src/App.svelte`

**Interfaces:** Consumes: `app.status`, `app.warn`, `app.outlook`, `format.js`. Komponen tanpa props.

- [ ] **Step 1: Tulis `Kesegaran.svelte`** dari `renderFresh`. Ambang tetap: basi bila lebih dari 6 jam atau kota tidak lengkap; laporan warga basi setelah 72 jam. Panel yang dibuka tetap terbuka setelah data disegarkan.
- [ ] **Step 2: Tulis `Status.svelte`** dari `renderStatus` dan markup lama, termasuk baris Model B dari `loadFlood` (aktif, basi, atau belum aktif).
- [ ] **Step 3: Verifikasi.** `npm run build` lulus; isi tabel `#status` sama dengan versi lama untuk database yang sama.
- [ ] **Step 4: Commit**, `feat: halaman Status dan kesegaran data (#<issue>)`.

---

### Task 5: Dasbor bagian cuaca

**Files:**
- Create: `frontend/src/views/DasborLangit.svelte`, `frontend/src/components/{PilihKota,Ringkasan,PeluangHujan,PeringatanBmkg,HujanPerJam,PrakiraanBmkg,DaftarKota}.svelte`
- Modify: `frontend/src/App.svelte`

**Interfaces:** Consumes: `app.forecast`, `app.rain`, `app.warn`, `pilihKota(i)`, `geometriHujan`, `cuaca.js`, `Tag`. Komponen tanpa props.

- [ ] **Step 1: Tulis komponen** dengan sumber: `renderCities` dan `markWarnTabs` (PilihKota, DaftarKota), `selectCity` (Ringkasan, PrakiraanBmkg), `renderChance`, `renderWarn`, dan `drawCurtain`. Kalimat perubahan prakiraan ditulis sebagai markup dengan `<em>`, bukan string HTML. Tautan infografis hanya dirender bila URL-nya diawali `https://` atau `http://`.
- [ ] **Step 2: Verifikasi.** `npm run build` lulus. Di browser: pindah kota mengubah semua bagian; kota WITA menampilkan WITA; hover batang menampilkan angka; klik cepat pada tiga kota dengan jaringan diperlambat berakhir di kota terakhir.
- [ ] **Step 3: Commit**, `feat: dasbor bagian cuaca (#<issue>)`.

---

### Task 6: Dasbor bagian banjir

**Files:**
- Create: `frontend/src/views/DasborBanjir.svelte`, `frontend/src/components/{RisikoBanjir,PapanDuga,AliranSungai,PetaLaporan,LaporanWarga}.svelte`
- Modify: `frontend/src/App.svelte`

**Interfaces:** Consumes: `app.risk`, `app.river`, `app.floods`, `geometriSungai`, `tampilkanTip`, `cuaca.js`. `PapanDuga` menerima prop `score: number | null`; komponen lain tanpa props.

- [ ] **Step 1: Tulis komponen** dari `renderRisk`, `renderGauge`, `loadRiver`, `drawRiver`, dan `renderFloods`. Lebar grafik sungai memakai `bind:clientWidth`. Elemen `#laporan-warga` tetap punya id itu.
- [ ] **Step 2: Verifikasi.** `npm run build` lulus. Di browser: skor, komponen, dan urutan wilayah sama dengan versi lama; grafik sungai menyesuaikan lebar; tooltip peta tidak keluar layar; `#laporan-warga` menggulir ke daftar.
- [ ] **Step 3: Commit**, `feat: dasbor bagian banjir (#<issue>)`.

---

### Task 7: Halaman Peta

**Files:**
- Create: `frontend/src/views/{PetaLangit,PetaKeterangan}.svelte`, `frontend/src/lib/{peta,petaState.svelte}.js`
- Modify: `frontend/src/App.svelte`

**Interfaces:**
- Consumes: `api`, `app`, `pilihKota`, `esc`, `cssVar`.
- Produces: `peta.js`: `buatPeta(elemen, {onPilihKota(slug)})` → `{isiKota(kota, popup), aturJam(i), isiBanjir(laporan), isiPeringatan(geojson), muatRadar() → Promise<string | null>, aturLapisan(nama, aktif), segarkanUkuran(), hapus()}`. `petaState.svelte.js`: `radar = $state({ jam: null, gagal: false })`, dipakai kedua komponen.

- [ ] **Step 1: Tulis `peta.js`** dari `initMap`, `buildCities`, `cityPopup`, `setHour`, `buildFloods`, `drawWarnLayer`, dan `loadRadar`. Leaflet diimpor dari npm. Peta dasar pindah ke OpenStreetMap setelah 4 kegagalan ubin Esri.
- [ ] **Step 2: Tulis komponen.** Peta dibuat saat `app.view` pertama kali menjadi `peta`; kunjungan berikutnya memanggil `segarkanUkuran()`. Interval animasi 750 ms dan berhenti saat halaman ditinggalkan.
- [ ] **Step 3: Verifikasi.** `npm run build` lulus. Di browser: empat lapisan bisa dimatikan; slider dan putar mengubah label serta popup yang terbuka; tombol "Buka di dasbor" memilih kota; posisi peta bertahan saat pindah halaman; memblokir `api.rainviewer.com` mematikan pilihan radar; memblokir `server.arcgisonline.com` menampilkan OpenStreetMap.
- [ ] **Step 4: Commit**, `feat: halaman Peta (#<issue>)`.

---

### Task 8: Halaman Tanya

**Files:**
- Create: `frontend/src/views/Tanya.svelte`, `frontend/src/components/{JawabanAgen,TeksJawaban}.svelte`
- Modify: `frontend/src/App.svelte`

**Interfaces:** Consumes: `uraiJawaban`, `argText`, `TOOL_NAMES`, `Tag`. `JawabanAgen` menerima `respons` (isi `/api/chat`); `TeksJawaban` menerima `parts` dan memanggil dirinya sendiri untuk `bold`.

- [ ] **Step 1: Tulis komponen** dari `ask` dan `renderAnswer`:
  - Body permintaan `{message, history}`, dengan `history` = 8 giliran terakhir.
  - Hanya status `ok` dan `cached` yang masuk riwayat; giliran model berbentuk `{role: 'model', text, sig}` tanpa diubah.
  - Pada status `fallback`, baris pertama tampil sebagai peringatan.
  - Error HTTP menampilkan `detail` bila berupa string, selain itu "Pertanyaan tidak bisa diproses."
  - Pesan dari `checks`, daftar sumber, dan langkah agen tetap ada. Input dikunci selama menunggu.
- [ ] **Step 2: Verifikasi.** `npm run build` lulus dan `grep -rn "@html" frontend/src` kosong. Di browser: dua pertanyaan berurutan diterima server; mode hemat tampil benar; pertanyaan `<img src=x onerror=alert(1)>` tampil sebagai teks; percakapan bertahan saat pindah halaman.
- [ ] **Step 3: Commit**, `feat: halaman Tanya (#<issue>)`.

---

### Task 9: Banner dan modal peringatan banjir

**Files:**
- Create: `frontend/src/components/{BannerBanjir,ModalBanjir}.svelte`
- Modify: `frontend/src/App.svelte`, `frontend/src/lib/data.js`

**Interfaces:** Consumes: `app.floodHit`, `warnOf`, `catatanHarian(() => window.localStorage)`, `pilihKota`. Produces: `resmiUntuk(slug) → string` di `data.js`, dari `officialFor`.

- [ ] **Step 1: Tulis komponen** dari `renderFloodBanner` dan `showFloodModal`. Kunci tetap `floodMini` dan `floodSeen:<slug>`. Modal muncul sekali sehari per kota, dan semua cara menutup (OK, Esc, tautan laporan) dihitung sudah dilihat. Kota yang sudah ditutup juga dicatat di `Set` selama tab terbuka. BMKG selalu ditulis sebelum perkiraan model.
- [ ] **Step 2: Verifikasi** dengan `?mock=flood` dan `?mock=flood-bmkg`: banner dan modal tampil; muat ulang tidak memunculkan modal lagi; Ringkas dan Lihat memindahkan fokus ke tombol; nama kota membuka dasbor kota itu; localStorage diblokir tidak menimbulkan error. `npm run build` lulus.
- [ ] **Step 3: Commit**, `feat: banner dan modal peringatan banjir (#<issue>)`.

---

### Task 10: CI, dokumen, dan pembandingan akhir

**Files:**
- Modify: `.github/workflows/ci.yml`, `README.md`, `CONTRIBUTING.md`, `docs/arsitektur.md`, `docs/data-processing.md`, komentar `[tool.vercel]` di `pyproject.toml`, `CLAUDE.md` (hanya lokal bila tidak dilacak git)

- [ ] **Step 1: Ubah CI.** Nama job `test` tetap. Setelah `pytest -q` (supaya terbukti jalan tanpa hasil build), tambahkan `actions/setup-node@v4` dengan Node 24 dan cache `frontend/package-lock.json`, lalu `npm ci`, `npm test`, dan `npm run build` dengan `working-directory: frontend`.
- [ ] **Step 2: Perbarui dokumen:** struktur `frontend/` dan `web/`, perintah `npm ci`, `npm run dev`, `npm run build`, serta keterangan bahwa Node hanya perlu untuk mengubah atau membangun dasbor.
- [ ] **Step 3: Jalankan versi lama** dari `git worktree add ../Asisten-Cuaca-lama development`, dengan `SIAGA_ENV_FILE` menunjuk ke `.env` repo utama dan `python -m uvicorn api.main:app --port 8011` dari folder worktree. Versi baru di port 8010 memakai database yang sama.
- [ ] **Step 4: Bandingkan** keempat halaman di lebar 375 px dan 1280 px. Cek juga setiap butir "Perilaku yang harus tetap sama" di spec dan konsol browser. Perbaiki semua perbedaan yang bukan disengaja.
- [ ] **Step 5: Pemeriksaan penuh.**
  Run: `ruff check .`, `pytest -q`, `npm test`, `npm run build`, dan `docker build -f docker/Dockerfile -t siaga-svelte .`
  Expected: semua lulus. Image yang dijalankan dengan `DATABASE_URL` ke database terisi menyajikan `/`, `/api/cities`, dan `/docs` dengan status 200.
- [ ] **Step 6: Commit**, `docs: alur kerja frontend Svelte dan CI (#<issue>)`. Hapus worktree lama.
- [ ] **Step 7: PR.** Minta izin pengguna untuk push dan membuka PR ke `development` dengan `Closes #<issue>`. Sebutkan bahwa merge memicu deploy Coolify. Cek preview Vercel sekali lagi sebelum meminta review.
