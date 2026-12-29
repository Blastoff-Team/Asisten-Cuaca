# Eksperimen MLflow · *MLflow experiments*

Ekspor dari server MLflow SIAGA NUSA (`data/mlflow/mlflow.db`, service `mlflow` di `docker-compose.yml`),
diambil 14 Desember 2026. File database tidak di-commit (folder `data/` diabaikan git), jadi halaman ini
adalah catatan yang bisa dibaca tanpa menjalankan server. Angka di bawah disalin apa adanya dari MLflow.<br>
*Export of the SIAGA NUSA MLflow server. The database is not committed, so this page is the readable record.*

Tiga eksperimen, 30 run aktif (eksperimen `siaganusa-banjir` ditambahkan 23 Desember 2026):

| Eksperimen | Run | Notebook | Hasil |
|---|:-:|---|---|
| `siaganusa-hujan` | 8 | [`04_model_a_hujan.ipynb`](../notebooks/04_model_a_hujan.ipynb) | Model A terdaftar: `siaganusa-hujan` v1, alias `@champion` |
| `siaganusa-indeks-risiko` | 8 | [`03_bobot_indeks_risiko.ipynb`](../notebooks/03_bobot_indeks_risiko.ipynb) | Bobot manual indeks risiko dipertahankan (tidak kalah dari bobot hasil data) |
| `siaganusa-banjir` | 14 | [`05_model_b_banjir.ipynb`](../notebooks/05_model_b_banjir.ipynb) | Model B ML terdaftar: `siaganusa-banjir` v1, alias `@champion` (dengan catatan, lihat §3) |

## 1. Model A · peluang hujan ≥20 mm besok (`siaganusa-hujan`)

**Label:** hujan ERA5 ≥20 mm/hari WIB besok (kategori "sedang–lebat" BMKG).
**Fitur:** prakiraan yang terbit **sehari sebelumnya** dari 4 model (Open-Meteo Previous Runs), 27 fitur, jadi tidak ada kebocoran data masa depan.
**Split berdasarkan waktu**, bukan acak (data cuaca berurutan):

| Bagian | Periode | Dipakai untuk |
|---|---|---|
| Latih | Feb 2024 – Jun 2025 | melatih kandidat |
| Validasi | Jul – Des 2025 | memilih model, kalibrasi, memilih ambang |
| Uji | Jan – Nov 2026 | **satu kali** di akhir, untuk model terpilih saja |

**Metrik utama:** PR-AUC (kelas positif jarang, ±5%), ditambah F1, presisi, recall, recall pada hari ekstrem ≥50 mm, dan Brier score untuk kalibrasi peluang.

### Seleksi model di data validasi

| Run | Model | Parameter kunci | `val_pr_auc` |
|---|---|---|:-:|
| `baseline-aturan-20mm` | Aturan: prakiraan best_match ≥20 mm | – | 0,295 |
| **`logreg-C0.1`** | **Regresi logistik** | **C=0,1, class_weight=balanced** | **0,327** |
| `logreg-C1` | Regresi logistik | C=1,0, class_weight=balanced | 0,325 |
| `rf-depth6` | Random forest | 400 pohon, max_depth=6, min_samples_leaf=5 | 0,296 |
| `rf-depth12` | Random forest | 400 pohon, max_depth=12, min_samples_leaf=3 | 0,274 |
| `xgb-depth3` | XGBoost | 400 pohon, max_depth=3, lr=0,03, scale_pos_weight=10,6 | 0,275 |
| `xgb-depth5` | XGBoost | 300 pohon, max_depth=5, lr=0,03, min_child_weight=3 | 0,291 |

Model paling sederhana menang. Random forest dan XGBoost terlalu menyesuaikan diri dengan data latih
(±1,5 tahun × 8 kota), sedangkan regresi logistik dengan regularisasi kuat lebih stabil.

### Run juara di data uji (`champion-logreg-C0.1`)

Model dikalibrasi (sigmoid, di data validasi), ambang keputusan 0,1301 dipilih di validasi, lalu dinilai sekali di data uji 2026.

