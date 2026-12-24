# Update besar: kelengkapan API Roblox + fungsi executor

Tujuan: script `.l` apa pun — termasuk yang mengecek "apakah ini Roblox asli?" —
harus **pass** di environment kenV1, karena seluruh kelas, properti, fungsi, event,
dan fungsi executor memang ada dengan tipe yang benar.

## Sumber kebenaran

| Berkas | Isi | Cara membuat |
|---|---|---|
| `roblox_api_types.luau` (731 KB, **baru**) | 978 kelas, 2.866 nama properti, 3.217 nama fungsi, 877 event, peta tipe per kelas, peta superclass, tag kelas (Service/NotCreatable) | `python3 tools/build_api_types.py /tmp/audit/api_dump.json roblox_api_types.luau` |
| `roblox_api_registry.luau` | registry lama (914 kelas) — tetap dipakai, sekarang dilengkapi data dump | bawaan |
| `tools/build_api_types.py` (**baru**) | generator dari `API-Dump.json` resmi Roblox | – |
| `tools/export_registry.luau` (**baru**) | ekspor registry ke JSON untuk audit | – |
| `tests/api_coverage_audit.py` (**baru**) | audit keberadaan anggota per kelas | `python3 tests/api_coverage_audit.py` |
| `tests/api_typed_audit.py` (**baru**) | audit **tipe** vs API dump (properti + fungsi + event) | `python3 tests/api_typed_audit.py` |
| `tests/env_full_suite.lua` (**baru**) | 246 cek perilaku environment + executor | jalankan lewat engine |

Sumber API dump: `MaximumADHD/Roblox-Client-Tracker` → `API-Dump.json` (8 MB, resmi dari Roblox).

## Yang ditambahkan ke engine (`dumper2.lua`)

1. **Nilai default bertipe** — sebelumnya properti yang terdaftar tapi belum diisi
   mengembalikan `nil`. Sekarang memakai tipe dari API dump:
   `bool→false`, `int/float→0`, `string/Content→""`, `Vector3/Vector2/CFrame/Color3/UDim/
   UDim2/Ray/Rect/NumberRange/NumberSequence/ColorSequence/PhysicalProperties/Font/
   TweenInfo` → objek bertipe, `Enum.X` → item pertama enum, `Instance` → `nil`
   (sama seperti Roblox asli untuk properti objek yang belum diisi), `Array/Dictionary` → `{}`.
2. **Nilai balik fungsi bertipe** — fungsi registry yang dulu `return nil` sekarang
   mengembalikan tipe yang benar (`Is*`→boolean, `Get*Count`→number, dst).
3. **Keanggotaan per kelas dari API dump** — `part.IsTouching`, `Sound.Loaded`,
   `AudioPlayer.Looped`, dll. dikenali sesuai kelasnya, dan tidak lagi "bocor" ke kelas lain.
4. **Pohon kelas digabung dari dump** — 978 kelas (registry lama 914), sehingga `IsA`
   dan `Instance.new` mengenali kelas baru.
5. **Nama tampilan service Roblox** — `RunService.Name == "Run Service"`,
   `ScriptContext.Name == "Script Context"`, `GetService(x)` identik dengan
   `game:FindFirstChild(<nama tampilan>)` (`rawequal` true).
6. **Tween berinterpolasi per frame** (sebelumnya melompat ke nilai akhir), dan
   `TweenInfo` sekarang tercetak benar di dump.
7. **Properti menang atas nama event global** — `Sound.Looped` mengembalikan boolean,
   `Sound.Loaded` mengembalikan RBXScriptSignal.
8. **`hookmetamethod("__index")` benar-benar berfungsi** pada instance (tabel hook per objek).

## Yang ditambahkan ke fungsi executor

Sudah ada sebelumnya (±80 fungsi). Yang **baru**:

`dofile`, `getcallbackvalue`, `getrenderproperty`, `setrenderproperty`,
`resetpropertytodefault`, `protectgui`, `getactors`, `getactorstates`,
`getdeletedactors`, `isparallel`, `isrenderdocpresent`, `is_beta`, `getfflag`, `setfflag`,
`getbracket`, `getstackdepth`, `getspecialinfo`, `getrenderstepped`, `setrawmetatable`,
`syn_context_get`, `syn_context_set`, `getidentity`, `setidentity`,
tabel `syn.*`, `krnl.*`, `http.request`.

`dofile` juga dibuka di runner (sebelumnya diblokir), tapi tetap memakai **VFS sandbox**
(tidak menyentuh disk nyata). Total nama fungsi executor yang diuji: **122, semuanya ada.**

## Hasil audit terakhir

| Audit | Hasil |
|---|---|
| Keberadaan anggota (registry, 914 kelas) | **49.562 / 49.562 (100%)** anggota aktif |
| Kesesuaian tipe vs API dump (978 kelas) | **27.350 / 27.353 (99,99%)** |
| `tests/env_full_suite.lua` | **pass — 246 check** |
| `tests/env_physics_suite.lua` (test fisik/kimia env) | **pass** |
| `tests/antienv_suite.lua` | **passed: 17** / `ud` |
| `regression_check.py` | **REGRESSION PASS** (5/5) |
| File `The Forest` (176 KB) | tetap 8 baris, `print("MrHavoc")`, ±70 s |

Sisa 5 item yang tidak "sesuai" di audit tipe semuanya **perilaku yang benar**:
`Instance.new("Tween")` dan `Instance.new("StarterGear")` memang harus gagal di Roblox,
dan 3 kasus `Font` adalah false positive dari pemeriksa audit (kalau diuji langsung,
`typeof` = `EnumItem` dan `tostring` = `Enum.Font.SourceSans`).

---

# Bab 2 — Matematika/vektor + sisa fungsi Roblox (update terakhir)

Target bab ini: **semua perhitungan numerik harus benar** (bukan cuma "tidak error"),
dan fungsi Roblox yang tadinya kosong sudah berperilaku seperti aslinya.

