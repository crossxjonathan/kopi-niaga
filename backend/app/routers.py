from sqlalchemy import literal, union_all
from decimal import Decimal, ROUND_HALF_UP
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.database import get_db
from app.deps import current_user
from app.models import *
from app.schemas import *
from app.security import verify_password, hash_password, create_access_token

api = APIRouter(prefix="/api")


def dbdep(db: Session = Depends(get_db)):
    return db


def admin_user(user: User = Depends(current_user)):
    if user.role != "admin":
        raise HTTPException(403, "Hanya admin yang dapat mengelola pengguna")
    return user


def lock_user_registration(db: Session):
    # Serialize registration and bootstrap on PostgreSQL.
    db.execute(text('LOCK TABLE "user" IN SHARE ROW EXCLUSIVE MODE'))


@api.post("/auth/register", response_model=UserOut, status_code=201)
def register(data: RegisterIn, db: Session = Depends(dbdep)):
    from app.config import settings

    if settings.app_env != "development":
        raise HTTPException(404, "Registrasi mandiri tidak tersedia")
    lock_user_registration(db)
    if (
        db.scalar(select(User.id_user).where(User.username == data.username))
        is not None
    ):
        raise HTTPException(409, "Username sudah digunakan")
    first_user = db.scalar(select(User.id_user).limit(1)) is None
    user = User(
        nama=data.nama,
        username=data.username,
        password=hash_password(data.password),
        role="admin" if first_user else "staf",
    )
    try:
        db.add(user)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Username sudah digunakan")
    db.refresh(user)
    return user


@api.post("/auth/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(dbdep)):
    user = db.scalar(select(User).where(User.username == data.username))
    if not user or not verify_password(data.password, user.password):
        raise HTTPException(401, "Username atau password salah")
    return {"access_token": create_access_token(str(user.id_user)), "user": user}


@api.post("/auth/seed-admin")
def seed_admin(data: UserCreate, db: Session = Depends(dbdep)):
    from app.config import settings

    if settings.app_env != "development":
        raise HTTPException(404, "Not found")
    lock_user_registration(db)
    if db.scalar(select(User.id_user).limit(1)):
        raise HTTPException(409, "User sudah tersedia")
    user = User(
        nama=data.nama,
        username=data.username,
        password=hash_password(data.password),
        role="admin",
    )
    db.add(user)
    db.commit()
    return {"message": "Admin dibuat", "username": user.username}


def crud_router(path, model, pk, schema):
    r = APIRouter(prefix=f"/{path}", tags=[path])

    @r.get("")
    def listing(
        q: str = "", db: Session = Depends(dbdep), _: User = Depends(current_user)
    ):
        stmt = select(model)
        if q:
            cols = [
                c
                for c in model.__table__.columns
                if str(c.type).startswith(("VARCHAR", "TEXT"))
            ]
            if cols:
                from sqlalchemy import or_

                stmt = stmt.where(or_(*[c.ilike(f"%{q}%") for c in cols]))
        return db.scalars(stmt.order_by(getattr(model, pk))).all()

    @r.post("")
    def create(
        data: schema, db: Session = Depends(dbdep), _: User = Depends(current_user)
    ):
        obj = model(**data.model_dump())
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

    @r.put("/{item_id}")
    def update(
        item_id: int,
        data: schema,
        db: Session = Depends(dbdep),
        _: User = Depends(current_user),
    ):
        obj = db.get(model, item_id)
        if not obj:
            raise HTTPException(404, "Data tidak ditemukan")
        for k, v in data.model_dump().items():
            setattr(obj, k, v)
        db.commit()
        db.refresh(obj)
        return obj

    @r.delete("/{item_id}")
    def delete(
        item_id: int, db: Session = Depends(dbdep), _: User = Depends(current_user)
    ):
        obj = db.get(model, item_id)
        if not obj:
            raise HTTPException(404, "Data tidak ditemukan")
        try:
            db.delete(obj)
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, "Data masih digunakan oleh transaksi")
        return {"message": "Data dihapus"}

    return r


