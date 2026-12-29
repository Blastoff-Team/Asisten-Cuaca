# Cara kerja tim

Semua pekerjaan dimulai dari issue, dikerjakan di branch sendiri, lalu masuk ke `main` lewat pull request (PR).

## Alur

1. Ambil issue yang ditugaskan ke Anda. Periksa bagian **Menunggu**: issue di sana harus selesai dulu.
2. Buat branch dari `main` terbaru:

   ```bash
   git switch main
   git pull
   git switch -c feat/12-model-hujan
   ```

3. Commit sedikit demi sedikit, lalu push:

   ```bash
   git push -u origin feat/12-model-hujan
   ```

4. Buka PR ke `main` dan tulis `Closes #12` supaya issue tertutup otomatis saat PR digabung.
5. Minta review dari satu anggota lain. PR bisa digabung setelah disetujui dan CI hijau.
6. Gabungkan dengan **Squash and merge**, lalu hapus branch-nya.

PR kecil lebih cepat direview. Kalau satu issue besar, pecah menjadi beberapa PR; pakai `Refs #12` di PR awal dan
`Closes #12` di PR terakhir.

## Nama branch

`<jenis>/<nomor-issue>-<nama-singkat>`

| Jenis | Untuk |
|---|---|
| `feat` | Fitur baru |
| `fix` | Perbaikan bug |
| `docs` | Dokumentasi saja |
| `chore` | Konfigurasi, dependensi, CI |

## Pesan commit

`<jenis>: <apa yang berubah> (#<nomor-issue>)`, contohnya `feat: tambah job prediksi harian (#16)`.

## Sebelum push

```bash
ruff check . --fix
pytest
```

Kalau mengubah dasbor (`frontend/`), jalankan juga ini. Folder `web/` adalah hasil build, jadi jangan diubah langsung:

```bash
cd frontend
npm test
npm run build
```

## Aturan penting

- **Repo ini publik.** Jangan pernah commit kunci API, password, atau connection string. Simpan di `.env`.
- Kalau ada kunci yang terlanjur ter-push, segera buat kunci baru dan beri tahu tim. Menghapus commit saja tidak cukup.
- PDF panduan dan data mentah tidak di-commit.
- Mengubah skema database atau bentuk respons API memengaruhi pekerjaan orang lain. Beri tahu tim sebelum PR digabung.
- Kalau terhambat lebih dari setengah hari, tulis di komentar issue.
