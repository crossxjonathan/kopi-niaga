# Kopi Niaga

Aplikasi pencatatan pembelian dan penjualan kopi.

## Stack
- Frontend: React + Vite + TypeScript + Sass, React Router, Axios, TanStack Query
- Backend: FastAPI, SQLAlchemy 2, Pydantic, Alembic, psycopg
- Database: PostgreSQL

## Menjalankan backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env  # Windows; atau cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```
Buat user admin pertama melalui endpoint `POST /api/auth/seed-admin` hanya untuk lingkungan development, lalu login di `/docs`.

## Menjalankan frontend
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

Frontend berjalan di `http://localhost:5173`, backend di `http://localhost:8000`.
Pastikan PostgreSQL aktif dan `DATABASE_URL` pada backend benar.

## Catatan penting
- Struktur database mengikuti delapan tabel pada `kopidb.sql`.
- Password disimpan sebagai hash Argon2.
- Perubahan stok dilakukan di backend dalam transaksi database dan mengunci baris produk (`SELECT FOR UPDATE`).
- Endpoint seed admin hanya aktif saat `APP_ENV=development`. Hapus/nonaktifkan untuk produksi.