api.include_router(crud_router("kebun", PemilikKebun, "id_pemilik_kebun", KebunIn))
api.include_router(crud_router("pabrik", Pabrik, "id_pabrik", PabrikIn))
api.include_router(crud_router("produk", ProdukKopi, "id_produk", ProdukIn))


@api.get("/users", response_model=list[UserOut])
def users(db: Session = Depends(dbdep), _: User = Depends(admin_user)):
    return db.scalars(select(User).order_by(User.id_user)).all()


@api.post("/users", response_model=UserOut)
def create_user(
    data: UserCreate, db: Session = Depends(dbdep), _: User = Depends(admin_user)
):
    lock_user_registration(db)
    require_current_admin(db, _)
    obj = User(
        nama=data.nama,
        username=data.username,
        password=hash_password(data.password),
        role=data.role,
    )
    db.add(obj)
    save_user(db)
    return obj


def require_current_admin(db, actor):
    actor = db.get(User, actor.id_user, populate_existing=True)
    if actor is None or actor.role != "admin":
        raise HTTPException(403, "Hanya admin yang dapat mengelola pengguna")


def save_user(db):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Username sudah digunakan")


def editable_user(db, item_id, actor):
    # Lock also covers development registration and concurrent role changes.
    lock_user_registration(db)
    require_current_admin(db, actor)
    target = db.get(User, item_id)
    if target is None:
        raise HTTPException(404, "Pengguna tidak ditemukan")
    return target


def keep_admin(db, target):
    if target.role == "admin" and not db.scalar(
        select(User.id_user)
        .where(User.role == "admin", User.id_user != target.id_user)
        .limit(1)
    ):
        raise HTTPException(409, "Minimal satu admin harus tetap aktif")


@api.put("/users/{item_id}", response_model=UserOut)
def update_user(
    item_id: int,
    data: UserUpdate,
    db: Session = Depends(dbdep),
    actor: User = Depends(admin_user),
):
    target = editable_user(db, item_id, actor)
    if data.role != "admin":
        keep_admin(db, target)
    target.nama, target.username, target.role = data.nama, data.username, data.role
    if data.password is not None:
        target.password = hash_password(data.password)
    save_user(db)
    return target


@api.delete("/users/{item_id}")
def delete_user(
    item_id: int, db: Session = Depends(dbdep), actor: User = Depends(admin_user)
):
    target = editable_user(db, item_id, actor)
    if target.id_user == actor.id_user:
        raise HTTPException(409, "Akun yang sedang digunakan tidak dapat dihapus")
    keep_admin(db, target)
    db.delete(target)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Pengguna masih tercatat sebagai penginput transaksi")
    return {"message": "Pengguna dihapus"}


def head_query(kind):
    buy = kind == "pembelian"
    header = Pembelian if buy else Penjualan
    partner = PemilikKebun if buy else Pabrik
    pk = header.id_pembelian if buy else header.id_penjualan
    return (
        select(
            literal(kind).label("jenis"),
            pk.label("id"),
            header.tanggal,
            partner.nama.label("nama_mitra"),
            User.nama.label("nama_admin"),
            header.sub_total,
        )
        .select_from(header)
        .join(partner)
        .join(User)
    )


def transaction_list(db, kind):
    header, detail = (
        (Pembelian, DetailPembelian)
        if kind == "pembelian"
        else (Penjualan, DetailPenjualan)
    )
    pk = getattr(header, "id_" + kind)
    fk = "id_pemilik_kebun" if kind == "pembelian" else "id_pabrik"
    stmt = head_query(kind).add_columns(getattr(header, fk), header.id_admin)
    if kind == "penjualan":
        stmt = stmt.add_columns(header.metode_pembayaran)
    rows = []
    by_id = {}
    for row in db.execute(stmt.order_by(header.tanggal.desc(), pk.desc())).mappings():
        obj = dict(row)
        number = obj.pop("id")
        obj["id_" + kind] = number
        obj["details"] = []
        by_id[number] = obj
        rows.append(obj)
    for line in db.execute(
        select(detail, ProdukKopi.nama_produk)
        .join(ProdukKopi)
        .order_by(getattr(detail, "id_detail_" + kind))
    ):
        d, name = line
        owner = by_id.get(getattr(d, "id_" + kind))
        if owner is not None:
            owner["details"].append(
                {
                    "id_produk": d.id_produk,
                    "nama_produk": name,
                    "jumlah_kg": d.jumlah_kg,
                    "harga_per_kg": d.harga_per_kg,
                    "subtotal_item": line_total(d),
                }
            )
    return rows