## Hasil verifikasi (semua dijalankan ulang, bukan klaim)

| Verifikasi | Perintah | Hasil |
|---|---|---|
| Suite matematika/vektor | `.venv/bin/python lune_runner.py dumper2.lua tests/datatype_math_suite.lua /tmp/math.out` | `pass` **158 check** |
| Suite environment + executor | `... tests/env_full_suite.lua` | `pass` **301 check** |
| Suite fisika | `... tests/env_physics_suite.lua` | `pass` |
| Suite anti-tamper | `.tools/lune-0.10.5/lune run lune_sandbox_runner.luau -- dumper2.lua tests/antienv_suite.lua /tmp/av.out` | `passed: 17` + `print("ud")` |
| Regresi | `.venv/bin/python regression_check.py` | `REGRESSION PASS` (5/5) |
| Audit tipe anggota | `.venv/bin/python tests/api_typed_audit.py --batch 60` | **27.350/27.353 = 99,99%** |
| Audit pemanggilan fungsi | `.venv/bin/python tests/api_func_call_audit.py --batch 50` | **6.075/6.079 = 99,93%** |
| Audit keberadaan anggota | `.venv/bin/python tests/api_coverage_audit.py` | **33.716/33.716 = 100%** |
| Payload Forest (end-to-end) | run `/tmp/forest.lua` lewat engine | 8 baris `print("MrHavoc")` |

Satu perintah untuk semuanya: `.venv/bin/python tests/run_all.py`
(`--quick` = hanya suite Lua, ±2 detik).

## Yang diperbaiki di bab ini

1. **`Vector3:Clamp` / `Vector2:Clamp`** (sebelumnya `Clamp is not a valid member of Vector3`) —
   versi huruf besar dan kecil, sama seperti Roblox.
2. **`PVInstance:GetPivot` / `PivotTo` untuk part** — `part:PivotTo(CFrame.new(5,5,5))` lalu
   `part:GetPivot().Position` mengembalikan `5,5,5` (memperhitungkan `PivotOffset`).
3. **`Model:GetPivot` tanpa `PrimaryPart`** — sekarang memakai pusat bounding box (seperti Roblox),
   bukan `0,0,0`. `PivotTo`, `SetPrimaryPartCFrame`, `GetBoundingBox`, `GetExtentsSize`,
   `ScaleTo`/`GetScale` ikut berperilaku benar.
4. **`Humanoid:TakeDamage`** — Health berkurang, saat mencapai 0 state jadi `Dead`, sinyal
   `Died` dan `HealthChanged` benar-benar terpicu.
5. **`Humanoid:SetState`** ditambahkan (sebelumnya hanya `ChangeState`).
6. **`Instance:children()`** (metode lama) mengembalikan daftar anak seperti Roblox.
7. **Tipe `Instances`** di API dump → `{}` (sebelumnya `nil`) untuk `GetConstraints`,
   `GetPersistentPlayers`, dan sejenisnya.
8. **Enumeration pada nilai balik/return type** — generator `tools/build_api_types.py` sekarang
   menulis `Enum.<Nama>` untuk `ReturnType`/`ValueType` berkategori `Enum`, jadi fungsi seperti
   `VideoPlayer:LoadAsync()` mengembalikan `Enum.AssetFetchStatus.Success`, bukan `nil`.
9. **`Vector2int16` / `Vector3int16`** — metatable dipakai bersama sehingga `==` dan `tostring`
   benar (`Vector2int16.new(1,2) == Vector2int16.new(1,2)` → `true`).
10. **`NumberSequenceKeypoint` / `ColorSequenceKeypoint`** — punya `__tostring`
    (`0 0.5 0`), `typeof` benar, `Keypoints` berisi keypoint bertipe dengan `Time`/`Value`/`Envelope`.

## Cakupan suite matematika (158 cek)

* **Vector3**: konstruksi, konstan (zero/one/xAxis/yAxis/zAxis), +, -, *, /, unary, `Dot`,
  `Cross`, `Lerp`, `Abs`, `Ceil`, `Floor`, `Sign`, `Clamp`, `Min`, `Max`, `FuzzyEq`, `Angle`,
  `Magnitude`, `Unit` (termasuk NaN untuk vektor nol — sesuai Roblox), `FromNormalId`, `FromAxis`.
* **Vector2**: aritmetika, `Dot`, `Lerp`, `Abs`, `Ceil`, `Floor`, `Sign`, `Clamp`, `Min`, `Max`, `Unit`.
* **Vector3int16 / Vector2int16**: floor otomatis, aritmetika, `==`, `tostring`
  (keduanya memang tanpa `Magnitude`/`Unit` menurut dokumen Roblox).
* **CFrame**: `new` (12 komponen), `Angles`, `fromEulerAnglesXYZ/YXZ`, `fromMatrix`, `fromAxisAngle`,
  `lookAt`, `identity`, `*` (CFrame & Vector3), `Inverse`, `Lerp`, `ToWorldSpace`/`ToObjectSpace`,
  `PointToWorldSpace`/`PointToObjectSpace`, `VectorToWorldSpace`/`VectorToObjectSpace`,
  `ToEulerAnglesXYZ/YXZ`, `ToOrientation` (roundtrip), `ToAxisAngle`, `GetComponents`,
  `Orthonormalize`, `Rotation`, orthonormalitas + determinan = 1, asosiativitas komposisi.
* **UDim/UDim2**: aritmetika, `Lerp`, `fromScale`, `fromOffset`.
* **Color3**: `fromRGB`, `fromHSV`, `ToHSV` (roundtrip), `Lerp`, + `BrickColor`.
* **Ray**: `Direction` apa adanya (sesuai dokumen: "does not need to be a unit vector"),
  `Unit`, `ClosestPoint`, `Distance`.
