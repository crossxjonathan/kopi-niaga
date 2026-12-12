"""Samakan database dengan rancangan PDF (Laporan Basis Data, hal. 12-16).

Perubahan:
1. Kolom primary key: SERIAL  ->  INT GENERATED ALWAYS AS IDENTITY.
2. DEFAULT di level database: user.role = 'admin'; produk_kopi.harga_beli,
   harga_jual, stok = 0; pembelian.sub_total dan penjualan.sub_total = 0.

Aman dijalankan pada:
- database lama (dibuat oleh 0001 versi lama, kolom masih SERIAL): kolom
  diubah menjadi IDENTITY, nomor urut lanjut dari nomor terakhir, data tidak
  disentuh.
- database baru (0001 sudah membuat IDENTITY): migration ini tidak mengubah
  apa pun pada kolom yang sudah sesuai.
"""

from alembic import op
import sqlalchemy as sa

revision = "0002_sesuaikan_pdf"
down_revision = "0001_initial"
branch_labels = None
depends_on = None

# (tabel, kolom primary key)
PKS = [
    ("user", "id_user"),
    ("pemilik_kebun", "id_pemilik_kebun"),
    ("pabrik", "id_pabrik"),
    ("produk_kopi", "id_produk"),
    ("pembelian", "id_pembelian"),
    ("detail_pembelian", "id_detail_pembelian"),
    ("penjualan", "id_penjualan"),
    ("detail_penjualan", "id_detail_penjualan"),
]

# (tabel, kolom, nilai DEFAULT sebagai SQL)
DEFAULTS = [
    ("user", "role", "'admin'"),
    ("produk_kopi", "harga_beli", "0"),
    ("produk_kopi", "harga_jual", "0"),
    ("produk_kopi", "stok", "0"),
    ("pembelian", "sub_total", "0"),
    ("penjualan", "sub_total", "0"),
]


def _q(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _is_identity(conn, table: str, column: str) -> bool:
    value = conn.execute(
        sa.text(
            "SELECT is_identity FROM information_schema.columns "
            "WHERE table_schema = current_schema() "
            "AND table_name = :t AND column_name = :c"
        ),
        {"t": table, "c": column},
    ).scalar()
    return value == "YES"


def upgrade():
    conn = op.get_bind()

    # 1. SERIAL -> IDENTITY
    for table, column in PKS:
        if _is_identity(conn, table, column):
            continue  # sudah sesuai PDF
        seq = conn.execute(
            sa.text("SELECT pg_get_serial_sequence(:t, :c)"),
            {"t": _q(table), "c": column},
        ).scalar()
        # Nomor berikutnya: lanjut dari sequence lama, minimal MAX(id)+1.
        nxt = conn.execute(
            sa.text(f"SELECT COALESCE(MAX({_q(column)}), 0) + 1 FROM {_q(table)}")
        ).scalar()
        if seq:
            last, called = conn.execute(
                sa.text(f"SELECT last_value, is_called FROM {seq}")
            ).one()
            nxt = max(nxt, last + 1 if called else last)
        op.execute(f"ALTER TABLE {_q(table)} ALTER COLUMN {_q(column)} DROP DEFAULT")
        if seq:
            op.execute(f"DROP SEQUENCE {seq}")
        op.execute(
            f"ALTER TABLE {_q(table)} ALTER COLUMN {_q(column)} "
            f"ADD GENERATED ALWAYS AS IDENTITY (START WITH {int(nxt)})"
        )

    # 2. DEFAULT di level database (aman diulang)
    for table, column, value in DEFAULTS:
        op.execute(
            f"ALTER TABLE {_q(table)} ALTER COLUMN {_q(column)} SET DEFAULT {value}"
        )


def downgrade():
    conn = op.get_bind()

    for table, column, _ in DEFAULTS:
        op.execute(f"ALTER TABLE {_q(table)} ALTER COLUMN {_q(column)} DROP DEFAULT")

    # IDENTITY -> SERIAL (kembali ke kondisi 0001 versi lama)
    for table, column in PKS:
        if not _is_identity(conn, table, column):
            continue
        nxt = conn.execute(
            sa.text(f"SELECT COALESCE(MAX({_q(column)}), 0) + 1 FROM {_q(table)}")
        ).scalar()
        seq_name = f"{table}_{column}_seq"
        op.execute(f"ALTER TABLE {_q(table)} ALTER COLUMN {_q(column)} DROP IDENTITY")
        op.execute(f"CREATE SEQUENCE {_q(seq_name)} START WITH {int(nxt)}")
        op.execute(
            f"ALTER TABLE {_q(table)} ALTER COLUMN {_q(column)} "
            f"SET DEFAULT nextval('{_q(seq_name)}')"
        )
        op.execute(f"ALTER SEQUENCE {_q(seq_name)} OWNED BY {_q(table)}.{_q(column)}")