| Data uji Jan–Nov 2026 | Pembanding (aturan ≥20 mm) | Model A |
|---|:-:|:-:|
| PR-AUC | 0,323 | **0,404** |
| F1 | 0,327 | **0,391** |
| Recall | 0,349 | **0,754** |
| Presisi | **0,308** | 0,264 |
| Recall hari ≥50 mm | 0,286 (2 dari 7) | **0,714 (5 dari 7)** |
| Brier score | – | 0,037 |
| Brier skill vs klimatologi | – | 0,235 |

Bootstrap per tanggal (2.000 sampel): selisih PR-AUC median **+0,078**, IK 95% [+0,013; +0,141], jadi keunggulannya
bukan kebetulan. Selisih F1 IK 95% [−0,004; +0,139] masih menyentuh nol, jadi untuk F1 keunggulannya belum pasti.

### Registrasi

| | |
|---|---|
| Nama model | `siaganusa-hujan` |
| Versi | 1 (23 Nov 2026), dari run `champion-logreg-C0.1` |
| Alias | `@champion` |
| Tag versi | `threshold=0.1301` |
| Syarat daftar | mengalahkan pembanding di data uji pada PR-AUC **dan** F1 (keduanya terpenuhi) |

**Dipakai aplikasi:** job `predict` ([`pipeline/predict.py`](../pipeline/predict.py)) memuat `models:/siaganusa-hujan@champion`
setiap pagi 05.30 WIB → tabel `rain_predictions` → endpoint `/api/rain-outlook`, kartu "Peluang hujan besok" di dasbor,
dan tool agen `get_rain_chance_tomorrow`. Salinan artefak yang sama di-commit di [`models/`](../models/) sebagai cadangan
kalau registry kosong (clean clone) atau server MLflow mati.

## 2. Bobot indeks risiko banjir (`siaganusa-indeks-risiko`)

Indeks risiko banjir Jakarta menggabungkan hujan 72 jam, prakiraan hujan, dan debit sungai GloFAS. Eksperimen ini
menguji apakah bobot manual yang dipakai layak, dengan label "ada laporan banjir PetaBencana di Jabodetabek hari itu"
(musim hujan 2017/18 – 2024/25). Metrik: ROC-AUC untuk hari dengan ≥5, ≥20, dan ≥50 laporan.

| Run | Metode | AUC ≥5 | AUC ≥20 | AUC ≥50 |
|---|---|:-:|:-:|:-:|
| `manual-v1` (dipakai) | bobot tetap | 0,591 | 0,661 | 0,777 |
| `sama-rata` | bobot sama | 0,592 | 0,665 | 0,779 |
| `hanya-hujan72` | satu komponen | 0,558 | 0,572 | 0,704 |
| `hanya-prakiraan` | satu komponen | 0,527 | 0,542 | 0,635 |
| `hanya-debit` | satu komponen | 0,597 | 0,681 | 0,739 |
| `logreg-nonneg-loso` | regresi logistik koefisien ≥0, validasi *leave-one-season-out* | 0,590 | 0,662 | 0,757 |
| `uji-kepekaan-grid` | semua kombinasi bobot (grid 0,05) | median 0,591 | median 0,664 | median 0,767 |
| `bootstrap-selisih-auc` | bootstrap per musim, logreg − manual | IK [−0,011; +0,008] | IK [−0,014; +0,020] | IK [−0,065; 0,000] |

Kesimpulan: bobot hasil data **tidak** lebih baik dari bobot manual (IK selisih memuat nol), dan bobot manual unggul
untuk hari banjir besar (≥50 laporan). Bobot manual dipertahankan karena lebih mudah dijelaskan ke warga.

## 3. Model B · peluang ada laporan banjir besok (`siaganusa-banjir`)

**Label:** ada ≥1 laporan banjir PetaBencana dalam radius 20 km dari titik kota pada hari target (8 kota). Label tambahan untuk evaluasi: banjir meluas (≥3 sel ±5 km) dan ≥20 laporan.
**Fitur (25):** hujan hari T dan T−1, hujan teramati sampai T−2 (3/7/14/30 hari, indeks hujan anteseden), kelembapan tanah ERA5-Land (T−6), debit GloFAS, musim, kota.
Di pelatihan, hujan T dan T−1 diambil dari ERA5. Di **uji realistis**, nilainya diganti prakiraan best_match yang benar-benar terbit pagi T−1.

| Bagian | Periode | Dipakai untuk |
|---|---|---|
| Pengembangan | Feb 2017 – Jun 2025 | *leave-one-year-out* per tahun hidrologi Jul–Jun (9 fold) |
| Uji | Jul 2025 – 17 Des 2026 | **satu kali** di akhir |