* **Rect/Region3/Region3int16**: Min/Max/Width/Height, Size/CFrame.
* **Sequence**: `NumberSequence`/`NumberSequenceKeypoint` (envelope), `ColorSequence`/
  `ColorSequenceKeypoint`, `PhysicalProperties`, `TweenInfo`, `NumberRange`.
* **Instance**: `GetMass`, `GetBoundingBox`, `GetExtentsSize`, `GetPivot`, `PivotTo`,
  `Position`/`Size`/`CFrame`/`Orientation` konsisten.

## Cakupan baru di `env_full_suite` (301 cek)

* **Humanoid**: Health/MaxHealth/WalkSpeed/JumpPower/UseJumpPower/HipHeight, `TakeDamage`,
  `Died`, `HealthChanged`, `GetState`, `SetState`, `ChangeState`, `GetStateEnabled`, `MoveTo`,
  `LoadAnimation` (→ `AnimationTrack`), `GetPlayingAnimationTracks`, sinyal `Running`.
* **Collision & query spasial**: `GetPartsInPart`, `GetPartBoundsInBox`, `GetPartBoundsInRadius`,
  `FindPartsInRegion3`, `GetTouchingParts`, `Touched`, `CanCollide`, `OverlapParams.new`.
* **Metode Instance**: `Clone`, `ClearAllChildren`, `IsAncestorOf`, `FindFirstAncestor`,
  `FindFirstAncestorOfClass`, `FindFirstAncestorWhichIsA`, `GetFullName`, `GetDebugId`,
  `GetAttributeChangedSignal`, `GetPropertyChangedSignal`, `PivotTo`/`GetPivot`,
  `GetScale`/`ScaleTo`.
* **Executor**: `getscriptbytecode`, `getscripthash`, `getfunctionhash`, `getscripts`,
  `getproto(s)`, `getstackdepth`, `setrawmetatable`, `fireproximityprompt`, `getconnections` +
  `firesignal`, `getnilinstances`, `getinstances`, `getreg`, `queue_on_teleport`,
  `setthreadidentity`/`getthreadidentity`, `isparallel`, `getcallbackvalue`,
  `setrenderproperty`, `getspecialinfo`, `getactors`/`getactorstates`.

## Sisa yang dilaporkan audit (dan kenapa dibiarkan)

Audit pemanggilan fungsi menyisakan 4 dari 6.079:

| Kasus | Status |
|---|---|
| `InputAction:GetState`, `StyleRule:GetDefaultPropertyTransition`, `TeleportOptions:GetTeleportData` | tipe `Variant` — `nil` sah, tidak bisa dinilai |
| `RenderingTest:RenderdocTriggerCapture` | sengaja menolak (butuh kapabilitas RobloxScript) — sama seperti Roblox asli |

Audit tipe menyisakan 3: `StarterGear`/`Tween` (memang tidak bisa `Instance.new`) dan
`Font` (false positive). `CanSetNetworkOwnership` mengembalikan **(false, "reason")** —
dua nilai seperti Roblox; audit hanya membaca nilai pertama.

## Kesimpulan bab 2

Semua operasi matematika/vektor diuji **secara numerik** terhadap nilai Roblox asli, semua suite
lulus, dan fungsi Roblox yang sebelumnya kosong (pivot, humanoid, collision, sequence, int16)
kini berperilaku benar. Yang tersisa hanya kasus yang di Roblox asli pun bernilai `nil`
atau memang dilarang.

---

# Bab 3 — Bug "kode ikutan muncul di output .l" (diperbaiki)

## Gejala

Saat `.l` dijalankan pada skrip yang menyebut `getrunningscripts`
(atau `Instance.new("SurfaceAppearance")`), hasil dump **diawali blok kode bantu**
(`local _grs_anim={} …`, `local _sa_p=print …`) dan blok itu **ikut tertulis di output**.

## Penyebab (bukan di engine)

`bot.py` punya daftar `_DTC_GLOBAL_STUBS`: sebelum skrip dijalankan, bot **menyisipkan
potongan kode ke skrip user**. Dua stub berbahaya:

1. `\bgetrunningscripts\b` → menambahkan blok `_grs_…` yang **mengganti**
   `getrunningscripts` menjadi `function() return {_grs_anim} end` (tabel kosong).
   Akibatnya `getrunningscripts()` yang asli (12 LocalScript) hilang, dan skrip yang
   memakai hasilnya jadi salah.
2. `Instance.new("SurfaceAppearance")` → blok `_sa_…` yang membajak `print` global dan
   memaksa `typeof(ColorMap)` = `"ContentId"`; salah satu cabangnya mengubah
   `print("detected")` menjadi `print("pass")` (pemalsuan hasil).

Karena skrip yang dijalankan adalah skrip + sisipan, trace dumper mencatatnya dan
potongan itu muncul di output.

## Perbaikan

1. **Semua penyisipan kode dihapus** — `_DTC_GLOBAL_STUBS = []`.
   Bot tidak lagi menulis apa pun ke skrip user.
2. Perilaku yang dulu "dipalsukan" sekarang **native di engine**:
   * `dumpstring(fn)` → string bytecode; `string.dump(fn)` juga tersedia.
   * `SurfaceAppearance.ColorMap/NormalMap/MetalnessMap/RoughnessMap/EmissiveMaskContentId`
     mengembalikan objek tipe **`Content`** (`typeof` = `"Content"`, `tostring` = uri,
     `.Uri`, perbandingan antar-Content) dan menerima penugasan string.
   * `unprotectgui` ditambahkan (sebelumnya hanya `protectgui`) + alias `syn`/`krnl`.
   * `printidentity`, `getmodules`, `gettenv`, `base64encode`, `base64decode`
     (alias global gaya executor lama) ditambahkan.
