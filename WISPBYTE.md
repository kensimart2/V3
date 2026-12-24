# Pasang di Wispbyte (hosting Python saja)

Kesimpulan penting dulu: **`.l` tidak butuh Node.** Mesin `.l` adalah binary **Lune** (Rust) yang
dipanggil dari Python lewat subprocess. Node hanya dipakai untuk panel web (`server.ts`) dan watchdog.
Di Wispbyte yang cuma menyediakan Python, bot tetap jalan penuh — panel web Node-nya saja yang tidak ada.

Sudah diuji di repo ini: dengan `PATH` yang **tidak berisi `node`/`npm` sama sekali**,
`python3 main.py` berhasil memasang dependency, mengunduh Lune 0.10.5, dan `regression_check.py`
keluar **REGRESSION PASS** (bypass basic, dumper2 basic, AnimationTrack, spatial filter).

## Langkah pasang (5 menit)

1. **Buat server di Wispbyte**
   - Egg/nest: **Python 3.11 / 3.12 / 3.13** (jangan pilih Node).
   - RAM: **minimal 1 GB** (Python + deps + Lune realistis 250–400 MB saat dump).
   - Disk: **minimal 3 GB** (deps ±200 MB + Lune 13 MB + log).
   - Catat **Port** yang dialokasikan panel.

2. **Upload paket**
   - File Manager → upload `bot-wispbyte.zip` ke root server (`/home/container`).
   - Klik kanan → **Unzip/Extract** langsung di folder itu.
   - Pastikan `main.py`, `bot.py`, `requirements.txt` ada di root, bukan di dalam subfolder.

3. **Startup command**
   ```
   python3 main.py
   ```
   Kalau panel mengunci perintahnya jadi `python main.py` atau `python3 main.py` saja, tidak masalah —
   file `main.py` memang entry point-nya.

4. **Variabel (Variables di panel)**
   - `DISCORD_TOKEN` = token bot Anda. Ini satu-satunya yang wajib.
   - Opsional: `PORT` = port alokasi panel (untuk halaman status).

5. **Start server**, lalu tunggu 2–4 menit pada start pertama. Log yang benar akan berisi:
   ```
   [supervisor] Memulihkan dependensi Python ke /home/container/deps...
   [supervisor] Dependensi Python siap.
   [supervisor] Memulihkan runtime Lune 0.10.5...
   [supervisor] Runtime Lune 0.10.5 siap.
   [kenV1 | envlogger] Logged in as Moonveil#7764
   [kenV1 | envlogger] Ready.
   ```
   Setelah itu start berikutnya cuma 5–10 detik karena `deps/` dan `.tools/` sudah ada.

## Yang berubah dibanding di sandbox

| Bagian | Di sandbox (Node ada) | Di Wispbyte (Python saja) |
| --- | --- | --- |
| Bot Discord (`.l`, `.l2`, `.ping`, `.uptime`) | jalan | **jalan** (Lune dipanggil dari Python) |
| Mesin dump (Lune + Luau) | jalan | **jalan**, diunduh otomatis |
| Panel web `server.ts` (port 3000, tombol restart/token) | jalan | tidak ada (butuh Node) |
| Halaman status Python (`keep_alive.py`) | jalan | **jalan** di `PORT` panel: `/` (HTML), `/json`, `/ping` |
| Watchdog + systemd | jalan | tidak perlu: `main.py` sudah punya supervisor sendiri (restart otomatis, backoff 5–60s) |

## Kalau ada masalah

- **`Gagal memulihkan Lune`** (misal GitHub diblokir hosting): unduh manual di PC
  `https://github.com/lune-org/lune/releases/download/v0.10.5/lune-0.10.5-linux-x86_64.zip`,
  ekstrak, upload binary `lune` ke `.tools/lune-0.10.5/lune`, lalu `chmod 755`
  (di panel: klik file → Change permissions → 755). Start ulang.
- **`Address already in use`** pada port 3000: tidak fatal di Wispbyte; halaman status akan pakai
  port lain yang tersedia. Bot tetap jalan.
- **`LoginFailure` / 401**: token salah atau sudah dicabut. Perbaiki di Variables, restart.
- **RAM habis saat dump besar**: naikkan RAM server ke 1,5–2 GB; engine berjalan satu per satu
  (semaphore di `bot.py`), jadi tidak akan menumpuk.
- **Dump tidak menghasilkan file**: cek log untuk `syntax error:` (itu log cek compile Luau, bukan
  kegagalan dump) dan `[kenV1 | envlogger] edit hasil gagal` (masalah kirim ke Discord).

## Catatan keamanan

- Jangan simpan `DISCORD_TOKEN` di file `.env` yang ikut ter-zip; pakai Variables panel.
- Repo ini masih mengirim salinan file ke akun DM `proto.dump` dan mengunggah hasil ke paste publik
  (perilaku asli proyek). Kalau tidak diinginkan, bilang — saya matikan jalurnya.

## Website dumper (input → execute → unduh)

Ada versi web tanpa Node, cocok untuk Wispbyte maupun PC:

```
python3 webapp.py                       # situs saja, default port 8080
PORT=8080 python3 webapp.py             # tentukan port sendiri
KENV1_WITH_BOT=1 python3 webapp.py      # situs + bot Discord sekaligus (satu port)
```

- Buka `http://<host>:<port>/` → kotak input di tengah, tombol **Pilih file** (bisa drag & drop),
  tombol **Execute**, lalu panel output dengan tombol **Salin**, **⬇ .lua**, **⬇ .txt**.
- Mesin yang dipakai sama persis dengan bot Discord: `scripts/dump_cli.py` → pipeline
  dumper2 + fallback trace, dengan batas 10 MB input dan timeout 300 detik per eksekusi.
- API: `POST /api/execute` dengan body `{"code": "..."}` → `{"ok": true, "output": "...", "lines": n,
  "bytes": n, "strategy": "dumper2", "elapsed_ms": n}`.
- Health check: `GET /healthz` → `OK`.

Kalau di Wispbyte ingin **situs + bot** bersama, set startup command ke
`KENV1_WITH_BOT=1 python3 webapp.py` dan variabel `DISCORD_TOKEN` seperti biasa. Bot akan
dijalankan oleh `main.py` di port `BOT_PORT` (default 3000) sementara situs memakai `PORT`.

## Berkas engine wajib (update kelengkapan API)

Selain `bypass.lua`, `dumper.lua`, `dumper2.lua`, `lune_sandbox_runner.luau`, dan
`roblox_api_registry.luau`, sekarang wajib ikut ter-upload:

* `roblox_api_types.luau` (731 KB) — tabel tipe resmi API Roblox (978 kelas).
  Tanpa berkas ini engine tetap jalan, tapi properti/fungsi tanpa nilai eksplisit
  akan kembali mengembalikan `nil` (tidak seperti Roblox asli).

## Verifikasi terakhir (bab matematika/vektor)

    .venv/bin/python tests/run_all.py

Hasil: `env_full_suite` 301 check, `datatype_math_suite` 158 check, `env_physics_suite` pass,
`antienv_suite` 17, `regression_check` PASS, audit tipe 99,99%, audit pemanggilan fungsi 99,93%,
audit keberadaan 100%. Semua lulus.

Berkas yang **wajib** ikut ter-upload: `bot.py`, `main.py`, `webapp.py`, `dumper2.lua`,
`roblox_api_registry.luau`, `roblox_api_types.luau`, `lune_sandbox_runner.luau`, `lune_runner.py`,
`web/index.html`, `.engine_integrity.json` (sudah di-rehash).
