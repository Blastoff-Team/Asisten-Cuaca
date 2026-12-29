# Desain · Refactor dasbor ke Svelte + Vite

Tanggal: 29 Desember 2026 · Status: disetujui · Issue dan branch: belum dibuat (`feat/<issue>-frontend-svelte` → PR ke `development`)

## Maksud

Seluruh dasbor ada di satu file, `web/index.html` (1.502 baris: CSS, markup, dan JS). Dasbor dipindah ke komponen
Svelte, dan hasilnya tetap jalan dalam satu image Python bersama FastAPI.

Tujuannya supaya kode lebih mudah dirawat dan dikerjakan bersama.

## Tujuan

- Kode dasbor terpecah per halaman dan komponen, dengan state yang jelas alirannya.
- Satu image, satu container, satu proses `uvicorn`. Node hanya ada saat build, tidak ikut di image akhir.
- Juri tetap cukup `docker compose up -d`, tanpa memasang Node.
- Perilaku yang dilihat warga sama dengan versi sekarang.

## Bukan tujuan

- Desain ulang tampilan, perubahan teks, atau fitur baru.
- Perubahan endpoint atau `api/schemas.py`.
- SvelteKit, SSR, library komponen, Tailwind, library router atau state, dan TypeScript.

## Anti-tujuan (gagal walau "jalan")

- Teks dari warga atau LLM bisa masuk ke halaman sebagai HTML.
- `pytest` atau API tidak bisa jalan di laptop anggota yang tidak punya Node.
- Hasil build ikut di-commit lalu berbeda dari kode sumbernya.

## Pendekatan yang dipertimbangkan

| Pendekatan | Untung | Rugi | Keputusan |
|---|---|---|---|
| **A. Svelte + Vite** | Markup, CSS, dan SVG lama banyak yang bisa dipindah | Ekosistem lebih kecil dari React | **Dipilih** |
| B. React + Vite | Paling umum dikenal | Lebih banyak yang ditulis ulang | Ditolak |
| C. Vue atau Preact tanpa build | Tanpa Node | Tanpa file komponen; kurang rapi untuk 4 halaman | Ditolak |
| D. NiceGUI atau Streamlit | UI ditulis di Python | Butuh koneksi dan state di server, tidak cocok dengan Vercel Function | Ditolak |

## Struktur

```text
frontend/                 kode sumber
  package.json, package-lock.json, vite.config.js, index.html
  public/.gitkeep         disalin ke web/ setiap build
  src/
    main.js, App.svelte   kerangka, routing hash, muat data, refresh 5 menit
    app.css               CSS sekarang, dipindah apa adanya
    lib/                  api.js, format.js, markdown.js, state bersama
    views/                Dasbor, Tanya, Peta, Status
    components/           Langit, HujanPerJam, RisikoBanjir, Sungai, BannerBanjir, ModalBanjir, dst.
web/                      hasil build, di-gitignore kecuali .gitkeep
```

- Vite menulis ke `../web` dengan `emptyOutDir: true`. Mount `StaticFiles` di `api/main.py` tidak berubah.
- `web/.gitkeep` tetap di-commit supaya folder selalu ada. Tanpa folder itu, `StaticFiles` gagal saat `api.main` diimpor
  dan `pytest` ikut gagal.
- CSS tidak dipecah ke tiap komponen dalam pekerjaan ini, untuk mengurangi risiko tampilan berubah.
- State bersama (kota terpilih, risiko, hujan, peringatan) memakai fitur bawaan Svelte.

## Perilaku yang harus tetap sama

- URL `#dasbor`, `#tanya`, `#peta`, `#status`, dan `#laporan-warga`. Hash tak dikenal membuka dasbor.
- Keempat halaman tetap terpasang dan hanya disembunyikan, jadi riwayat Tanya dan posisi peta tidak hilang saat pindah
  halaman. Peta baru dibuat saat pertama dibuka, dan animasinya berhenti saat ditinggalkan.