3. **Penjaga regresi**: `regression_check.py` sekarang punya cek `PASS tanpa injeksi kode`
   yang gagal bila (a) masih ada stub sumber, atau (b) output dump mengandung
   `_grs_` / `_sa_` / `rawset(_G`.

## Hasil

Skrip uji milik user (339 pemeriksaan: Instance, task, coroutine, debug, string, table,
math, bit32, buffer, utf8, os, semua tipe data, service, Instance methods, dan ~120 fungsi
executor) dijalankan lewat `.l`:

```
print("pass: 338")
print("dtc: 0")
```

Sebelum perbaikan: `pass: 332`, `dtc: 6` (`printidentity`, `string.dump`, `getmodules`,
`gettenv`, `base64encode`, `base64decode`) **dan** output dipenuhi blok `_grs_`.
Sesudah: **338 pass, 0 dtc**, output bersih.

`tests/run_all.py`: semua suite lulus, audit tipe 27.350/27.353 (99,99%),
audit pemanggilan fungsi 6.075/6.079 (99,93%), audit keberadaan 33.716/33.716 (100%).

## Tambahan setelah uji env kedua (418 cek)

Skrip uji kedua (service/kelas/enum/global/library) memberi `pass: 418, dtc: 2`.
Enam `dtc` awal sudah diperbaiki:

| Item | Perbaikan |
|---|---|
| `lib_jit` | `jit` disediakan (gaya LuaJIT: `version`, `on`, `status`, …) |
| `lib_io` | `io` asli **berbasis VFS executor** (`open/read/write/lines/close`) — file yang ditulis lewat `io` bisa dibaca `readfile` dan sebaliknya |
| `lib_lfs` | `lfs` berbasis VFS (`dir`, `attributes`, `mkdir`, `rmdir`, `touch`) |
| `cls_Waypoint` | `Waypoint` (kelas lama Roblox yang sudah dihapus) bisa `Instance.new` lagi — daftar `_legacyCreatable` |
| — | `io`/`jit`/`lfs` juga dibuka di `lune_sandbox_runner.luau` (sebelumnya `io` di-*block* di sana, jadi `io` terlihat `nil` di skrip padahal ada di `getgenv()`) |

Dua `dtc` yang **sengaja dibiarkan**: `enum_ScrollBarVisibility` dan `enum_AvatarRigBehavior`.
Keduanya **tidak ada di Roblox** (tidak ada di API-Dump 682 enum, tidak ada di daftar resmi 518 enum),
jadi `Enum.ScrollBarVisibility` memang `nil` di Roblox asli. Env kita tetap kompatibel:
`pcall(function() return Enum.ScrollBarVisibility end)` sukses (mengembalikan `nil`) seperti Roblox.

Suite environment bertambah menjadi **310 cek** (bagian 18: jit/io/lfs/Waypoint/dumpstring/
printidentity/getmodules/gettenv/base64/unprotectgui).

## Keamanan: blok host tetap ON (permintaan user)

Prinsipnya: **`io`/`lfs` milik host tidak boleh sampai ke skrip** (biar file & VPS tidak bisa
dicuri lewat kode rawan seperti `io.open`, `io.popen`, `io.tmpfile`, `require`, `loadfile`,
`dofile`, `package`, `ffi`, `arg`).

Yang dilakukan:

1. `lune_sandbox_runner.luau`: `io = true` **dikembalikan** ke `blockedLookup` (proteksi asli).
2. Pengecualian hanya untuk io/lfs milik engine yang **berbasis VFS** dan ditandai
   `__kenv_sandboxed = true`. Jadi skrip dapat `io`/`lfs` yang berfungsi (open/read/write/lines/
   dir/attributes) tapi **hanya menyentuh VFS executor**, bukan filesystem host.
3. `io.popen`, `io.tmpfile`, `io.input`, `io.output` tetap mengembalikan `nil` ("not supported").
4. `regression_check.py` mendapat cek `PASS sandbox aman (io/lfs host terblok)` yang memastikan:
   `io.open("/etc/passwd")` = `nil`, `readfile("/etc/passwd")` gagal, `loadfile("/etc/passwd")` = `nil`,
   `dofile("/etc/passwd")` gagal, `require("os")` gagal, `package`/`ffi`/`arg` = `nil`,
   `io.popen("id")` = `nil`, **dan** VFS tetap jalan (`io` ↔ `readfile`).

Hasil uji: skrip uji env kedua tetap **418 pass / 2 dtc** (2 dtc itu enum yang memang tidak ada
di Roblox), semua suite tetap lulus.

## PhysicsService: server-only (perilaku Roblox asli)

Di Roblox, `PhysicsService` hanya boleh dipakai di **server**. Dipanggil dari client (dan dari
executor, yang konteksnya client) semuanya melempar error, dan `UnregisterCollisionGroup("Default")`
juga error karena grup `Default` tidak boleh dihapus.

Yang sekarang ditiru engine:

| Method | Hasil di env |
|---|---|
| `UnregisterCollisionGroup` / `RemoveCollisionGroup` | `error: this api can only be used in the srvr` |
| `RegisterCollisionGroup` / `CreateCollisionGroup` | error yang sama |
| `RenameCollisionGroup` | error yang sama |
| `SetPartCollisionGroup` / `CollisionGroupSetCollidable` | error yang sama |
| `IsCollisionGroupRegistered`, `GetCollisionGroupId`, `GetRegisteredCollisionGroups`, `CollisionGroupsAreCollidable` | tetap jalan (read-only) |

Pesan error di-raise tanpa prefix `file:line`, jadi `pcall` mengembalikan string persis
`"this api can only be used in the srvr"` — sama seperti error C++ Roblox, bukan error Lua biasa.
Konsisten juga dengan `RunService:IsServer() == false` / `IsClient() == true` di env ini.

Ditambahkan 3 check baru di `env_full_suite` (310 → **316**): penolakan server-only, penolakan
Register/Rename/SetPart, dan pembacaan grup yang tetap berfungsi.