**Pembanding:** `risk-v1` (rumus produksi, informasi sama) dan `kota+musim` (regresi logistik yang hanya tahu kota dan bulan). Pembanding kedua perlu karena laporan banjir ada di 41% hari Jakarta, sedangkan di kota lain hanya 2–7%.

### Seleksi model (LOSO, pengembangan)

| Run | PR-AUC | AUC | AUC dalam kota | AUC Jakarta ≥20 |
|---|:-:|:-:|:-:|:-:|
| `risk-v1` | 0,146 | 0,678 | 0,593 | 0,684 |
| `kota-musim` | 0,322 | 0,828 | 0,573 | 0,663 |
| **`logreg-C0.1`** | **0,374** | **0,836** | **0,620** | **0,752** |
| `logreg-C1` | 0,374 | 0,836 | 0,620 | 0,751 |
| `hgb-monoton-d3` | 0,367 | 0,833 | 0,613 | 0,723 |
| `hgb-bebas-d3` | 0,355 | 0,832 | 0,608 | 0,713 |
| `hgb-monoton-l15` | 0,362 | 0,833 | 0,615 | 0,730 |

Ablasi (`ablasi-*`): tanpa kelembapan tanah 0,372, tanpa debit 0,373, tanpa prakiraan 0,369, tanpa hujan teramati 0,369. Riset `riset-tambah-chirps`: 0,387 (PR-AUC dalam kota 0,122 → 0,139).

### Run juara di data uji (`champion-logreg-C0.1`)

| Uji realistis, Jul 2025 – Des 2026 | `risk-v1` | `kota+musim` | Model B |
|---|:-:|:-:|:-:|
| PR-AUC (ada laporan) | 0,089 | 0,123 | **0,136** |
| AUC | 0,651 | 0,772 | **0,776** |
| AUC dalam kota | 0,603 | 0,625 | **0,657** |
| PR-AUC banjir meluas (16 kejadian) | **0,079** | 0,015 | 0,016 |
| Brier | – | 0,043 | 0,043 |

Bootstrap per tahun (`bootstrap-per-tahun`, 2.000 sampel, pengembangan): PR-AUC vs `risk-v1` +0,227, IK 95% [+0,171; +0,312]; vs `kota+musim` +0,049 [+0,024; +0,079]; AUC dalam kota vs `risk-v1` +0,033 [−0,015; +0,078].

| Registrasi | |
|---|---|
| Nama model | `siaganusa-banjir` v1 (23 Des 2026), alias `@champion` |
| Tag versi | `threshold_tinggi=0.6118`, `threshold_sedang=0.1906` |
| Syarat daftar | di uji realistis PR-AUC mengalahkan `risk-v1` **dan** `kota+musim`, dan di pengembangan mengalahkan `risk-v1` (terpenuhi) |

**Catatan:** keunggulan terbesar berasal dari fitur kota. Banjir meluas di data uji lebih baik ditangkap `risk-v1`. Peringatan level Tinggi hanya pernah muncul untuk Jakarta (presisi 60% di pengembangan, 7 dari 19 = 37% di uji), karena laporan Jakarta turun dari 41% hari menjadi 13%. **Dipakai aplikasi:** job `predict_flood` ([`pipeline/predict_flood.py`](../pipeline/predict_flood.py)) memuat `models:/siaganusa-banjir@champion` setiap pagi 05.30 WIB → tabel `flood_predictions` → endpoint `/api/flood-outlook`. Belum ditampilkan di dasbor (#47). Salinan artefak di [`models/siaganusa-banjir/`](../models/siaganusa-banjir/) dipakai kalau MLflow tidak terjangkau.

## Mengulang eksperimen · *Reproducing*

```bash
docker compose up -d --build        # db + mlflow + scheduler mengisi data dari API sumber
pip install -e ".[dev,ml]"
jupyter lab notebooks/              # jalankan 03, 04, lalu 05; run tercatat di http://127.0.0.1:5000
```

Notebook 05 butuh data mentah tambahan (`docs/data-processing.md` §2.5). Notebook 04 dan 05 mendaftarkan versi baru dan memindahkan alias `@champion` hanya kalau model baru mengalahkan pembanding.
