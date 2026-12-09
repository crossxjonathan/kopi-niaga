export type User = {
  id_user: number;
  nama: string;
  username: string;
  role: string;
};
export type Product = {
  id_produk: number;
  nama_produk: string;
  jenis_kopi: string | null;
  harga_beli: number;
  harga_jual: number;
  stok: number;
};
export type Partner = {
  id_pemilik_kebun?: number;
  id_pabrik?: number;
  nama: string;
  nama_kebun?: string;
  telepon?: string;
  email?: string;
  alamat?: string;
};
export type Detail = {
  id_produk: number;
  jumlah_kg: number;
  harga_per_kg: number;
};
export type Transaction = {
  id_pembelian?: number;
  id_penjualan?: number;
  id_pemilik_kebun?: number;
  id_pabrik?: number;
  id_admin: number;
  tanggal: string;
  sub_total: number;
  metode_pembayaran?: string;
  details: Detail[];
};

export type ListedTransaction = Omit<Transaction, "details"> & {
  nama_mitra: string;
  nama_admin: string;
  details: (Detail & { nama_produk: string; subtotal_item: number })[];
};