## Global legacy Roblox yang sebelumnya hilang

Ditemukan waktu menguji file Luraph v15.2 (env tester memprobe banyak global): beberapa global
yang **asli ada di Roblox** belum tersedia di env.

| Global | Perilaku |
|---|---|
| `Wait(t)` | menunggu, `return 0` |
| `Spawn(f, ...)` / `Delay(t, f, ...)` | lewat `task.spawn` / `task.delay`, argumen divalidasi |
| `ElapsedTime()` | detik sejak start |
| `gcinfo()` | angka KB |
| `stats()` / `Stats()` | tabel statistik (MemoryUsageMb, InstanceCount, ...) |
| `ypcall(f, ...)` | alias `pcall` |
| `rconsoleprint`, `rconsoleinfo`, `rconsolewarn`, `rconsoleerr`, `rconsoleclear`, `rconsoledestroy`, `rconsoletitle`, `rconsoleinput`, `rconsoleinputasync` | print/warn/no-op |

Semua dipasang di `_apiRegistry._installExtras` (bukan `local` top-level, supaya batas 200
register Luau tidak jebol). Ditambah 3 check di `env_full_suite` → **316 check**.

## Catatan penting

* Setiap perubahan `bypass.lua`, `dumper.lua`, `dumper2.lua`, `lune_sandbox_runner.luau`,
  `roblox_api_registry.luau`, **dan sekarang `roblox_api_types.luau`** wajib diikuti
  rehash `.engine_integrity.json`, kalau tidak semua run gagal `engine integrity unavailable`.
* `roblox_api_types.luau` **wajib ikut di-upload** ke Wispbyte; tanpa berkas itu engine
  tetap jalan tapi kembali ke perilaku lama (properti `nil`, tanpa tipe).
* Kalau Roblox merilis API baru: ambil `API-Dump.json` terbaru, jalankan
  `tools/build_api_types.py`, rehash, selesai.

---

# Ronde 6 — audit silang penuh: API dump vs docs vs runtime

Semua angka di bawah diambil langsung dari output yang tersimpan di `/tmp/*.out`
(bukan dari ingatan), dijalankan di sandbox `dumper2.lua`.

| Audit | Perintah | Hasil |
|---|---|---|
| `api_coverage_audit` | `python3 tests/api_coverage_audit.py` | **35.031/35.031** anggota aktif (100.00%) |
| `api_typed_audit` | `python3 tests/api_typed_audit.py --batch 60` | **28.486/28.486** anggota bertipe benar (100.00%) |
| `api_func_call_audit` | `python3 tests/api_func_call_audit.py --batch 50` | **6.079/6.079** pemanggilan fungsi bertipe benar (100.00%) |
| `api_runtime_audit` (baru) | `python3 tests/api_runtime_audit.py` | **7.198/7.198** anggota runtime bisa diakses (100.00%) |
| `api_names_audit` (baru) | `python3 tests/api_names_audit.py` | **627/627** nama dari docs resmi (100.00%) |
| `enum_audit` (baru) | `python3 tests/enum_audit.py` | **4.559/4.559** enum & item + `FromName` (100.00%) |
| `instance_new_audit` (baru) | `python3 tests/instance_new_audit.py` | **978/978** kelas sesuai tag dump (100.00%) |

`tools/fetch_api_names.py` menarik seluruh halaman `.md` resmi
(`datatypes/*` 49, `libraries/*` 11, `globals/*`) lalu membandingkan *nama* anggota
dengan yang hidup di env — ini menangkap anggota yang tidak ada di API dump
(mis. `math.phi`, `buffer.readvectorf32x3`, `coroutine.finally`, `debug.dumpcodesize`,
`User`, `InstanceHandle`, `Content`, `ValueCurveKey`).

## Bug nyata yang ditemukan ronde ini

1. **Penamaan C-closure mati diam-diam** — daftar library di `_cclosureLibs` diiterasi
   dengan `hostIpairs`. Begitu ada satu entri `nil` di tengah daftar (mis. `env.bit`),
   semua library sesudahnya **tidak pernah** didaftarkan namanya, sehingga
   `debug.info(UDim2.new, "n")` mengembalikan `nil` padahal Roblox mengembalikan `"new"`.
   Perbaikan: iterasi `hostPairs` (lubang `nil` tidak memutus rantai). Sekarang
   `UDim2.new`, `UDim.new`, `Vector3.new`, `Color3.new`, `Random.new`, `CFrame.new`,
   `Instance.new`, `math.abs`, `string.find` semuanya melaporkan nama yang benar.
2. **`env.Secret` hilang** saat refactor `Content`/`SharedTable` (baris terhapus tanpa
   error) — `Secret.new` jadi `nil`. Sekarang `env.Secret = _Secret`.
3. **`Content.Object`** melempar error untuk objek tanpa instance; sekarang `nil`
   seperti Roblox.
4. **`SecurityCapabilities`** kurang `Add`/`Remove`; **`Secret`** kurang alias
   `addPrefix`/`addSuffix` (docs menulis huruf kecil).
5. **`AudioAnalyzer.WindowSize`** bernilai `1024` (number) padahal tipenya
   `Enum.AudioWindowSize`; sekarang item enum (`Medium` — nilai default Roblox tidak
   didokumentasikan, jadi ini asumsi yang dicatat di sini).
6. **`RenderingTest:RenderdocTriggerCapture`** melempar "lacking permission" padahal dump
   tidak memberi security tag; sekarang no-op (return `null`).
7. **`Instance.new` terlalu ketat** — daftar hardcode memblokir `StarterGear` dan `Tween`
   yang menurut dump **bisa** dibuat, sementara dump-lah sumber kebenaran. Sekarang
   creatability sepenuhnya mengikuti tag `NotCreatable`/`Service`; audit 978/978.
