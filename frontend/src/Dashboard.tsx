import { Link } from "react-router-dom";
import type { Product } from "./types";
import {
  useData,
  Heading,
  Failure,
  date,
  kg,
  money,
  numberOf,
  LOW_STOCK_KG,
} from "./ui";

type Recent = {
  jenis: "pembelian" | "penjualan";
  id: number;
  tanggal: string;
  nama_mitra: string;
  sub_total: number;
};
type Summary = {
  total_stok: number;
  total_pembelian: number;
  total_penjualan: number;
  selisih: number;
  produk: Product[];
  terbaru: Recent[];
};
export function Dashboard() {
  const query = useData<Summary>("dashboard");
  const d = query.data;
  const max = Math.max(1, ...(d?.produk || []).map((p) => Number(p.stok)));
  return (
    <>
      <Heading title="Dashboard" sub="Ringkasan stok dan transaksi terbaru." />
      {query.isError ? (
        <Failure error={query.error} retry={query.refetch} />
      ) : !d ? (
        <p role="status">Memuat dashboard…</p>
      ) : (
        <>
          <section className="cards">
            {[
              ["Total stok", kg(d.total_stok)],
              ["Total pembelian", money(d.total_pembelian)],
              ["Total penjualan", money(d.total_penjualan)],
              ["Selisih jual − beli", money(d.selisih)],
            ].map(([l, v], i) => (
              <article className={"card c" + i} key={l}>
                <small>{l}</small>
                <strong>{v}</strong>
              </article>
            ))}
          </section>
          <section className="panels">
            <article className="panel">
              <h2>Stok per produk</h2>
              {!d.produk.length && (
                <p className="muted">Belum ada produk kopi.</p>
              )}
              {d.produk.map((p) => (
                <div
                  key={p.id_produk}
                  className={"stock " + (p.stok <= LOW_STOCK_KG ? "low" : "")}
                >
                  <div>
                    <b>{p.nama_produk}</b>
                    <span>
                      {kg(p.stok)}
                      {p.stok <= LOW_STOCK_KG ? " · menipis" : ""}
                    </span>
                  </div>
                  <div className="track">
                    <i style={{ width: (p.stok / max) * 100 + "%" }} />
                  </div>
                </div>
              ))}
              <Link className="button" to="/produk">
                Kelola produk
              </Link>
            </article>
            <article className="panel">
              <h2>Transaksi terbaru</h2>
              {!d.terbaru.length && (
                <p className="muted">Belum ada transaksi.</p>
              )}
              {d.terbaru.map((t) => (
                <div className="recent" key={t.jenis + t.id}>
                  <div>
                    <b>{t.nama_mitra}</b>
                    <small>
                      {numberOf(t.jenis, t.id)} · {date(t.tanggal)}
                    </small>
                  </div>
                  <strong
                    className={t.jenis === "pembelian" ? "purchase" : "sale"}
                  >
                    {t.jenis === "pembelian" ? "−" : "+"} {money(t.sub_total)}
                  </strong>
                </div>
              ))}
            </article>
          </section>
        </>
      )}
    </>
  );
}
