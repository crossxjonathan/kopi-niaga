import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api, errorText } from "./api";
import type { User } from "./types";
import { useData, Heading, Failure, kg, money, LOW_STOCK_KG } from "./ui";

type Field = [
  string,
  string,
  "text" | "number" | "select" | "password" | "email" | "stock",
];
type Config = { title: string; sub: string; pk: string; fields: Field[] };
const conf: Record<string, Config> = {
  produk: {
    title: "Produk Kopi",
    sub: "Harga dan stok yang berubah otomatis lewat transaksi.",
    pk: "id_produk",
    fields: [
      ["nama_produk", "Nama produk", "text"],
      ["jenis_kopi", "Jenis kopi", "select"],
      ["harga_beli", "Harga beli / kg", "number"],
      ["harga_jual", "Harga jual / kg", "number"],
      ["stok", "Stok (kg)", "stock"],
    ],
  },
  kebun: {
    title: "Pemilik Kebun",
    sub: "Petani tempat kita membeli kopi.",
    pk: "id_pemilik_kebun",
    fields: [
      ["nama", "Nama", "text"],
      ["nama_kebun", "Nama kebun", "text"],
      ["telepon", "Telepon", "text"],
      ["alamat", "Alamat", "text"],
    ],
  },
  pabrik: {
    title: "Pabrik",
    sub: "Pabrik pembeli kopi kita.",
    pk: "id_pabrik",
    fields: [
      ["nama", "Nama pabrik", "text"],
      ["telepon", "Telepon", "text"],
      ["email", "Email", "email"],
      ["alamat", "Alamat", "text"],
    ],
  },
  users: {
    title: "Pengguna",
    sub: "Admin dan staf yang menginput transaksi.",
    pk: "id_user",
    fields: [
      ["nama", "Nama", "text"],
      ["username", "Username", "text"],
      ["password", "Password", "password"],
      ["role", "Peran", "select"],
    ],
  },
};
type Row = Record<string, string | number | null>;
export function Master({
  kind,
  onUserChange,
}: {
  kind: string;
  onUserChange: (u: User) => void;
}) {
  const c = conf[kind],
    query = useData<Row[]>(kind),
    qc = useQueryClient();
  const [search, S] = useState(""),
    [form, F] = useState<Row | null>(null),
    [error, E] = useState(""),
    [busy, B] = useState(false);
  const rows = (query.data || []).filter((row) =>
    c.fields.some(
      ([k, , type]) =>
        type !== "password" &&
        String(row[k] ?? "")
          .toLowerCase()
          .includes(search.trim().toLowerCase()),
    ),
  );
  const edit = Boolean(form?.[c.pk]);
  const open = (r: Row) => {
    F({ ...r });
    E("");
  };
  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!form || busy) return;
    E("");
    B(true);
    const body: Row = {};
    for (const [k, , t] of c.fields) {
      if (t === "stock" || (t === "password" && edit && !form[k])) continue;
      body[k] = form[k] === "" || form[k] === undefined ? null : form[k];
    }
    try {
      const { data } = edit
        ? await api.put("/" + kind + "/" + form[c.pk], body)
        : await api.post("/" + kind, body);
      if (kind === "users" && edit) onUserChange(data);
      F(null);
      await qc.invalidateQueries();
    } catch (err) {
      E(errorText(err));
    } finally {
      B(false);
    }
  }
  async function del(id: Row[string]) {
    if (busy || !confirm("Hapus data ini?")) return;
    B(true);
    E("");
    try {
      await api.delete("/" + kind + "/" + id);
      await qc.invalidateQueries();
    } catch (err) {
      E(errorText(err));
    } finally {
      B(false);
    }
  }
  function cell(r: Row, k: string, t: string) {
    if (t === "password")
      return <span aria-label="Password tersembunyi">••••••</span>;
    if (t === "stock")
      return (
        <b className={Number(r[k]) <= LOW_STOCK_KG ? "low" : ""}>
          {kg(Number(r[k]))}
        </b>
      );
    if (t === "number") return money(Number(r[k]));
    if (t === "select" && r[k]) return <span className="badge">{r[k]}</span>;
    return r[k] || "—";
  }
  return (
    <>
      <Heading title={c.title} sub={c.sub} />
      <div className="toolbar">
        <input
          aria-label={"Cari " + c.title}
          placeholder={"Cari " + c.title.toLowerCase() + "…"}
          value={search}
          onChange={(e) => S(e.target.value)}
        />
        <button
          className="primary"
          onClick={() => open(kind === "users" ? { role: "staf" } : {})}
        >
          Tambah {c.title.toLowerCase()}
        </button>
      </div>
      {!form && error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {query.isError ? (
        <Failure error={query.error} retry={query.refetch} />
      ) : (
        <div className="tablewrap">
          <table>
            <thead>
              <tr>
                {c.fields.map(([k, l]) => (
                  <th key={k}>{l}</th>
                ))}
                <th>Aksi</th>
              </tr>
            </thead>
            <tbody>
              {!rows.length && (
                <tr>
                  <td colSpan={c.fields.length + 1}>
                    {query.isLoading
                      ? "Memuat…"
                      : search
                        ? "Tidak ada hasil pencarian."
                        : "Belum ada data."}
                  </td>
                </tr>
              )}
              {rows.map((r) => (
                <tr key={r[c.pk]}>
                  {c.fields.map(([k, , t]) => (
                    <td key={k}>{cell(r, k, t)}</td>
                  ))}
                  <td className="cmd">
                    <button onClick={() => open(r)}>Ubah</button>{" "}
                    <button
                      disabled={busy}
                      className="danger"
                      onClick={() => del(r[c.pk])}
                    >
                      Hapus
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {form && (
        <div className="overlay">
          <form
            role="dialog"
            aria-modal="true"
            aria-label={c.title}
            className="dialog"
            onSubmit={save}
          >
            <h2>
              {edit ? "Ubah" : "Tambah"} {c.title.toLowerCase()}
            </h2>
            {c.fields
              .filter(([, , t]) => t !== "stock")
              .map(([k, l, t]) => {
                const options =
                  k === "role"
                    ? ["admin", "staf"]
                    : ["Arabika", "Robusta", "Liberika", "Excelsa"];
                if (
                  t === "select" &&
                  form[k] &&
                  !options.includes(String(form[k]))
                )
                  options.push(String(form[k]));
                const required =
                  [
                    "nama",
                    "username",
                    "nama_produk",
                    "role",
                    "harga_beli",
                    "harga_jual",
                  ].includes(k) ||
                  (k === "password" && !edit);
                return (
                  <label key={k}>
                    {l}
                    {k === "password" && edit ? " (kosongkan jika tetap)" : ""}
                    {t === "select" ? (
                      <select
                        aria-label={l}
                        required={required}
                        value={form[k] ?? ""}
                        onChange={(e) => F({ ...form, [k]: e.target.value })}
                      >
                        <option value="">Pilih</option>
                        {options.map((v) => (
                          <option key={v}>{v}</option>
                        ))}
                      </select>
                    ) : (
                      <input
                        type={t}
                        required={required}
                        min={t === "number" ? 0 : undefined}
                        step={t === "number" ? ".01" : undefined}
                        minLength={
                          k === "username"
                            ? 3
                            : t === "password"
                              ? 8
                              : undefined
                        }
                        maxLength={
                          k === "telepon"
                            ? 20
                            : k === "username"
                              ? 50
                              : t === "password"
                                ? 128
                                : k === "alamat"
                                  ? undefined
                                  : 100
                        }
                        value={form[k] ?? ""}
                        onChange={(e) => F({ ...form, [k]: e.target.value })}
                      />
                    )}
                  </label>
                );
              })}
            {kind === "produk" && (
              <p className="muted">
                {edit
                  ? "Stok berubah melalui transaksi."
                  : "Stok awal 0 kg. Catat pembelian untuk menambah stok."}
              </p>
            )}
            {error && (
              <p role="alert" className="error">
                {error}
              </p>
            )}
            <div className="actions">
              <button
                type="button"
                disabled={busy}
                onClick={() => {
                  F(null);
                  E("");
                }}
              >
                Batal
              </button>
              <button disabled={busy} className="primary">
                Simpan
              </button>
            </div>
          </form>
        </div>
      )}
    </>
  );
}