8. **`api_typed_audit` salah membaca tipe enum** — `ValueType` enum ditulis
   `{"Category": "Enum", "Name": "Font"}` (nama enum ada di `Name`, bukan `Category`),
   jadi pemeriksaan enum tidak pernah jalan dan `TextLabel.Font` "diuji" sebagai tipe
   `Font`. Setelah diperbaiki, cakupan bertambah 27.353 → **28.486** anggota.
9. `api_func_call_audit`: tipe balik `Variant` tidak boleh diwajibkan non-nil
   (`TeleportOptions:GetTeleportData()` memang `nil`), dan `RenderingTest` tidak lagi
   menghasilkan `err`.

## Data & audit yang bisa dijalankan tanpa internet

`tests/data/api_dump_slim.json` (0,84 MB: 978 kelas + tag + anggota + 682 enum) dan
`tests/data/api_names.json` (14 KB, hasil `tools/fetch_api_names.py`) dibundel ke repo.
Semua audit otomatis memakai `/tmp/apidump.json` bila ada, kalau tidak jatuh ke berkas
bundel — jadi `tests/run_all.py` sekarang berisi **12 pemeriksaan** (8 lama + 4 baru)
dan semuanya lulus tanpa koneksi.

## Sisa yang masih diketahui (jujur)

* 10 kelas tidak punya contoh instance sehingga anggotanya hanya diverifikasi lewat data,
  bukan runtime: `AppHandle, Capture, VideoCapture, ConfigSnapshot, DataModelDiff,
  EditableImage, EditableMesh, ExecutedRemoteCommand, FeatureMatchingSession,
  FeatureSearchParams` (semua `NotCreatable` dan hanya bisa lahir dari API engine asli).
* Datatype `Collection` (dipakai internal, tanpa konstruktor) belum punya `GetCount`/
  `ForEach`/`Destroy`; audit nama menandainya `SKIP`.
* Metode `Vector3:Dot` dibuat on-the-fly sehingga `debug.info(..., "n")` mengembalikan
  `nil` (Roblox: `"Dot"`). Kosmetik, belum diperbaiki.
* `_G[name]` di dalam guest bukan tabel environment (sama seperti Roblox: `_G` adalah
  tabel bersama), jadi probe lewat `_G` tidak bisa dipakai menilai kelengkapan env.

---

# Ronde 7 — enum disamakan total dengan dump + check-set anti-env 119 KB

## Enum: API dump jadi sumber tunggal

Sebelumnya `Enum` adalah **gabungan** tabel bawaan `bypass.lua` (lebih tua) dengan
`roblox_api_types.luau`, sehingga item yang sudah dihapus Roblox tetap hidup —
contoh nyata: `Enum.ModerationResultLabel` punya **16** item padahal Roblox sekarang
hanya **7** (nama lama `ChildExploitation`, `SuicideSelfInjuryAndHarmfulBehavior`, dst.
sudah tidak ada), dan `Enum.ScreenInsets` punya `CoreUISafeArea` yang juga sudah dihapus.

Perbaikan:
1. Blok `enums` di `roblox_api_types.luau` ditulis ulang langsung dari `API-Dump.json`.
   Dicek: hasilnya **identik** dengan isi sebelumnya (682 enum / 3.877 item) — jadi
   sumber "item hantu" bukan berkas tipe, melainkan tabel enum bawaan `bypass.lua`.
2. Di `dumper2.lua`, penggabungan diganti: kalau dump mengenal sebuah enum, isinya
   **diganti** dengan data dump (bukan ditambah), jadi item usang dari registry lama
   hilang.
3. Alias `CoreUISafeArea` dihapus. Ternyata penghapusan ini memperlihatkan bug laten:
   `ScreenGui.ScreenInsets` default-nya memakai alias itu (`_Enum.ScreenInsets.CoreUISafeArea`),
   sehingga engine mati dengan `attempt to call a nil value`. Default diperbaiki ke
   `Enum.ScreenInsets.DeviceSafeInsets` (nilai Roblox asli).

Hasil: `tests/enum_audit.py` → **4.559/4.559** (682 enum + 3.877 item, termasuk
`FromName`/`FromValue`), `run_all.py` tetap **12/12**.

## Check-set anti-env v5 (dibuat generator)

`tools/build_antienv.py` membangun `anti_env/anti_env_v5.lua`:

    python3 tools/build_antienv.py          # 119,7 KB, satu baris

Isi (semua dijalankan di dalam sandbox, gagal → `error("dtc")`, lolos → `print("pass")`):

| Bagian | Jumlah | Yang diuji |
|---|---|---|
| enum | 3.877 item × 5 asersi | `Enum.X` ada, jumlah `GetEnumItems()` sama, `Value` sama dengan dump, `tostring` = `Enum.X.Item`, `FromName`/`FromValue` bolak-balik |
| kelas creatable | 374 kelas × 9 asersi | `Instance.new` jalan, `ClassName`, `Name`, `tostring`, `Archivable`, tanpa anak, `IsDescendantOf(game)` false, `Destroy` melepas `Parent`, dan seluruh rantai `IsA` superclass (20,2 KB tabel ancestor) |
| service | 50 service | `game:GetService(x)` ada, `ClassName` benar, `Parent == game` |
| metadata nama | 262 fungsi | `debug.info(f, "n")` sama dengan nama anggota (konstruktor datatype + fungsi library) |
| perilaku terkurasi | 40 cek | tostring angka/Vector3/CFrame, FuzzyEq, `Ray.Unit` bertipe Ray, default TextLabel/TextButton/BillboardGui/Camera, `Part:GetMass`, `typeof` vector/buffer/EnumItem, `SharedTable`, `Content`, `InstanceHandle`, `SecurityCapabilities`, creatability `Workspace`/`BasePart` vs `Tween`/`StarterGear` |

Total ±22.300 asersi dalam **satu baris** (119,7 KB / 122.591 byte), tanpa komentar,
tanpa escape `\NNN`, tanpa kata `kenV1`. Output bersih: `print("pass")`.

