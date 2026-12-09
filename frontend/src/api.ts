import axios from "axios";
export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000/api",
});
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("kn_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});
api.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err.response?.status === 401 && err.config?.url !== "/auth/login") {
      localStorage.removeItem("kn_token");
      localStorage.removeItem("kn_user");
      window.dispatchEvent(new Event("kn-logout"));
    }
    return Promise.reject(err);
  },
);

export function errorText(err: unknown) {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (err.response?.status === 422) {
      const field = Array.isArray(detail)
        ? detail[0]?.loc?.slice(-1)[0]
        : undefined;
      const hints: Record<string, string> = {
        jumlah_kg:
          "Jumlah harus lebih dari 0 kg dan maksimal tiga angka desimal.",
        harga_per_kg:
          "Harga per kg harus nol atau lebih dengan maksimal dua angka desimal.",
        harga_beli: "Periksa harga beli. Gunakan maksimal dua angka desimal.",
        harga_jual: "Periksa harga jual. Gunakan maksimal dua angka desimal.",
        email: "Format email belum benar.",
        password: "Password harus terdiri dari 8 hingga 128 karakter.",
        id_produk: "Pilih produk kopi.",
        id_pemilik_kebun: "Pilih pemilik kebun.",
        id_pabrik: "Pilih pabrik.",
      };
      return (
        hints[field] || "Periksa kembali kolom wajib, format, dan batas angka."
      );
    }
    if (!err.response)
      return "Tidak dapat terhubung ke server. Periksa koneksi lalu coba lagi.";
  }
  return "Permintaan gagal diproses. Silakan coba lagi.";
}
