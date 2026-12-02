# Football Player Market Value Lakehouse

Proyek big data: ETL batch + streaming dan aplikasi prediksi market value pemain.
Lihat `PROGRESS.md` untuk status dan `SPRINTS.md` untuk rencana 4 minggu.

## Arsitektur aplikasi (3 layer)

```
Frontend (dashboard/, Next.js)
   │ HTTP / SSE
Controller     backend/app/controllers/   terima request, validasi, kembalikan JSON
   │
Business logic backend/app/services/      aturan dan perhitungan
   │
Data access    backend/app/data_access/   baca/tulis data (sekarang data contoh)
   │
DB             Parquet (Gold), dibaca lewat DuckDB
```

Pipeline Bronze/Silver/Gold dan streaming hanya **mengisi DB**; aplikasi hanya **membaca**.

## Menjalankan backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Buka http://localhost:8000/docs untuk melihat dan mencoba semua endpoint.

## Test dan lint

```bash
cd backend
ruff check .
pytest
```

Test dibagi per layer: `tests/test_data_access.py`, `tests/test_services.py`,
`tests/test_controllers.py`.

## Endpoint

| Method | Path | Fungsi |
|---|---|---|
| GET | `/players?search=` | daftar dan pencarian pemain |
| GET | `/players/{id}` | profil dan riwayat valuasi |
| POST | `/predict` | prediksi market value (`{"player_id": 1}`) |
| GET | `/metrics` | metrik model |
| GET | `/stream/predictions` | aliran prediksi terbaru (SSE) |
| GET | `/health` | cek hidup |

## Lisensi

Kode: MIT (lihat `LICENSE`). Lisensi ini hanya mencakup kode di repo ini, **tidak**
mencakup data. Data berasal dari dcaribou/transfermarkt-datasets dan konten aslinya milik
Transfermarkt; jangan mengunggah ulang data mentah ke repo.

## Catatan

- Prediksi dan data saat ini adalah placeholder agar dashboard bisa dibangun lebih dulu.
- Data sumber: dcaribou/transfermarkt-datasets (CC0). Jangan scraping Transfermarkt.
  Cantumkan atribusi dan sifat non-komersial/akademik di laporan.
