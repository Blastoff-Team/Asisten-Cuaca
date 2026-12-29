# Arsitektur SIAGA NUSA

Dokumen ini menjelaskan bagian-bagian sistem, jalannya data dari sumber sampai ke layar pengguna, dan urutan
membangunnya. Baca ini dulu sebelum mengerjakan issue pertama Anda.

> **Ini rancangan, belum kondisi sekarang.** Saat dokumen ini ditulis (16 Desember 2026), repo baru berisi kerangka
> proyek dari [A1]. Kode di kurung siku seperti [B1] adalah issue yang membangun bagian tersebut.
> Kalau rancangan berubah saat dikerjakan, perbarui dokumen ini di PR yang sama.

**Isi:** [Gambaran besar](#gambaran-besar) · [Alur 1: data](#alur-1-data-masuk) · [Alur 2: model](#alur-2-model-a) ·
[Alur 3: pertanyaan](#alur-3-pertanyaan-pengguna) · [Database](#database) · [Kontrak](#kontrak-antarbagian) ·
[Alasan rancangan](#alasan-di-balik-rancangan) · [Urutan pengembangan](#urutan-pengembangan) · [Istilah](#istilah)

## Gambaran besar

Sistem ini punya dua sisi yang bertemu di database:

- **Sisi pengisi** (pipeline) berjalan sesuai jadwal: mengambil data, membersihkannya, lalu menyimpannya.
- **Sisi pembaca** (API, agen, web) berjalan saat ada pengguna: membaca data yang sudah tersimpan.

Keduanya tidak saling memanggil. Kalau BMKG sedang tidak bisa diakses, dasbor tetap terbuka dengan data terakhir.

```mermaid
flowchart LR
    subgraph SRC["Sumber data"]
        S1["BMKG<br/>prakiraan, peringatan"]
        S2["Open-Meteo<br/>prakiraan, ERA5, GloFAS"]
        S3["PetaBencana<br/>laporan banjir"]
        S4["PDF panduan resmi"]
    end

    subgraph ISI["Sisi pengisi"]
        P["Pipeline<br/>dijalankan penjadwal"]
        ML["MLflow<br/>eksperimen dan model"]
    end

    subgraph SIMPAN["Penyimpanan"]
        DB[("PostgreSQL<br/>+ PostGIS")]
        Q[("Qdrant<br/>potongan panduan")]
    end

    subgraph BACA["Sisi pembaca"]
        API["FastAPI"]
        AG["Agen AI"]
        W["Dasbor web"]
    end

    G["Gemini API"]
    U(["Pengguna"])

    SRC --> P
    P --> DB
    P --> Q
    ML -->|"model champion"| P
    DB --> API
    DB --> AG
    Q --> AG
    AG <--> G
    API <--> AG
    API <--> W
    W <--> U
```

| Bagian | Tugas | Folder | Issue |
|---|---|---|---|
| Pipeline | Mengambil, membersihkan, dan memuat data | `pipeline/` | [B1]–[B6], [C1]–[C3] |
| Penjadwal | Menjalankan pipeline pada waktunya | `pipeline/scheduler.py` | [A3] |
| PostgreSQL + PostGIS | Menyimpan semua data berbentuk tabel, termasuk lokasi dan poligon | `sql/` | [A2], [B1] |
| Qdrant | Menyimpan potongan panduan resmi untuk dicari berdasarkan makna | `pipeline/knowledge.py` | [A2], [D1] |
| MLflow | Mencatat eksperimen dan menyimpan model terpilih | `notebooks/`, `models/` | [A2], [C4] |
| Indeks risiko | Menghitung skor risiko banjir dengan rumus yang bisa dijelaskan | `pipeline/risk.py` | [C6] |
| FastAPI | Menyajikan data dan menerima pertanyaan | `api/` | [E1]–[E3] |
| Agen AI | Memilih data yang dibutuhkan, lalu menyusun jawaban | `api/agent/` | [D2]–[D5] |
| Dasbor web | Dasbor, peta, halaman status, dan widget Tanya (Svelte, dibangun ke `web/`) | `frontend/` | [E4]–[E6] |

## Alur 1: data masuk

Setiap pengambilan data adalah satu **job** yang bisa dijalankan sendiri:

```bash
python -m pipeline.run <nama-job>
```

Penjadwal memanggil job yang sama, jadi job bisa dikembangkan dan diuji tanpa menunggu [A3] selesai.

```mermaid
flowchart LR
    A["Ambil<br/>dari sumber"] --> B["Bersihkan<br/>tipe, waktu, duplikat"]
    B --> C{"Nilainya<br/>wajar?"}
    C -->|ya| D[("Tabel utama")]
    C -->|tidak| E[("quarantine<br/>+ alasan")]
    D --> F["View SQL<br/>hitungan siap pakai"]
    A -.-> L[("ingest_runs<br/>catatan setiap job")]
    D -.-> L
```

| Job | Sumber | Hasil | Jadwal | Issue |
|---|---|---|---|---|
| `alerts` | Peringatan dini BMKG | `weather_alerts` | 15 menit | [B5] |
| `snapshot` | BMKG, Open-Meteo | File JSON asli di `data/snapshots/` | Per jam | [C1] |
| `raw` | File snapshot | `raw_payloads` | Per jam | [B2] |
| `forecasts` | File snapshot | `forecast_bmkg`, `forecast_hourly` | Per jam | [B2] |
| `history` | Open-Meteo Archive (ERA5) | `obs_daily` | Harian | [B3] |
| `floods` | PetaBencana | `flood_reports` | Harian | [B4] |
| `rivers` | GloFAS lewat Open-Meteo | `river_points`, `river_daily` | Harian | [C2] |
| `archive` | Open-Meteo Previous Runs | `forecast_archive_daily` | Harian | [C3] |
| `views` | Tabel di atas | View `v_...` | Per jam dan harian | [B6] |
| `predict` | Prakiraan terbaru + model champion | `rain_predictions` | Harian | [C5] |
| `predict_flood` | ERA5 + run best_match terbaru + GloFAS + ERA5-Land + Model B champion | `flood_predictions` | Harian | [C5] |
| `knowledge` | PDF panduan resmi | Koleksi Qdrant | Sekali, saat koleksi kosong | [D1] |

Job harian berjalan pukul 05.30 WIB.

Tiga aturan berlaku untuk semua job:

1. **Aman diulang.** Menjalankan job dua kali tidak menggandakan data.
2. **Gagal sendiri-sendiri.** Satu job gagal tidak menghentikan job lain, dan kegagalannya tercatat di `ingest_runs`.
3. **Tidak menebak.** Nilai kosong dibiarkan kosong. Nilai yang tidak wajar masuk `quarantine`, bukan dihapus diam-diam.

## Alur 2: Model A

Model A memperkirakan peluang hujan 20 mm atau lebih untuk besok di tiap kota. Ada dua tahap: **pelatihan** dilakukan
sesekali oleh tim, sedangkan **prediksi** berjalan otomatis setiap pagi.

```mermaid
flowchart TB
    subgraph LATIH["Pelatihan (C4)"]
        F1["forecast_archive_daily<br/>prakiraan sehari sebelumnya"] --> DS["Dataset"]
        F2["obs_daily<br/>hujan yang terjadi"] --> DS
        DS --> EX["Bandingkan beberapa model<br/>tiap percobaan = satu run"]
        EX --> REG["MLflow<br/>siaganusa-hujan @champion"]
    end

    subgraph PREDIKSI["Prediksi harian (C5)"]
        N["Prakiraan terbaru<br/>untuk besok"] --> FT["Hitung fitur"]
        FT --> PR["Job predict"]
        PR --> RP[("rain_predictions")]
    end

    REG --> PR
    RP --> OUT["Dasbor, peta, dan agen"]
```

- **Fitur** (masukan) adalah prakiraan yang sudah terbit sehari sebelumnya. **Label** (jawaban benar) adalah hujan yang
  benar-benar terjadi menurut ERA5.
- Data dibagi berdasarkan waktu, bukan acak, supaya model tidak "melihat" masa depan.
- Model yang terpilih diberi alias `@champion`. Job `predict` selalu memuat alias itu, jadi mengganti model tidak perlu
  mengubah kode.
- Salinan model disimpan di `models/` supaya prediksi tetap jalan saat server MLflow mati.

**Indeks risiko banjir bukan model ML.** Skornya dihitung dengan rumus dari hujan 72 jam terakhir, prakiraan 24 jam,
debit sungai, dan riwayat laporan banjir. Rinciannya ada di [C6].

## Alur 3: pertanyaan pengguna

Contoh: pengguna mengetik **"Besok Bogor hujan lebat nggak?"**

```mermaid
sequenceDiagram
    actor U as Pengguna
    participant W as Web
    participant A as API
    participant G as Agen
    participant L as Gemini
    participant D as Database

    U->>W: Besok Bogor hujan lebat nggak?
    W->>A: POST /api/chat
    A->>A: Periksa batas request
    A->>G: Teruskan pertanyaan
    G->>G: Periksa prompt injection
    G->>L: Pertanyaan + daftar tool
    L-->>G: Panggil get_rain_chance_tomorrow(bogor)
    G->>D: Baca rain_predictions
    D-->>G: Peluang, level, versi model
    G->>L: Hasil tool
    L-->>G: Kalimat jawaban
    G->>G: Cocokkan angka dengan hasil tool
    G-->>A: Jawaban, sumber, langkah agen
    A-->>W: JSON
    W-->>U: Jawaban beserta sumber dan waktunya
```

**Gemini yang memilih tool**, dan bisa memilih lebih dari satu atau tidak sama sekali:

| Pertanyaan | Yang terjadi |
|---|---|
| "Besok Bogor hujan lebat nggak?" | Membaca prediksi dari database |
| "Apa yang disiapkan sebelum banjir?" | Mencari di panduan resmi (RAG lewat Qdrant) |
| "Halo" | Menjawab langsung tanpa tool |
| "Cuaca di Tokyo?" | Menolak, karena di luar 8 kota |

Gemini tidak pernah menyentuh database. Ia hanya meminta tool dijalankan, dan semua tool hanya bisa membaca.
Kalau kuota Gemini habis, **mode hemat** ([D4]) memanggil tool yang sama berdasarkan kata kunci, lalu menjawab
dengan template.

Membuka dasbor lebih sederhana: web meminta data ke API, lalu API membacanya dari database. Gemini tidak terlibat.

## Database

| Kelompok | Tabel | Diisi oleh | Dipakai untuk |
|---|---|---|---|
| Acuan | `locations`, `river_points` | [B1], [C2] | Daftar kota dan titik sungai |
| Prakiraan | `raw_payloads`, `forecast_bmkg`, `forecast_hourly` | [B2] | Dasbor, peta, agen, indeks risiko |
| Historis | `obs_daily`, `river_daily` | [B3], [C2] | Riwayat, indeks risiko, label Model A |
| Data latih | `forecast_archive_daily` | [C3] | Fitur Model A |
| Banjir dan peringatan | `flood_reports`, `weather_alerts` | [B4], [B5] | Dasbor, peta, agen |
| Hasil model | `rain_predictions` | [C5] | Dasbor, peta, agen |
| Hasil model B | `flood_predictions` | [C5] | `/api/flood-outlook` (UI menyusul) |
| Catatan sistem | `ingest_runs`, `quarantine`, `agent_logs` | Semua job, [D3] | Halaman Status, batas harian agen |

Semua waktu disimpan dalam UTC dan baru diubah ke waktu setempat di API. Makassar memakai WITA, kota lain WIB.

## Kontrak antarbagian

Bagian-bagian ini dipakai lebih dari satu orang. Beri tahu tim sebelum mengubahnya.

| Kontrak | Letak | Dibuat di | Dipakai oleh |
|---|---|---|---|
| Nama tabel dan kolom | `sql/schema.sql` | [B1] | Semua job, API, agen |
| Bentuk respons API | `api/schemas.py` | [E1] | Web, agen |
| Fungsi query | Modul bersama, letaknya disepakati di [E2] | [E2], [D2] | API dan agen, supaya angkanya selalu sama |
| Perhitungan fitur | `pipeline/` | [C4] | Pelatihan dan prediksi harian |
| Label sumber | `api/schemas.py` | [E1] | Semua jawaban dan tampilan |

Label sumber menunjukkan seberapa resmi sebuah informasi:

| Label | Artinya |
|---|---|
| RESMI | Langsung dari BMKG |
| DATA MODEL CUACA | Open-Meteo atau GloFAS, bukan pernyataan resmi |
| PREDIKSI SIAGA NUSA | Hasil hitungan kita |
| LAPORAN WARGA | PetaBencana, belum tentu terverifikasi |

## Alasan di balik rancangan

| Keputusan | Alasan |
|---|---|
| Menyimpan respons asli sebelum dibersihkan | BMKG tidak menyediakan arsip. Kalau ada bug di pembersihan, data bisa diolah ulang. |
| Fitur dari prakiraan sehari sebelumnya | Saat memprediksi besok, hanya itu yang tersedia. Data hari yang sama akan membocorkan jawaban. |
| API dan agen memakai fungsi query yang sama | Angka di dasbor dan di jawaban agen tidak boleh berbeda. |
| Agen memilih tool sendiri | Tidak semua pertanyaan butuh panduan. Ini juga kriteria utama penilaian final project. |
| Status peringatan hanya dari BMKG, diputuskan kode | LLM bisa salah atau dimanipulasi, dan peringatan palsu berbahaya. |
| Embedding dihitung lokal | Pencarian panduan tidak menghabiskan kuota Gemini. |

## Urutan pengembangan

Issue dalam satu tahap bisa dikerjakan bersamaan. Tahap dihitung dari bagian **Menunggu** di tiap issue.

```mermaid
flowchart LR
    T1["<b>Tahap 1</b><br/>A2 · C1 · E1"] --> T2["<b>Tahap 2</b><br/>B1 · D1 · E3"]
    T2 --> T3["<b>Tahap 3</b><br/>B2 · B3 · B4<br/>B5 · C2 · C3"]
    T3 --> T4["<b>Tahap 4</b><br/>A3 · B6 · C4"]
    T4 --> T5["<b>Tahap 5</b><br/>C5 · C6"]
    T5 --> T6["<b>Tahap 6</b><br/>D2 · E2"]
    T6 --> T7["<b>Tahap 7</b><br/>D3 · E4"]
    T7 --> T8["<b>Tahap 8</b><br/>D4 · D5<br/>E5 · E6"]
    T8 --> T9["<b>Tahap 9</b><br/>A4 · D6"]
    T9 --> T10["<b>Tahap 10</b><br/>A5 · A6"]
    T10 --> T11["<b>Tahap 11</b><br/>T1"]
```

| Tahap | Setelah selesai, tim bisa |
|---|---|
| 1–2 | Menyalakan layanan dengan satu perintah, memuat data ke tabel, dan membuka API berisi data contoh |
| 3–4 | Melihat semua sumber data di database dan hasil eksperimen di MLflow |
| 5 | Mendapat prediksi hujan besok dan skor risiko banjir |
| 6–8 | Memakai dasbor dan bertanya ke agen |
| 9–11 | Menjalankan semuanya dari clone baru, membuka URL publik, dan presentasi |

**Supaya tidak banyak menunggu:**

- **Dahulukan [A2], lalu [B1].** Semua job yang mengisi database menunggu keduanya. Buka PR skema tabel lebih dulu
  walau modul lainnya belum selesai.
- **[E4] bisa mulai lebih awal** dengan `API_MOCK=true`, begitu [E1] selesai.
- **[D2] dan [E2] bisa dicicil** per tool atau per kelompok endpoint, mulai dari data yang sudah siap.
- **[C1] dijalankan sedini mungkin**, karena prakiraan BMKG yang tidak disimpan akan hilang.

### Mulai membaca dari mana

| Tim | Mengerjakan | Baca dulu |
|---|---|---|
| A | Platform, guardrail, deploy | [Gambaran besar](#gambaran-besar), lalu [Alur 1](#alur-1-data-masuk) |
| B | Database dan data | [Alur 1](#alur-1-data-masuk), lalu [Database](#database) |
| C | Data cuaca dan model | [Alur 1](#alur-1-data-masuk), lalu [Alur 2](#alur-2-model-a) |
| D | Agen, RAG, indeks risiko | [Alur 3](#alur-3-pertanyaan-pengguna), lalu [Kontrak](#kontrak-antarbagian) |
| E | API dan web | [Alur 3](#alur-3-pertanyaan-pengguna), lalu [Kontrak](#kontrak-antarbagian) |

## Istilah

| Istilah | Arti |
|---|---|
| Job | Satu pekerjaan pipeline yang bisa dijalankan sendiri |
| Snapshot | Salinan respons asli dari sumber pada satu waktu |
| Run prakiraan | Satu kali model cuaca menghitung prakiraan. Run baru bisa mengubah angka sebelumnya. |
| ERA5 | Data cuaca historis hasil olahan model dan pengamatan, tertinggal sekitar 5 hari |
| GloFAS | Model debit sungai global |
| CAP | Format standar dokumen peringatan dini yang dipakai BMKG |
| View | Query SQL yang disimpan dan dibaca seperti tabel |
| Tool | Fungsi Python yang boleh diminta agen untuk dijalankan |
| RAG | Mencari potongan dokumen yang relevan, lalu memakainya sebagai bahan jawaban |
| Embedding | Teks yang diubah menjadi deretan angka supaya bisa dicari berdasarkan makna |
| Champion | Model yang sedang dipakai aplikasi |
| Prompt injection | Upaya mengubah perilaku agen lewat teks yang disisipkan |

[A1]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/1
[A2]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/2
[A3]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/14
[A4]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/27
[A5]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/29
[A6]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/30
[B1]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/3
[B2]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/7
[B3]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/8
[B4]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/9
[B5]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/12
[B6]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/13
[C1]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/4
[C2]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/10
[C3]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/11
[C4]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/15
[C5]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/16
[C6]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/17
[D1]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/6
[D2]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/20
[D3]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/21
[D4]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/22
[D5]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/23
[D6]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/28
[E1]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/5
[E2]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/18
[E3]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/19
[E4]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/24
[E5]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/25
[E6]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/26
[T1]: https://github.com/AbdurraghibSS/Asisten-Cuaca/issues/31
