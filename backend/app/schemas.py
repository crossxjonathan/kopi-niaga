from datetime import date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing import Annotated, Literal
from pydantic import EmailStr


class LoginIn(BaseModel):
    username: str
    password: str


class RegisterIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nama: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
    ]
    username: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=3, max_length=50)
    ]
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


Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
Username = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=3, max_length=50)
]
ShortText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)
]
Price = Annotated[Decimal, Field(ge=0, max_digits=15, decimal_places=2)]
Role = Literal["admin", "staf"]


class KebunIn(BaseModel):
    nama: Name
    nama_kebun: Name | None = None
    telepon: str | None = Field(default=None, max_length=20)
    alamat: str | None = None


class PabrikIn(BaseModel):
    nama: Name
    telepon: str | None = Field(default=None, max_length=20)
    email: EmailStr | None = Field(default=None, max_length=100)
    alamat: str | None = None


class ProdukIn(BaseModel):
    # Stok hanya berubah melalui transaksi.
    model_config = ConfigDict(extra="forbid")
    nama_produk: Name
    jenis_kopi: ShortText | None = None
    harga_beli: Price
    harga_jual: Price


class UserCreate(BaseModel):
    nama: Name
    username: Username
    password: str = Field(min_length=8, max_length=128)
    role: Role = "staf"


class UserUpdate(BaseModel):
    nama: Name
    username: Username
    role: Role
    password: str | None = Field(default=None, min_length=8, max_length=128)


class DetailIn(BaseModel):
    id_produk: int = Field(gt=0)
    jumlah_kg: Decimal = Field(gt=0, max_digits=12, decimal_places=3)
    harga_per_kg: Price


class PembelianIn(BaseModel):
    id_pemilik_kebun: int = Field(gt=0)
    tanggal: date
    items: list[DetailIn] = Field(min_length=1)


class PenjualanIn(BaseModel):
    id_pabrik: int = Field(gt=0)
    tanggal: date
    metode_pembayaran: ShortText
    items: list[DetailIn] = Field(min_length=1)
