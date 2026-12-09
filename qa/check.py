"""Uji API dan browser pada PostgreSQL lokal kosong khusus QA. Lihat LAPORAN-QA.md."""

import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, build_opener, ProxyHandler

from playwright.sync_api import sync_playwright, expect
from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
http = build_opener(ProxyHandler({}))
passed = set()


def ok(n):
    passed.add(n)
    print(f"TC-{n:02} PASS", flush=True)


def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_url(url, process):
    for _ in range(150):
        if process.poll() is not None:
            raise RuntimeError("Server QA berhenti saat startup")
        try:
            with http.open(url, timeout=1):
                return
        except OSError:
            time.sleep(0.15)
    raise RuntimeError("Server QA tidak merespons")


def run():
    db = make_url(os.environ["KOPI_TEST_DATABASE_URL"])
    if (
        db.get_backend_name() != "postgresql"
        or db.host not in ("localhost", "127.0.0.1")
        or not (db.database or "").startswith("kopi_qa_")
    ):
        raise SystemExit("Gunakan PostgreSQL lokal kosong dengan nama kopi_qa_*.")
    engine = create_engine(db)
    if inspect(engine).get_table_names():
        raise SystemExit("Database QA harus kosong. Data lama tidak disentuh.")
    apiport, webport = port(), port()
    web, base = f"http://127.0.0.1:{webport}", f"http://127.0.0.1:{apiport}"
    env = dict(
        os.environ,
        DATABASE_URL=db.render_as_string(hide_password=False),
        APP_ENV="development",
        JWT_SECRET=secrets.token_hex(32),
        CORS_ORIGINS=web,
        VITE_API_URL=base + "/api",
    )
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")

    def call(method, path, data=None, token=None, status=200):
        req = Request(
            base + "/api" + path,
            method=method,
            data=None if data is None else json.dumps(data).encode(),
            headers={
                "Content-Type": "application/json",
                **({"Authorization": "Bearer " + token} if token else {}),
            },
        )
        try:
            response = http.open(req, timeout=12)
        except HTTPError as exc:
            response = exc
        with response:
            assert response.status == status, (
                method,
                path,
                response.status,
                status,
                response.read()[:350],
            )
            return json.load(response)

    with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=ROOT / "backend",
            env=env,
            check=True,
        )
        structure = inspect(engine)
        tables = set(structure.get_table_names()) - {"alembic_version"}
        assert tables == {
            "user",
            "produk_kopi",
            "pembelian",
            "penjualan",
            "detail_pembelian",
            "detail_penjualan",
            "pabrik",
            "pemilik_kebun",
        }
        expected_fk = {
            "pembelian": {"id_admin": "user", "id_pemilik_kebun": "pemilik_kebun"},
            "penjualan": {"id_admin": "user", "id_pabrik": "pabrik"},
            "detail_pembelian": {
                "id_pembelian": "pembelian",
                "id_produk": "produk_kopi",
            },
            "detail_penjualan": {
                "id_penjualan": "penjualan",
                "id_produk": "produk_kopi",
            },
        }
        for table, fks in expected_fk.items():
            assert {
                k["constrained_columns"][0]: k["referred_table"]
                for k in structure.get_foreign_keys(table)
            } == fks
        assert all(
            len(structure.get_pk_constraint(t)["constrained_columns"]) == 1
            for t in tables
        )
        assert any(
            i.get("unique") and i["column_names"] == ["username"]
            for i in structure.get_indexes("user")
        )
        print("8 tabel bisnis, 8 FK, PK, dan indeks unik username terverifikasi.")
        subprocess.run(
            [npm, "run", "build", "--", "--outDir", tmp],
            cwd=ROOT / "frontend",
            env=env,
            check=True,
        )
        ok(24)

        def start(args, cwd, child_env=env):
            p = subprocess.Popen(
                args,
                cwd=cwd,
                env=child_env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            def stop():
                p.terminate()
                try:
                    p.wait(timeout=6)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()

            stack.callback(stop)
            return p

        api = start(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(apiport),
            ],
            ROOT / "backend",
        )
        wait_url(base + "/health", api)
        site = start(
            [
                shutil.which("node"),
                "node_modules/vite/bin/vite.js",
                "preview",
                "--outDir",
                tmp,
                "--host",
                "127.0.0.1",
                "--port",
                str(webport),
                "--strictPort",
            ],
            ROOT / "frontend",
        )
        wait_url(web, site)
        pwd = secrets.token_urlsafe(14)
        creds = {"username": "qaadmin", "password": pwd}
        admin = call(
            "POST", "/auth/register", {"nama": "Admin QA", **creds}, status=201
        )
        token = call("POST", "/auth/login", creds)["access_token"]

        def req(m, path, data=None, status=200):
            return call(m, path, data, token, status)

        pw = stack.enter_context(sync_playwright())
        browser = pw.chromium.launch(
            executable_path=os.environ.get("CHROMIUM_PATH"),
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        stack.callback(browser.close)
        page = browser.new_page(viewport={"width": 1320, "height": 750}, locale="id-ID")
        page.set_default_timeout(5500)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: d.accept())

        def shot(name):
            if directory := os.environ.get("KOPI_QA_SCREENSHOTS"):
                Path(directory).mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(Path(directory) / (name + ".png")))

        page.goto(web)
        page.get_by_label("Username", exact=True).fill("qaadmin")
        page.get_by_label("Password", exact=True).fill("salah")
        page.get_by_role("button", name="Masuk", exact=True).click()
        expect(page.get_by_role("alert")).to_contain_text(
            "Username atau password salah"
        )
        ok(2)
        page.get_by_label("Password", exact=True).fill(pwd)
        page.get_by_role("button", name="Masuk", exact=True).click()
        expect(page.get_by_text("Belum ada transaksi.")).to_be_visible()
        ok(1)

        def nav(label):
            page.get_by_role("link", name=label, exact=True).click()

        def button(label):
            return page.get_by_role("button", name=label, exact=True)

        def dialog():
            return page.get_by_role("dialog")

        def fill(label, value):
            dialog().get_by_label(label, exact=True).fill(str(value))

        def save():
            dialog().get_by_role("button", name="Simpan").click()
            expect(dialog()).to_have_count(0)

        def row(name):
            return page.get_by_role("row").filter(
                has=page.get_by_role("cell", name=name, exact=True)
            )

        def master(menu, label, fields):
            nav(menu)
            button("Tambah " + label).click()
            for key, v in fields.items():
                fill(key, v)
            if menu == "Produk Kopi":
                dialog().get_by_label("Jenis kopi").select_option("Arabika")
            save()
            expect(row(next(iter(fields.values())))).to_be_visible()

        master(
            "Produk Kopi",
            "produk kopi",
            {
                "Nama produk": "Arabika QA",
                "Harga beli / kg": "80000",
                "Harga jual / kg": "95000",
            },
        )
        expect(row("Arabika QA")).to_contain_text("0 kg")
        ok(3)
        master(
            "Pemilik Kebun",
            "pemilik kebun",
            {"Nama": "Kebun A", "Nama kebun": "Lahan A"},
        )
        ok(4)
        master(
            "Pabrik", "pabrik", {"Nama pabrik": "Pabrik A", "Email": "a@example.org"}
        )
        ok(5)
        farm1 = req("GET", "/kebun")[0]["id_pemilik_kebun"]
        factory1 = req("GET", "/pabrik")[0]["id_pabrik"]
        farm2 = req("POST", "/kebun", {"nama": "Kebun B"})["id_pemilik_kebun"]
        factory2 = req("POST", "/pabrik", {"nama": "Pabrik B"})["id_pabrik"]
        product = req("GET", "/produk")[0]["id_produk"]

        def stock():
            return float(req("GET", "/produk")[0]["stok"])

        def tx(kind, party, qty, price, day="2026-12-08"):
            return {
                ("id_pemilik_kebun" if kind == "pembelian" else "id_pabrik"): party,
                "tanggal": day,
                **({"metode_pembayaran": "Transfer"} if kind == "penjualan" else {}),
                "items": [
                    {"id_produk": product, "jumlah_kg": qty, "harga_per_kg": price}
                ],
            }

        def create_tx(k, partner, qty):
            nav(k.capitalize())
            button("Catat " + k).click()
            dialog().get_by_label(
                "Pemilik kebun" if k == "pembelian" else "Pabrik", exact=True
            ).select_option(label=partner)
            fill("Tanggal", "2026-12-08")
            dialog().get_by_label("Produk kopi").select_option(str(product))
            fill("Jumlah (kg)", qty)
            save()

        create_tx("pembelian", "Kebun A", 100)
        assert stock() == 100
        ok(6)
        create_tx("penjualan", "Pabrik A", 30)
        assert stock() == 70
        ok(7)
        button("Catat penjualan").click()
        dialog().get_by_label("Pabrik", exact=True).select_option(label="Pabrik A")
        dialog().get_by_label("Produk kopi").select_option(str(product))
        fill("Jumlah (kg)", 71)
        dialog().get_by_role("button", name="Simpan").click()
        expect(dialog().get_by_role("alert")).to_contain_text("Stok Arabika QA")
        assert stock() == 70
        button("Batal").click()
        ok(8)
        initial = req("GET", "/pembelian")[0]
        bid = initial["id_pembelian"]
        sid = req("GET", "/penjualan")[0]["id_penjualan"]
        req("DELETE", f"/pembelian/{bid}", status=409)
        assert stock() == 70
        ok(23)
        req("PUT", f"/pembelian/{bid}", tx("pembelian", farm1, 20, 80000), 409)
        assert stock() == 70
        req("PUT", f"/pembelian/{bid}", tx("pembelian", farm1, 110, 80000))
        assert stock() == 80
        req("PUT", f"/penjualan/{sid}", tx("penjualan", factory1, 40, 95000))
        assert stock() == 70
        assert float(req("GET", "/penjualan")[0]["sub_total"]) == 3800000
        assert float(req("GET", "/pembelian")[0]["sub_total"]) == 8800000
        ok(9)
        b2 = req("POST", "/pembelian", tx("pembelian", farm2, 10, 70000, "2026-12-09"))[
            "id_pembelian"
        ]
        s2 = req(
            "POST", "/penjualan", tx("penjualan", factory2, 5, 90000, "2026-12-09")
        )["id_penjualan"]
        for kind, number, partner, other, mainid in [
            ("pembelian", b2, "Kebun B", "Kebun A", bid),
            ("penjualan", s2, "Pabrik B", "Pabrik A", sid),
        ]:
            nav(kind.capitalize())
            page.reload()
            code = "PB-" if kind == "pembelian" else "PJ-"
            expect(row(code + f"{number:03}")).to_contain_text(partner)
            expect(row(code + f"{mainid:03}")).to_contain_text(other)
            expect(row(code + f"{number:03}")).to_contain_text("Admin QA")
            shot(kind)
            detail = button("Detail " + code + f"{number:03}")
            detail.click()
            expect(
                page.get_by_role("cell", name="Arabika QA", exact=True)
            ).to_be_visible()
            expect(button("Ubah")).to_be_visible()
            detail.click()
            expect(button("Ubah")).to_have_count(0)
        ok(11)
        ok(12)
        nav("Dashboard")
        expect(page.get_by_text("75 kg", exact=True).first).to_be_visible()
        dashboard = req("GET", "/dashboard")
        assert [
            float(dashboard[k])
            for k in ("total_stok", "total_pembelian", "total_penjualan", "selisih")
        ] == [75, 9500000, 4250000, -5250000]
        assert {t["nama_mitra"] for t in dashboard["terbaru"][:2]} == {
            "Kebun B",
            "Pabrik B",
        }
        expect(page.get_by_text("Rp -5.250.000", exact=True)).to_be_visible()
        expect(page.get_by_text("Pabrik B", exact=True)).to_be_visible()
        shot("dashboard")
        ok(19)
        req("DELETE", f"/penjualan/{s2}")
        assert stock() == 80
        req("DELETE", f"/pembelian/{b2}")
        assert stock() == 70
        ok(10)
        for k, id_ in [("kebun", farm1), ("pabrik", factory1), ("produk", product)]:
            req("DELETE", f"/{k}/{id_}", status=409)
        master(
            "Pengguna",
            "pengguna",
            {"Nama": "Staf QA", "Username": "qastaf", "Password": pwd},
        )
        ok(13)
        u = next(x for x in req("GET", "/users") if x["username"] == "qastaf")
        assert "password" not in u
        row("Staf QA").get_by_role("button", name="Ubah").click()
        fill("Nama", "Staf Uji")
        save()
        staff = call("POST", "/auth/login", {"username": "qastaf", "password": pwd})[
            "access_token"
        ]
        expect(row("Staf Uji")).to_contain_text("••••••")
        ok(14)
        for m, path in [
            ("GET", "/users"),
            ("PUT", f"/users/{u['id_user']}"),
            ("DELETE", f"/users/{u['id_user']}"),
        ]:
            call(
                m,
                path,
                {"nama": "Staf", "username": "qastaf", "role": "staf"}
                if m == "PUT"
                else None,
                staff,
                403,
            )
        ok(22)
        req(
            "POST",
            "/users",
            {"nama": "Duplikat", "username": "qastaf", "password": pwd},
            409,
        )
        ok(16)
        req("DELETE", f"/users/{admin['id_user']}", status=409)
        req(
            "PUT",
            f"/users/{admin['id_user']}",
            {"nama": "Admin QA", "username": "qaadmin", "role": "staf"},
            409,
        )
        st = call("POST", "/pembelian", tx("pembelian", farm2, 1, 50000), staff)
        req("DELETE", f"/users/{u['id_user']}", status=409)
        ok(21)
        req("DELETE", f"/pembelian/{st['id_pembelian']}")
        for menu, target in [
            ("Pengguna", "Staf Uji"),
            ("Produk Kopi", "Arabika QA"),
            ("Pemilik Kebun", "Kebun B"),
            ("Pabrik", "Pabrik B"),
        ]:
            nav(menu)
            search = page.get_by_role("textbox", name="Cari " + menu)
            search.fill("tidak-ada")
            expect(page.get_by_text("Tidak ada hasil pencarian.")).to_be_visible()
            search.fill(target)
            expect(row(target)).to_be_visible()
            search.fill("")
            shot(menu.replace(" ", "-"))
        ok(17)
        nav("Pengguna")
        row("Staf Uji").get_by_role("button", name="Hapus").click()
        expect(row("Staf Uji")).to_have_count(0)
        ok(15)
        for k, id_, data in [
            ("kebun", farm2, {"nama": "Kebun Baru"}),
            ("pabrik", factory2, {"nama": "Pabrik Baru"}),
        ]:
            assert req("PUT", f"/{k}/{id_}", data)["nama"] == data["nama"]
            req("DELETE", f"/{k}/{id_}")
        req("POST", "/pabrik", {"nama": "Tes", "email": "invalid"}, 422)
        prod = {"nama_produk": "Arabika QA", "harga_beli": 1, "harga_jual": 2}
        req("PUT", f"/produk/{product}", {**prod, "stok": 999}, 422)
        req("PUT", f"/produk/{product}", prod)
        assert stock() == 70
        req("POST", "/produk", {**prod, "harga_beli": -1}, 422)
        p = req("POST", "/produk", {**prod, "nama_produk": "Tambahan"})
        req("DELETE", f"/produk/{p['id_produk']}")
        # Numeric precision, multi-line rounding and atomic rollback.
        b = tx("pembelian", farm1, "0.001", "5.00")
        b["items"] *= 2
        b["sub_total"] = 99999
        h = req("POST", "/pembelian", b)
        assert float(h["sub_total"]) == 0.02
        assert abs(stock() - 70.002) < 1e-8
        req("DELETE", f"/pembelian/{h['id_pembelian']}")
        assert stock() == 70
        sale = tx("penjualan", factory1, 40, 1)
        sale["items"] *= 2
        req("POST", "/penjualan", sale, 409)
        assert stock() == 70
        # Two concurrent sales compete for the same stock.
        from concurrent.futures import ThreadPoolExecutor

        def compete(_):
            try:
                return req("POST", "/penjualan", tx("penjualan", factory1, 60, 1))[
                    "id_penjualan"
                ]
            except AssertionError as e:
                assert e.args[0][2] == 409
                return None

        with ThreadPoolExecutor(2) as pool:
            wins = [n for n in pool.map(compete, range(2)) if n is not None]
        assert len(wins) == 1 and stock() == 10
        req("DELETE", f"/penjualan/{wins[0]}")
        assert stock() == 70
        nav("Dashboard")
        page.route("**/api/dashboard", lambda route: route.abort())
        page.reload()
        expect(page.get_by_role("alert")).to_contain_text("Tidak dapat terhubung")
        page.unroute("**/api/dashboard")
        button("Coba lagi").click()
        expect(page.get_by_text("Transaksi terbaru", exact=True)).to_be_visible()
        # A running API whose PostgreSQL is unreachable must return a readable 503.
        broken_port = port()
        bad_db = db.set(port=port())
        broken = start(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--port",
                str(broken_port),
            ],
            ROOT / "backend",
            dict(env, DATABASE_URL=bad_db.render_as_string(hide_password=False)),
        )
        broken_base = f"http://127.0.0.1:{broken_port}"
        wait_url(broken_base + "/health", broken)

        def db_down(route):
            response = route.fetch(url=broken_base + "/api/dashboard")
            assert response.status == 503
            route.fulfill(response=response)

        page.route("**/api/dashboard", db_down)
        page.reload()
        expect(page.get_by_role("alert")).to_contain_text(
            "Database belum dapat diakses"
        )
        page.unroute("**/api/dashboard")
        button("Coba lagi").click()
        expect(page.get_by_text("Transaksi terbaru", exact=True)).to_be_visible()
        ok(18)
        button("Keluar").click()
        expect(button("Masuk")).to_be_visible()
        assert page.evaluate("localStorage.getItem('kn_token')") is None
        ok(20)
        assert not errors, errors
        assert passed == set(range(1, 25)), sorted(set(range(1, 25)) - passed)
        print("24/24 PASS. Tidak ada pageerror di Chromium.")
    engine.dispose()


if __name__ == "__main__":
    run()
