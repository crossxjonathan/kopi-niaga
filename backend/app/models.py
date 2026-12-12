
from sqlalchemy import String, Text, Date, ForeignKey, Numeric, Identity, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class User(Base):
    __tablename__ = "user"

    id_user: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    nama: Mapped[str] = mapped_column(String(100))
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    password: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(
        String(20), default="admin", server_default="admin"
    )


class PemilikKebun(Base):
    __tablename__ = "pemilik_kebun"

    id_pemilik_kebun: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    nama: Mapped[str] = mapped_column(String(100))
    nama_kebun: Mapped[str | None] = mapped_column(String(100), nullable=True)
    telepon: Mapped[str | None] = mapped_column(String(20), nullable=True)
    alamat: Mapped[str | None] = mapped_column(Text, nullable=True)


class Pabrik(Base):
    __tablename__ = "pabrik"

    id_pabrik: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    nama: Mapped[str] = mapped_column(String(100))
    telepon: Mapped[str | None] = mapped_column(String(20), nullable=True)
    email: Mapped[str | None] = mapped_column(String(100), nullable=True)
    alamat: Mapped[str | None] = mapped_column(Text, nullable=True)


class ProdukKopi(Base):
    __tablename__ = "produk_kopi"

    id_produk: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    nama_produk: Mapped[str] = mapped_column(String(100))
    jenis_kopi: Mapped[str | None] = mapped_column(String(30), nullable=True)
    harga_beli: Mapped[float] = mapped_column(
        Numeric(15, 2), default=0, server_default=text("0")
    )
    harga_jual: Mapped[float] = mapped_column(
        Numeric(15, 2), default=0, server_default=text("0")
    )
    stok: Mapped[float] = mapped_column(
        Numeric(12, 3), default=0, server_default=text("0")
    )


class Pembelian(Base):
    __tablename__ = "pembelian"

    id_pembelian: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    id_pemilik_kebun: Mapped[int] = mapped_column(
        ForeignKey("pemilik_kebun.id_pemilik_kebun")
    )
    id_admin: Mapped[int] = mapped_column(ForeignKey("user.id_user"))
    tanggal: Mapped[object] = mapped_column(Date)
    sub_total: Mapped[float] = mapped_column(
        Numeric(18, 2), default=0, server_default=text("0")
    )

    details = relationship(
        "DetailPembelian",
        cascade="all, delete-orphan",
        lazy="selectin"
    )


class DetailPembelian(Base):
    __tablename__ = "detail_pembelian"

    id_detail_pembelian: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    id_pembelian: Mapped[int] = mapped_column(
        ForeignKey("pembelian.id_pembelian", ondelete="CASCADE")
    )
    id_produk: Mapped[int] = mapped_column(
        ForeignKey("produk_kopi.id_produk")
    )
    jumlah_kg: Mapped[float] = mapped_column(Numeric(12, 3))
    harga_per_kg: Mapped[float] = mapped_column(Numeric(15, 2))


class Penjualan(Base):
    __tablename__ = "penjualan"

    id_penjualan: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    id_pabrik: Mapped[int] = mapped_column(ForeignKey("pabrik.id_pabrik"))
    id_admin: Mapped[int] = mapped_column(ForeignKey("user.id_user"))
    tanggal: Mapped[object] = mapped_column(Date)
    sub_total: Mapped[float] = mapped_column(
        Numeric(18, 2), default=0, server_default=text("0")
    )
    metode_pembayaran: Mapped[str] = mapped_column(String(30))

    details = relationship(
        "DetailPenjualan",
        cascade="all, delete-orphan",
        lazy="selectin"
    )


class DetailPenjualan(Base):
    __tablename__ = "detail_penjualan"

    id_detail_penjualan: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    id_penjualan: Mapped[int] = mapped_column(
        ForeignKey("penjualan.id_penjualan", ondelete="CASCADE")
    )
    id_produk: Mapped[int] = mapped_column(
        ForeignKey("produk_kopi.id_produk")
    )
    jumlah_kg: Mapped[float] = mapped_column(Numeric(12, 3))
    harga_per_kg: Mapped[float] = mapped_column(Numeric(15, 2))
