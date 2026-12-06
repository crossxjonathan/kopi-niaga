from datetime import date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing import Annotated

class LoginIn(BaseModel):
    username: str
    password: str

class RegisterIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nama: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    username: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=50)]
    password: str = Field(min_length=8, max_length=128)

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_user: int
    nama: str
    username: str
    role: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut

class KebunIn(BaseModel):
    nama: str
    nama_kebun: str | None = None
    telepon: str | None = None
    alamat: str | None = None

class PabrikIn(BaseModel):
    nama: str
    telepon: str | None = None
    email: str | None = None
    alamat: str | None = None

class ProdukIn(BaseModel):
    nama_produk: str
    jenis_kopi: str | None = None
    harga_beli: Decimal = Field(ge=0)
    harga_jual: Decimal = Field(ge=0)
    stok: Decimal = Field(ge=0)

class UserCreate(BaseModel):
    nama: str
    username: str
    password: str = Field(min_length=8)
    role: str = "staf"

class UserUpdate(BaseModel):
    nama: str
    username: str
    role: str
    password: str | None = None

class DetailIn(BaseModel):
    id_produk: int
    jumlah_kg: Decimal = Field(gt=0)
    harga_per_kg: Decimal = Field(ge=0)

class PembelianIn(BaseModel):
    id_pemilik_kebun: int
    tanggal: date
    items: list[DetailIn] = Field(min_length=1)

class PenjualanIn(BaseModel):
    id_pabrik: int
    tanggal: date
    metode_pembayaran: str
    items: list[DetailIn] = Field(min_length=1)
