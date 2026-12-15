# Kopi Niaga

Aplikasi pencatatan jual beli kopi dari kebun ke pabrik. Pembelian menambah stok, penjualan menguranginya. Dashboard menampilkan stok terkini dan selisih nominal penjualan dengan pembelian. Angka tersebut belum memperhitungkan biaya usaha.

## Membuka revisi

Ekstrak ZIP ke folder baru. Pada proyek lama, salin hanya file yang tercantum pada daftar perubahan di LAPORAN-QA.md jika ingin mempertahankan folder kerja yang ada. Pertahankan konfigurasi dan kredensial lokal. Revisi ini menambah migration `0002_sesuaikan_pdf` yang menyamakan database dengan rancangan PDF (kolom ID menjadi IDENTITY dan nilai DEFAULT di level database). Data tidak diubah.

## Menjalankan pada Windows

Gunakan Python 3.12, Node.js yang mendukung Vite 6, dan PostgreSQL. Buka dua terminal PowerShell dari folder proyek.

**Terminal backend**

Jika environment lama sudah aktif dan dependensi sudah terpasang, langsung jalankan Uvicorn dari folder backend. Untuk instalasi baru, siapkan environment seperti berikut.

~~~powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
~~~

Isi konfigurasi lokal dengan koneksi PostgreSQL, JWT secret, serta origin frontend yang sesuai. Pastikan nama database sudah benar. Jalankan migrasi untuk database baru yang masih kosong maupun database lama yang masih di revisi 0001_initial. Migration 0002 aman diulang dan tidak mengubah data.

~~~powershell
.\.venv\Scripts\python -m alembic upgrade head
.\.venv\Scripts\python -m uvicorn app.main:app --reload
~~~

**Terminal frontend**

~~~powershell
cd frontend
npm ci
npm run dev
~~~

Buka [aplikasi](http://localhost:5173). Backend berada di [localhost port 8000](http://localhost:8000/docs). Alamat API default adalah `http://localhost:8000/api`. Pertahankan `frontend/.env` yang sudah ada jika memakai alamat berbeda. Untuk membuat build produksi, jalankan `npm run build` di folder frontend.

Di Linux atau macOS, gunakan `python3.12 -m venv .venv`, lalu `source .venv/bin/activate`. Gunakan `python -m pip`, `python -m alembic`, dan `python -m uvicorn` dari environment tersebut.

## Akun dan data

Gunakan akun lama jika tersedia. Menu **Daftar akun** tersedia pada halaman Masuk di development dan production. Di development, akun pertama pada database kosong menjadi admin; di production semua pendaftaran mandiri menjadi staf. Gunakan akun admin yang sudah diprovisikan secara aman. Admin dapat mengelola pengguna melalui sidebar. Untuk mulai mencatat, masukkan produk, pemilik kebun dan pabrik. Produk baru memiliki stok awal 0 kg.

## Teknologi dan QA

Frontend menggunakan React, TypeScript, Sass, React Router, TanStack Query, Axios, dan Vite. Backend menggunakan FastAPI, SQLAlchemy, Alembic, PostgreSQL, JWT dan Argon2. Lihat LAPORAN-QA.md untuk hasil uji, rincian perubahan, dan cara menjalankan ulang pengujian terisolasi.