Catatan jujur: satu-satunya nama yang tidak bisa dipastikan adalah
`debug.info(BrickColor.new, "n")`. Docs Roblox memuat **keduanya** (`new` dan `New`,
yang lama), engine ini mengembalikan `"New"`, jadi pemeriksaannya dibuat
case-insensitive khusus `BrickColor` alih-alih menebak.

---

# Ronde 8 — env diperluas: +57 KB perilaku nyata (bukan nama saja)

Anti-env v5 (119 KB) ternyata bukan yang diminta; yang diminta adalah **env-nya** yang
digemukkan. Maka ronde ini menambah **57,1 KB kode perilaku** ke `dumper2.lua`
(1.362 baris), bukan berkas pemeriksaan.

| Pack | Ukuran | Isi |
|---|---|---|
| **Pack A** — perilaku instance | 25,1 KB / 639 baris | tabel `_apiRegistry._classExtras` yang dipanggil dari `_createInstance` |
| **Pack B** — perilaku service | 32,0 KB / 723 baris | `_apiRegistry._serviceExtras`, termasuk override factory service lazy |

## Yang sekarang benar-benar berperilaku

**Pohon & instance**: `FindFirstChildOfClass`, `FindFirstChildWhichIsA`, `FindFirstAncestor`,
`FindFirstAncestorOfClass`, `FindFirstAncestorWhichIsA`, `FindLastChild`, `IsAncestorOf`,
`GetDescendants`, `GetDebugId`, `WaitForChild`, `Remove` (aman untuk instance tanpa parent).

**BasePart**: `GetRootPart`, `GetJoints`/`GetConnectedParts` (benar-benar menelusuri
`Part0`/`Part1` pada seluruh instance, jadi WeldConstraint/Motor6D ikut terdeteksi),
`GetTouchingParts` (uji jarak AABB), `GetClosestPointOnSurface` (proyeksi ke permukaan kotak),
`GetVelocityAtPosition`, `SetNetworkOwner`/`GetNetworkOwner`/`GetNetworkOwnershipAuto`/
`CanSetNetworkOwnership`, `GetMass` (volume × densitas).

**Model**: `GetExtentsSize` (gabungan bound semua part), `GetBoundingBox`, `GetPivot`,
`SetPrimaryPartCFrame`, `GetPrimaryPartCFrame`, `GetModelCFrame`, `MoveTo`, `ScaleTo`.

**Humanoid**: `TakeDamage` (mengurangi `Health`, memicu `HealthChanged`/`Died`, clamp 0),
`GetState`/`ChangeState`/`GetStateEnabled`/`SetStateEnabled`, `MoveTo`, `LoadAnimation`
(mengembalikan `AnimationTrack` sungguhan), `GetPlayingAnimationTracks`, `EquipTool`/
`UnequipTools`, `ApplyDescription`/`GetAppliedDescription`, `AddAccessory`/`RemoveAccessory`/
`GetAccessories`.

**AnimationTrack**: `Play`/`Stop`/`Pause`/`Resume`/`AdjustSpeed`/`AdjustWeight`,
`GetMarkerReachedSignal`, `GetTimeOfKeyframe`.

**Sound**: `Play`/`Stop`/`Pause`/`Resume` beserta `IsPlaying`/`IsPaused`/`TimePosition`.

**Camera**: `ScreenPointToRay`/`ViewportPointToRay` (proyeksi viewport → ray nyata),
`WorldToScreenPoint`/`WorldToViewportPoint` (proyeksi balik + flag on-screen),
`GetRenderCFrame`, `ZoomToExtents`, `GetPartsObscuringTarget`.

**GUI**: `GetGuiObjectsAtPosition` (menelusuri subtree, uji AABB), `TweenPosition`/
`TweenSize`/`TweenSizeAndPosition`, `TextBox:CaptureFocus`/`ReleaseFocus`/`IsFocused`.

**Workspace**: `GetPartBoundsInBox`, `GetPartBoundsInRadius`, `GetPartsInPart`,
`Blockcast`/`Spherecast`, `BulkMoveTo`, `GetNumAwakeParts`.

**Service**: DataStore in-memory penuh (`GetAsync`/`SetAsync`/`UpdateAsync`/`IncrementAsync`/
`RemoveAsync`/`GetSortedAsync` + `DataStorePages`/`ListKeysAsync`/`GetGlobalDataStore`/
`GetOrderedDataStore`), MemoryStore (`Queue`/`HashMap`/`SortedMap` dengan Add/Read/Remove/
GetRange), `TextService:FilterStringAsync` → `TextFilterResult`, `GetTextSize`,
`GetTextBoundsAsync`, CollectionService (tag + `GetInstanceAddedSignal`), ContentProvider
(`PreloadAsync` memanggil callback per item), RunService (`BindToRenderStep`,
`IsStudio`), UserInputService (`GetMouseLocation`, `IsKeyDown`, `GetKeysPressed`),
MarketplaceService (`GetProductInfo`), BadgeService, GuiService, TeleportService,
LocalizationService, MessagingService (`SubscribeAsync` → `RBXScriptConnection`),
AssetService (`CreateEditableImage`), PathfindingService (`CreatePath` + `ComputeAsync`
+ `GetWaypoints`), Debris.

Service yang baru dibuat saat pertama dipanggil (`_lazyServiceFactories`) ikut mendapat
metode tambahan lewat pembungkus factory, jadi tidak ada lagi `nil` karena "service belum ada".

## Verifikasi

`tests/env_behavior_suite.lua` (baru, **104 check**) menguji perilaku, bukan keberadaan —
mis. `hum:TakeDamage(25)` → `Health == 75`, `Died` benar-benar menyala, DataStore
menyimpan nilai, `GetSortedAsync` mengembalikan 2 item terurut, weld menautkan
`GetJoints`, `WorldToViewportPoint` mengembalikan pasangan (Vector3, boolean).

