# PROGRESS

Cara baca: centang `[x]` berarti selesai **dan** test-nya hijau di CI.
Rencana per minggu ada di `SPRINTS.md`. Angka dalam kurung (W1-W4) = minggu target.

Status sebenarnya selalu bisa dicek di:
- API hidup: buka `http://localhost:8000/docs` (daftar endpoint, bisa dicoba langsung)
- Test: tab **Actions** di GitHub (hijau = aman, merah = ada yang rusak)

Aturan layer: Frontend → Controller → Business logic → Data access → DB.
Tidak boleh melompat layer.

## Layer 1: Controller (`backend/app/controllers/`)
- [x] `GET /players` (daftar + pencarian)
- [x] `GET /players/{id}` (profil + riwayat valuasi)
- [x] `POST /predict`
- [x] `GET /metrics`
- [x] `GET /stream/predictions` (SSE)

## Layer 2: Business logic (`backend/app/services/`)
- [x] Daftar dan detail pemain
- [x] Aturan "undervalued" (ambang 15%)
- [ ] Ganti prediksi placeholder dengan model LightGBM/Ridge (W3)
- [ ] Fitur rolling form dari event streaming (W3)

## Layer 3: Data access (`backend/app/data_access/`)
- [x] Fungsi baca/tulis dengan data contoh (FAKE)
- [ ] Baca tabel Gold (Parquet) lewat DuckDB (W2)
- [ ] Tulis dan baca tabel `predictions` (W3)

## Kontrak
- [ ] `backend/app/schemas.py` dibekukan (W1, hari ke-2)

## Frontend (`dashboard/`)
- [ ] Salin dashboard-3 ke folder `dashboard/` dan `bun run build` sukses (W1)
- [ ] Halaman daftar dan detail pemain dari API (W1)
- [ ] Grafik nilai historis (W2)
- [ ] Halaman metrik model (W2)
- [ ] Panel aliran prediksi (SSE) dan daftar "undervalued" (W3)

## Pipeline data (di luar tumpukan aplikasi, hanya mengisi data)
- [ ] Tes asap Docker Compose Redpanda + Spark (W1)
- [ ] Bronze: CSV Kaggle → Parquet (W1)
- [ ] Silver (W1-W2)
- [ ] Gold: tabel fitur point-in-time (W2)
- [ ] Baseline persistence dan Ridge (W1-W2)
- [ ] LightGBM + `metrics.json` (W2)
- [ ] Producer replay → Redpanda (W3)
- [ ] Spark Structured Streaming → tabel fitur terbaru (W3)
- [ ] Benchmark Spark vs DuckDB, data 1x dan 10x (W4)

## CI/CD
- [x] CI backend (ruff + pytest)
- [ ] CI dashboard (aktifkan blok yang di-comment di `ci.yml`) (W1)
- [ ] Branch protection (PR wajib hijau) (W1)
- [ ] Deploy dashboard ke Vercel (W4)

## Laporan dan demo (W4)
- [ ] Bagian legal/etika data (ToS Transfermarkt, CC0, tanpa scraping)
- [ ] Pernyataan jujur: medium data, streaming = replay historis
- [ ] Pembahasan bias label crowd-sourced
- [ ] Latihan demo ujung ke ujung (2x berturut-turut tanpa error)

## Catatan
- Data sekarang masih contoh. Dashboard bisa dibangun terhadap kontrak API ini
  tanpa menunggu pipeline.
- Mengubah `backend/app/schemas.py` = mengubah kontrak. Kabari tim.
- Fitur dibekukan hari Kamis minggu 4.
