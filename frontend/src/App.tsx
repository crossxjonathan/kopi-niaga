import { useEffect, useState } from "react";
import {
  Navigate,
  NavLink,
  Route,
  Routes,
  useNavigate,
} from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { api } from "./api";
import type { User } from "./types";
import { Dashboard } from "./Dashboard";
import { Master } from "./Master";
import { Transactions } from "./Transactions";
function Login({ onLogin }: { onLogin: (u: User) => void }) {
  const [register, setRegister] = useState(false);
  const [nama, setNama] = useState("");
  const [username, U] = useState("");
  const [password, P] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [error, E] = useState("");
  const [success, setSuccess] = useState("");
  const [busy, setBusy] = useState(false);
  function switchMode(next: boolean) {
    setRegister(next);
    E("");
    setSuccess("");
    P("");
    setConfirmation("");
    setShowPassword(false);
  }
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (busy) return;
    E("");
    setSuccess("");
    if (register && (!nama.trim() || username.trim().length < 3)) {
      E("Nama wajib diisi dan username minimal 3 karakter.");
      return;
    }
    if (register && (password.length < 8 || password !== confirmation)) {
      E(
        password.length < 8
          ? "Password minimal 8 karakter."
          : "Konfirmasi password tidak sama.",
      );
      return;
    }
    setBusy(true);
    try {
      if (register) {
        await api.post("/auth/register", {
          nama: nama.trim(),
          username: username.trim(),
          password,
        });
        U(username.trim());
        switchMode(false);
        setNama("");
        setSuccess(
          "Akun berhasil dibuat. Silakan masuk dengan username dan password baru.",
        );
      } else {
        const { data } = await api.post("/auth/login", {
          username: username.trim(),
          password,
        });
        localStorage.setItem("kn_token", data.access_token);
        localStorage.setItem("kn_user", JSON.stringify(data.user));
        onLogin(data.user);
      }
    } catch (err: any) {
      const status = err.response?.status;
      const detail = err.response?.data?.detail;
      E(
        typeof detail === "string"
          ? detail
          : status === 422
            ? "Periksa kembali data yang diisi."
            : !status
              ? "Tidak dapat terhubung ke server."
              : register
                ? "Pendaftaran gagal. Coba lagi."
                : "Gagal masuk. Coba lagi.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="login">
      <section className="hero">
        <b className="brand">Kopi Niaga</b>
        <h1>Dari kebun ke pabrik, tercatat rapi.</h1>
        <div className="flow">
          <span>Beli dari kebun</span>→<span>Stok kopi</span>→
          <span>Jual ke pabrik</span>
        </div>
      </section>
      <section className="loginbox">
        <form onSubmit={submit}>
          <h2>{register ? "Daftar akun" : "Masuk"}</h2>
          <p className="muted">
            {register
              ? "Buat akun untuk menggunakan Kopi Niaga."
              : "Masuk untuk mengelola pembelian, stok, dan penjualan."}
          </p>
          {register && (
            <label>
              Nama lengkap
              <input
                value={nama}
                onChange={(e) => setNama(e.target.value)}
                required
                maxLength={100}
                autoComplete="name"
                disabled={busy}
              />
            </label>
          )}
          <label>
            Username
            <input
              value={username}
              onChange={(e) => U(e.target.value)}
              required
              minLength={register ? 3 : undefined}
              maxLength={register ? 50 : undefined}
              autoComplete="username"
              disabled={busy}
            />
          </label>
          <label>
            Password
            <input
              type={showPassword ? "text" : "password"}
              value={password}
              onChange={(e) => P(e.target.value)}
              required
              minLength={register ? 8 : undefined}
              maxLength={register ? 128 : undefined}
              autoComplete={register ? "new-password" : "current-password"}
              disabled={busy}
            />
          </label>
          {register && (
            <label>
              Konfirmasi password
              <input
                type={showPassword ? "text" : "password"}
                value={confirmation}
                onChange={(e) => setConfirmation(e.target.value)}
                required
                minLength={8}
                maxLength={128}
                autoComplete="new-password"
                disabled={busy}
              />
            </label>
          )}
          <label className="auth-show">
            <input
              type="checkbox"
              checked={showPassword}
              onChange={(e) => setShowPassword(e.target.checked)}
            />{" "}
            Tampilkan password
          </label>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          {success && (
            <p className="auth-success" role="status">
              {success}
            </p>
          )}
          <button className="primary full" disabled={busy}>
            {busy ? "Memproses…" : register ? "Daftar" : "Masuk"}
          </button>
          {(register || import.meta.env.DEV) && (
            <div className="auth-switch">
              <span>
                {register ? "Sudah punya akun?" : "Belum punya akun?"}
              </span>
              <button
                type="button"
                className="full"
                onClick={() => switchMode(!register)}
                disabled={busy}
              >
                {register ? "Kembali ke masuk" : "Daftar akun"}
              </button>
            </div>
          )}
        </form>
      </section>
    </div>
  );
}

const menus = [
  ["Ringkasan", [["/", "Dashboard", "neutral"]]],
  [
    "Transaksi",
    [
      ["/pembelian", "Pembelian", "buy"],
      ["/penjualan", "Penjualan", "sell"],
    ],
  ],
  [
    "Data master",
    [
      ["/produk", "Produk Kopi", "master"],
      ["/kebun", "Pemilik Kebun", "master"],
      ["/pabrik", "Pabrik", "master"],
      ["/pengguna", "Pengguna", "user"],
    ],
  ],
] as const;

export default function App() {
  const [user, setUser] = useState<User | null>(() => {
    try {
      return (
        localStorage.getItem("kn_token") &&
        JSON.parse(localStorage.getItem("kn_user") || "null")
      );
    } catch {
      return null;
    }
  });
  const nav = useNavigate();
  const qc = useQueryClient();
  useEffect(() => {
    function reset() {
      qc.clear();
      setUser(null);
      nav("/", { replace: true });
    }
    window.addEventListener("kn-logout", reset);
    return () => window.removeEventListener("kn-logout", reset);
  }, [nav, qc]);
  function logout() {
    localStorage.removeItem("kn_token");
    localStorage.removeItem("kn_user");
    window.dispatchEvent(new Event("kn-logout"));
  }
  if (!user)
    return (
      <Login
        onLogin={(u) => {
          qc.clear();
          setUser(u);
          nav("/");
        }}
      />
    );
  return (
    <div className="app">
      <aside className="side">
        <div className="brand">
          Kopi Niaga<small>Jual beli biji kopi</small>
        </div>
        {menus.map(([group, links]) => (
          <div className="navgroup" key={group}>
            <p className="group">{group}</p>
            {links
              .filter(([path]) => path != "/pengguna" || user.role === "admin")
              .map(([path, label, color]) => (
                <NavLink
                  key={path}
                  to={path}
                  end={path === "/"}
                  className="nav"
                >
                  <i className={"dot " + color} />
                  {label}
                </NavLink>
              ))}
          </div>
        ))}
      </aside>
      <main className="main">
        <header className="top">
          <div>
            <strong>{user.nama}</strong> <small>{user.role}</small>
          </div>
          <button onClick={logout}>Keluar</button>
        </header>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          {(["produk", "kebun", "pabrik", "users"] as const)
            .filter((k) => k !== "users" || user.role === "admin")
            .map((k) => (
              <Route
                key={k}
                path={k === "users" ? "/pengguna" : "/" + k}
                element={
                  <Master
                    key={k}
                    kind={k}
                    onUserChange={(u) => {
                      if (u.id_user === user.id_user) {
                        setUser(u);
                        localStorage.setItem("kn_user", JSON.stringify(u));
                      }
                    }}
                  />
                }
              />
            ))}
          {(["pembelian", "penjualan"] as const).map((k) => (
            <Route
              key={k}
              path={"/" + k}
              element={<Transactions key={k} kind={k} />}
            />
          ))}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}
