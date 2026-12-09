# Kopi Niaga · Laporan perbaikan dan QA

**Hasil 9 Desember 2026 — 24 dari 24 skenario lulus.** Build produksi berhasil. Pengujian menggunakan PostgreSQL lokal terpisah, FastAPI, dan Chromium yang membuka hasil build Vite. Database pengguna tidak diakses. Tidak ada commit, push, deployment, atau migrasi baru.

## Temuan dan perbaikan

| Temuan audit | Perubahan |
|---|---|
| BUG-001 · Frontend memanggil PUT dan DELETE pengguna, tetapi router hanya menyediakan GET dan POST. | Endpoint admin ditambahkan. Password boleh dikosongkan di form ubah. Username duplikat, penghapusan akun sendiri, penurunan peran admin terakhir, dan penghapusan pengguna dengan riwayat ditolak. |
| BUG-002 · Pencarian mitra membandingkan dua pasangan ID dengan operator OR. Dua kolom yang sama-sama kosong bisa membuat baris pertama terpilih. | Backend menghubungkan mitra melalui FK transaksi yang tepat. Nama penginput diambil dari tabel pengguna. Staf dapat melihat nama penginput tanpa akses ke daftar pengguna. |
| BUG-003 · Dashboard membaca data kosong setelah permintaan API gagal. | Tersedia tampilan memuat, kosong, gagal, dan tombol Coba lagi. Jika PostgreSQL tidak dapat dihubungi, API mengembalikan 503 dengan pesan dalam bahasa Indonesia. |
| BUG-004 · Kegagalan simpan atau hapus tidak ditangani pada halaman transaksi dan master. | Pesan ditampilkan di form atau di atas tabel. Form yang gagal disimpan tetap terbuka sehingga pengguna dapat memperbaiki isian. |
| BUG-005 · Operasi transaksi sudah memakai penguncian dan rollback. Namun stok juga dapat ditulis langsung melalui CRUD produk. | Penguncian dan rollback dipertahankan. API produk menolak field stok. Produk baru dimulai dari 0 kg. Perubahan stok melalui transaksi diuji untuk tambah, ubah, hapus, serta dua penjualan bersamaan. |

## Database dan keputusan tampilan

- Delapan tabel bisnis ditemukan setelah migrasi awal dijalankan pada database QA kosong. Nama kolom, tipe data dan presisi pada model sesuai rancangan. Tabel teknis Alembic tidak termasuk hitungan delapan tabel bisnis.
- Delapan FK pada PostgreSQL sesuai LRS. Pembelian terhubung ke kebun dan pengguna, penjualan ke pabrik dan pengguna. Setiap tabel detail terhubung ke header transaksi serta produk. Seluruh tabel bisnis memiliki primary key, dan username memiliki indeks unik. Metode pembayaran tetap berupa VARCHAR(30).
- Tidak ada batas stok menipis pada implementasi awal. Revisi memakai **≤ 50 kg**. Indikator dapat diubah di frontend/src/ui.tsx. Panjang batang stok dibandingkan dengan stok produk terbanyak yang sedang ditampilkan.
- Panel menampilkan lima transaksi terbaru. Urutan memakai tanggal transaksi, kemudian ID terbesar dan jenis transaksi jika tanggal sama. Skema hanya menyimpan tanggal, sehingga urutan jam input antara pembelian dan penjualan pada hari yang sama tidak diketahui.
- Pada transaksi baru atau yang disimpan ulang, backend membulatkan nilai tiap baris ke dua desimal sebelum menjumlahkannya. Subtotal dari klien diabaikan. Nilai historis tidak dihitung ulang secara massal.

## Kesesuaian halaman

Tujuh halaman dibandingkan secara visual dengan screenshot pada tampilan desktop Chromium 1320 × 750. Pemeriksaan mencakup urutan, posisi, warna dan isi komponen utama. Font, skala dan jarak tidak diuji dengan perbandingan piksel.

| Halaman | Hasil pemeriksaan |
|---|---|
| Dashboard | Empat kartu, dua panel berdampingan, indikator stok dan tautan Kelola produk. Pembelian bertanda minus dan penjualan bertanda plus. |
| Pembelian | Tombol hijau, nomor PB, tanggal, kebun, penginput dan subtotal. Detail dapat dibuka untuk melihat produk dan tombol aksi. |
| Penjualan | Tombol biru, nomor PJ, pabrik, badge pembayaran, penginput dan subtotal. Detail dapat dibuka dan ditutup. |
| Produk Kopi | Harga beli dan jual per kg, badge jenis kopi, stok, pencarian dan tombol tambah merah. Stok tidak dapat diedit di form. |
| Pemilik Kebun | Nama, nama kebun, telepon, alamat, pencarian serta aksi ubah dan hapus. |
| Pabrik | Nama pabrik, telepon, email, alamat dan aksi. Format email juga divalidasi di backend. |
| Pengguna | Identitas kuning pada sidebar, tombol tambah merah, badge peran dan placeholder password statis. Respons API pengguna tidak menyertakan password atau hash. |

## Hasil pengujian

