from datetime import date
from decimal import Decimal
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
def dbdep(db: Session = Depends(get_db)): return db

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
    if db.scalar(select(User.id_user).where(User.username == data.username)) is not None:
        raise HTTPException(409, "Username sudah digunakan")
    first_user = db.scalar(select(User.id_user).limit(1)) is None
    user = User(nama=data.nama, username=data.username,
                password=hash_password(data.password),
                role="admin" if first_user else "staf")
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
    user = User(nama=data.nama, username=data.username, password=hash_password(data.password), role="admin")
    db.add(user); db.commit()
    return {"message": "Admin dibuat", "username": user.username}

def crud_router(path, model, pk, schema):
    r = APIRouter(prefix=f"/{path}", tags=[path])
    @r.get("")
    def listing(q: str = "", db: Session = Depends(dbdep), _: User = Depends(current_user)):
        stmt = select(model)
        if q:
            cols = [c for c in model.__table__.columns if str(c.type).startswith(("VARCHAR", "TEXT"))]
            if cols:
                from sqlalchemy import or_
                stmt = stmt.where(or_(*[c.ilike(f"%{q}%") for c in cols]))
        return db.scalars(stmt.order_by(getattr(model, pk))).all()
    @r.post("")
    def create(data: schema, db: Session = Depends(dbdep), _: User = Depends(current_user)):
        obj = model(**data.model_dump()); db.add(obj); db.commit(); db.refresh(obj); return obj
    @r.put("/{item_id}")
    def update(item_id: int, data: schema, db: Session = Depends(dbdep), _: User = Depends(current_user)):
        obj = db.get(model, item_id)
        if not obj: raise HTTPException(404, "Data tidak ditemukan")
        for k,v in data.model_dump().items(): setattr(obj,k,v)
        db.commit(); db.refresh(obj); return obj
    @r.delete("/{item_id}")
    def delete(item_id: int, db: Session = Depends(dbdep), _: User = Depends(current_user)):
        obj = db.get(model, item_id)
        if not obj: raise HTTPException(404, "Data tidak ditemukan")
        try: db.delete(obj); db.commit()
        except Exception: db.rollback(); raise HTTPException(409, "Data masih digunakan oleh transaksi")
        return {"message":"Data dihapus"}
    return r

api.include_router(crud_router("kebun", PemilikKebun, "id_pemilik_kebun", KebunIn))
api.include_router(crud_router("pabrik", Pabrik, "id_pabrik", PabrikIn))
api.include_router(crud_router("produk", ProdukKopi, "id_produk", ProdukIn))

@api.get("/users", response_model=list[UserOut])
def users(db: Session = Depends(dbdep), _: User = Depends(admin_user)):
    return db.scalars(select(User).order_by(User.id_user)).all()

@api.post("/users", response_model=UserOut)
def create_user(data: UserCreate, db: Session = Depends(dbdep), _: User = Depends(admin_user)):
    if db.scalar(select(User).where(User.username == data.username)): raise HTTPException(409, "Username sudah digunakan")
    if data.role not in {"admin", "staf"}: raise HTTPException(422, "Role tidak valid")
    obj=User(nama=data.nama, username=data.username, password=hash_password(data.password), role=data.role)
    db.add(obj); db.commit(); db.refresh(obj); return obj

@api.get("/dashboard")
def dashboard(db: Session = Depends(dbdep), _: User = Depends(current_user)):
    stock = db.scalar(select(func.coalesce(func.sum(ProdukKopi.stok),0))) or 0
    buy = db.scalar(select(func.coalesce(func.sum(Pembelian.sub_total),0))) or 0
    sell = db.scalar(select(func.coalesce(func.sum(Penjualan.sub_total),0))) or 0
    products = db.scalars(select(ProdukKopi).order_by(ProdukKopi.nama_produk)).all()
    return {"total_stok":stock,"total_pembelian":buy,"total_penjualan":sell,"selisih":sell-buy,"produk":products}