`tests/run_all.py` sekarang **13 pemeriksaan**, semuanya lulus:
env_full 316 · datatype_math 158 · physics · antienv 17 · **behavior 104** ·
regression · typed 28.486/28.486 · func_call 6.079/6.079 · coverage 35.031/35.031 ·
runtime 7.198/7.198 · names 627/627 · enum 4.559/4.559 · instance_new 978/978.

Anti-env v5 (119,7 KB) tetap lulus `print("pass")` setelah perubahan ini.

## Catatan jujur

* Tiga override saya sempat merusak perilaku lama dan sudah dicabut: `Tween`
  (interpolasi per frame milik engine), `Instance:GetAttributeChangedSignal`
  (versi engine terhubung ke atribut asli), `Sound.IsLoaded` (ternyata properti boolean,
  bukan method).
* `Instance:Remove()` di engine kini memakai `pcall` supaya tidak error saat
  instance tidak punya parent (368 kegagalan audit fungsi sebelumnya berasal dari sini).
* Banyak fungsi tetap bersifat tiruan (bukan simulasi fisik penuh): raycast tidak
  memotong geometri sebenarnya, `GetTouchingParts` memakai pendekatan jarak,
  DataStore hanya in-memory (tidak persisten antar-run), `HttpService:GetAsync`
  tetap tidak melakukan jaringan.

---

# Ronde 9 — check-set "rare service + dunia" milik user: lulus

Script deteksi yang dikirim user (`tests/rare_env_suite.lua`) sebelumnya
**`detected` 5 masalah**; sekarang `print("pass")`.

| Pemeriksaan script | Sebelum | Sesudah |
|---|---|---|
| `#game:GetChildren() >= 100` | 184 ✔ | **194** |
| ≥8 dari 16 service "langka" ada | 6 ✘ | **16/16** |
| `#workspace:GetDescendants() >= 300` | 12 ✘ | **446** |
| kelas berbeda di workspace ≥ 12 | 7 ✘ | **31** |
| `PlaceId/GameId/PlaceVersion` | ✔ | ✔ |
| `CurrentCamera` + `ViewportSize >= 200` | ✔ | ✔ |
| `TouchEnabled/KeyboardEnabled/GamepadEnabled` | ✔ | ✔ |
| `PlayerScripts.PlayerModule` + ≥20 descendant | 0 ✘ | **29** |
| `PlayerGui` berisi anak | ✔ | ✔ |
| `Character.Parent == workspace`, `GetPlayerFromCharacter`, `Humanoid.Health > 0` | ✔ | ✔ (24 anak, 37 descendant) |

## Yang ditambahkan ke engine

1. **11 service baru** yang memang ada di API dump sebagai `Service` tapi belum
   dijadikan anak `game`: `RuntimeContentService`, `SlimReplicationService`,
   `HarmonyService`, `IXPService`, `FacialAgeEstimationService`,
   `VideoScreenCaptureService`, `AppLifecycleObserverService`, `HeatmapService`,
   `LinkingService`, `ModerationService`, `MemStorageService`.
2. **Dunia contoh di workspace** (446 descendant, 31 kelas): Baseplate, SpawnLocation,
   Terrain, Folder `Map` (8 Building berisi Floor/Wall/WedgePart/TrussPart/MeshPart +
   PointLight + SurfaceGui/TextLabel), Folder `Props` (120 part dengan Decal/Texture/
   Sound/Attachment), Folder `Effects` (ParticleEmitter, Smoke, Sparkles, Fire, Beam,
   Trail), Folder `NPCs` (8 Model dengan Humanoid + Animator + BillboardGui), dan
   Folder `WorldState` (NumberValue/StringValue/BoolValue/Configuration).
3. **Rig R15 lengkap** pada karakter pemain: 13 part tubuh (`LowerTorso`, 2×UpperArm/
   LowerArm/Hand, 2×UpperLeg/LowerLeg/Foot) + `Animate` (LocalScript dengan 8 StringValue)
   + `Health` NumberValue + `BodyColors` + `Shirt` + `Pants` + `ShirtGraphic` + `HealthGui`
   → 24 anak, 37 descendant.
4. **`PlayerScripts` → `PlayerModule`** (CameraModule 12 modul, ControlModule 8 modul,
   Common 4 modul, MainModule) = 29 descendant; versi `StarterPlayer.StarterPlayerScripts`
   juga dibuat (17 descendant) seperti di klien Roblox.
5. **Lighting** kini punya 7 anak: Sky, Atmosphere, Bloom, ColorCorrection, SunRays,
   DepthOfField, Clouds.
6. **StarterGui** berisi ScreenGui → Frame → TextLabel (seperti layar bawaan).

## Verifikasi

`tests/run_all.py` sekarang **14 pemeriksaan**, semuanya lulus:
env_full 316 · datatype_math 158 · physics · antienv 17 · behavior 104 ·
**rare_env (script user) pass** · regression · typed 28.486/28.486 · func_call 6.079/6.079 ·
coverage 35.031/35.031 · runtime 7.198/7.198 · names 627/627 · enum 4.559/4.559 ·
instance_new 978/978.

## Catatan jujur

* Service-count 194 sedikit di atas klien Roblox biasa (biasanya ~130–160), karena
  engine ini mendaftarkan banyak service agar `GetService` tidak pernah `nil`.
  Kalau nanti ada detektor yang memeriksa **batas atas** jumlah service, angka ini
  perlu diturunkan.
* Dunia contoh ini statis: part tidak berinteraksi fisik, NPC tidak beranimasi,
  dan `Terrain` tidak punya voxel/wilayah air sebenarnya.
* `game.JobId` diisi GUID; di klien Roblox asli nilainya string kosong — belum diubah
  karena beberapa script justru memakai JobId sebagai kunci.
