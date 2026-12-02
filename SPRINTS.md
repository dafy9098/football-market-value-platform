# SPRINTS (4 minggu, 4 orang)

Peran:
- **A** data engineer: Bronze, Silver, Gold, streaming
- **B** ML
- **C** backend
- **D** frontend dan CI/CD

Ritme: Senin perencanaan 15 menit. Jumat demo ke Head of IT, lalu centang `PROGRESS.md`.

## Stack v1 (minimum)

| Bagian | Dipakai | Ditunda / dibuang |
|---|---|---|
| Penyimpanan | Parquet + DuckDB | Delta Lake, PostgreSQL, MinIO |
| Batch | PySpark | Airflow/Prefect (cukup Makefile) |
| Streaming | Redpanda + Spark Structured Streaming (irisan tipis) | football-data.org (bonus saja) |
| ML | Ridge (baseline) + LightGBM | XGBoost, SHAP |
| Versioning model | file model + `metrics.json` | MLflow |
| Backend | FastAPI (sudah ada) | deploy backend |
| Dashboard | dashboard-3 + Recharts | - |
| Infra | Docker Compose (Redpanda + Spark) | Kubernetes, cloud berbayar |
| Deploy | Dashboard ke Vercel; pipeline lokal | - |

## Minggu 1: Fondasi dan kontrak

- A: unduh dataset, Bronze, mulai Silver
- B: EDA, baseline persistence
- C: kontrak `schemas.py` dibekukan di hari ke-2
- D: dashboard-3 ke `dashboard/`, sambung ke API data contoh, aktifkan job CI dashboard
- Semua: tes asap Docker Compose Redpanda + Spark

**Selesai kalau:** CI backend dan dashboard hijau; halaman daftar dan detail pemain tampil dari API; Bronze terisi; `bun run build` sukses.

## Minggu 2: Data asli dan model

- A: Silver dan Gold (tabel fitur point-in-time, split berdasarkan waktu)
- B: Ridge lalu LightGBM, metrik ke `metrics.json`
- C: data access membaca Gold lewat DuckDB
- D: grafik nilai historis dan halaman metrik

**Selesai kalau:** dashboard menampilkan pemain asli; ada R² dan MAE nyata yang mengalahkan baseline persistence.

## Minggu 3: Streaming tipis dan integrasi

- A: producer replay → Redpanda → Spark Streaming → tabel fitur terbaru
- B: model dipasang ke business logic
- C: `/predict` memakai model asli; SSE membaca tabel prediksi
- D: panel aliran prediksi dan daftar "undervalued"

**Selesai kalau:** satu event dari producer terlihat mengubah prediksi di dashboard (ujung ke ujung).

## Minggu 4: Rapikan, laporan, demo

- Hari 1-3: perbaikan bug, benchmark Spark vs DuckDB (data 1x dan 10x saja), deploy dashboard ke Vercel
- **Fitur dibekukan hari Kamis**
- Hari terakhir: laporan dan latihan demo

Isi laporan wajib: legal/etika data, jujur bahwa ini medium data, streaming adalah replay historis, bias label crowd-sourced.

**Selesai kalau:** demo ujung ke ujung berjalan dua kali berturut-turut tanpa error; laporan selesai.

## Jaring pengaman

1. **Tes asap Spark + Redpanda di minggu 1.** Jika di akhir minggu 1 belum jalan di laptop tim, pakai consumer Python biasa dengan Redpanda untuk streaming, dan laporkan dengan jujur.
2. **Jika minggu 2 terlambat,** korbankan LightGBM dulu: pakai Ridge saja dan tulis alasannya. Alur ujung ke ujung di minggu 3 lebih penting daripada akurasi.

## Risiko terbesar

Streaming di minggu 3 tidak punya ruang untuk mengulang. Tes asap minggu 1 tidak boleh dilewati.