- `/api/risk`, `/api/rain-outlook`, dan `/api/warnings` boleh gagal tanpa menjatuhkan dasbor.
- Tanya mengirim maksimal 8 riwayat terakhir, termasuk `sig` dari server tanpa diubah.
- Kunci localStorage `floodSeen:<kota>` dan `floodMini`, dengan cadangan di memori bila penyimpanan diblokir.
- Data uji `?mock=flood` dan `?mock=flood-bmkg`.
- Peta dasar pindah ke OpenStreetMap bila Esri gagal; lapisan radar mati bila RainViewer gagal.
- Animasi mengikuti `prefers-reduced-motion`; label ARIA, `aria-live`, dan perpindahan fokus tetap ada.

Yang sengaja berubah: Leaflet 1.9.4 dipasang lewat npm, bukan unpkg. Google Fonts, peta dasar, dan radar tetap diambil dari luar.

## Keamanan

- `{@html}` tidak dipakai. Jawaban agen diurai `markdown.js` menjadi data (paragraf, daftar, tebal, label), lalu dirender
  komponen, sehingga Svelte meng-escape teksnya.
- Popup dan tooltip Leaflet menerima string HTML, jadi teks di dalamnya tetap lewat `esc()`.

## Build dan deploy

| Tempat | Perubahan |
|---|---|
| Docker | Tahap `node:24-slim` menjalankan `npm ci` dan build, lalu hasilnya disalin ke `/app/web`. Tahap ini memakai `--platform=$BUILDPLATFORM`, jadi tidak lewat QEMU untuk arm64 |
| `.dockerignore`, `.gitignore` | Abaikan `node_modules` dan hasil build di `web/` |
| `image.yml` | Filter path `web/**` menjadi `frontend/**` |
| `ci.yml` | Job `test` (nama tetap) ditambah Node 24, `npm ci`, tes, dan build |
| Vercel | `[tool.vercel.scripts] build` menjalankan npm; `frontend` masuk `excludeFiles` |
| Development | `npm run dev` meneruskan `/api` ke `localhost:8010` |
| Dokumen | README, CONTRIBUTING, `docs/arsitektur.md`, `docs/data-processing.md`, CLAUDE.md |

Anggota yang menjalankan `uvicorn` dari clone baru harus build sekali untuk melihat dasbor. API dan `pytest` tetap jalan tanpa itu.

## Risiko

1. **npm di build Vercel.** Dokumentasi Vercel mendukung build command untuk FastAPI, tetapi belum terbukti npm tersedia
   di build proyek ini atau hasilnya terangkut ke CDN. Ini diuji **pertama**, dengan halaman Svelte minimal di preview
   deploy. Bila gagal, cadangannya: GitHub Actions membangun lalu mengirim dengan `vercel deploy --prebuilt`. Cadangan itu
   butuh secret Vercel, jadi dibahas dulu sebelum dipakai.
2. **Tampilan berubah tanpa sengaja.** Belum ada tes frontend. Versi lama dijalankan berdampingan dari worktree
   `development`, lalu dibandingkan.
3. **PR lain mengubah `web/index.html` selama refactor.** Perubahan dasbor ditahan sampai PR ini masuk, atau dipindah manual.

## Urutan kerja

1. Keluarkan `web/index.html` dari git di branch ini (build akan menimpanya), lalu kerangka Svelte minimal, build Docker, dan uji preview Vercel.
2. `lib/` beserta tesnya, lalu kerangka, langit, dan routing.
3. Halaman Status, Dasbor, Peta, dan Tanya, lalu banner dan modal banjir.
4. Pembandingan, CI, dan dokumen.

Semuanya masuk sebagai satu PR. Versi lama tetap ada di `development` sampai PR ini di-merge.

## Selesai bila

- `ruff check .` dan `pytest -q` lulus, termasuk dari clone tanpa Node dan tanpa hasil build.
- Tes `node --test` lulus untuk format angka dan waktu, pengurai jawaban agen (termasuk masukan berisi HTML), dan `esc()`.
- Keempat halaman dibandingkan dengan versi lama di lebar 375 px dan 1280 px, dengan data yang sama. Tidak ada error di konsol.
- Daftar "Perilaku yang harus tetap sama" dicek satu per satu.
- Image hasil build menyajikan `/`, `/api/cities`, dan `/docs`, dan tidak berisi Node.
- Preview Vercel menyajikan dasbor dan API.

## Diserahkan ke pelaksana

Batas dan nama komponen, bentuk state bersama, serta versi Svelte dan Vite (stabil terbaru, dikunci di `package-lock.json`).
