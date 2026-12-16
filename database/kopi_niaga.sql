-- =========================================
-- DATABASE PEMASOK KOPI
-- PostgreSQL - 8 Tabel
-- =========================================

-- 1. TABEL USER
CREATE TABLE "user" (
    id_user INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nama VARCHAR(100) NOT NULL,
    username VARCHAR(50) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'admin'
);

-- 2. TABEL PEMILIK KEBUN
CREATE TABLE pemilik_kebun (
    id_pemilik_kebun INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nama VARCHAR(100) NOT NULL,
    nama_kebun VARCHAR(100),
    telepon VARCHAR(20),
    alamat TEXT
);

-- 3. TABEL PABRIK
CREATE TABLE pabrik (
    id_pabrik INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nama VARCHAR(100) NOT NULL,
    telepon VARCHAR(20),
    email VARCHAR(100),
    alamat TEXT
);

-- 4. TABEL PRODUK KOPI
CREATE TABLE produk_kopi (
    id_produk INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nama_produk VARCHAR(100) NOT NULL,
    jenis_kopi VARCHAR(30),
    harga_beli DECIMAL(15,2) NOT NULL DEFAULT 0,
    harga_jual DECIMAL(15,2) NOT NULL DEFAULT 0,
    stok DECIMAL(12,3) NOT NULL DEFAULT 0
);

-- 5. TABEL PEMBELIAN
CREATE TABLE pembelian (
    id_pembelian INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_pemilik_kebun INT NOT NULL,
    id_admin INT NOT NULL,
    tanggal DATE NOT NULL,
    sub_total DECIMAL(18,2) NOT NULL DEFAULT 0,

    FOREIGN KEY (id_pemilik_kebun)
        REFERENCES pemilik_kebun(id_pemilik_kebun),

    FOREIGN KEY (id_admin)
        REFERENCES "user"(id_user)
);

-- 6. TABEL DETAIL PEMBELIAN
CREATE TABLE detail_pembelian (
    id_detail_pembelian INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_pembelian INT NOT NULL,
    id_produk INT NOT NULL,
    jumlah_kg DECIMAL(12,3) NOT NULL,
    harga_per_kg DECIMAL(15,2) NOT NULL,

    FOREIGN KEY (id_pembelian)
        REFERENCES pembelian(id_pembelian)
        ON DELETE CASCADE,

    FOREIGN KEY (id_produk)
        REFERENCES produk_kopi(id_produk)
);

-- 7. TABEL PENJUALAN
CREATE TABLE penjualan (
    id_penjualan INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_pabrik INT NOT NULL,
    id_admin INT NOT NULL,
    tanggal DATE NOT NULL,
    sub_total DECIMAL(18,2) NOT NULL DEFAULT 0,
    metode_pembayaran VARCHAR(30) NOT NULL,

    FOREIGN KEY (id_pabrik)
        REFERENCES pabrik(id_pabrik),

    FOREIGN KEY (id_admin)
        REFERENCES "user"(id_user)
);

-- 8. TABEL DETAIL PENJUALAN
CREATE TABLE detail_penjualan (
    id_detail_penjualan INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_penjualan INT NOT NULL,
    id_produk INT NOT NULL,
    jumlah_kg DECIMAL(12,3) NOT NULL,
    harga_per_kg DECIMAL(15,2) NOT NULL,

    FOREIGN KEY (id_penjualan)
        REFERENCES penjualan(id_penjualan)
        ON DELETE CASCADE,

    FOREIGN KEY (id_produk)
        REFERENCES produk_kopi(id_produk)
);

-- =========================================
-- CONTOH DATA
-- =========================================

-- USER
INSERT INTO "user" (nama, username, password, role)
VALUES ('Admin Utama', 'admin', 'ganti_dengan_hash', 'admin');

-- PEMILIK KEBUN
INSERT INTO pemilik_kebun (nama, nama_kebun)
VALUES ('Pak Budi', 'Kebun Gayo Lestari');

-- PABRIK
INSERT INTO pabrik (nama, email)
VALUES ('PT Kopi Nusantara', 'info@kopinusantara.example');

-- PRODUK KOPI
INSERT INTO produk_kopi
(nama_produk, jenis_kopi, harga_beli, harga_jual, stok)
VALUES
('Arabika Gayo', 'Arabika', 80000, 95000, 100),
('Robusta Lampung', 'Robusta', 35000, 45000, 50);

-- PEMBELIAN
INSERT INTO pembelian
(id_pemilik_kebun, id_admin, tanggal, sub_total)
VALUES (1, 1, '2026-11-03', 50500000);

-- DETAIL PEMBELIAN
INSERT INTO detail_pembelian
(id_pembelian, id_produk, jumlah_kg, harga_per_kg)
VALUES
(1, 1, 500, 80000),
(1, 2, 300, 35000);

-- PENJUALAN
INSERT INTO penjualan
(id_pabrik, id_admin, tanggal, sub_total, metode_pembayaran)
VALUES (1, 1, '2026-11-10', 49250000, 'Transfer');

-- DETAIL PENJUALAN
INSERT INTO detail_penjualan
(id_penjualan, id_produk, jumlah_kg, harga_per_kg)
VALUES
(1, 1, 400, 95000),
(1, 2, 250, 45000);

-- =========================================
-- CEK TOTAL PEMBELIAN
-- =========================================

SELECT
    pb.id_pembelian,
    pb.sub_total AS tersimpan,
    SUM(d.jumlah_kg * d.harga_per_kg) AS hitungan_detail
FROM pembelian pb
JOIN detail_pembelian d
    ON d.id_pembelian = pb.id_pembelian
GROUP BY pb.id_pembelian, pb.sub_total;

-- =========================================
-- CEK TOTAL PENJUALAN
-- =========================================

SELECT
    pj.id_penjualan,
    pj.sub_total AS tersimpan,
    SUM(d.jumlah_kg * d.harga_per_kg) AS hitungan_detail
FROM penjualan pj
JOIN detail_penjualan d
    ON d.id_penjualan = pj.id_penjualan
GROUP BY pj.id_penjualan, pj.sub_total;