| ID | Skenario | Status | Hasil yang diamati |
|---|---|---|---|
| TC-01 | Login valid | PASS | Dashboard terbuka. Database kosong menampilkan pesan belum ada transaksi. |
| TC-02 | Login tidak valid | PASS | Pesan username atau password salah muncul pada halaman masuk. |
| TC-03 | Tambah produk | PASS | Produk muncul di tabel dengan stok 0 kg. |
| TC-04 | Tambah kebun | PASS | Kebun tersimpan dari form dan dapat dipilih saat pembelian. |
| TC-05 | Tambah pabrik | PASS | Pabrik tersimpan dari form dan dapat dipilih saat penjualan. |
| TC-06 | Pembelian 100 kg | PASS | Stok naik dari 0 ke 100 kg. |
| TC-07 | Penjualan 30 kg | PASS | Stok turun dari 100 ke 70 kg. |
| TC-08 | Penjualan melebihi stok | PASS | Penjualan 71 kg ditolak saat tersedia 70 kg. Nama produk muncul di pesan kesalahan dan stok tetap 70 kg. |
| TC-09 | Ubah transaksi | PASS | Pembelian diubah ke 110 kg, penjualan ke 40 kg. Stok akhir 70 kg. Subtotal menjadi Rp 8.800.000 dan Rp 3.800.000. Diuji melalui API. |
| TC-10 | Hapus transaksi | PASS | Menghapus penjualan 5 kg mengembalikan stok dari 75 ke 80 kg. Menghapus pembelian 10 kg menurunkannya ke 70 kg. Diuji melalui API. |
| TC-11 | Beberapa mitra | PASS | Dua kebun dan dua pabrik dipetakan ke baris yang tepat di browser beserta nama penginput. |
| TC-12 | Buka dan tutup detail | PASS | Produk dan aksi terlihat saat dibuka, aksi tersembunyi saat ditutup pada kedua jenis transaksi. |
| TC-13 | Tambah pengguna | PASS | Staf baru tersimpan melalui form admin. |
| TC-14 | Ubah pengguna | PASS | Nama berubah dan password lama tetap bisa dipakai setelah kolom password dibiarkan kosong. |
| TC-15 | Hapus pengguna | PASS | Staf tanpa transaksi berhasil dihapus dari halaman pengguna. |
| TC-16 | Username duplikat | PASS | API menolak dengan 409. |
| TC-17 | Pencarian master | PASS | Keempat halaman menampilkan baris yang cocok dan pesan saat pencarian tidak menghasilkan data. |
| TC-18 | Kegagalan API | PASS | Permintaan terputus menampilkan pesan koneksi. API yang berjalan tanpa koneksi PostgreSQL mengembalikan 503. Dashboard pulih setelah Coba lagi. |
| TC-19 | Ringkasan dashboard | PASS | Data uji menghasilkan stok 75 kg, pembelian Rp 9.500.000, penjualan Rp 4.250.000 dan selisih Rp -5.250.000. Urutan transaksi terbaru juga diperiksa. |
| TC-20 | Logout | PASS | Halaman masuk tampil dan token aplikasi tidak lagi tersimpan. |
| TC-21 | Data masih direferensikan | PASS | Penghapusan kebun, pabrik, produk dan penginput transaksi ditolak dengan 409. |
| TC-22 | Akses staf ke administrasi | PASS | Permintaan daftar, ubah dan hapus pengguna menggunakan token staf ditolak dengan 403. |
| TC-23 | Hapus pembelian yang stoknya sudah terjual | PASS | API menolak penghapusan dengan 409. Stok tetap 70 kg. Pengurangan pembelian yang akan membuat stok negatif juga ditolak. |
| TC-24 | Build produksi | PASS | TypeScript dan Vite selesai tanpa error. Hasil build dibuka di Chromium untuk pengujian. |

**Uji tambahan.** Dua penjualan bersamaan sebesar 60 kg saat stok 70 kg menghasilkan satu transaksi berhasil dan satu ditolak. Stok akhir 10 kg. Uji juga mencakup produk ganda dalam satu transaksi, pembulatan subtotal, input email dan harga tidak valid, serta penolakan penulisan stok langsung.

**Belum diuji.** Database lama milik pengguna, peramban selain Chromium, tampilan pada perangkat fisik, dan deployment. Data lama tidak dibaca atau ditimpa. Selisih jual − beli merupakan perbandingan dua total transaksi dan tidak menunjukkan laba bersih.

## File yang berubah

| Lokasi | File |
|---|---|
| Backend | backend/app/routers.py, backend/app/schemas.py, backend/app/main.py |
| Frontend yang diperbarui | frontend/src/App.tsx, frontend/src/api.ts, frontend/src/types.ts, frontend/src/styles.scss |
| Komponen frontend baru | frontend/src/Dashboard.tsx, frontend/src/Master.tsx, frontend/src/Transactions.tsx, frontend/src/ui.tsx |
| Dokumentasi dan pengujian | README.md, LAPORAN-QA.md, qa/check.py |

Model, migrasi awal, stack, lockfile, dan dependensi aplikasi dipertahankan. ZIP memuat source code dan contoh konfigurasi. File .env aktif, database, riwayat Git, dependensi terpasang, dan hasil build lokal tidak disertakan.

## Menjalankan dan mengulang QA

Petunjuk setup dan perintah lengkap Windows ada di README.md. Untuk penggunaan harian, jalankan `python -m uvicorn app.main:app --reload` dari folder backend dengan environment aktif, lalu `npm run dev` dari folder frontend.

Untuk mengulang suite, siapkan PostgreSQL lokal dengan **database baru yang kosong** bernama `kopi_qa_...`. Pasang dependensi backend dan jalankan `npm ci` di frontend. Pasang `playwright` di environment Python QA dan jalankan `python -m playwright install chromium`. Set variabel `KOPI_TEST_DATABASE_URL` ke URL SQLAlchemy database QA, dengan driver `postgresql+psycopg`. Dari akar proyek jalankan `python qa/check.py`. Skrip memulai API dan frontend sendiri, menolak database yang sudah berisi tabel, dan membiarkan hasil uji tersimpan pada database QA. Untuk memakai Chromium yang telah tersedia, set `CHROMIUM_PATH` ke executable tersebut.
