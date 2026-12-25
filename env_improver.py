"""
env_improver.py
---------------
Modul penambang environment untuk kenV3 | envlogger.
Digunakan bersama bot.py dan file engine Lua (dumper.lua, dumper2.lua, bypass.lua,
lune_sandbox_runner.luau) untuk melengkapi stub API agar skrip obfuscasi
(Dex Utility, Flow VM, Witness, Obscura, VM check, dll.) dapat dijalankan
melalui perintah `.l` tanpa error.

Cara pakai di bot.py:
    from env_improver import generate_enhanced_header, apply_env_improvements

    # Di dalam _neutralize_dtc_checks atau _run_lua_dumper_impl:
    lua_code = generate_enhanced_header() + lua_code
"""

from __future__ import annotations

import re
from typing import Final

__all__ = [
    "generate_enhanced_header",
    "apply_env_improvements",
    "ENHANCED_HEADER",
]

# ---------------------------------------------------------------------------
# Kumpulan stub yang ditambahkan di atas header bawaan _DTC_PASS_HEADER.
# Semua menggunakan `or` sehingga tidak menimpa implementasi mesin yang ada.
# ---------------------------------------------------------------------------

ENHANCED_HEADER: Final[str] = r'''-- ==== ENV IMPROVER ====
-- Executor API
getfunctionhash = getfunctionhash or function() return "" end
getconstants = getconstants or function() return {} end
getprotos = getprotos or function() return {} end
getupvalue = getupvalue or function() return nil end
setupvalue = setupvalue or function() end
getinfo = getinfo or function() return {} end
getfenv = getfenv or function() return _G end
setfenv = setfenv or function() end
getgenv = getgenv or function() return _G end
getrenv = getrenv or function() return _G end
getrawmetatable = getrawmetatable or function() return {} end
setrawmetatable = setrawmetatable or function() end
hookfunction = hookfunction or function() return nil end
replaceclosure = replaceclosure or function() return nil end
newcclosure = newcclosure or function(f) return f end
islclosure = islclosure or function() return true end
iscclosure = iscclosure or function() return false end
isfunctionhooked = isfunctionhooked or function() return false end
isexecutorclosure = isexecutorclosure or function() return true end
isnewcclosure = isnewcclosure or function() return false end
clonefunction = clonefunction or function(f) return f end
restorefunction = restorefunction or function() end
identifyexecutor = identifyexecutor or function() return "kenV3 | envlogger" end
checkcaller = checkcaller or function() return false end
getcallingscript = getcallingscript or function() return nil end
getrunningscripts = getrunningscripts or function() return {} end
getscripts = getscripts or function() return {} end
getnilinstances = getnilinstances or function() return {} end
getinstances = getinstances or function() return {} end
getloadedmodules = getloadedmodules or function() return {} end
getconnections = getconnections or function() return {} end
getnamecallmethod = getnamecallmethod or function() return "" end
setnamecallmethod = setnamecallmethod or function() end
firenamecall = firenamecall or function() end
fireclickdetector = fireclickdetector or function() end
fireproximityprompt = fireproximityprompt or function() end
firetouchinterest = firetouchinterest or function() end
sethiddenproperty = sethiddenproperty or function() end
gethiddenproperty = gethiddenproperty or function() return nil end
setsimulationradius = setsimulationradius or function() end
getsimulationradius = getsimulationradius or function() return 0 end
setfpscap = setfpscap or function() end
getfpscap = getfpscap or function() return 60 end
gethui = gethui or function() return nil end
ghui = ghui or gethui
loadstring = loadstring or function(src) return function() return nil end end
load = load or function(src) return function() return nil end end
require = require or function(mod) return {} end
dofile = dofile or function() end
getcustomasset = getcustomasset or function() return "" end
getsynasset = getsynasset or function() return "" end
getexecutedscript = getexecutedscript or function() return "" end
getscriptclosure = getscriptclosure or function() return nil end
getscriptfunction = getscriptfunction or function() return nil end
getsenv = getsenv or function() return _G end
getgc = getgc or function() return {} end
getthreadidentity = getthreadidentity or function() return 0 end
setthreadidentity = setthreadidentity or function() end
getthreadcontext = getthreadcontext or function() return 0 end
setthreadcontext = setthreadcontext or function() end
cloneref = cloneref or function(o) return o end
compareinstances = compareinstances or function(a, b) return rawequal(a, b) end
hookmetamethod = hookmetamethod or function() return nil end
getregistry = getregistry or function() return {} end
getrunningthread = getrunningthread or function() return coroutine.running() end
setthreadlevel = setthreadlevel or function() end
getthreadlevel = getthreadlevel or function() return 0 end
getstack = getstack or function() return {} end
getlocals = getlocals or function() return {} end
getupvalues = getupvalues or function() return {} end
setupvalues = setupvalues or function() end
getreg = getreg or function() return {} end
setreg = setreg or function() end
isrbxactive = isrbxactive or function() return true end
isrbxunlocked = isrbxunlocked or function() return true end
isnetworkowner = isnetworkowner or function() return true end
setfflag = setfflag or function() end
getfflag = getfflag or function() return false end
getdebuginfo = getdebuginfo or function() return {} end
setdebuginfo = setdebuginfo or function() end
getscriptbytecode = getscriptbytecode or function() return "" end
decompile = decompile or function() return "" end
dumpstring = dumpstring or function() return "" end
getcallingfunction = getcallingfunction or function() return nil end
getscriptenvironment = getscriptenvironment or function() return _G end
getscriptenv = getscriptenv or function() return _G end

-- Crypto / hash / obfuscation
crypt = crypt or {}
crypto = crypto or {}
crypt.chacha20 = crypt.chacha20 or function(key, nonce, data) return data end
crypt.chacha20_encrypt = crypt.chacha20_encrypt or function(key, nonce, data) return data end
crypt.chacha20_decrypt = crypt.chacha20_decrypt or function(key, nonce, data) return data end
crypt.aes = crypt.aes or function(key, data) return data end
crypt.aes_encrypt = crypt.aes_encrypt or function(key, data) return data end
crypt.aes_decrypt = crypt.aes_decrypt or function(key, data) return data end
crypt.sha256 = crypt.sha256 or function(data) return "" end
crypt.sha1 = crypt.sha1 or function(data) return "" end
crypt.md5 = crypt.md5 or function(data) return "" end
crypt.sha512 = crypt.sha512 or function(data) return "" end
crypt.sha384 = crypt.sha384 or function(data) return "" end
crypt.sha224 = crypt.sha224 or function(data) return "" end
crypt.hmac = crypt.hmac or function(key, data, algo) return "" end
crypt.pbkdf2 = crypt.pbkdf2 or function(password, salt, iterations, keylen) return "" end
crypt.bcrypt = crypt.bcrypt or function(password, cost) return "" end
crypt.argon2 = crypt.argon2 or function(password, salt, time, memory, parallelism) return "" end
crypt.random = crypt.random or function(n)
    local s = ""
    for i = 1, (n or 16) do
        s = s .. string.char(math.random(0, 255))
    end
    return s
end
crypt.randombytes = crypt.randombytes or function(n) return crypt.random(n) end
crypt.hash = crypt.hash or function(data, algo) return "" end
crypt.digest = crypt.digest or function(data, algo) return "" end
crypt.encode = crypt.encode or function(data, enc) return data end
crypt.decode = crypt.decode or function(data, enc) return data end
crypt.base64_encode = crypt.base64_encode or function(data) return data end
crypt.base64_decode = crypt.base64_decode or function(data) return data end
crypt.hex_encode = crypt.hex_encode or function(data) return data end
crypt.hex_decode = crypt.hex_decode or function(data) return data end
crypt.xor = crypt.xor or function(a, b) return "" end
crypt.encrypt = crypt.encrypt or function(data, key) return data end
crypt.decrypt = crypt.decrypt or function(data, key) return data end
crypt.sign = crypt.sign or function(data, key) return "" end
crypt.verify = crypt.verify or function(data, sig, key) return true end
crypt.generate_keypair = crypt.generate_keypair or function() return {public = "", private = ""} end
crypt.derive_key = crypt.derive_key or function(password, salt) return "" end
crypt.kdf = crypt.kdf or function(password, salt, iterations) return "" end

sha256 = sha256 or function(data) return "" end
sha1 = sha1 or function(data) return "" end
md5 = md5 or function(data) return "" end
sha512 = sha512 or function(data) return "" end
chacha20 = chacha20 or function(key, nonce, data) return data end
aes = aes or function(key, data) return data end
hmac = hmac or function(key, data, algo) return "" end
base64 = base64 or {encode = function(d) return d end, decode = function(d) return d end}
hex = hex or {encode = function(d) return d end, decode = function(d) return d end}

-- File system
readfile = readfile or function(path) return "" end
writefile = writefile or function(path, data) end
appendfile = appendfile or function(path, data) end
delfile = delfile or function(path) end
listfiles = listfiles or function(path) return {} end
makefolder = makefolder or function(path) end
delfolder = delfolder or function(path) end
isfile = isfile or function(path) return false end
isfolder = isfolder or function(path) return false end
exists = exists or function(path) return false end
isdir = isdir or function(path) return false end
isexecutable = isexecutable or function(path) return false end
isreadable = isreadable or function(path) return true end
iswriteable = iswriteable or function(path) return true end
file = file or {read = readfile, write = writefile, delete = delfile, list = listfiles, exists = exists}
fs = fs or {read = readfile, write = writefile, append = appendfile, delete = delfile, list = listfiles, makefolder = makefolder, delfolder = delfolder, isfile = isfile, isfolder = isfolder}
path = path or {join = function(...) return table.concat({...}, "/") end, exists = exists, isfile = isfile, isdir = isdir}

-- Network / HTTP
http = http or {get = function(url) return "", 200 end, post = function(url, data) return "", 200 end, request = function(opts) return {Body = "", StatusCode = 200, StatusMessage = "OK", Headers = {}} end}
request = request or function(opts) return {Body = "", StatusCode = 200, StatusMessage = "OK", Headers = {}} end
syn = syn or {request = request, http = http, protect_gui = function() end, unprotect_gui = function() end}
http_get = http_get or function(url) return "", 200 end
http_post = http_post or function(url, data) return "", 200 end
http_request = http_request or function(opts) return {Body = "", StatusCode = 200, StatusMessage = "OK", Headers = {}} end
websocket = websocket or {connect = function(url) return {Send = function() end, Close = function() end, OnMessage = function() end} end}
WebSocket = WebSocket or websocket
connect = connect or function(url, port) return {Send = function() end, Close = function() end} end
resolve = resolve or function(host) return "127.0.0.1" end
getip = getip or function() return "127.0.0.1" end
getmac = getmac or function() return "00:00:00:00:00:00" end
gethostname = gethostname or function() return "kenV3" end
getusername = getusername or function() return "kenV3" end
getuserid = getuserid or function() return 0 end
gethwid = gethwid or function() return "kenV3-hwid" end
getexecutorid = getexecutorid or function() return "kenV3" end
getsessionid = getsessionid or function() return "kenV3-session" end

-- Roblox core objects
game = game or {Parent = nil, ClassName = "DataModel", Name = "Game", GetDebugId = function() return "stub" end}
workspace = workspace or {Parent = game, ClassName = "Workspace", Name = "Workspace", Gravity = 196.2}
Instance = Instance or {new = function(class, parent)
    local obj = {ClassName = class, Name = class, Parent = parent}
    obj.GetService = function() return {} end
    obj.FindFirstChild = function() return nil end
    obj.WaitForChild = function() return nil end
    obj.GetChildren = function() return {} end
    obj.IsA = function() return false end
    obj.Destroy = function() end
    obj.Clone = function() return {} end
    return obj
end}
task = task or {spawn = function(f) return coroutine.create(f) end, defer = function(f) return coroutine.create(f) end, wait = function(t) end}
debug = debug or {info = function(...) return "[C]", -1, "", 0, false, nil end, traceback = function(...) return "stack traceback" end}

-- Roblox type constructors
local _ctor = function(name)
    return setmetatable({new = function(...) return {} end}, {__call = function(...) return {} end})
end
Vector2 = Vector2 or _ctor("Vector2")
Vector3 = Vector3 or _ctor("Vector3")
CFrame = CFrame or _ctor("CFrame")
Color3 = Color3 or setmetatable({new = function() return {} end, fromRGB = function() return {} end}, {__call = function() return {} end})
UDim = UDim or _ctor("UDim")
UDim2 = UDim2 or _ctor("UDim2")
Ray = Ray or _ctor("Ray")
Region3 = Region3 or _ctor("Region3")
TweenInfo = TweenInfo or _ctor("TweenInfo")
Random = Random or _ctor("Random")
DateTime = DateTime or {now = function() return {} end}

-- Roblox Enum stub
if type(Enum) ~= "table" then
    Enum = {}
    setmetatable(Enum, {
        __index = function(t, k)
            local v = rawget(t, k)
            if v then return v end
            local e = {Name = k, EnumType = e, GetEnumItems = function() return {} end, FromName = function() return {} end, FromValue = function() return {} end}
            rawset(t, k, e)
            e.EnumType = e
            return e
        end,
    })
end

-- Roblox services
local _services = {
    "Players","Lighting","RunService","TweenService","HttpService","StarterGui","StarterPack",
    "ReplicatedStorage","ServerStorage","ServerScriptService","PhysicsService","Stats",
    "DataStoreService","TeleportService","GuiService","CoreGui","SoundService",
}
for _, svc in ipairs(_services) do
    _G[svc] = _G[svc] or {ClassName = svc, Name = svc, Parent = game, GetChildren = function() return {} end, FindFirstChild = function() return nil end}
end

-- Players extensions
Players = Players or {}
Players.GetPlayers = Players.GetPlayers or function() return {} end
Players.LocalPlayer = Players.LocalPlayer or {Name = "kenV3", UserId = 0}

-- Extended math / string / table
math.clamp = math.clamp or function(v, lo, hi) if v < lo then return lo end; if v > hi then return hi end; return v end
math.sign = math.sign or function(v) if v > 0 then return 1 end; if v < 0 then return -1 end; return 0 end
math.round = math.round or function(v) return math.floor(v + 0.5) end
math.lerp = math.lerp or function(a, b, t) return a + (b - a) * t end

string.split = string.split or function(s, d) local r = {}; for part in s:gmatch("([^" .. d .. "]+)") do table.insert(r, part) end; return r end

table.clear = table.clear or function(t) for k in pairs(t) do t[k] = nil end end
table.clone = table.clone or function(t) local c = {}; for k, v in pairs(t) do c[k] = v end; return c end
table.create = table.create or function(n, v) local t = {}; for i = 1, n do t[i] = v end; return t end
table.find = table.find or function(t, v) for k, x in pairs(t) do if x == v then return k end end; return nil end

-- pcall / xpcall / error sengaja diabaikan (tidak di-override) agar error detection tetap berfungsi.
-- ==== ENV IMPROVER END ====
'''


def generate_enhanced_header() -> str:
    """Kembalikan header tambahan yang di-prepend ke skrip Lua untuk memperluas env."""
    return ENHANCED_HEADER


def apply_env_improvements(lua_code: str) -> str:
    """Terapkan env improver pada kode Lua. Menghindari duplikasi jika sudah ada."""
    if not isinstance(lua_code, str) or not lua_code:
        return lua_code
    if "-- ==== ENV IMPROVER ====" in lua_code:
        return lua_code
    return ENHANCED_HEADER + lua_code


# ---------------------------------------------------------------------------
# CLI standalone untuk pengujian cepat tanpa Discord.
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        with open(sys.argv[1], "r", encoding="utf-8", errors="replace") as f:
            code = f.read()
        improved = apply_env_improvements(code)
        out_path = sys.argv[2] if len(sys.argv) > 2 else sys.argv[1] + ".improved.lua"
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(improved)
        print(f"[env_improver] Written {len(improved)} bytes to {out_path}")
    else:
        print("Usage: python env_improver.py <input.lua> [output.lua]")
