import { Fragment, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api, errorText } from "./api";
import type { ListedTransaction, Product, Partner } from "./types";
import { Heading, Failure, useData, kg, money, date, numberOf } from "./ui";

type Item = { id_produk: string; jumlah_kg: string; harga_per_kg: string };
type Form = {
  id?: number;
  party: string;
  tanggal: string;
  metode_pembayaran: string;
  items: Item[];
};
const blank = (): Item => ({
  id_produk: "",
  jumlah_kg: "1",
  harga_per_kg: "0",
});
function today() {
  const d = new Date();
  return [
    d.getFullYear(),
    String(d.getMonth() + 1).padStart(2, "0"),
    String(d.getDate()).padStart(2, "0"),
  ].join("-");
}
export function Transactions({ kind }: { kind: "pembelian" | "penjualan" }) {
  const buy = kind === "pembelian",
    title = buy ? "Pembelian" : "Penjualan",
    color = buy ? "green" : "blue",
    fk = buy ? "id_pemilik_kebun" : "id_pabrik";
  const qc = useQueryClient(),
    rows = useData<ListedTransaction[]>(kind),
    parties = useData<Partner[]>(buy ? "kebun" : "pabrik"),
    products = useData<Product[]>("produk");
  const [form, F] = useState<Form | null>(null),
    [expanded, X] = useState<number | null>(null),
    [error, E] = useState(""),
    [busy, B] = useState(false);
  function open(f: Form) {
    E("");
    F(f);
  }
  function item(i: number, patch: Partial<Item>) {
    if (form)
      F({
        ...form,
        items: form.items.map((it, n) => (n === i ? { ...it, ...patch } : it)),
      });
  }
  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!form || busy) return;
    E("");
    B(true);
    const payload = {
      [fk]: Number(form.party),
      tanggal: form.tanggal,
      ...(!buy ? { metode_pembayaran: form.metode_pembayaran } : {}),
      items: form.items.map((it) => ({
        ...it,
        id_produk: Number(it.id_produk),
      })),
    };
    try {
      if (form.id) await api.put("/" + kind + "/" + form.id, payload);
      else await api.post("/" + kind, payload);
      F(null);
      await qc.invalidateQueries();
    } catch (err) {
      E(errorText(err));
    } finally {
      B(false);
    }
  }
  async function del(id: number) {
    if (busy || !confirm("Hapus transaksi? Stok akan disesuaikan otomatis."))
      return;
    E("");
    B(true);
    try {
      await api.delete("/" + kind + "/" + id);
      X(null);
      await qc.invalidateQueries();
    } catch (err) {
      E(errorText(err));
    } finally {
      B(false);
    }
  }
  const unavailable = parties.isError || products.isError;
  return (
    <>
      <Heading
        title={title}
        sub={
          buy
            ? "Kopi yang dibeli dari pemilik kebun. Stok bertambah."
            : "Kopi yang dijual ke pabrik. Stok berkurang."
        }
      />
      <div className="toolbar end">
        <button
          className={color}
          disabled={unavailable || parties.isLoading || products.isLoading}
          onClick={() =>
            open({
              party: "",
              tanggal: today(),
              metode_pembayaran: "Transfer",
              items: [blank()],
            })
          }
        >
          Catat {kind}
        </button>
      </div>
      {unavailable && (
        <Failure
          error={parties.error || products.error}
          retry={() => {
            parties.refetch();
            products.refetch();
          }}
        />
      )}
      {!form && error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {rows.isError ? (
        <Failure error={rows.error} retry={rows.refetch} />
      ) : (
        <div className="tablewrap">
          <table className="transactions">
            <thead>
              <tr>
                <th>No.</th>
                <th>Tanggal</th>
                <th>{buy ? "Pemilik kebun" : "Pabrik"}</th>
                {!buy && <th>Pembayaran</th>}
                <th>Diinput oleh</th>
                <th>Sub total</th>
              </tr>
            </thead>
            <tbody>
              {!rows.data?.length && (
                <tr>
                  <td colSpan={buy ? 5 : 6}>
                    {rows.isLoading ? "Memuat…" : "Belum ada transaksi."}
                  </td>
                </tr>
              )}
              {rows.data?.map((r) => {
                const id = (buy ? r.id_pembelian : r.id_penjualan)!,
                  number = numberOf(kind, id),
                  on = expanded === id;
                const toggle = () => {
                  X(on ? null : id);
                  E("");
                };
                return (
                  <Fragment key={id}>
                    <tr className="transrow" onClick={toggle}>
                      <td>
                        <b>{number}</b>
                      </td>
                      <td>{date(r.tanggal)}</td>
                      <td>{r.nama_mitra}</td>
                      {!buy && (
                        <td>
                          <span className="badge">{r.metode_pembayaran}</span>
                        </td>
                      )}
                      <td>{r.nama_admin}</td>
                      <td>
                        <button
                          className="disclose"
                          aria-label={"Detail " + number}
                          aria-expanded={on}
                          onClick={(e) => {
                            e.stopPropagation();
                            toggle();
                          }}
                        >
                          {money(r.sub_total)}{" "}
                          <span aria-hidden="true">{on ? "▴" : "▾"}</span>
                        </button>
                      </td>
                    </tr>
                    {on && (
                      <tr>
                        <td colSpan={buy ? 5 : 6} className="detail">
                          <h3>Detail {number}</h3>
                          <table>
                            <thead>
                              <tr>
                                <th>Produk kopi</th>
                                <th>Jumlah</th>
                                <th>Harga per kg</th>
                                <th>Subtotal produk</th>
                              </tr>
                            </thead>
                            <tbody>
                              {r.details.map((d, i) => (
                                <tr key={i}>
                                  <td>{d.nama_produk}</td>
                                  <td>{kg(d.jumlah_kg)}</td>
                                  <td>{money(d.harga_per_kg)}</td>
                                  <td>{money(d.subtotal_item)}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                          <div className="actions">
                            <button
                              disabled={busy || unavailable}
                              onClick={() =>
                                open({
                                  id,
                                  party: String(r[fk]),
                                  tanggal: r.tanggal,
                                  metode_pembayaran:
                                    r.metode_pembayaran || "Transfer",
                                  items: r.details.map((d) => ({
                                    id_produk: String(d.id_produk),
                                    jumlah_kg: String(d.jumlah_kg),
                                    harga_per_kg: String(d.harga_per_kg),
                                  })),
                                })
                              }
                            >
                              Ubah
                            </button>
                            <button
                              className="danger"
                              disabled={busy}
                              onClick={() => del(id)}
                            >
                              Hapus
                            </button>
                          </div>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
      {form && (
        <div className="overlay">
          <form
            role="dialog"
            aria-modal="true"
            aria-label={title}
            className="dialog wide"
            onSubmit={save}
          >
            <h2>
              {form.id ? "Ubah" : "Catat"} {kind}
            </h2>
            <label>
              {buy ? "Pemilik kebun" : "Pabrik"}
              <select
                aria-label={buy ? "Pemilik kebun" : "Pabrik"}
                required
                value={form.party}
                onChange={(e) => F({ ...form, party: e.target.value })}
              >
                <option value="">Pilih mitra</option>
                {parties.data?.map((p) => (
                  <option key={p[fk]} value={p[fk]}>
                    {p.nama}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Tanggal
              <input
                type="date"
                required
                value={form.tanggal}
                onChange={(e) => F({ ...form, tanggal: e.target.value })}
              />
            </label>
            {!buy && (
              <label>
                Metode pembayaran
                <select
                  aria-label="Metode pembayaran"
                  value={form.metode_pembayaran}
                  onChange={(e) =>
                    F({ ...form, metode_pembayaran: e.target.value })
                  }
                >
                  {Array.from(
                    new Set([
                      "Transfer",
                      "Tunai",
                      "Tempo 30 hari",
                      form.metode_pembayaran,
                    ]),
                  ).map((v) => (
                    <option key={v}>{v}</option>
                  ))}
                </select>
              </label>
            )}
            {(!parties.data?.length || !products.data?.length) && (
              <p className="muted">
                Tambahkan mitra dan produk kopi di menu Data master sebelum
                mencatat transaksi.
              </p>
            )}
            {form.items.map((it, i) => (
              <div className="itemrow" key={i}>
                <label>
                  Produk kopi
                  <select
                    aria-label="Produk kopi"
                    required
                    value={it.id_produk}
                    onChange={(e) => {
                      const p = products.data?.find(
                        (x) => x.id_produk === Number(e.target.value),
                      );
                      item(i, {
                        id_produk: e.target.value,
                        harga_per_kg: String(
                          p ? (buy ? p.harga_beli : p.harga_jual) : 0,
                        ),
                      });
                    }}
                  >
                    <option value="">Pilih produk</option>
                    {products.data?.map((p) => (
                      <option key={p.id_produk} value={p.id_produk}>
                        {p.nama_produk} · {kg(p.stok)}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  Jumlah (kg)
                  <input
                    type="number"
                    required
                    min=".001"
                    step=".001"
                    value={it.jumlah_kg}
                    onChange={(e) => item(i, { jumlah_kg: e.target.value })}
                  />
                </label>
                <label>
                  Harga per kg
                  <input
                    type="number"
                    required
                    min="0"
                    step=".01"
                    value={it.harga_per_kg}
                    onChange={(e) => item(i, { harga_per_kg: e.target.value })}
                  />
                </label>
                <button
                  type="button"
                  aria-label={"Hapus baris " + (i + 1)}
                  disabled={form.items.length === 1}
                  onClick={() =>
                    F({ ...form, items: form.items.filter((_, n) => n !== i) })
                  }
                >
                  ×
                </button>
              </div>
            ))}
            <button
              type="button"
              onClick={() => F({ ...form, items: [...form.items, blank()] })}
            >
              + Tambah produk
            </button>
            <div className="sum">
              <b>Subtotal</b>
              <b>
                {money(
                  form.items.reduce(
                    (s, it) =>
                      s +
                      Math.round(
                        Number(it.jumlah_kg) * Number(it.harga_per_kg) * 100,
                      ) /
                        100,
                    0,
                  ),
                )}
              </b>
            </div>
            {error && (
              <p className="error" role="alert">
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
              <button disabled={busy || unavailable} className={color}>
                Simpan
              </button>
            </div>
          </form>
        </div>
      )}
    </>
  );
}