def line_total(row):
    return (row.jumlah_kg * row.harga_per_kg).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


@api.get("/dashboard")
def dashboard(db: Session = Depends(dbdep), _: User = Depends(current_user)):
    stock = db.scalar(select(func.coalesce(func.sum(ProdukKopi.stok), 0))) or 0
    buy = db.scalar(select(func.coalesce(func.sum(Pembelian.sub_total), 0))) or 0
    sell = db.scalar(select(func.coalesce(func.sum(Penjualan.sub_total), 0))) or 0
    products = db.scalars(select(ProdukKopi).order_by(ProdukKopi.nama_produk)).all()
    combined = union_all(head_query("pembelian"), head_query("penjualan")).subquery()
    recent = (
        db.execute(
            select(combined)
            .order_by(combined.c.tanggal.desc(), combined.c.id.desc(), combined.c.jenis)
            .limit(5)
        )
        .mappings()
        .all()
    )
    return {
        "terbaru": [dict(r) for r in recent],
        "total_stok": stock,
        "total_pembelian": buy,
        "total_penjualan": sell,
        "selisih": sell - buy,
        "produk": products,
    }


def transaction_service(db, kind, data, user, item_id=None):
    buy = kind == "pembelian"
    Header = Pembelian if buy else Penjualan
    Detail = DetailPembelian if buy else DetailPenjualan
    fk = "id_pemilik_kebun" if buy else "id_pabrik"
    party_id = getattr(data, fk)
    partner_type = PemilikKebun if buy else Pabrik
    # Prevent a concurrent delete while this header is being saved.
    if not db.scalar(
        select(partner_type)
        .where(getattr(partner_type, fk) == party_id)
        .with_for_update(read=True, key_share=True)
    ):
        raise HTTPException(404, "Mitra transaksi tidak ditemukan")
    old = (
        db.scalar(
            select(Header)
            .where(getattr(Header, "id_" + kind) == item_id)
            .with_for_update()
        )
        if item_id
        else None
    )
    if item_id and not old:
        raise HTTPException(404, "Transaksi tidak ditemukan")
    old_items = list(old.details) if old else []
    # Lock every affected product in sorted order to reduce deadlock risk.
    ids = sorted({x.id_produk for x in data.items} | {x.id_produk for x in old_items})
    products = {
        p.id_produk: p
        for p in db.scalars(
            select(ProdukKopi)
            .where(ProdukKopi.id_produk.in_(ids))
            .order_by(ProdukKopi.id_produk)
            .with_for_update()
        ).all()
    }
    if len(products) != len(ids):
        raise HTTPException(404, "Produk tidak ditemukan")
    new_qty = {}
    for row in old_items:
        new_qty[row.id_produk] = new_qty.get(row.id_produk, Decimal("0")) + (
            Decimal(row.jumlah_kg) * (Decimal("-1") if buy else Decimal("1"))
        )
    for row in data.items:
        new_qty[row.id_produk] = new_qty.get(row.id_produk, Decimal("0")) + (
            row.jumlah_kg if buy else -row.jumlah_kg
        )
    for pid, delta in new_qty.items():
        if products[pid].stok + delta < 0:
            raise HTTPException(409, f"Stok {products[pid].nama_produk} tidak cukup")
        if products[pid].stok + delta >= 10**9:
            raise HTTPException(422, "Stok melampaui kapasitas pencatatan")
    total = sum(map(line_total, data.items), Decimal("0"))
    if total >= 10**16:
        raise HTTPException(422, "Subtotal transaksi terlalu besar")
    if old:
        for d in old.details:
            db.delete(d)
        obj = old
    else:
        obj = Header(
            **{fk: party_id, "id_admin": user.id_user, "tanggal": data.tanggal}
        )
        db.add(obj)
    obj.tanggal = data.tanggal
    setattr(obj, fk, party_id)
    obj.sub_total = total
    if not buy:
        obj.metode_pembayaran = data.metode_pembayaran
    db.flush()
    for pid, delta in new_qty.items():
        products[pid].stok += delta
    for row in data.items:
        db.add(
            Detail(
                **{
                    "id_" + kind: getattr(obj, "id_" + kind),
                    "id_produk": row.id_produk,
                    "jumlah_kg": row.jumlah_kg,
                    "harga_per_kg": row.harga_per_kg,
                }
            )
        )
    db.commit()
    db.refresh(obj)
    return obj