def transaction_service(db, kind, data, user, item_id=None):
    buy = kind == "pembelian"
    Header = Pembelian if buy else Penjualan
    Detail = DetailPembelian if buy else DetailPenjualan
    fk = "id_pemilik_kebun" if buy else "id_pabrik"
    party_id = getattr(data, fk)
    if not db.get(PemilikKebun if buy else Pabrik, party_id):
        raise HTTPException(404, "Mitra transaksi tidak ditemukan")
    old = db.scalar(select(Header).where(getattr(Header, "id_"+kind)==item_id).with_for_update()) if item_id else None
    if item_id and not old: raise HTTPException(404, "Transaksi tidak ditemukan")
    old_items = list(old.details) if old else []
    # Lock every affected product in sorted order to reduce deadlock risk.
    ids = sorted({x.id_produk for x in data.items} | {x.id_produk for x in old_items})
    products = {p.id_produk:p for p in db.scalars(select(ProdukKopi).where(ProdukKopi.id_produk.in_(ids)).order_by(ProdukKopi.id_produk).with_for_update()).all()}
    if len(products) != len(ids): raise HTTPException(404, "Produk tidak ditemukan")
    new_qty = {}
    for row in old_items:
        new_qty[row.id_produk] = new_qty.get(row.id_produk, Decimal("0")) + (Decimal(row.jumlah_kg) * (Decimal("-1") if buy else Decimal("1")))
    for row in data.items:
        new_qty[row.id_produk] = new_qty.get(row.id_produk, Decimal("0")) + (row.jumlah_kg if buy else -row.jumlah_kg)
    for pid, delta in new_qty.items():
        if products[pid].stok + delta < 0:
            raise HTTPException(409, f"Stok {products[pid].nama_produk} tidak cukup")
    total = sum((x.jumlah_kg*x.harga_per_kg for x in data.items), Decimal("0"))
    if old:
        for d in old.details: db.delete(d)
        obj=old
    else:
        obj=Header(**{fk:party_id,"id_admin":user.id_user,"tanggal":data.tanggal})
        db.add(obj)
    obj.tanggal=data.tanggal; setattr(obj,fk,party_id); obj.sub_total=total
    if not buy: obj.metode_pembayaran=data.metode_pembayaran
    db.flush()
    for pid, delta in new_qty.items(): products[pid].stok += delta
    for row in data.items:
        db.add(Detail(**{"id_"+kind: getattr(obj,"id_"+kind),"id_produk":row.id_produk,"jumlah_kg":row.jumlah_kg,"harga_per_kg":row.harga_per_kg}))
    db.commit(); db.refresh(obj)
    return obj

@api.get("/pembelian")
def list_pembelian(db: Session = Depends(dbdep), _: User = Depends(current_user)):
    return db.scalars(select(Pembelian).order_by(Pembelian.tanggal.desc(), Pembelian.id_pembelian.desc())).all()
@api.post("/pembelian")
def create_pembelian(data: PembelianIn, db: Session = Depends(dbdep), user: User = Depends(current_user)):
    try: return transaction_service(db,"pembelian",data,user)
    except: db.rollback(); raise
@api.put("/pembelian/{item_id}")
def update_pembelian(item_id: int, data: PembelianIn, db: Session = Depends(dbdep), user: User = Depends(current_user)):
    try: return transaction_service(db,"pembelian",data,user,item_id)
    except: db.rollback(); raise
@api.delete("/pembelian/{item_id}")
def delete_pembelian(item_id: int, db: Session = Depends(dbdep), _: User = Depends(current_user)):
    try:
        obj=db.scalar(select(Pembelian).where(Pembelian.id_pembelian==item_id).with_for_update())
        if not obj: raise HTTPException(404,"Transaksi tidak ditemukan")
        ids=sorted({d.id_produk for d in obj.details})
        products={p.id_produk:p for p in db.scalars(select(ProdukKopi).where(ProdukKopi.id_produk.in_(ids)).order_by(ProdukKopi.id_produk).with_for_update()).all()}
        for d in obj.details:
            if products[d.id_produk].stok < d.jumlah_kg: raise HTTPException(409,f"Stok {products[d.id_produk].nama_produk} tidak cukup untuk menghapus pembelian")
            products[d.id_produk].stok -= d.jumlah_kg
        db.delete(obj); db.commit(); return {"message":"Pembelian dihapus"}
    except: db.rollback(); raise

@api.get("/penjualan")
def list_penjualan(db: Session = Depends(dbdep), _: User = Depends(current_user)):
    return db.scalars(select(Penjualan).order_by(Penjualan.tanggal.desc(), Penjualan.id_penjualan.desc())).all()
@api.post("/penjualan")
def create_penjualan(data: PenjualanIn, db: Session = Depends(dbdep), user: User = Depends(current_user)):
    try: return transaction_service(db,"penjualan",data,user)
    except: db.rollback(); raise
@api.put("/penjualan/{item_id}")
def update_penjualan(item_id: int, data: PenjualanIn, db: Session = Depends(dbdep), user: User = Depends(current_user)):
    try: return transaction_service(db,"penjualan",data,user,item_id)
    except: db.rollback(); raise
@api.delete("/penjualan/{item_id}")
def delete_penjualan(item_id: int, db: Session = Depends(dbdep), _: User = Depends(current_user)):
    try:
        obj=db.scalar(select(Penjualan).where(Penjualan.id_penjualan==item_id).with_for_update())
        if not obj: raise HTTPException(404,"Transaksi tidak ditemukan")
        ids=sorted({d.id_produk for d in obj.details})
        products={p.id_produk:p for p in db.scalars(select(ProdukKopi).where(ProdukKopi.id_produk.in_(ids)).order_by(ProdukKopi.id_produk).with_for_update()).all()}
        for d in obj.details: products[d.id_produk].stok += d.jumlah_kg
        db.delete(obj); db.commit(); return {"message":"Penjualan dihapus"}
    except: db.rollback(); raise