@api.get("/pembelian")
def list_pembelian(db: Session = Depends(dbdep), _: User = Depends(current_user)):
    return transaction_list(db, "pembelian")


@api.post("/pembelian")
def create_pembelian(
    data: PembelianIn, db: Session = Depends(dbdep), user: User = Depends(current_user)
):
    try:
        return transaction_service(db, "pembelian", data, user)
    except Exception:
        db.rollback()
        raise


@api.put("/pembelian/{item_id}")
def update_pembelian(
    item_id: int,
    data: PembelianIn,
    db: Session = Depends(dbdep),
    user: User = Depends(current_user),
):
    try:
        return transaction_service(db, "pembelian", data, user, item_id)
    except Exception:
        db.rollback()
        raise


@api.delete("/pembelian/{item_id}")
def delete_pembelian(
    item_id: int, db: Session = Depends(dbdep), _: User = Depends(current_user)
):
    try:
        obj = db.scalar(
            select(Pembelian).where(Pembelian.id_pembelian == item_id).with_for_update()
        )
        if not obj:
            raise HTTPException(404, "Transaksi tidak ditemukan")
        ids = sorted({d.id_produk for d in obj.details})
        products = {
            p.id_produk: p
            for p in db.scalars(
                select(ProdukKopi)
                .where(ProdukKopi.id_produk.in_(ids))
                .order_by(ProdukKopi.id_produk)
                .with_for_update()
            ).all()
        }
        for d in obj.details:
            if products[d.id_produk].stok < d.jumlah_kg:
                raise HTTPException(
                    409,
                    f"Stok {products[d.id_produk].nama_produk} tidak cukup untuk menghapus pembelian",
                )
            products[d.id_produk].stok -= d.jumlah_kg
        db.delete(obj)
        db.commit()
        return {"message": "Pembelian dihapus"}
    except Exception:
        db.rollback()
        raise


@api.get("/penjualan")
def list_penjualan(db: Session = Depends(dbdep), _: User = Depends(current_user)):
    return transaction_list(db, "penjualan")


@api.post("/penjualan")
def create_penjualan(
    data: PenjualanIn, db: Session = Depends(dbdep), user: User = Depends(current_user)
):
    try:
        return transaction_service(db, "penjualan", data, user)
    except Exception:
        db.rollback()
        raise


@api.put("/penjualan/{item_id}")
def update_penjualan(
    item_id: int,
    data: PenjualanIn,
    db: Session = Depends(dbdep),
    user: User = Depends(current_user),
):
    try:
        return transaction_service(db, "penjualan", data, user, item_id)
    except Exception:
        db.rollback()
        raise


@api.delete("/penjualan/{item_id}")
def delete_penjualan(
    item_id: int, db: Session = Depends(dbdep), _: User = Depends(current_user)
):
    try:
        obj = db.scalar(
            select(Penjualan).where(Penjualan.id_penjualan == item_id).with_for_update()
        )
        if not obj:
            raise HTTPException(404, "Transaksi tidak ditemukan")
        ids = sorted({d.id_produk for d in obj.details})
        products = {
            p.id_produk: p
            for p in db.scalars(
                select(ProdukKopi)
                .where(ProdukKopi.id_produk.in_(ids))
                .order_by(ProdukKopi.id_produk)
                .with_for_update()
            ).all()
        }
        for d in obj.details:
            product = products[d.id_produk]
            if product.stok + d.jumlah_kg >= 10**9:
                raise HTTPException(422, "Stok melampaui kapasitas pencatatan")
            product.stok += d.jumlah_kg
        db.delete(obj)
        db.commit()
        return {"message": "Penjualan dihapus"}
    except Exception:
        db.rollback()
        raise
