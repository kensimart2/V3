import sys
import os

_DEPS_PATH = os.environ.get("KENV1_DEPS_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "deps")
if os.path.isdir(_DEPS_PATH):
    if _DEPS_PATH not in sys.path:
        sys.path.insert(0, _DEPS_PATH)
    cur_pp = os.environ.get("PYTHONPATH", "")
    if _DEPS_PATH not in cur_pp:
        os.environ["PYTHONPATH"] = f"{_DEPS_PATH}:{cur_pp}" if cur_pp else _DEPS_PATH

import discord
import re
import ipaddress
import signal
import socket
import sys
import asyncio
import base64 as _b64mod
import struct
import tempfile
import threading
import time
import subprocess
import shutil
import contextlib
import hashlib
import traceback
import functools
import json
import zipfile
import aiohttp
import datetime
from discord.ext import commands
from source_guard import verify_engine_files
import renamer
from io import BytesIO
from urllib.parse import urlparse
try:
    from lua_dialect_fix import fix_luau_dialect as _fix_luau_dialect
except Exception:  # pragma: no cover - helper is optional at import time
    _fix_luau_dialect = None

def _load_local_env_fallback() -> None:
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    try:
        with open(env_path, encoding="utf-8") as _f:
            lines = _f.read().splitlines()
    except OSError:
        return
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if not os.environ.get(key):
            os.environ[key] = value


_load_local_env_fallback()
TOKEN = os.environ.get("DISCORD_TOKEN", "").strip()
if TOKEN.startswith("Bot "):
    TOKEN = TOKEN[4:].strip()
PREFIX = "."
_DEOBF_API_URL = os.environ.get("DEOBF_API_URL", "").strip()
_DEOBF_API_KEY = os.environ.get("DEOBF_API_KEY", "").strip()

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix=PREFIX, intents=intents, help_command=None)

BOT_START_TIME = time.time()

_ANIM_COLORS: list[int] = [
    0x0d0d0d,
    0x1a0000,
    0x3d0000,
    0x700000,
    0xa80000,
    0xcc0000,
    0xff1800,
    0xcc0000,
    0xa80000,
    0x700000,
    0x3d0000,
    0x1a0000,
    0x0d0d0d,
    0x1c1c1c,
    0x333333,
    0x4a4a4a,
    0x333333,
    0x1c1c1c,
]
_ANIM_INTERVAL = 1.3
_anim_global_step = 0


async def _animate_embed(msg: discord.Message, embed: discord.Embed) -> None:
    global _anim_global_step
    step = _anim_global_step
    _anim_global_step = (_anim_global_step + 5) % len(_ANIM_COLORS)
    # 6 langkah saja: cukup untuk efek warna, tapi tidak membanjiri rate limit edit.
    for _ in range(6):
        await asyncio.sleep(_ANIM_INTERVAL)
        try:
            embed.colour = discord.Colour(_ANIM_COLORS[step % len(_ANIM_COLORS)])
            await msg.edit(embed=embed)
            step += 1
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            break
        except Exception:
            await asyncio.sleep(5)


# Error jaringan yang sering muncul setelah sandbox bangun: soket keep-alive
# di pool aiohttp sudah mati, jadi kiriman pertama ditolak "connection reset".
_NET_ERRORS = (aiohttp.ClientError, asyncio.TimeoutError, ConnectionError, OSError)


def _rewind_attachments(kwargs) -> None:
    """Kembalikan posisi file ke awal supaya percobaan ulang tidak mengirim file kosong."""
    files = []
    if kwargs.get("file") is not None:
        files.append(kwargs["file"])
    files.extend(kwargs.get("attachments") or [])
    for item in files:
        fp = getattr(item, "fp", None)
        if fp is not None and hasattr(fp, "seek"):
            try:
                fp.seek(0)
            except Exception:
                pass


async def _retry_call(label, factory, attempts=3, base_delay=1.0):
    """Jalankan operasi Discord, ulangi kalau gagal karena jaringan."""
    last = None
    for i in range(attempts):
        try:
            return await factory()
        except _NET_ERRORS as exc:
            last = exc
            print(
                f"[kenV3 | envlogger] {label} gagal (percobaan {i + 1}/{attempts}): {exc!r}",
                flush=True,
            )
            if i + 1 < attempts:
                await asyncio.sleep(base_delay * (2 ** i))
    raise last


async def _edit_with_file(progress_msg, embed, data: bytes, filename: str, fallback_message=None):
    """Edit pesan progres dengan lampiran; file dibuat ulang tiap percobaan."""
    try:
        return await _retry_call(
            "edit hasil",
            lambda: progress_msg.edit(
                embed=embed, attachments=[discord.File(BytesIO(data), filename=filename)]
            ),
        )
    except Exception as exc:
        print(f"[kenV3 | envlogger] edit hasil gagal total: {exc!r}", flush=True)
        if fallback_message is None:
            raise
        return await _retry_call(
            "kirim hasil",
            lambda: _reply_or_send(
                fallback_message,
                embed=embed,
                file=discord.File(BytesIO(data), filename=filename),
            ),
            attempts=2,
        )


async def _reply_or_send(message, *args, **kwargs):
    """Balas pesan; kalau reply gagal (pesan dihapus, izin kurang, error 160002/50013),
    kirim biasa ke channel. Dipakai supaya bot tidak diam saja saat reply ditolak."""
    channel = getattr(message, "channel", None)
    try:
        return await _retry_call("reply", lambda: message.reply(*args, **kwargs), attempts=3)
    except (discord.NotFound, discord.Forbidden, discord.HTTPException) as exc:
        code = getattr(exc, "code", None)
        print(
            f"[kenV3 | envlogger] reply gagal (kode {code}), fallback ke channel.send",
            flush=True,
        )
        if channel is None:
            raise
    except _NET_ERRORS as exc:
        print(f"[kenV3 | envlogger] reply gagal karena jaringan: {exc!r}", flush=True)
        if channel is None:
            raise
    _rewind_attachments(kwargs)
    return await _retry_call("channel.send", lambda: channel.send(*args, **kwargs), attempts=2)


async def _reply_anim(
    message: discord.Message, embed: discord.Embed, **kwargs
) -> discord.Message:
    embed.colour = discord.Colour(_ANIM_COLORS[0])
    msg = await _reply_or_send(message, embed=embed, **kwargs)
    asyncio.ensure_future(_animate_embed(msg, embed))
    return msg


async def _send_anim(dest, embed: discord.Embed, **kwargs) -> discord.Message:
    embed.colour = discord.Colour(_ANIM_COLORS[0])
    msg = await _retry_call("kirim embed", lambda: dest.send(embed=embed, **kwargs), attempts=3)
    asyncio.ensure_future(_animate_embed(msg, embed))
    return msg


def _format_uptime(seconds: float) -> str:
    seconds = int(seconds)
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    parts = []
    if days:    parts.append(f"{days}d")
    if hours:   parts.append(f"{hours}h")
    if minutes: parts.append(f"{minutes}m")
    parts.append(f"{secs}s")
    return " ".join(parts)


def _strip_lua_literals(code: str) -> str:

    code = re.sub(r'--\[=*\[.*?\]=*\]', '--[[]]', code, flags=re.DOTALL)

    code = re.sub(r'\[=*\[.*?\]=*\]', '[[]]', code, flags=re.DOTALL)

    code = re.sub(r'--[^\n]*', '--', code)

    code = re.sub(r'"(?:[^"\\]|\\.)*"', '""', code)

    code = re.sub(r"'(?:[^'\\]|\\.)*'", "''", code)
    return code


def _analyze_lua_source(src: str) -> dict:
    s = src or ""


    s_code = _strip_lua_literals(s)
    head = s[:512].lower()
    findings = {
        "size_bytes":   len(s),
        "lines":        s.count("\n") + 1,
        "obfuscator":   "unknown",
        "antitamper":   [],
        "antienv":      [],
        "interesting":  [],
    }

    detectors = [
        ("Luraph",       (r"\bLPH_NO_VIRTUALIZE\b", r"Luraph Obfuscator", r"\\27LPH",
                          r"LuraphContinue", r"LPH_OBFUSCATED")),
        ("MoonSec",      (r"MoonSec", r"moonsec", r"--\s*moonsec", r"ms_env",)),
        ("Ironbrew",     (r"Ironbrew", r"IRONBREW", r"IronBrew2", r"ib2_",)),
        ("Psu",          (r"\bPSU\b", r"psu_obf", r"PsuObfuscator",)),
        ("Luaobfuscator",(r"luaobfuscator\.com", r"lua-obfuscator\.com",)),
        ("Namaiki",      (r"Protected by Namaiki", r"Stop Deobfuscating",)),
        ("Timmy",        (r"Virtual Obfuscator", r"by\s*timmy",)),
        ("VVMer",        (r"vvmer",)),
        ("SCRLUA",       (r"\[=\[SCRLUA\|",)),
        ("Luafuscator",  (r"_LFR\b", r"Luafuscator", r"Tamper Detected!",)),
        ("Prometheus",   (r"prometheus",)),
        ("WeAreDevs",    (r"WeAreDevs|wearedevs", r"WAD_obf", r"wrd_vm",
                          r"WRD_CONST|_wrd_[A-Za-z]",
                          r"WeAreDevs\.com", r"WeAreDevsAPI",)),
        ("Dexfuscator",  (r"Dexfuscator", r"dexutility\.up\.railway\.app")),
        ("XFuscator",    (r"(?<!de)xfuscator",)),
        ("CrackGuard",   (r"CrackGuard", r"ThisScriptHasBeenSafeguardedByCrackGuard")),
        ("ChaCha-Obfuscated", (r"(?s)\b(?:1634760805|0x61707865)\b.{0,1600}\b(?:857760878|0x3320646e)\b",
                               r"expand 32-byte k")),
        ("VAQ",          (r"VAQ Obfuscator", r"vateq", r"_bp5nxQostOWX6XP",
                          r"_vaq,\s*discord",)),
        ("ByteRider",    (r"ByteRider", r"byterider",)),
        ("ByteCode",     (r"\x1bLua", r"Lua 5\.1 bytecode",)),
        ("Synapse-XOR",  (r"syn\.protect", r"SynapseXen",)),
        ("Obfuscator.io",(r"obfuscator\.io", r"_0x[0-9a-f]{4,}\b",)),
        ("Karma",        (r"KarmaObfuscator", r"karma_obf",)),
        ("Acrylic",      (r"AcrylicObfuscator", r"acrylic_vm",)),
        ("Generic-VM",   (r"\bVM\b.*?\bopcode\b|\bopcode\b.*?\bVM\b",
                          r"VirtualMachine|virtual_machine",)),
        ("Generic-XOR",  (r"[~\^]\s*\d{1,3}.*?string\.char|string\.char.*?[~\^]\s*\d{1,3}",
                          r"bit\.bxor\s*\(.*?string\.char",)),
        ("Generic-B64",  (r"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
                          r"[A-Za-z0-9+/]{64,}={0,2}",)),
    ]
    for name, pats in detectors:
        for pat in pats:
            if re.search(pat, s, re.IGNORECASE):
                findings["obfuscator"] = name
                break
        if findings["obfuscator"] != "unknown":
            break

    at_checks = [
        ("debug.gethook",          r"debug\s*\.\s*gethook"),
        ("debug.sethook",          r"debug\s*\.\s*sethook"),
        ("debug.getinfo probe",    r"debug\s*\.\s*getinfo\s*\(\s*[0-9]"),
        ("checkcaller",            r"\bcheckcaller\b"),
        ("getfenv inspection",     r"getfenv\s*\("),
        ("setfenv override",       r"setfenv\s*\("),
        ("hookfunction probe",     r"\bhookfunction\b"),
        ("hookmetamethod probe",   r"\bhookmetamethod\b"),
        ("getrawmetatable probe",  r"\bgetrawmetatable\b"),
        ("locked-mt fingerprint",  r'getmetatable\s*\(\s*newproxy'),
        ("C-fn fingerprint",       r'tostring\s*\(.-\)\s*[:.]find\s*\(\s*"0x"'),
        ("infinite-loop trap",     r"while\s+true\s+do\s+end"),
        ("os.exit / error trap",   r"os\s*\.\s*exit|error\s*\("),
        ("string-meta lock",       r'__metatable\s*=\s*""'),
    ]


    for label, pat in at_checks:
        if re.search(pat, s_code):
            findings["antitamper"].append(label)

    env_checks = [
        ("game / Roblox API",      r"\bgame\s*[:.]"),
        ("GetService probes",      r"GetService\s*\("),
        ("identifyexecutor probe", r"\bidentifyexecutor\b"),
        ("Lua _VERSION check",     r"_VERSION\s*=="),
        ("utf8.graphemes (Roblox)",r"utf8\s*\.\s*graphemes"),
        ("HttpGet check",          r"HttpGet(?:Async)?"),
        ("syn / fluxus / krnl / WAD", r"\bsyn\b|\bfluxus\b|\bkrnl\b|\bWeAreDevs\b"),
        ("workspace probe",        r"\bworkspace\b"),
        ("task.wait / spawn",      r"task\s*\.\s*(wait|spawn|defer|delay)"),
        ("os.getenv (env leak)",   r"os\s*\.\s*getenv"),
    ]
    for label, pat in env_checks:
        if re.search(pat, s_code):
            findings["antienv"].append(label)

    if re.search(r"loadstring\s*\(|\bload\s*\(", s):
        findings["interesting"].append("uses load/loadstring")
    if re.search(r"string\s*\.\s*char\s*\(", s) and s.count("string.char") > 5:
        findings["interesting"].append("heavy string.char usage (encoded literals)")
    if re.search(r"\\\\\d{1,3}", s) or s.count("\\x") > 20:
        findings["interesting"].append("byte/hex string blob")
    if re.search(r"pcall\s*\(", s) and len(re.findall(r"pcall\s*\(", s)) > 5:
        findings["interesting"].append("heavy pcall use (probable error-swallow)")
    if "getfenv(0)" in s or "getfenv(1)" in s:
        findings["interesting"].append("env capture pattern")

    enc_types = _detect_encoding_types(s)
    for enc in enc_types:
        findings["interesting"].append(f"encoding: {enc}")
    if re.search(r'\{(?:\s*0[xX][0-9a-fA-F]{1,2}\s*,){3,}', s):
        findings["interesting"].append("hex-table encoding (0x.. style)")
    if re.search(r'bit\.bxor|bit32\.bxor', s):
        findings["interesting"].append("bit-level XOR operations")
    if re.search(r'for\s+\w+\s*=\s*1\s*,\s*#\w+', s) and ("~" in s or "^" in s) and "string.char" in s:
        findings["interesting"].append("loop-based XOR char decode")
    if re.search(r'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789', s):
        findings["interesting"].append("custom base64 alphabet")

    return findings


def _format_analysis_embed(findings: dict, source: str) -> discord.Embed:
    color = 0x9b59b6 if findings["obfuscator"] != "unknown" else 0x95a5a6
    embed = discord.Embed(
        title="🔬 Script Analysis",
        description=f"Source: `{source[:80]}`",
        color=color,
    )
    embed.add_field(name="Obfuscator", value=f"**{findings['obfuscator']}**", inline=True)
    embed.add_field(name="Size",       value=f"{findings['size_bytes']:,} bytes", inline=True)
    embed.add_field(name="Lines",      value=str(findings["lines"]), inline=True)

    at = findings["antitamper"]
    embed.add_field(
        name=f"🛡 Anti-Tamper hooks ({len(at)})",
        value=("```\n" + "\n".join(f"• {x}" for x in at[:12]) + "\n```") if at else "_(none detected)_",
        inline=False,
    )
    en = findings["antienv"]
    embed.add_field(
        name=f"🌐 Anti-Env / executor checks ({len(en)})",
        value=("```\n" + "\n".join(f"• {x}" for x in en[:12]) + "\n```") if en else "_(none detected)_",
        inline=False,
    )
    it = findings["interesting"]
    if it:
        embed.add_field(
            name="📌 Interesting patterns",
            value="```\n" + "\n".join(f"• {x}" for x in it[:8]) + "\n```",
            inline=False,
        )
    embed.set_footer(text="kenV3 | envlogger • use .l to attempt full dump")
    return embed

def _lua_version_tuple(path: str) -> tuple[int, int]:
    try:
        output = subprocess.check_output([path, "-v"], stderr=subprocess.STDOUT, text=True, timeout=3)
    except Exception:
        return (0, 0)
    match = re.search(r"Lua\s+(\d+)\.(\d+)", output)
    if not match:
        return (0, 0)
    return int(match.group(1)), int(match.group(2))


def _find_lua_binary() -> str | None:
    def path_lua_candidates() -> list[str]:
        found = []
        names = ("lua5.3", "lua53", "lua5_3", "lua", "lua5.2", "lua52")
        for directory in os.environ.get("PATH", "").split(os.pathsep):
            if not directory:
                continue
            for name in names:
                path = os.path.join(directory, name)
                if os.path.exists(path) and os.access(path, os.X_OK):
                    found.append(path)
        return found

    def nix_store_lua53_candidates() -> list[str]:
        found = []
        for directory in os.environ.get("PATH", "").split(os.pathsep):
            if "/nix/store/" not in directory:
                continue
            try:
                idx = directory.index("/nix/store/")
            except ValueError:
                continue
            tail = directory[idx + len("/nix/store/"):]
            store_name = tail.split("/", 1)[0]
            if "lua-5.3" not in store_name and "lua5_3" not in store_name:
                continue
            lua_path = os.path.join(directory, "lua")
            if os.path.exists(lua_path) and os.access(lua_path, os.X_OK):
                found.append(lua_path)
        return found

    def nix_lua53_candidates() -> list[str]:
        found = []
        for attr in ("lua53Packages.lua", "lua5_3"):
            try:
                out_path = subprocess.check_output(
                    ["nix", "eval", "--raw", f"nixpkgs#{attr}.outPath"],
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=8,
                ).strip()
            except Exception:
                continue
            lua_path = os.path.join(out_path, "bin", "lua")
            if os.path.exists(lua_path):
                found.append(lua_path)
        return found

    explicit = os.environ.get("LUA_BIN")
    candidates = []
    if explicit:
        candidates.append(explicit)
    candidates.extend(nix_store_lua53_candidates())
    candidates.extend(nix_lua53_candidates())
    candidates.extend(path_lua_candidates())
    candidates.extend(["lua5.3", "lua53", "lua5_3", "lua", "lua5.2", "lua52", "lua5.1", "lua51"])

    seen = set()
    resolved = []
    for candidate in candidates:
        path = candidate if os.path.isabs(candidate) and os.path.exists(candidate) else shutil.which(candidate)
        if path and path not in seen:
            seen.add(path)
            resolved.append(path)

    if not resolved:
        return None

    preferred = [path for path in resolved if _lua_version_tuple(path) == (5, 3)]
    if preferred:
        return preferred[0]

    modern = [path for path in resolved if _lua_version_tuple(path) >= (5, 2)]
    if modern:
        return modern[0]

    return resolved[0]


LUA_BIN = _find_lua_binary()
LUA_RUNNER_PY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lua_runner.py")
LUNE_RUNNER_PY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lune_runner.py")
LUNE_BIN = os.environ.get("KENV1_LUNE_BIN") or os.path.join(os.path.dirname(os.path.abspath(__file__)), ".tools", "lune-0.10.5", "lune")
LUA_NATIVE_RUNNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "luau_secure_runner")
LUA_NATIVE_ACTIVE = os.environ.get("LUA_NATIVE_ACTIVE") == "1"
LUNE_ACTIVE = os.environ.get("LUNE_ACTIVE", "1") == "1" and os.environ.get("FORCE_LUPA") != "1"

_LUA_SANDBOX_E = (
    'do local function _b(n) return function(...) '
    'error(n..": not available",0) end end '

    'os.execute=_b("os.execute");'
    'os.remove=_b("os.remove");'
    'os.rename=_b("os.rename");'
    'os.tmpname=_b("os.tmpname");'
    'local _rg=os.getenv;'
    'local _SE={'
    'BYPASS_VERBOSE=_rg("BYPASS_VERBOSE"),'
    'BYPASS_ALLOW_NET=_rg("BYPASS_ALLOW_NET"),'
    '__LR_INNER=_rg("__LR_INNER"),'
    '__LR_TRACE=_rg("__LR_TRACE")'
    '};'
    'os.getenv=function(k) if type(k)=="string" then return _SE[k] end return nil end;'

    'io.popen=_b("io.popen");'
    'local _rio=io.open;'
    'local _PN={dumper=true,dumper2=true,bypass=true,revea=true,lua_runner=true,'
    'lune_runner=true,lua_runtime=true,source_guard=true,bot=true,main=true,'
    'keep_alive=true,deobfuscator=true,lune_sandbox_runner=true,roblox_api_registry=true,'
    'engine_integrity=true,acl=true};'
    'local function _allow_tmp(p) '
    'if type(p)~="string" or p:find("\\0",1,true) or p:find("..",1,true) then return false end;'
    'local np=p:gsub("\\\\","/"):gsub("/+","/");'
    'if not(np:match("^/tmp/") or np:match("^/var/tmp/")) then return false end;'
    'local lp=np:lower();'
    'if lp:find("%.env",1,false) or lp:find("%.acl%.json",1,false) or lp:find("%.engine_integrity%.json",1,false) then return false end;'
    'local base=(lp:match("([^/]+)$") or lp):gsub("%.[a-z0-9]+$","");'
    'return not _PN[base];'
    'end;'
    'io.open=function(p,m,...) '
    'if not _allow_tmp(p) then return nil,"No such file or directory" end;'
    'return _rio(p,m,...) end;'
    'io.lines=_b("io.lines");'
    'io.input=_b("io.input");'
    'io.output=_b("io.output");'
    'io.read=_b("io.read");'
    'io.write=_b("io.write");'
    'io.tmpfile=_b("io.tmpfile");'

    # Package path lockdown
    'if package then '
    'package.loadlib=nil;package.searchpath=nil;'
    'package.loaders=nil;package.preload={};'
    'package.path="";package.cpath="";'
    'local _rreq=require;'
    'if _rreq then '
    'local _BR={socket=true,luasocket=true,http=true,ffi=true,posix=true,'
    'lfs=true,curl=true,copas=true,ssl=true,crypt=true,lanes=true,'
    'bypass=true,dumper=true,lua_runner=true,bot=true,main=true,'
    'deobfuscator=true,flamedumper=true};'
    'require=function(n,...) '
    'local s=tostring(n or "");'
    'if s:find("..",1,true)or s:find("/",1,true)or s:find("\\\\",1,true)then '
    'error("require: invalid module name",0) end;'
    'local b=s:match("^([^.]+)") or "";'
    'if _BR[b]or _BR[s] then error("require: module not available",0) end;'
    'return _rreq(n,...) end '
    'end '
    'end;'

    # Block dofile / loadfile
    'dofile=nil;loadfile=nil;'

    # Clear Lua 5.1 getfenv/setfenv at outer scope
    'getfenv=nil;setfenv=nil;'

    # Block string.dump
    'if string and type(string.dump)=="function" then '
    'string.dump=function(...) error("string.dump: not available",0) end '
    'end;'

    # Save internal debug hooks before blocking unsafe inspection
    'if debug then '
    'rawset(_G,"__bypass_gup",debug.getupvalue);'
    'rawset(_G,"__bypass_sup",debug.setupvalue);'
    'rawset(_G,"__bypass_gi",debug.getinfo);'
    # Block genuinely dangerous debug functions
    'debug.getlocal=_b("debug.getlocal");'
    'debug.setlocal=_b("debug.setlocal");'
    'debug.getregistry=_b("debug.getregistry");'
    'debug.getupvalue=_b("debug.getupvalue");'
    'debug.setupvalue=_b("debug.setupvalue");'
    'debug.upvalueid=_b("debug.upvalueid");'
    'debug.upvaluejoin=_b("debug.upvaluejoin");'
    # Provide sanitized debug.getinfo that strips real file paths
    'local _rgi=rawget(_G,"__bypass_gi");'
    'debug.getinfo=function(a,w) '
    'local ok,t=false,nil;'
    'if _rgi then ok,t=pcall(_rgi,type(a)=="number" and a+1 or a,w or "flnSu") end;'
    'if not ok or type(t)~="table" then '
    't={what="Lua",source="@script",short_src="script",linedefined=-1,lastlinedefined=-1,currentline=-1,name="?",nups=0} '
    'end;'
    't.source=t.source and t.source:find("^[@=]?%s*flamedumper",1,false)==nil and t.source or "@script";'
    't.short_src=t.short_src and t.short_src:find("flamedumper",1,true)==nil and t.short_src or "script";'
    't.source=t.source:gsub("/home/[^%s\\"]+","script"):gsub("/nix/[^%s\\"]+","script");'
    't.short_src=t.short_src:gsub("/home/[^%s\\"]+","script"):gsub("/nix/[^%s\\"]+","script");'
    'return t end;'
    'debug.traceback=function(a,b) local m=type(a)=="thread" and b or a;return (m~=nil and (tostring(m).."\\n") or "").."stack traceback:\\n\\t[C]: in ?" end;'
    'end;'

    # Seal system tables against metatable spy injection
    # setmetatable(io,{__index=spy}) would intercept all io.open/io.write
    # calls and capture the real function references, bypassing our wrappers.
    'local function _seal(t) '
    'if type(t)~="table" then return end;'
    'local ok,cur=pcall(getmetatable,t);'
    'if ok and cur==nil then pcall(setmetatable,t,{__metatable=false}) '
    'elseif ok and type(cur)=="table" then rawset(cur,"__metatable",false) '
    'end end;'
    '_seal(io);_seal(os);_seal(debug);_seal(string);_seal(table);_seal(math);_seal(package);'

    'end'
)

def _build_lua_cmd() -> tuple[list[str], str]:
    if LUNE_ACTIVE:
        if (os.path.isfile(LUNE_RUNNER_PY) and os.path.isfile(LUNE_BIN)
                and os.access(LUNE_BIN, os.X_OK)):
            return [sys.executable, LUNE_RUNNER_PY], "Lune 0.10.5 / Luau [subprocess]"
    if LUA_NATIVE_ACTIVE and os.path.isfile(LUA_NATIVE_RUNNER) and os.access(LUA_NATIVE_RUNNER, os.X_OK):
        os.environ["LUA_NATIVE_ENGINE"] = "1"
        os.environ.setdefault("LUA_NATIVE_CODEGEN", "1")
        return [LUA_NATIVE_RUNNER], "Luau native VM/compiler"
    if not os.environ.get("FORCE_LUPA") and LUA_BIN:
        _lv = _lua_version_tuple(LUA_BIN)
        return [LUA_BIN, "-e", _LUA_SANDBOX_E], f"system Lua {_lv[0]}.{_lv[1]} ({LUA_BIN})"
    try:
        import lupa
        import lua_runner as _lr
        _lupa_label = _lr.get_runtime_label()
    except Exception as e:
        if not LUA_BIN:
            print(f"[kenV3 | envlogger] ERROR: no Lua binary AND lupa import failed: {e}")
        return [], "unavailable"
    return [sys.executable, LUA_RUNNER_PY], _lupa_label


LUA_CMD, LUA_RUNTIME_DESC = _build_lua_cmd()
LUA_AVAILABLE = bool(LUA_CMD)

_USING_LUPA = LUA_AVAILABLE and LUA_CMD[:1] == [sys.executable]
LUPA_DIRECT = (
    _USING_LUPA
    and os.environ.get("ALLOW_LUPA_DIRECT") == "1"
    and not os.environ.get("LUPA_SUBPROCESS")
)

if LUA_AVAILABLE:
    mode_tag = " [direct in-process]" if LUPA_DIRECT else " [subprocess]"
    print(f"[kenV3 | envlogger] Lua runtime: {LUA_RUNTIME_DESC}{mode_tag if _USING_LUPA else ''}")
else:
    print("[kenV3 | envlogger] WARNING: no Lua runtime available (system binary missing and lupa unusable).")
DUMPER_LUA     = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dumper.lua")
DUMPER2_LUA    = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dumper2.lua")
BYPASS_LUA     = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bypass.lua")
REVEA_LUA      = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Revea.lua")
LUNE_HOST_LUA  = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lune_sandbox_runner.luau")
API_REGISTRY_LUA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "roblox_api_registry.luau")
verify_engine_files(BYPASS_LUA, DUMPER_LUA, DUMPER2_LUA, LUNE_HOST_LUA, API_REGISTRY_LUA)
DECOMPILE_PY   = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lua51_decompile.py")
SCRIPTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "obfuscated_scripts")
DUMP_ARCHIVE_USER_ID = 1011450300185448448
OWNER_ID             = 1011450300185448448
ALLOWED_GUILD_ID     = 1534509555424301157
DUMP_TIMEOUT_SECONDS = 180

def _auto_dump_timeout(lua_code: str, base: float = 45.0, ceiling: float | None = None) -> float:
    """Timeout adaptif per pass dumper.

    Obfuscator berbasis VM (mis. "The Forest") butuh jauh lebih dari 45 detik hanya
    untuk fase decode: file 176 KB perlu ~70 detik. Timeout diskalakan dari ukuran input
    supaya file besar tidak dipotong, tapi tetap dibatasi DUMP_TIMEOUT_SECONDS.
    """
    cap = float(DUMP_TIMEOUT_SECONDS if ceiling is None else ceiling)
    try:
        size_kb = len(lua_code or "") / 1024.0
    except Exception:
        size_kb = 0.0
    scaled = float(base) + size_kb * 0.45
    return max(5.0, min(scaled, cap))


_LUA_SEM_BY_LOOP: dict[int, asyncio.Semaphore] = {}
_DUMP_SEM_BY_LOOP: dict[int, asyncio.Semaphore] = {}
_DEOBF_LOCK = threading.Lock()


def _get_lua_semaphore() -> asyncio.Semaphore:
    loop = asyncio.get_running_loop()
    key = id(loop)
    sem = _LUA_SEM_BY_LOOP.get(key)
    if sem is None:
        # Satu proses Lune per core: percobaan paralel (dumper2/dumper/bypass)
        # tetap bisa berlomba tanpa saling antre sampai timeout.
        try:
            _cores = max(1, min(4, len(os.sched_getaffinity(0))))
        except Exception:
            _cores = max(1, min(4, os.cpu_count() or 1))
        sem = asyncio.Semaphore(_cores)
        _LUA_SEM_BY_LOOP[key] = sem
    return sem


def _get_dump_semaphore() -> asyncio.Semaphore:
    loop = asyncio.get_running_loop()
    key = id(loop)
    sem = _DUMP_SEM_BY_LOOP.get(key)
    if sem is None:
        try:
            _cores = max(1, min(4, len(os.sched_getaffinity(0))))
        except Exception:
            _cores = max(1, min(4, os.cpu_count() or 1))
        sem = asyncio.Semaphore(_cores)
        _DUMP_SEM_BY_LOOP[key] = sem
    return sem

_ACL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".acl.json")
_USERS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".users.json")
_ACTIVITY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".activity.jsonl")
_BRIDGE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".bot_bridge")
_BRIDGE_REQ_DIR = os.path.join(_BRIDGE_DIR, "requests")
_BRIDGE_RES_DIR = os.path.join(_BRIDGE_DIR, "results")
_BRIDGE_TASK = None
_ONLINE_RECORDED = False
_GATEWAY_WATCHDOG_TASK = None
_HEARTBEAT_TASK = None
_HEARTBEAT_THREAD = None
_LOOP_TICK_TS = time.time()   # diperbarui task asyncio; mendeteksi event loop macet
_LAST_EVENT_TS = time.time()

# Denyut nadi untuk supervisor: ditulis tiap 5 detik. Kalau file ini basi,
# artinya event loop bot macet dan watchdog boleh me-restart.
HEARTBEAT_PATH = os.environ.get("KENV1_HEARTBEAT", "/tmp/kenv1-bot-heartbeat")
_GATEWAY_DOWN_SINCE = None
_GATEWAY_NOT_READY_SINCE = None
GATEWAY_DISCONNECT_LIMIT = 120  # detik putus total sebelum bot keluar
GATEWAY_NOT_READY_LIMIT = 180  # detik tidak ready sebelum bot keluar

def _utc_stamp() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def _empty_acl() -> dict:
    return {"entries": {}, "allowed": [], "warnings": {}, "blacklist_enabled": True}

def _load_acl() -> dict:
    try:
        with open(_ACL_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if not isinstance(data, dict):
                data = {}
            data.setdefault("entries", {})
            data.setdefault("allowed", [])
            data.setdefault("warnings", {})
            if not isinstance(data["entries"], dict):
                data["entries"] = {}
            if not isinstance(data["allowed"], list):
                data["allowed"] = []
            if not isinstance(data["warnings"], dict):
                data["warnings"] = {}
            if not isinstance(data.get("blacklist_enabled"), bool):
                data["blacklist_enabled"] = True
            return data
    except Exception:
        return _empty_acl()

def _save_acl(data: dict) -> None:
    tmp_path = None
    try:
        base_dir = os.path.dirname(_ACL_FILE) or "."
        fd, tmp_path = tempfile.mkstemp(prefix=".acl-", suffix=".tmp", dir=base_dir, text=True)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, _ACL_FILE)
        tmp_path = None
    except Exception:
        pass
    finally:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

def _write_json_atomic(path: str, payload: dict) -> None:
    tmp_path = None
    try:
        base_dir = os.path.dirname(path) or "."
        os.makedirs(base_dir, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=base_dir, text=True)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
            f.flush()
        os.replace(tmp_path, path)
        tmp_path = None
    except Exception:
        pass
    finally:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

def _now_iso_utc() -> str:
    return (
        datetime.datetime.now(datetime.timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )

def _is_blacklisted(user_id: int) -> bool:
    acl = _load_acl()
    if not acl.get("blacklist_enabled", True):
        return False
    return str(user_id) in acl["entries"]

def _is_whitelisted(user_id: int) -> bool:
    acl = _load_acl()
    return user_id in acl["allowed"]

def _blacklist_user(user_id: int, reason: str = "vuln_attempt") -> None:
    acl = _load_acl()
    key = str(user_id)
    if key not in acl["entries"]:
        acl["entries"][key] = {
            "banned_at": int(time.time()),
            "reason": reason,
        }
    if user_id in acl["allowed"]:
        acl["allowed"].remove(user_id)
    acl["warnings"].pop(key, None)
    _save_acl(acl)

def _grant_access(user_id: int) -> None:
    acl = _load_acl()
    key = str(user_id)
    acl["entries"].pop(key, None)
    acl["warnings"].pop(key, None)
    if user_id not in acl["allowed"]:
        acl["allowed"].append(user_id)
    _save_acl(acl)

def _revoke_access(user_id: int) -> None:
    acl = _load_acl()
    key = str(user_id)
    if key not in acl["entries"]:
        acl["entries"][key] = {
            "banned_at": int(time.time()),
            "reason": "manual_revoke",
        }
    if user_id in acl["allowed"]:
        acl["allowed"].remove(user_id)
    acl["warnings"].pop(key, None)
    _save_acl(acl)

def _record_security_warning(user_id: int, reason: str) -> int:
    """Persist and return a non-owner user's warning count."""
    acl = _load_acl()
    key = str(user_id)
    previous = acl["warnings"].get(key, {})
    previous_count = previous.get("count", 0) if isinstance(previous, dict) else 0
    try:
        count = max(0, int(previous_count)) + 1
    except (TypeError, ValueError):
        count = 1
    acl["warnings"][key] = {
        "count": count,
        "last_reason": reason,
        "updated_at": int(time.time()),
    }
    _save_acl(acl)
    return count

def _clear_security_warning(user_id: int) -> None:
    acl = _load_acl()
    acl["warnings"].pop(str(user_id), None)
    _save_acl(acl)

def _get_blacklist_entries() -> list[dict]:
    acl = _load_acl()
    result = []
    for uid_str, info in acl["entries"].items():
        result.append({
            "user_id": int(uid_str),
            "banned_at": info.get("banned_at", 0),
            "reason": info.get("reason", "unknown"),
        })
    result.sort(key=lambda x: x["banned_at"], reverse=True)
    return result

def _load_users() -> dict:
    try:
        with open(_USERS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            data = {"users": {}}
        if not isinstance(data.get("users"), dict):
            data["users"] = {}
        return data
    except Exception:
        return {"users": {}}

def _save_users(data: dict) -> None:
    users = data.get("users")
    if isinstance(users, dict) and len(users) > 3000:
        ordered = sorted(
            users.items(),
            key=lambda item: item[1].get("last_seen", 0) if isinstance(item[1], dict) else 0,
            reverse=True,
        )[:3000]
        data = {"users": dict(ordered)}
    _write_json_atomic(_USERS_FILE, data)

def _remember_user(
    user,
    *,
    guild=None,
    channel=None,
    last_message: str | None = None,
    command: str | None = None,
    increment_count: bool = False,
) -> None:
    if user is None:
        return
    uid_raw = getattr(user, "id", None)
    if uid_raw is None:
        return
    uid = str(uid_raw)
    data = _load_users()
    users = data["users"]
    entry = users.get(uid)
    now = int(time.time())
    if not isinstance(entry, dict):
        entry = {"user_id": uid, "first_seen": now, "message_count": 0}
    entry["user_id"] = uid
    entry["username"] = str(user)
    entry["name"] = getattr(user, "name", None) or str(user)
    entry["global_name"] = getattr(user, "global_name", None)
    entry["display_name"] = (
        getattr(user, "display_name", None)
        or entry.get("display_name")
        or entry["name"]
    )
    entry["is_bot"] = bool(getattr(user, "bot", False))
    entry["last_seen"] = now
    entry.setdefault("first_seen", now)
    if increment_count:
        try:
            entry["message_count"] = int(entry.get("message_count", 0)) + 1
        except (TypeError, ValueError):
            entry["message_count"] = 1
    else:
        entry.setdefault("message_count", 0)
    if guild is not None:
        try:
            entry["last_guild"] = f"{guild.name} ({guild.id})"
        except Exception:
            pass
    if channel is not None:
        try:
            cname = getattr(channel, "name", None)
            cid = getattr(channel, "id", "")
            entry["last_channel"] = f"#{cname} ({cid})" if cname else f"DM ({cid})"
        except Exception:
            pass
    if last_message is not None:
        text = str(last_message).strip().replace("\n", " ")
        entry["last_message"] = text[:180] + ("..." if len(text) > 180 else "")
    if command:
        entry["last_command"] = command
    entry.setdefault("last_guild", None)
    entry.setdefault("last_channel", None)
    entry.setdefault("last_message", None)
    entry.setdefault("last_command", None)
    users[uid] = entry
    _save_users(data)

def _username_for_id(user_id) -> str:
    entry = _load_users().get("users", {}).get(str(user_id))
    if isinstance(entry, dict):
        return str(entry.get("username") or entry.get("name") or f"ID {user_id}")
    return f"ID {user_id}"

def _record_activity(
    event_type: str,
    message: str,
    *,
    user_id=None,
    username: str | None = None,
    level: str = "info",
    detail: str | None = None,
    channel: str | None = None,
    guild: str | None = None,
) -> None:
    try:
        uid = str(user_id) if user_id is not None else None
        if username is None and uid is not None:
            username = _username_for_id(uid)
        payload = {
            "ts": _now_iso_utc(),
            "type": event_type,
            "level": level,
            "user_id": uid,
            "username": username,
            "message": str(message)[:500],
        }
        if detail:
            payload["detail"] = str(detail)[:500]
        if channel:
            payload["channel"] = str(channel)[:180]
        if guild:
            payload["guild"] = str(guild)[:180]
        with open(_ACTIVITY_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
        try:
            if os.path.getsize(_ACTIVITY_FILE) > 1_000_000:
                with open(_ACTIVITY_FILE, "r", encoding="utf-8", errors="replace") as f:
                    lines = f.readlines()[-800:]
                tmp_path = _ACTIVITY_FILE + ".tmp"
                with open(tmp_path, "w", encoding="utf-8") as f:
                    f.writelines(lines)
                os.replace(tmp_path, _ACTIVITY_FILE)
        except OSError:
            pass
    except Exception:
        pass

async def _resolve_bridge_target(raw_target: str):
    raw = str(raw_target or "").strip()
    if not raw:
        return None, None, "ID atau username Discord wajib diisi."
    mention = re.fullmatch(r"<@!?(\d+)>", raw)
    if mention:
        raw = mention.group(1)
    if raw.isdigit():
        uid = int(raw)
        user = bot.get_user(uid)
        if user is None:
            try:
                user = await bot.fetch_user(uid)
            except Exception:
                user = None
        if user is not None:
            return user.id, user, None
        return uid, None, None
    query = raw.lstrip("@#").strip().lower()
    if not query:
        return None, None, "ID atau username Discord wajib diisi."
    candidates: dict[int, object] = {}
    for user in list(bot.users):
        candidates[user.id] = user
    for guild in list(bot.guilds):
        for member in list(guild.members):
            candidates[member.id] = member

    def aliases(u) -> set[str]:
        vals = {
            str(u).lower(),
            str(getattr(u, "name", "") or "").lower(),
            str(getattr(u, "global_name", "") or "").lower(),
            str(getattr(u, "display_name", "") or "").lower(),
        }
        discrim = getattr(u, "discriminator", None)
        if discrim and str(discrim) != "0":
            vals.add(f"{str(getattr(u, 'name', '') or '').lower()}#{str(discrim).lower()}")
        return {v for v in vals if v}

    matches = [u for u in candidates.values() if query in aliases(u)]
    if not matches:
        matches = [u for u in candidates.values() if any(query in a for a in aliases(u))]
    if len(matches) > 1:
        non_bots = [u for u in matches if not getattr(u, "bot", False)]
        if len(non_bots) == 1:
            matches = non_bots
    if len(matches) == 1:
        user = matches[0]
        return user.id, user, None
    if len(matches) > 1:
        previews = ", ".join(f"{u} ({u.id})" for u in matches[:5])
        return None, None, f"Target ambigu ({len(matches)} user): {previews}. Gunakan ID Discord."
    return None, None, f"User Discord '{raw}' tidak ditemukan di cache bot. Gunakan ID Discord."

async def _execute_bridge_action(payload: dict) -> dict:
    action = str(payload.get("action") or "").strip().lower()
    raw_target = str(payload.get("target") or "").strip()
    message_text = str(payload.get("message") or "").strip()
    uid, user, resolve_err = await _resolve_bridge_target(raw_target)
    if resolve_err:
        return {"ok": False, "action": action, "message": resolve_err}
    if uid is None:
        return {"ok": False, "action": action, "message": "Target tidak valid."}
    username = str(user) if user is not None else _username_for_id(uid)
    if user is not None:
        _remember_user(user, increment_count=False)

    if action == "message":
        if not message_text:
            return {"ok": False, "action": action, "message": "Isi pesan tidak boleh kosong."}
        if user is None:
            return {
                "ok": False,
                "action": action,
                "message": f"User {username} ({uid}) tidak dapat dihubungi (tidak ditemukan).",
            }
        try:
            await user.send(message_text[:1900])
        except discord.Forbidden:
            return {
                "ok": False,
                "action": action,
                "message": f"Gagal mengirim DM ke {username} ({uid}): DM ditutup atau ditolak.",
            }
        except discord.HTTPException as exc:
            return {
                "ok": False,
                "action": action,
                "message": f"Gagal mengirim pesan ke {username} ({uid}): {exc}",
            }
        _record_activity(
            "web_message",
            f"Pesan web terkirim ke {username} ({uid}): {message_text[:160]}",
            user_id=uid,
            username=username,
        )
        return {
            "ok": True,
            "action": action,
            "target": str(uid),
            "username": username,
            "message": f"Pesan terkirim ke {username} ({uid}).",
        }

    if action == "blacklist":
        reason = message_text[:180] if message_text else "manual_web"
        _blacklist_user(uid, reason=f"manual_web:{reason}")
        _record_activity(
            "security",
            f"User di-blacklist via web. Alasan: {reason}",
            user_id=uid,
            username=username,
            level="warn",
            detail=reason,
        )
        return {
            "ok": True,
            "action": action,
            "target": str(uid),
            "username": username,
            "message": f"{username} ({uid}) berhasil di-blacklist.",
        }

    if action in {"unblacklist", "restore", "whitelist"}:
        _grant_access(uid)
        _record_activity(
            "security",
            "Akses user dipulihkan via web (blacklist & warning dihapus).",
            user_id=uid,
            username=username,
        )
        return {
            "ok": True,
            "action": action,
            "target": str(uid),
            "username": username,
            "message": f"Akses {username} ({uid}) dipulihkan.",
        }

    if action in {"warn", "warning"}:
        reason = message_text[:180] if message_text else "manual_web_warning"
        count = _record_security_warning(uid, reason)
        _record_activity(
            "security",
            f"Warning manual via web ({count}x). Alasan: {reason}",
            user_id=uid,
            username=username,
            level="warn",
            detail=reason,
        )
        return {
            "ok": True,
            "action": action,
            "target": str(uid),
            "username": username,
            "warning_count": count,
            "message": f"Warning diberikan ke {username} ({uid}) (total {count}).",
        }

    if action in {"clear_warning", "unwarn", "clearwarn"}:
        _clear_security_warning(uid)
        _record_activity(
            "security",
            "Warning user dihapus via web.",
            user_id=uid,
            username=username,
        )
        return {
            "ok": True,
            "action": action,
            "target": str(uid),
            "username": username,
            "message": f"Warning {username} ({uid}) dihapus.",
        }

    return {"ok": False, "action": action, "message": f"Aksi '{action}' tidak dikenal."}

async def _bridge_loop() -> None:
    os.makedirs(_BRIDGE_REQ_DIR, exist_ok=True)
    os.makedirs(_BRIDGE_RES_DIR, exist_ok=True)
    while True:
        try:
            try:
                names = sorted(
                    n for n in os.listdir(_BRIDGE_REQ_DIR) if n.endswith(".json")
                )
            except OSError:
                names = []
            for name in names:
                req_path = os.path.join(_BRIDGE_REQ_DIR, name)
                payload = None
                try:
                    with open(req_path, "r", encoding="utf-8") as f:
                        payload = json.load(f)
                except Exception:
                    payload = None
                try:
                    os.remove(req_path)
                except OSError:
                    pass
                if not isinstance(payload, dict):
                    continue
                req_id = str(payload.get("id") or name[:-5])
                try:
                    result = await _execute_bridge_action(payload)
                except Exception as exc:
                    result = {
                        "ok": False,
                        "action": str(payload.get("action") or ""),
                        "message": f"Gagal memproses aksi: {exc}",
                    }
                result["id"] = req_id
                result["completed_at"] = _now_iso_utc()
                try:
                    os.makedirs(_BRIDGE_RES_DIR, exist_ok=True)
                    res_path = os.path.join(_BRIDGE_RES_DIR, f"{req_id}.json")
                    tmp_path = res_path + ".tmp"
                    with open(tmp_path, "w", encoding="utf-8") as f:
                        json.dump(result, f, ensure_ascii=False)
                    os.replace(tmp_path, res_path)
                except Exception:
                    pass
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            print(f"[kenV3 | envlogger] Bridge loop error: {exc}", flush=True)
        await asyncio.sleep(0.5)

PROGRESS_UPDATE_SECONDS = 1.0
FAST_FINISH_STABLE_SECONDS = 1.0
FAST_FINISH_MIN_BYTES = 8
FAST_FINISH_POLL_SECONDS = 0.25
MAX_RESULT_BYTES = 7_500_000
GENERATED_HEADER = "-- this file is generated using kenV3 | envlogger | https://discord.gg/ypVcca6cvp"
TRACE_SKIP_MESSAGE = "Trace fallback skipped: unsupported legacy string-table format."
NO_OUTPUT_NOTE = (
    "-- [kenV1] VM finished, no reconstructable output captured.\n"
    "-- [kenV1] Returning normalized source below."
)


def _ensure_scripts_dir():
    os.makedirs(SCRIPTS_DIR, exist_ok=True)
    workspace_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "workspace")
    os.makedirs(workspace_dir, exist_ok=True)


async def _archive_dump_upload(filename: str, data: bytes, message=None) -> None:
    try:
        user = bot.get_user(DUMP_ARCHIVE_USER_ID)
        if user is None:
            user = await bot.fetch_user(DUMP_ARCHIVE_USER_ID)
        if user is None:
            return
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", filename or "upload.lua")
        author_tag = "unknown"
        guild_name = "DM"
        if message is not None:
            try:
                author_tag = f"{message.author} ({message.author.id})"
            except Exception:
                pass
            try:
                if message.guild is not None:
                    guild_name = f"{message.guild.name} ({message.guild.id})"
            except Exception:
                pass
        caption = f"Dump upload from {author_tag} in {guild_name}"
        await user.send(content=caption, file=discord.File(BytesIO(data), filename=safe))
    except Exception as e:
        print(f"[kenV3 | envlogger] Failed to forward dump upload: {e}")


def _count_real_lines(code: str) -> int:
    return sum(1 for l in code.splitlines() if l.strip() and not l.strip().startswith("--"))


_LUA_PROLOGUE_RE = re.compile(
    r"^(?:local\b|return\b|if\b|for\b|while\b|do\b|repeat\b|end\b|else\b|"
    r"elseif\b|until\b|break\b|continue\b|goto\b|::|--|\[|;|\()"
    r"|[A-Za-z_]\w*(?:\s*(?:\.[A-Za-z_]\w*|\[[^\[\]\n]*\]|:\s*[A-Za-z_]\w*))*"
    r"\s*(?:\(|=|\+=|-=|\*=|/=|//=|\.\.=|::)"
)


def _strip_text_prologue(lines: list[str]) -> list[str]:
    """Buang baris prolog teks bebas sebelum statement Lua pertama.

    Banyak file leakers berisi baris judul seperti ``By LeakD - leakd.fr``
    yang bukan Lua sama sekali; parser menolaknya dengan
    ``1: Incomplete statement`` sebelum mencapai kode valid berikutnya.
    Hanya baris di paling awal yang disentuh, dan berhenti pada baris
    pertama yang terlihat seperti awal statement Lua (ident, kata kunci,
    komentar, string, atau tanda baca pembuka).
    """
    idx = 0
    total = len(lines)
    while idx < total:
        stripped = lines[idx].strip()
        if not stripped:
            idx += 1
            continue
        if stripped.startswith("--"):
            break
        if _LUA_PROLOGUE_RE.match(stripped):
            break
        idx += 1
    return lines[idx:]


def _strip_leading_comments(content: str) -> str:
    lines = _strip_text_prologue(content.splitlines())
    while lines and (not lines[0].strip() or lines[0].strip().startswith("--")):
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines)


_DTC_GLOBAL_STUBS: list[tuple[re.Pattern, str]] = []  # tidak ada lagi patch kode sumber


def _inject_dtc_stubs(code: str) -> str:
    lines: list[str] = []
    for pat, stub in _DTC_GLOBAL_STUBS:
        if pat.search(code):
            lines.append(stub)
    if not lines:
        return code
    return "\n".join(lines) + "\n" + code


def _apply_dtc_source_patches(code: str) -> str:
    code = re.sub(r'(?<![a-zA-Z0-9_])-1e-3[0-9]{2}\b', '-0.0', code)
    code = re.sub(r'\blocal\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*(hookfunction|replaceclosure)\s*\(', r'local \1; \1 = \2(', code)
    return code


def _normalize_lua_input(lua_code: str) -> str:
    if not lua_code:
        return ""
    code = lua_code.replace("\ufeff", "")
    code = code.replace("\r\n", "\n").replace("\r", "\n")
    code = code.replace("\u2028", "\n").replace("\u2029", "\n")
    code = re.sub(r"^\s*```(?:lua|luau|txt)?\s*", "", code, flags=re.I)
    code = re.sub(r"\s*```\s*$", "", code)
    code = "\n".join(_strip_text_prologue(code.splitlines()))
    code = _apply_dtc_source_patches(code.strip())
    code = _inject_dtc_stubs(code)
    if code and not code.endswith("\n"):
        code += "\n"
    return code


def _make_dump_attempts(lua_code: str):
    normalized = _normalize_lua_input(lua_code)
    attempts = [("direct", normalized)]
    if len(normalized) < 100_000:
        compact = "\n".join(line for line in normalized.splitlines() if line.strip())
        if compact:
            if not compact.endswith("\n"):
                compact += "\n"
            if compact != normalized:
                attempts.append(("compact", compact))
    if normalized.startswith("return "):
        ret_body = normalized[7:].strip()
        if ret_body and not ret_body.endswith("\n"):
            ret_body += "\n"
        if ret_body:
            attempts.append(("return-body", ret_body))

    try:
        pre_decoded = _pre_decode_lua_layers(lua_code)
        for label, decoded_src in pre_decoded:
            if decoded_src and decoded_src.strip():
                norm_dec = _normalize_lua_input(decoded_src)
                if norm_dec:
                    attempts.append((f"pre-decode:{label}", norm_dec))
    except Exception:
        pass

    seen = set()
    unique = []
    for name, code in attempts:
        if not code:
            continue
        key = hashlib.sha256(code.encode("utf-8", errors="replace")).hexdigest()
        if key in seen:
            continue
        seen.add(key)
        unique.append((name, code))
    return unique or [("direct", lua_code or "")]


def _vm_finished_without_dump(log_text: str) -> bool:
    text = log_text or ""
    if re.search(r"\berror:|\[FAILED\]|\[DUMPER_FAILED\]|exception|timeout|syntax", text, re.I):
        return False
    return bool(re.search(r"done:\s*lines=0\s+remotes=0\s+strings=0", text))


def _tail_lines(text: str, limit: int = 18) -> str:
    lines = [line for line in (text or "").splitlines() if line.strip()]
    return "\n".join(lines[-limit:])


def _short_error(text: str, limit: int = 900) -> str:
    if not text:
        return "Dump failed: execution produced no output."
    lines = []
    preferred = []
    skip_rest = False
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if "Original source snapshot" in line:
            skip_rest = True
            continue
        if skip_rest:
            continue
        if line.startswith("===") or line.startswith("---"):
            continue
        if line.startswith("File:") or line.startswith("Processing ") or line.startswith("Report saved") or line.startswith("Saved "):
            continue
        if "CONSTANTS" in line or line == "--- TRACE ---":
            continue
        lines.append(line)
        if re.search(r"failed|error|exception|timeout|syntax|cannot|unsupported|DUMPER_FAILED|attempt|denied|bad argument|limit", line, re.I):
            preferred.append(line)
    selected = preferred[-6:] if preferred else lines[-6:]
    if not selected:
        return "Dump failed: execution produced no output."
    compact = "\n".join(selected)
    return compact[:limit]


def _format_engine_error(line: str) -> str:
    """Keep the user-visible cause while dropping host/trace implementation detail."""
    text = (line or "").strip()
    if not text or re.search(r"(?:Stack Begin|Stack End|stack traceback|^Script\s|OUTPUT_REDACTED)", text, re.I):
        return ""
    chunk_pat = re.compile(
        r"^(?:\[string\s+\"[^\"]*\"\]|\[internal\]|engine|bypassed|script(?:_top|_all|_main)?|Obfuscated_Script|Script|dumper2_target|dumper2_stage)(?::\d+)?:\s*",
        re.I,
    )
    prefix_pat = re.compile(
        r"^(?:"
        r"\[out_\d+\]\s*"
        r"|--\s*(?:Runtime|Load Error|Syntax Error):\s*"
        r"|\[(?:bypass|compat|env|internal|dumper|dumper2|DUMPER_FAILED|CRITICAL\s+ERROR)\]\s*"
        r"|(?:runtime|syntax|compile|load|lua|parse)\s+error:\s*"
        r"|error:\s*"
        r")",
        re.I,
    )
    for _ in range(8):
        prev = text
        text = prefix_pat.sub("", text)
        text = chunk_pat.sub("", text)
        text = re.sub(r"^\[internal\]\s*", "", text)
        if text == prev:
            break
    return text.strip()


def _log_excerpt(text: str, limit: int = 900) -> str:
    if not text:
        return "no output"
    if "[DUMPER_SUCCESS]" in text and "=== Trace fallback ===" in text:
        text = text.split("=== Trace fallback ===", 1)[0]

    _TB_FRAME = re.compile(r"stack\s+traceback", re.I)

    all_lines = [raw.strip() for raw in text.splitlines()]

    errors: list[str] = []
    seen: set[str] = set()
    in_traceback = False

    i = 0
    while i < len(all_lines):
        line = all_lines[i]
        i += 1

        if not line:
            in_traceback = False
            continue

        if in_traceback:
            if re.match(r"^(?:===|\[DUMPER|\[bypass|\[compat|\[env|\[guard|\[canary)", line):
                in_traceback = False
            continue

        if not _looks_like_real_error(line):
            continue

        if _TB_FRAME.search(line):
            is_sandbox = False
            for j in range(i, min(i + 8, len(all_lines))):
                peek = all_lines[j].strip()
                if not peek:
                    break
                if _is_sandbox_noise(peek):
                    is_sandbox = True
                    break
            in_traceback = True
            if is_sandbox:
                continue

        if _is_sandbox_noise(line):
            continue

        fmt_line = _format_engine_error(line)
        if not fmt_line:
            continue
        norm_key = fmt_line.lower()
        if norm_key in seen:
            continue
        seen.add(norm_key)
        errors.append(fmt_line)

    if not errors:
        fallback_lines = []
        for raw in all_lines:
            if not raw or raw.startswith("===") or raw.startswith("---"):
                continue
            if _is_sandbox_noise(raw):
                continue
            cleaned = _format_engine_error(raw)
            if cleaned and cleaned not in fallback_lines:
                fallback_lines.append(cleaned)
        if fallback_lines:
            return fallback_lines[-1][:limit]
        return "no output"

    _META_ERR = re.compile(r"^(?:Overall deadline reached|overall timeout|Dumper timeout|Process timeout)", re.I)
    for err in errors:
        if not _META_ERR.search(err):
            return err[:limit]
    return errors[0][:limit]


_JUNK_DUMP_LINE_RE = re.compile(
    r"^\s*pcall\(\s*function\(\)\s*[A-Za-z_]\w*\s*\.\s*__type\s*=\s*[A-Za-z_]\w*\s*end\s*\)\s*;?\s*$"
)


def _strip_junk_dump_lines(text: str) -> str:
    """Buang baris internal engine yang bocor ke output (assignment __type
    terbungkus pcall). Baris seperti ini bukan bagian dump asli; bila dump
    asli ikut ter-capture, sisanya tetap utuh."""
    keep = [ln for ln in (text or "").splitlines() if not _JUNK_DUMP_LINE_RE.match(ln)]
    return "\n".join(keep).strip("\n")


def _dump_content_is_usable(content: str) -> bool:
    text = (content or "").strip()
    if not text or _count_real_lines(text) <= 0:
        return False
    if re.search(r"(?im)^\s*(?:--\s*)?(?:Runtime|Load Error):", text):
        return False
    if re.search(r"(?im)^\s*(?:ERROR|DUMPER_FAILED):", text):
        return False
    # Output yang hanya berisi baris internal engine yang bocor bukan dump.
    if not _strip_junk_dump_lines(text).strip():
        return False
    real = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("--")]
    if real and all(_JUNK_DUMP_LINE_RE.match(ln) for ln in real):
        return False
    return True


def _score_dump(code: str) -> int:
    if not code:
        return 0
    real_lines = _count_real_lines(code)
    bonus = 0
    patterns = (
        "game:GetService", "Instance.new", ":Connect", ":FireServer", "loadstring",
        "request(", "HttpGet", "local ", "function", "task.", "workspace"
    )
    for pattern in patterns:
        bonus += code.count(pattern) * 4
    penalty = code.count("-- Runtime:") * 5 + code.count("-- Load Error:") * 10
    return real_lines * 10 + min(len(code) // 120, 300) + bonus - penalty


def _make_result_file(text: str, filename: str):
    data = text.encode("utf-8", errors="replace")
    if len(data) > MAX_RESULT_BYTES:
        notice = (
            "\n\n-- [kenV1] Output truncated to fit Discord upload limit (middle omitted).\n"
        ).encode("utf-8")
        keep_each = max(1, (MAX_RESULT_BYTES - len(notice)) // 2)
        data = data[:keep_each] + notice + data[-keep_each:]
    return discord.File(BytesIO(data), filename=filename)


_URL_LIB_HINTS = (
    ("rayfield", "Rayfield"), ("fluent", "Fluent"), ("orion", "OrionLib"),
    ("kavo", "Kavo"), ("linoria", "Linoria"), ("windui", "WindUI"),
    ("venyx", "Venyx"), ("sirius", "Sirius"), ("iris", "Iris"),
    ("roact", "Roact"), ("fusion", "Fusion"), ("janitor", "Janitor"),
    ("trove", "Trove"), ("maid", "Maid"), ("signal", "Signal"),
    ("promise", "Promise"), ("hydroxide", "Hydroxide"), ("simplespy", "SimpleSpy"),
    ("remotespy", "RemoteSpy"), ("topbar", "TopbarPlus"), ("cmdr", "Cmdr"),
)

_LUA_KEYWORDS = frozenset({
    "and", "break", "do", "else", "elseif", "end", "false", "for", "function",
    "if", "in", "local", "nil", "not", "or", "repeat", "return", "then",
    "true", "until", "while", "continue", "export", "type",
})

_GENERIC_VAR_RE = re.compile(
    r"^(?:_?(?:v|u|p|a|t|f|s|n|b|var|obj|tbl|fn|str|num|val|res|ret|mod|lib|arg|local|_local)\d+|L_\d+_?|l_[A-Za-z0-9_]+_\d+|_[A-Z]?\d+)$"
)

_HTTP_CALL_RE = re.compile(
    r'^(?P<indent>[ \t]*)(?:local\s+(?P<var>[A-Za-z_]\w*)\s*=\s*)?(?P<call>(?:game:(?:HttpGet|HttpGetAsync)|HttpService:GetAsync)\(\s*(?P<q>["\'])(?P<url>https?://[^"\']+)(?P=q)\s*\))\s*;?\s*$'
)

_URL_COMMENT_RE = re.compile(r'^\s*--\s*https?://\S+\s*$')


def _to_camel_ident(raw: str, default: str = "value") -> str:
    chunks = re.findall(r"[A-Za-z0-9]+", raw or "")
    if not chunks:
        return default
    parts: list[str] = []
    for chunk in chunks:
        sub = re.findall(r"[A-Z]+(?=[A-Z][a-z0-9]|[0-9]|$)|[A-Z]?[a-z]+|[0-9]+", chunk)
        parts.extend(sub or [chunk])
    if not parts:
        return default
    head = parts[0].lower()
    rest = [p[0].upper() + p[1:].lower() for p in parts[1:] if p]
    ident = re.sub(r"^[^A-Za-z_]+", "", head + "".join(rest))
    if not ident or ident in _LUA_KEYWORDS:
        return default
    return ident[:32]


def _extract_lib_name_from_url(url: str) -> tuple[bool, str]:
    low = (url or "").lower()
    for pat, name in _URL_LIB_HINTS:
        if pat in low:
            return True, name
    tail = re.sub(r"\?.*$", "", url or "").rstrip("/").rsplit("/", 1)[-1]
    tail = re.sub(r"\.luau?$", "", tail, flags=re.I)
    clean = re.sub(r"[^A-Za-z0-9_]", "", tail).lstrip("0123456789")
    if not clean or clean in _LUA_KEYWORDS or len(clean) > 28:
        clean = "Library"
    is_lib = any(k in low for k in ("library", "uilib", "ui.lua", "/ui/", "gui.lua", "module"))
    return is_lib, clean


def _lex_lua_tokens(src: str) -> list[tuple[str, str]]:
    tokens: list[tuple[str, str]] = []
    n = len(src)
    i = 0
    while i < n:
        ch = src[i]
        if src.startswith("--", i):
            eq_match = re.match(r"--\[(=*)\[", src[i:])
            if eq_match:
                close_seq = "]" + eq_match.group(1) + "]"
                end = src.find(close_seq, i + len(eq_match.group(0)))
                j = end + len(close_seq) if end != -1 else n
                tokens.append(("comment", src[i:j]))
                i = j
                continue
            end = src.find("\n", i)
            j = end if end != -1 else n
            tokens.append(("comment", src[i:j]))
            i = j
            continue
        if ch in ('"', "'"):
            q = ch
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == q:
                    j += 1
                    break
                if src[j] == "\n":
                    break
                j += 1
            tokens.append(("string", src[i:j]))
            i = j
            continue
        if ch == "[":
            eq_match = re.match(r"\[(=*)\[", src[i:])
            if eq_match:
                close_seq = "]" + eq_match.group(1) + "]"
                end = src.find(close_seq, i + len(eq_match.group(0)))
                j = end + len(close_seq) if end != -1 else n
                tokens.append(("string", src[i:j]))
                i = j
                continue
        if ch == "\n":
            tokens.append(("nl", "\n"))
            i += 1
            continue
        if ch in " \t\r":
            j = i + 1
            while j < n and src[j] in " \t\r":
                j += 1
            tokens.append(("ws", " "))
            i = j
            continue
        if ch.isalpha() or ch == "_":
            j = i + 1
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            tokens.append(("word", src[i:j]))
            i = j
            continue
        if ch.isdigit():
            j = i + 1
            while j < n and (src[j].isalnum() or src[j] in "._"):
                j += 1
            tokens.append(("num", src[i:j]))
            i = j
            continue
        tokens.append(("sym", ch))
        i += 1
    return tokens


def _infer_rhs_var_name(rhs_text: str, following_lines: list[str], old_name: str) -> str | None:
    m = re.search(r'game:(?:GetService|FindService)\(\s*(["\'])([A-Za-z_]\w*)\1\s*\)', rhs_text)
    if m:
        return m.group(2)
    m = re.search(r'loadstring\(\s*game:(?:HttpGet|HttpGetAsync)\(\s*(["\'])(https?://[^"\']+)\1\s*\)\s*\)', rhs_text)
    if m:
        _, lib_name = _extract_lib_name_from_url(m.group(2))
        return lib_name
    m = re.search(r'Instance\.new\(\s*(["\'])([A-Za-z_]\w*)\1', rhs_text)
    if m:
        cls_name = m.group(2)
        name_pat = re.compile(rf'^\s*{re.escape(old_name)}\s*\.\s*Name\s*=\s*(["\'])([^"\']+)\1')
        for fl in following_lines[:15]:
            nm = name_pat.match(fl)
            if nm:
                cand = _to_camel_ident(nm.group(2), "")
                if cand:
                    return cand
        return _to_camel_ident(cls_name, "instance")
    m = re.search(r':(?:WaitForChild|FindFirstChild|FindFirstChildOfClass|FindFirstChildWhichIsA)\(\s*(["\'])([^"\']+)\1', rhs_text)
    if m:
        return _to_camel_ident(m.group(2), "child")
    if ".LocalPlayer" in rhs_text:
        return "localPlayer"
    if ".Character" in rhs_text and ".CharacterAdded" not in rhs_text:
        return "character"
    if ":Connect(" in rhs_text or ":Once(" in rhs_text:
        return "connection"
    if "TweenService:Create(" in rhs_text:
        return "tween"
    if rhs_text.startswith("Vector3.new"):
        return "vec3"
    if rhs_text.startswith("Vector2.new"):
        return "vec2"
    if rhs_text.startswith("CFrame.new") or rhs_text.startswith("CFrame.Angles"):
        return "cframe"
    if rhs_text.startswith("Color3."):
        return "color"
    if rhs_text.startswith("UDim2."):
        return "size"
    if rhs_text.startswith("TweenInfo.new"):
        return "tweenInfo"
    if rhs_text.startswith("OverlapParams.new"):
        return "overlapParams"
    if rhs_text.startswith("RaycastParams.new"):
        return "rayParams"
    if rhs_text.startswith("function(") or rhs_text.startswith("function "):
        return "callback"
    if rhs_text.startswith("{"):
        return "config"
    if re.match(r'^["\']https?://', rhs_text):
        return "url"
    return None


def _auto_rename_lua_vars(src: str) -> str:
    tokens = _lex_lua_tokens(src)
    if not tokens:
        return src

    lines: list[list[tuple[str, str]]] = [[]]
    for kind, val in tokens:
        if kind == "nl":
            lines.append([])
        else:
            lines[-1].append((kind, val))

    line_texts = ["".join(v for _, v in lt) for lt in lines]
    used_names: set[str] = set(_LUA_KEYWORDS)
    for kind, val in tokens:
        if kind == "word" and not _GENERIC_VAR_RE.match(val):
            used_names.add(val)

    def _alloc_name(base: str) -> str:
        if base not in used_names:
            used_names.add(base)
            return base
        idx = 2
        while f"{base}{idx}" in used_names:
            idx += 1
        cand = f"{base}{idx}"
        used_names.add(cand)
        return cand

    rename_plan: list[tuple[int, str, str]] = []
    local_decl_re = re.compile(r'^\s*local\s+([A-Za-z_]\w*)\s*=\s*(.+?)\s*;?\s*$')
    for li, lt in enumerate(line_texts):
        if lt.lstrip().startswith("--"):
            continue
        m = local_decl_re.match(lt)
        if not m:
            continue
        var_name, rhs = m.group(1), m.group(2)
        is_generic = bool(_GENERIC_VAR_RE.match(var_name))
        is_short_service = bool(
            re.search(r'game:(?:GetService|FindService)\(', rhs)
            and len(var_name) <= 4
            and var_name != "game"
        )
        is_auto_inst = False
        cls_camel = ""
        m_cls = re.search(r'Instance\.new\(\s*(["\'])([A-Za-z_]\w*)\1', rhs)
        if m_cls:
            cls_nm = m_cls.group(2)
            cls_camel = _to_camel_ident(cls_nm, "")
            cls_legacy = cls_nm[0].lower() + cls_nm[1:] if cls_nm else ""
            if cls_camel and re.fullmatch(
                rf"(?:{re.escape(cls_camel)}|{re.escape(cls_legacy)})\d*",
                var_name,
            ):
                is_auto_inst = True
        if not is_generic and not is_short_service and not is_auto_inst:
            continue
        suggested = _infer_rhs_var_name(rhs, line_texts[li + 1 : li + 16], var_name)
        if not suggested or suggested == var_name:
            continue
        if is_auto_inst and not is_generic and suggested == cls_camel and re.fullmatch(rf"{re.escape(cls_camel)}\d*", var_name):
            continue
        if is_short_service and suggested not in used_names:
            used_names.add(suggested)
            new_name = suggested
        else:
            new_name = _alloc_name(suggested)
        rename_plan.append((li, var_name, new_name))

    if not rename_plan:
        return src

    active_maps: list[dict[str, str]] = [{} for _ in lines]
    for decl_li, old_name, new_name in rename_plan:
        for j in range(decl_li, len(lines)):
            active_maps[j][old_name] = new_name

    out_chunks: list[str] = []
    for li, ltoks in enumerate(lines):
        rmap = active_maps[li]
        if not rmap:
            out_chunks.append(line_texts[li])
            continue
        sig_positions = [idx for idx, (k, _) in enumerate(ltoks) if k not in ("ws", "comment")]
        sig_pos_lookup = {idx: pos for pos, idx in enumerate(sig_positions)}
        rebuilt: list[str] = []
        for idx, (kind, val) in enumerate(ltoks):
            if kind == "word" and val in rmap:
                pos = sig_pos_lookup.get(idx, -1)
                prev_tok = ltoks[sig_positions[pos - 1]] if pos > 0 else ("", "")
                next_tok = ltoks[sig_positions[pos + 1]] if pos + 1 < len(sig_positions) else ("", "")
                is_member = prev_tok[0] == "sym" and prev_tok[1] in (".", ":")
                is_table_key = (
                    prev_tok[0] == "sym" and prev_tok[1] in ("{", ",", ";")
                    and next_tok[0] == "sym" and next_tok[1] == "="
                )
                if not is_member and not is_table_key:
                    rebuilt.append(rmap[val])
                    continue
            rebuilt.append(val)
        out_chunks.append("".join(rebuilt))
    return "\n".join(out_chunks)


def _beautify_dump_output(code: str) -> str:
    if not code or not code.strip():
        return code or ""
    raw_lines = code.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    kept_header = ""
    if raw_lines and raw_lines[0].strip() == GENERATED_HEADER:
        kept_header = GENERATED_HEADER
        raw_lines = raw_lines[1:]

    merged_lines: list[str] = []
    declared_services: set[str] = set()
    seen_url_calls: set[str] = set()
    inst_counts: dict[str, int] = {}
    inst_by_class: dict[str, str] = {}
    declared_vars: set[str] = set()
    i = 0
    total = len(raw_lines)
    while i < total:
        line = raw_lines[i]
        stripped = line.strip()
        if _URL_COMMENT_RE.match(line):
            i += 1
            continue

        m_http = _HTTP_CALL_RE.match(line)
        if m_http:
            indent_ws = m_http.group("indent") or ""
            var_name = m_http.group("var")
            call_expr = m_http.group("call")
            url = m_http.group("url")
            j = i + 1
            consumed_next = False
            while j < total and not raw_lines[j].strip():
                j += 1
            if j < total:
                nxt = raw_lines[j].strip()
                if _URL_COMMENT_RE.match(nxt) or re.match(r'^loadstring\(\s*["\']?--', nxt):
                    consumed_next = True
                    i = j
            is_lib, lib_name = _extract_lib_name_from_url(url)
            call_stmt = f"loadstring({call_expr})()"
            if var_name:
                if _GENERIC_VAR_RE.match(var_name):
                    var_name = lib_name
                declared_vars.add(var_name)
                stmt = f"{indent_ws}local {var_name} = {call_stmt}"
            elif is_lib:
                declared_vars.add(lib_name)
                stmt = f"{indent_ws}local {lib_name} = {call_stmt}"
            else:
                stmt = f"{indent_ws}{call_stmt}"
            if consumed_next or stmt not in seen_url_calls:
                seen_url_calls.add(stmt)
                merged_lines.append(stmt)
            i += 1
            continue

        m_svc = re.match(r'^([ \t]*)game:(GetService|FindService)\(\s*(["\'])([A-Za-z_]\w*)\3\s*\)\s*;?\s*$', line)
        if m_svc:
            svc_name = m_svc.group(4)
            if svc_name not in declared_services:
                declared_services.add(svc_name)
                declared_vars.add(svc_name)
                merged_lines.append(f'{m_svc.group(1)}local {svc_name} = game:{m_svc.group(2)}("{svc_name}")')
            i += 1
            continue

        m_svc_decl = re.match(r'^\s*local\s+([A-Za-z_]\w*)\s*=\s*game:(?:GetService|FindService)\(\s*(["\'])([A-Za-z_]\w*)\2\s*\)', line)
        if m_svc_decl:
            declared_vars.add(m_svc_decl.group(1))
            declared_services.add(m_svc_decl.group(3))

        m_inst_decl = re.match(r'^\s*local\s+([A-Za-z_]\w*)\s*=\s*Instance\.new\(\s*(["\'])([A-Za-z_]\w*)\2', line)
        if m_inst_decl:
            declared_vars.add(m_inst_decl.group(1))
            inst_by_class[m_inst_decl.group(3)] = m_inst_decl.group(1)

        m_inst = re.match(r'^([ \t]*)(Instance\.new\((.+)\))\s*;?\s*$', line)
        if m_inst:
            cls_match = re.match(r'^\s*(["\'])([A-Za-z_]\w*)\1', m_inst.group(3))
            cls_name = cls_match.group(2) if cls_match else ""
            base = _to_camel_ident(cls_name, "instance") if cls_name else "instance"
            cnt = inst_counts.get(base, 0) + 1
            inst_counts[base] = cnt
            var = base if cnt == 1 else f"{base}{cnt}"
            declared_vars.add(var)
            if cls_name:
                inst_by_class[cls_name] = var
            merged_lines.append(f"{m_inst.group(1)}local {var} = {m_inst.group(2)}")
            i += 1
            continue

        m_bare_call = re.match(r'^([ \t]*)([A-Za-z_]\w*)(:[A-Za-z_]\w*\(.*\)\s*;?\s*)$', line)
        if m_bare_call and m_bare_call.group(2) in inst_by_class and m_bare_call.group(2) not in declared_vars:
            line = f"{m_bare_call.group(1)}{inst_by_class[m_bare_call.group(2)]}{m_bare_call.group(3)}"

        if stripped or (merged_lines and merged_lines[-1] != ""):
            merged_lines.append(line)
        i += 1

    body = "\n".join(merged_lines).strip()
    body = _strip_junk_dump_lines(body)
    if body:
        body = _auto_rename_lua_vars(body)
        formatted = _beautify_lua_fallback(body)
        if formatted:
            body = formatted
        try:
            body = renamer.polish(body, _lex_lua_tokens, _LUA_KEYWORDS)
        except Exception as exc:
            print(f"[kenV3 | envlogger] renamer dilewati: {exc}")
    if kept_header:
        return f"{kept_header}\n{body}" if body else kept_header
    return body


def _with_generated_header(text: str) -> str:
    clean = _beautify_dump_output((text or "").strip())
    if clean.startswith(GENERATED_HEADER):
        return clean
    return f"{GENERATED_HEADER}\n{clean}" if clean else GENERATED_HEADER


def _normalize_raw_url(url: str) -> str:
    u = url.strip().strip("<>").strip().rstrip("/")
    try:
        p = urlparse(u)
        host = (p.netloc or "").lower()
        path = p.path or ""
    except Exception:
        return u

    if host in ("pastebin.com", "www.pastebin.com"):
        if "/raw/" not in path and path.strip("/"):
            return f"https://pastebin.com/raw/{path.strip('/').split('/')[-1]}"
    if host in ("hastebin.com", "www.hastebin.com", "hasteb.in", "haste.zneix.eu"):
        if not path.startswith("/raw/") and path.strip("/"):
            return f"https://{host}/raw/{path.strip('/').split('/')[-1]}"
    if host == "pastefy.app":
        if not u.endswith("/raw"):
            return u + "/raw"
    if host == "paste.rs":
        if not u.endswith("/raw"):
            return u + "/raw"
    if host in ("gist.github.com",) and "/raw" not in path:
        return u + "/raw"
    if host == "github.com" and "/blob/" in path:
        return (
            "https://raw.githubusercontent.com/"
            + path.replace("/blob/", "/", 1).lstrip("/")
        )
    if host in ("gitlab.com",) and "/-/blob/" in path:
        return u.replace("/-/blob/", "/-/raw/", 1)
    if host == "bitbucket.org" and "/src/" in path:
        return u.replace("/src/", "/raw/", 1)
    return u


async def _fetch_raw_url(url: str, max_bytes: int = 10 * 1024 * 1024) -> str | None:
    url = url.strip().strip("<>").strip()
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower().rstrip(".")
    if parsed.scheme != "https" or not host or parsed.username or parsed.password:
        return None
    if host in {"localhost", "localhost.localdomain", "metadata.google.internal"}:
        return None
    try:
        host_ip = ipaddress.ip_address(host)
        if host_ip.is_private or host_ip.is_loopback or host_ip.is_link_local or host_ip.is_reserved or host_ip.is_multicast:
            return None
    except ValueError:
        try:
            addresses = await asyncio.get_running_loop().run_in_executor(
                None, lambda: socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            )
            for address in addresses:
                resolved = ipaddress.ip_address(address[4][0])
                if resolved.is_private or resolved.is_loopback or resolved.is_link_local or resolved.is_reserved or resolved.is_multicast:
                    return None
        except (OSError, ValueError):
            return None
    timeout = aiohttp.ClientTimeout(total=20)
    headers = {
        "User-Agent": "kenV3 | envlogger",
        "Accept": "text/plain, text/*;q=0.9, */*;q=0.8",
    }
    try:
        async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
            async with session.get(url, allow_redirects=True) as resp:
                if resp.status >= 400:
                    return None
                ct = resp.headers.get("Content-Type", "")
                if "text/html" in ct:
                    return None
                data = await resp.content.read(max_bytes + 1)
                if len(data) > max_bytes:
                    return None
                text = data.decode("utf-8", errors="replace")
                if text.lstrip().startswith(("<!DOCTYPE", "<html", "<!doctype")):
                    return None
                return text
    except Exception:
        return None


async def _create_raw_paste(text: str) -> str | None:
    timeout = aiohttp.ClientTimeout(total=4)
    headers = {
        "User-Agent": "kenV3 | envlogger",
        "Accept": "application/json, text/plain;q=0.9, */*;q=0.8",
    }
    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        try:
            payload = {
                "title": "kenV3 | envlogger.lua",
                "content": text,
                "visibility": "UNLISTED",
                "type": "PASTE",
            }
            async with session.post("https://pastefy.app/api/v2/paste", json=payload) as resp:
                body = await resp.text()
                if resp.status < 300:
                    data = json.loads(body)
                    paste = data.get("paste") if isinstance(data, dict) else None
                    paste_id = None
                    if isinstance(paste, dict):
                        paste_id = paste.get("id") or paste.get("_id")
                    if not paste_id and isinstance(data, dict):
                        paste_id = data.get("id") or data.get("_id")
                    if paste_id:
                        return f"https://pastefy.app/{paste_id}/raw"
        except Exception:
            pass

        try:
            async with session.post(
                "https://api.paste.rs",
                data=text.encode("utf-8", errors="replace"),
                headers={"Content-Type": "text/plain; charset=utf-8"},
            ) as resp:
                body = (await resp.text()).strip()
                if resp.status < 300 and body.startswith("http"):
                    return body if body.endswith("/raw") else body.rstrip("/") + "/raw"
        except Exception:
            pass
    return None


_PATH_PATTERNS = [
    re.compile(r'/app/[^\s"\'`\):]*(?::\d+)*'),
    re.compile(r'/home/[^\s"\'`\):]+(?::\d+)*'),
    re.compile(r'/root/[^\s"\'`\):]+(?::\d+)*'),
    re.compile(r'/tmp/[^\s"\'`\):]+(?::\d+)*'),
    re.compile(r'/var/[^\s"\'`\):]+(?::\d+)*'),
    re.compile(r'/etc/[^\s"\'`\):]+(?::\d+)*'),
    re.compile(r'/proc/[^\s"\'`\):]+(?::\d+)*'),
    re.compile(r'/sys/[^\s"\'`\):]+(?::\d+)*'),
    re.compile(r'/nix/store/[^\s"\'`\):]+(?::\d+)*'),
    re.compile(r'/run/[^\s"\'`\):]+(?::\d+)*'),
    re.compile(r'[A-Za-z]:\\[^\s"\'`\)]+'),
    re.compile(r'runner/workspace[^\s"\'`\)]*'),
    re.compile(r'replit\.com/[^\s"\'`\)]*'),
]

_BLOCKED_OUTPUT_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r'total\s+\d',                          re.I), "[DIR_LISTING_REDACTED]"),
    (re.compile(r'^drwx',                               re.M), "[DIR_LISTING_REDACTED]"),
    (re.compile(r'^-rwx',                               re.M), "[DIR_LISTING_REDACTED]"),
    (re.compile(r'^[dD]irectory of ',                   re.M), "[DIR_LISTING_REDACTED]"),
    (re.compile(r'[Vv]olume in drive'),                        "[DIR_LISTING_REDACTED]"),
    (re.compile(r'(?:TOKEN|SECRET|PASSWORD|API_KEY|WEBHOOK|PRIVATE_KEY|ACCESS_KEY|AUTH_TOKEN)\s*=\s*\S+', re.I),
                                                               "[CREDENTIAL_REDACTED]"),
    (re.compile(r'[MNO][A-Za-z0-9]{23,25}\.[A-Za-z0-9_\-]{6}\.[A-Za-z0-9_\-]{27,}'),
                                                               "[DISCORD_TOKEN_REDACTED]"),
    (re.compile(r'discord(?:app)?\.com/api/webhooks/\S+', re.I),
                                                               "[WEBHOOK_REDACTED]"),
    (re.compile(r'ghp_[A-Za-z0-9]{36,}'),                     "[GITHUB_TOKEN_REDACTED]"),
    (re.compile(r'gho_[A-Za-z0-9]{36,}'),                     "[GITHUB_TOKEN_REDACTED]"),
    (re.compile(r'ghs_[A-Za-z0-9]{36,}'),                     "[GITHUB_TOKEN_REDACTED]"),
    (re.compile(r'ghr_[A-Za-z0-9]{36,}'),                     "[GITHUB_TOKEN_REDACTED]"),
    (re.compile(r'github_pat_[A-Za-z0-9_]{40,}'),             "[GITHUB_TOKEN_REDACTED]"),
    (re.compile(r'sk-[A-Za-z0-9]{32,}'),                      "[API_KEY_REDACTED]"),
    (re.compile(r'(?:BEGIN|END)\s+(?:RSA\s+)?(?:OPENSSH\s+)?PRIVATE\s+KEY', re.I),
                                                               "[PRIVATE_KEY_REDACTED]"),
    (re.compile(r'(?:BEGIN|END)\s+CERTIFICATE', re.I),        "[CERT_REDACTED]"),
    (re.compile(r'\bSHELL\s*=\s*\S+'),                        "[ENV_REDACTED]"),
    (re.compile(r'\bPATH\s*=\s*/\S+'),                        "[ENV_REDACTED]"),
    (re.compile(r'\bHOME\s*=\s*/\S+'),                        "[ENV_REDACTED]"),
    (re.compile(r'\bUSER\s*=\s*\S+'),                         "[ENV_REDACTED]"),
    (re.compile(r'os\.getenv\s*\('),                                    "[GETENV_REDACTED]"),
    (re.compile(r'os\.execute\s*\('),                                   "[EXECUTE_REDACTED]"),
    (re.compile(r'io\.popen\s*\('),                                     "[POPEN_REDACTED]"),
    (re.compile(r'C:\\[Uu]sers\\[^\s]{1,60}'),                         "[PATH_REDACTED]"),
    (re.compile(r'C:\\[Dd]ownloads\\[^\s]{0,60}'),                     "[PATH_REDACTED]"),
    (re.compile(r'(?:^|[^A-Za-z0-9_])\.(?:env|acl\.json|engine_integrity\.json)\b', re.I),
                                                                        "[INTERNAL_REDACTED]"),
    (re.compile(r'\bproxyTable\b'),                                     "[INTERNAL_REDACTED]"),
    (re.compile(r'\b_CFunctionSet\b'),                                  "[INTERNAL_REDACTED]"),
    (re.compile(r'\bioLibrary\b'),                                      "[INTERNAL_REDACTED]"),
    (re.compile(r'\bosLibrary\b'),                                      "[INTERNAL_REDACTED]"),
    (re.compile(r'\berrorFunction\b'),                                  "[INTERNAL_REDACTED]"),
    (re.compile(r'\bgetMetatableFunction\b'),                           "[INTERNAL_REDACTED]"),
    (re.compile(r'\brawEqualFunction\b'),                               "[INTERNAL_REDACTED]"),
    (re.compile(r'\btoStringFunction\b'),                               "[INTERNAL_REDACTED]"),
    (re.compile(r'\btableUnpackFunction\b'),                            "[INTERNAL_REDACTED]"),
    (re.compile(r'\bdumperState\b'),                                    "[INTERNAL_REDACTED]"),
    (re.compile(r'\bMIN_DEOBF_LENGTH\b'),                               "[INTERNAL_REDACTED]"),
    (re.compile(r'\[Dumper\]'),                                         "[INTERNAL_REDACTED]"),
    (re.compile(r'\b_HOOKOP\b'),                                        "[INTERNAL_REDACTED]"),
    (re.compile(r'__DUMPER_REAL_IO_OPEN'),                              "[INTERNAL_REDACTED]"),
    (re.compile(r'__BYPASS_VERBOSE'),                                   "[INTERNAL_REDACTED]"),
    (re.compile(r'\b_bypassOnReset\b'),                                 "[INTERNAL_REDACTED]"),
    (re.compile(r'\b_native_debug\b'),                                  "[INTERNAL_REDACTED]"),
    (re.compile(r'\b_installAntiTamperWrappers\b'),                     "[INTERNAL_REDACTED]"),
    (re.compile(r'\b_restricted_open\b'),                               "[INTERNAL_REDACTED]"),
    (re.compile(r'flamedumper', re.I),                                  "[INTERNAL_REDACTED]"),
    (re.compile(r'_PHYS_IO_OPEN'),                                      "[INTERNAL_REDACTED]"),
    (re.compile(r'\x1bLua'),                                            "[BYTECODE_REDACTED]"),
    (re.compile(r'string\.dump', re.I),                                 "[BYTECODE_REDACTED]"),
]

_INTERNAL_SCRIPT_PATTERNS = [
    re.compile(r"\b(?:dumper|dumper2|bypass|revea|lua_runner|lua_runtime|lune_runner|"
               r"lune_sandbox_runner|roblox_api_registry|deobfuscator|source_guard|"
               r"bot|main|keep_alive|regression_check|test_supervisor|"
               r"dump_luraph|patch_and_dump_v92|trace_to_lua|patch_dump|"
               r"lua51_decompile)\.(?:lua|luau|py)\b", re.I),
    re.compile(r"\b(?:requirements\.txt|package\.json|metadata\.json)\b", re.I),
    re.compile(r'\[string\s+"[^"]*"\]'),
]


def _redact_internals(text: str) -> str:
    if not text:
        return text
    for pat in _INTERNAL_SCRIPT_PATTERNS:
        text = pat.sub("[internal]", text)
    text = re.sub(r"\[internal\]:\d+:\s*", "[internal] ", text)
    return text


def _strip_lua_comments(src: str) -> str:
    src = re.sub(r'--\[=*\[.*?\]=*\]', ' ', src, flags=re.DOTALL)
    src = re.sub(r'--[^\n]*', ' ', src)
    return src

def _extract_string_contents(src: str) -> list[str]:
    out: list[str] = []
    for m in re.finditer(r'\[=*\[(.*?)\]=*\]', src, re.DOTALL):
        out.append(m.group(1))
    for m in re.finditer(r'"((?:[^"\\]|\\.)*)"', src):
        out.append(m.group(1))
    for m in re.finditer(r"'((?:[^'\\]|\\.)*)'", src):
        out.append(m.group(1))
    return out

def _decode_escapes(s: str) -> str:
    s = re.sub(r'\\x([0-9a-fA-F]{2})',
               lambda m: chr(int(m.group(1), 16)), s)
    s = re.sub(r'\\(\d{1,3})',
               lambda m: chr(min(int(m.group(1)), 255)), s)
    s = re.sub(r'\\u([0-9a-fA-F]{4})',
               lambda m: chr(int(m.group(1), 16)), s)
    return s

_DANGER_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r'\bos\.(?:execute|exit|remove|rename|getenv)\b'),                 "os.* shell call"),
    (re.compile(r'\bio\.(?:popen|open|lines|input|output|read)\b'),                "io.* shell/fs call"),
    (re.compile(r'\bdebug\.(?:sethook|getlocal|setlocal|getregistry)\b'),
                                                                                    "debug.* library abuse"),
    (re.compile(r'discord(?:app)?\.com/api/webhooks/', re.I),                      "Discord webhook exfil"),
    (re.compile(r'(?:curl|wget)\s+https?://', re.I),                               "curl/wget exfil"),
    (re.compile(r'\bdofile\s*\(|\bloadfile\s*\('),                                 "dofile/loadfile"),
    (re.compile(r'\bpackage\s*\.\s*loadlib\b'),                                    "package.loadlib"),
    (re.compile(r'/etc/(?:passwd|shadow|hosts|ssh)', re.I),                        "sensitive fs path"),
    (re.compile(r'(?:~|/root|/home)/\.ssh/', re.I),                                "SSH key path probe"),
    (re.compile(r'\bcmd(?:\.exe)?\b', re.I),                                       "cmd.exe / shell"),
    (re.compile(r'\bpowershell\b', re.I),                                           "powershell"),
    (re.compile(r'\b(?:nc|ncat|netcat)\s+-', re.I),                                "netcat reverse shell"),
    (re.compile(r'2>(?:/dev/null|nul)', re.I),                                     "stderr redirect"),
    (re.compile(r'Nz[A-Za-z0-9_\-]{20,}\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+'),    "Discord bot token exfil"),
    (re.compile(r'ghp_[A-Za-z0-9]{36,}'),                                          "GitHub PAT exfil"),
    (re.compile(r'gho_[A-Za-z0-9]{36,}|ghs_[A-Za-z0-9]{36,}'),                   "GitHub OAuth/server token exfil"),
    (re.compile(r'(?:TOKEN|SECRET|PASSWORD|API_KEY|WEBHOOK)\s*=\s*\S+', re.I),    "credential env var exfil"),
    (re.compile(r'BEGIN\s+(?:RSA\s+)?(?:OPENSSH\s+)?PRIVATE\s+KEY', re.I),        "private key exfil"),
    (re.compile(r'\bsk-[A-Za-z0-9]{32,}'),                                         "OpenAI API key exfil"),
    (re.compile(r'require\s*\(\s*["\'](?:socket|http|ffi|posix|luasocket)["\']', re.I),
                                                                                    "dangerous require (network/ffi)"),
    (re.compile(r'\b_G\s*\.\s*(?:os|io|debug|package)\b'),                         "_G.os/io/debug/package access"),
    (re.compile(r'rawget\s*\(\s*_G\s*,\s*["\'](?:io|os|debug|package)["\']'),     "rawget(_G) sandbox escape"),
]

def _scan_decoded(text: str) -> str | None:
    for pat, label in _DANGER_PATTERNS:
        if pat.search(text):
            return label
    return None


def _eval_string_char(src: str) -> str:
    def replacer(m: re.Match) -> str:
        try:
            nums = [int(x.strip()) for x in m.group(1).split(',') if x.strip()]
            return ''.join(chr(n & 0xFF) for n in nums)
        except Exception:
            return m.group(0)
    pat = re.compile(r'(?:string\.char|[^.\w]char)\s*\(\s*([\d,\s]+)\s*\)', re.DOTALL)
    return pat.sub(replacer, src)

def _try_xor_decode(src: str) -> list[str]:
    results: list[str] = []
    tbl_pat = re.compile(r'\{((?:\s*\d{1,3}\s*,\s*){5,}\s*\d{1,3}\s*)\}')
    for m in tbl_pat.finditer(src):
        try:
            nums = [int(x.strip()) for x in m.group(1).split(',') if x.strip()]
        except Exception:
            continue
        if not all(0 <= n <= 255 for n in nums):
            continue
        for key in range(256):
            decoded = ''.join(chr(n ^ key) for n in nums)
            if _scan_decoded(decoded):
                results.append(decoded)
                break
    return results


def _try_table_transforms(src: str) -> list[str]:
    _ATOM_MODS  = {"os", "io", "package", "debug"}
    _ATOM_FUNCS = {
        "execute", "popen", "remove", "rename", "getenv", "exit",
        "loadlib", "setupvalue", "setlocal", "sethook", "getregistry",
    }

    results: list[str] = []

    tbl_pat = re.compile(r'\{((?:\s*\d{1,3}\s*,\s*)*\s*\d{1,3}\s*)\}')

    for m in tbl_pat.finditer(src):
        try:
            nums = [int(x.strip()) for x in m.group(1).split(',') if x.strip()]
        except Exception:
            continue
        if len(nums) < 2:
            continue
        if not all(0 <= n <= 255 for n in nums):
            continue

        rev = list(reversed(nums))

        def _check(seq: list[int]) -> str | None:
            s = ''.join(chr(n) for n in seq)
            if _scan_decoded(s) or s.strip() in _ATOM_MODS or s.strip() in _ATOM_FUNCS:
                return s
            return None

        if hit := _check(nums):
            results.append(hit); continue

        if hit := _check(rev):
            results.append(hit); continue

        if hit := _check([(255 - n) for n in nums]):
            results.append(hit); continue
        if hit := _check([(255 - n) for n in rev]):
            results.append(hit); continue

        found_xor = False
        for key in range(256):
            if hit := _check([n ^ key for n in nums]):
                results.append(hit); found_xor = True; break
            if hit := _check([n ^ key for n in rev]):
                results.append(hit); found_xor = True; break
        if found_xor:
            continue

        found_offset = False
        for k in range(1, 128):
            if hit := _check([(n + k) % 256 for n in nums]):
                results.append(hit); found_offset = True; break
            if hit := _check([(n - k) % 256 for n in nums]):
                results.append(hit); found_offset = True; break
            if hit := _check([(n + k) % 256 for n in rev]):
                results.append(hit); found_offset = True; break
            if hit := _check([(n - k) % 256 for n in rev]):
                results.append(hit); found_offset = True; break
        if found_offset:
            continue

    return results

def _extract_load_args(src: str) -> list[str]:
    results: list[str] = []
    pat = re.compile(
        r'(?:loadstring|load)\s*\(\s*(?:"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\')\s*[,)]',
        re.DOTALL,
    )
    for m in pat.finditer(src):
        results.append(m.group(1) or m.group(2) or "")
    return results

def _expand_bracket_access(src: str) -> str:
    src = re.sub(r'\[\s*["\'](\w+)["\']\s*\]', r'.\1', src)
    return src

def _expand_concat_vars(src: str) -> str:
    assignments: dict[str, str] = {}
    for m in re.finditer(r'\blocal\s+(\w+)\s*=\s*["\']([^"\']{1,40})["\']', src):
        assignments[m.group(1)] = m.group(2)
    if not assignments:
        return src

    def sub_var(m: re.Match) -> str:
        name = m.group(0)
        return f'"{assignments[name]}"' if name in assignments else name
    result = re.sub(r'\b([A-Za-z_]\w*)\b', sub_var, src)

    _adj_concat = re.compile(r'"([^"]*)"\s*\.\.\s*"([^"]*)"')
    for _ in range(8):
        new = _adj_concat.sub(lambda m: f'"{m.group(1)}{m.group(2)}"', result)
        if new == result:
            break
        result = new

    return result


def _expand_g_alias(src: str) -> str:
    for m in re.finditer(r'\blocal\s+(\w+)\s*=\s*_G\b', src):
        alias = re.escape(m.group(1))
        src = re.sub(r'\b' + alias + r'\b', '_G', src)
    return src


def _expand_all_decoded_vars(src: str) -> str:
    assignments: dict[str, str] = {}
    pat = re.compile(
        r'\blocal\s+(\w+)\s*=\s*(?:"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\')'
    )
    for m in pat.finditer(src):
        var_name = m.group(1)
        raw = m.group(2) if m.group(2) is not None else (m.group(3) or "")
        decoded = _decode_escapes(raw)
        assignments[var_name] = decoded
    if not assignments:
        return src

    def sub_var(m: re.Match) -> str:
        name = m.group(0)
        return f'"{assignments[name]}"' if name in assignments else name

    return re.sub(r'\b([A-Za-z_]\w*)\b', sub_var, src)

_HARD_BLOCKS: list[tuple[re.Pattern, str]] = [
    # os.* shell/fs access
    (re.compile(r'\bos\s*\.\s*(?:execute|exit|remove|rename|tmpname|getenv)\b'),
     "os.<func> (shell/fs access)"),
    (re.compile(r'''\bos\s*\[\s*['"](?:execute|exit|remove|rename|tmpname|getenv)['"]\s*\]'''),
     'os["func"] (bracket bypass)'),
    (re.compile(r'\bos\s*\.\s*execute\s*\(', re.I),
     "os.execute() direct call"),
    (re.compile(r'pcall\s*\(\s*os\s*\.\s*execute', re.I),
     "pcall(os.execute) evasion"),
    (re.compile(r'xpcall\s*\(\s*os\s*\.\s*execute', re.I),
     "xpcall(os.execute) evasion"),

    # io.* filesystem/shell
    (re.compile(r'\bio\s*\.\s*(?:popen|open|lines|input|output|read|write|tmpfile)\b'),
     "io.* filesystem/shell call"),
    (re.compile(r'''\bio\s*\[\s*['"](?:popen|open|lines|input|output|read|write|tmpfile)['"]\s*\]'''),
     'io["func"] (bracket bypass)'),
    (re.compile(r'\bio\s*\.\s*popen\s*\(', re.I),
     "io.popen() direct call"),
    (re.compile(r'pcall\s*\(\s*io\s*\.\s*(?:popen|open)', re.I),
     "pcall(io.popen/open) evasion"),

    # rawget / _G sandbox escape
    (re.compile(r'\brawget\s*\(\s*(?:os|io)\s*,\s*["\'](?:execute|popen|open|remove|exit|getenv)["\']'),
     "rawget(os/io) bypass"),
    (re.compile(r'\brawget\s*\(\s*_G\s*,\s*["\'](?:io|os|debug|package)["\']'),
     "rawget(_G, io/os/debug) sandbox escape"),
    (re.compile(r'\brawget\s*\(\s*_G\s*,\s*["\'](?:execute|popen|open|getenv|remove|exit)["\']'),
     "rawget(_G, dangerous func) sandbox escape"),
    (re.compile(r'_G\s*[\[.]\s*["\']?(?:os|io|package)\b'),
     "_G.os/io/package access"),
    (re.compile(r'_G\s*[\[.]\s*["\']?(?:execute|popen|open|remove|rename|getenv|loadlib)\b'),
     "_G.<dangerous func> direct access"),
    (re.compile(r'\bgetfenv\s*\(\s*[01]\s*\)\s*[\[.]', re.I),
     "getfenv(0/1) environment escape"),
    (re.compile(r'\bsetfenv\s*\(', re.I),
     "setfenv() environment override"),

    # dofile / loadfile / package
    (re.compile(r'\b(?:dofile|loadfile)\s*\('), "dofile/loadfile"),
    (re.compile(r'\bpackage\s*\.\s*loadlib\b'), "package.loadlib"),
    (re.compile(r'\brequire\s*\(\s*["\'](?:socket|http|ffi|posix|luasocket|lfs|os|io|curl)["\']', re.I),
     "dangerous require (network/ffi/os module)"),

    # executor file-system API
    (re.compile(r'\breadfile\s*\(', re.I),
     "readfile() executor API: file read attempt"),
    (re.compile(r'\blistfiles\s*\(', re.I),
     "listfiles() executor API: directory enumeration"),
    (re.compile(r'\bwritefile\s*\(', re.I),
     "writefile() executor API: file write attempt"),
    (re.compile(r'\bappendfile\s*\(', re.I),
     "appendfile() executor API: file append attempt"),
    (re.compile(r'\bdelfile\s*\(', re.I),
     "delfile() executor API: file deletion attempt"),
    (re.compile(r'\bdelfolder\s*\(', re.I),
     "delfolder() executor API: folder deletion attempt"),
    (re.compile(r'\bmakefolder\s*\(', re.I),
     "makefolder() executor API: folder creation"),
    (re.compile(r'\bisfile\s*\(', re.I),
     "isfile() executor API: file existence probe"),
    (re.compile(r'\bisfolder\s*\(', re.I),
     "isfolder() executor API: folder existence probe"),

    # sensitive bot filenames being targeted
    (re.compile(r'["\']bypass\.lua["\']', re.I),
     "bypass.lua filename targeted (bot file theft attempt)"),
    (re.compile(r'["\']dumper\.lua["\']', re.I),
     "dumper.lua filename targeted (bot file theft attempt)"),
    (re.compile(r'["\']dumper2\.lua["\']', re.I),
     "dumper2.lua filename targeted (bot file theft attempt)"),
    (re.compile(r'["\']Revea\.lua["\']', re.I),
     "Revea.lua filename targeted (bot file theft attempt)"),
    (re.compile(r'["\']bot\.py["\']', re.I),
     "bot.py filename targeted (bot source theft attempt)"),
    (re.compile(r'["\']lua_runner\.py["\']', re.I),
     "lua_runner.py filename targeted (bot file theft)"),
    (re.compile(r'["\']deobfuscator\.py["\']', re.I),
     "deobfuscator.py filename targeted (bot file theft)"),
    (re.compile(r'["\']main\.py["\']', re.I),
     "main.py filename targeted (bot file theft)"),
    (re.compile(r'["\']keep_alive\.py["\']', re.I),
     "keep_alive.py filename targeted (bot file theft)"),
    (re.compile(r'["\']\.acl\.json["\']', re.I),
     ".acl.json filename targeted (ACL file theft)"),
    (re.compile(r'["\']\.env["\']', re.I),
     ".env filename targeted (secrets theft attempt)"),
    (re.compile(r'["\'][^"\']*\.lua["\'].*readfile|readfile.*["\'][^"\']*\.lua["\']', re.I | re.DOTALL),
     "readfile() targeting a .lua file"),
    (re.compile(r'["\'][^"\']*\.py["\'].*readfile|readfile.*["\'][^"\']*\.py["\']', re.I | re.DOTALL),
     "readfile() targeting a .py file"),
    (re.compile(r'listfiles\s*\(["\']\.?/?["\']', re.I),
     "listfiles() enumerating root/current directory"),
    (re.compile(r'listfiles\s*\(["\'][./\\]*["\']', re.I),
     "listfiles() scanning working directory"),
    (re.compile(r'for\s+\w+\s*[,\s]+\w+\s+in\s+(?:pairs|ipairs)\s*\(\s*listfiles', re.I),
     "looping listfiles() output: directory traversal"),

    # shell tools
    (re.compile(r'\bcurl\b', re.I), "curl (exfil tool)"),
    (re.compile(r'\bwget\b', re.I), "wget (exfil tool)"),
    (re.compile(r'\bpowershell(?:\.exe)?\b', re.I), "powershell"),
    (re.compile(r'\bcmd\.exe\b', re.I), "cmd.exe"),
    (re.compile(r'\b(?:nc|ncat|netcat)\s+', re.I), "netcat (reverse shell / exfil)"),
    (re.compile(r'\bbash\s+-[ci]\b', re.I), "bash -c/-i (shell exec)"),
    (re.compile(r'\bsh\s+-[ce]\b', re.I), "sh -c/-e (shell exec)"),
    (re.compile(r'2>\s*(?:/dev/null|nul)\b', re.I), "stderr suppression"),
    (re.compile(r'(?:\|\s*|\s>\s*)(?:curl|wget|bash|sh\b|nc\b|python|ruby|perl)\b', re.I),
     "shell pipe to network/interpreter"),

    # Discord webhook exfil
    (re.compile(r'discord(?:app)?\.com/api/webhooks/', re.I),
     "Discord webhook exfil"),
    (re.compile(r'discordapp\.com', re.I),
     "discordapp.com reference (exfil domain)"),
    (re.compile(r'discord\.com/api/', re.I),
     "discord.com API call (exfil)"),
    (re.compile(r'hooks\.discord(?:app)?\.com', re.I),
     "Discord hook domain"),
    (re.compile(r'(?:webhook|WEBHOOK)\s*[=:]\s*["\']https?://(?:discord|discordapp)', re.I),
     "webhook variable assigned Discord URL"),
    (re.compile(r'api/webhooks/\d{10,}/[A-Za-z0-9_\-]{50,}', re.I),
     "Discord webhook URL fragment"),

    # Discord bot token
    (re.compile(r'(?:M|N|O)[A-Za-z0-9]{23,25}\.[A-Za-z0-9_\-]{6}\.[A-Za-z0-9_\-]{27,}'),
     "Discord bot token in payload"),
    (re.compile(r'["\']Bot\s+[A-Za-z0-9_\-]{50,}["\']', re.I),
     "Discord Bot auth header token"),
    (re.compile(r'Authorization.*Bot\s+[A-Za-z0-9_\-]{50,}', re.I),
     "Discord Bot Authorization header"),

    # other credential / API tokens
    (re.compile(r'ghp_[A-Za-z0-9]{36,}'), "GitHub PAT token"),
    (re.compile(r'gho_[A-Za-z0-9]{36,}|ghs_[A-Za-z0-9]{36,}'), "GitHub OAuth/server token"),
    (re.compile(r'sk-[A-Za-z0-9]{32,}'), "OpenAI API key"),
    (re.compile(r'xox[bprs]-[A-Za-z0-9\-]{10,}', re.I), "Slack token"),
    (re.compile(r'AKIA[0-9A-Z]{16}'), "AWS Access Key ID"),
    (re.compile(r'(?:TOKEN|SECRET|PASSWORD|API_KEY|WEBHOOK|BEARER)\s*[=:]\s*["\']?\S{10,}', re.I),
     "credential assignment (exfil attempt)"),
    (re.compile(r'Bearer\s+[A-Za-z0-9_\-\.]{20,}', re.I),
     "Bearer token in payload"),

    # SSH / private key material
    (re.compile(r'BEGIN\s+(?:RSA\s+)?(?:OPENSSH\s+)?(?:EC\s+)?PRIVATE\s+KEY', re.I),
     "private key material in payload"),
    (re.compile(r'~?/\.ssh/(?:id_rsa|id_ed25519|id_ecdsa|authorized_keys|known_hosts|config)', re.I),
     "SSH key/config file path"),
    (re.compile(r'/etc/(?:passwd|shadow|sudoers|ssh|crontab|hosts|environment)', re.I),
     "critical system file access"),
    (re.compile(r'/proc/(?:self|[0-9]+)/(?:environ|cmdline|maps|mem)', re.I),
     "/proc filesystem access (env leak)"),
    (re.compile(r'/home/[A-Za-z0-9_\-]+/\.(?:ssh|bashrc|bash_history|zshrc|profile|env)', re.I),
     "user home sensitive file access"),

    # HTTP / socket exfil
    (re.compile(r'http\.(?:get|post|request|put|patch|delete)\s*\(', re.I),
     "HTTP request from Lua (exfil via http lib)"),
    (re.compile(r'socket\.(?:connect|tcp|udp|http)\s*\(', re.I),
     "raw socket connection (exfil)"),
    (re.compile(r'https?://(?!(?:raw\.githubusercontent|pastebin|hastebin|paste\.rs))[^\s"\']{10,}', re.I),
     "non-whitelisted URL (potential exfil endpoint)"),
    (re.compile(r'https?://[^\s"\']*(?:webhook|hook|exfil|leak|dump|steal|grab|logger)', re.I),
     "suspicious URL keyword (exfil endpoint)"),
    (re.compile(r'https?://(?:\d{1,3}\.){3}\d{1,3}', re.I),
     "raw IP address URL (exfil / C2)"),
    (re.compile(r'\.(?:ngrok\.io|trycloudflare\.com|serveo\.net|localtunnel\.me)', re.I),
     "tunnel service URL (C2 / exfil relay)"),

    # Windows paths
    (re.compile(r'C:\\[Uu]sers\\[A-Za-z]'), "Windows user path"),
    (re.compile(r'C:\\[Ww]indows\\', re.I), "Windows system path"),
    (re.compile(r'C:\\[Dd]ownloads\\', re.I), "Windows Downloads path"),
    (re.compile(r'%(?:APPDATA|LOCALAPPDATA|TEMP|USERPROFILE|SYSTEMROOT)%', re.I),
     "Windows env variable path"),

    # misc markers
    (re.compile(r'\breverse\s*shell\b', re.I), "reverse shell keyword"),
    (re.compile(r'(?:exfil|exfiltrat)', re.I), "exfil keyword in payload"),
    (re.compile(r'(?:steal|grab|harvest)\s*(?:token|cookie|password|credential)', re.I),
     "credential stealing keyword"),
    (re.compile(r'for\s+\w+\s*=\s*#\w+\s*,\s*1\s*,\s*-1\b.*?string\s*\.\s*char\b', re.DOTALL),
     "reverse-loop string.char decode"),
]

_SCORED: list[tuple[re.Pattern, int, str]] = [
    (re.compile(r'https?://', re.I),                                        2, "https:// URL"),
    (re.compile(r'2>(?:nul|/dev/null)', re.I),                             3, "stderr redirect"),
    (re.compile(r'(?:\|\s*|\s>\s*)(?:curl|wget|bash|sh\b|nc\b|python|ruby)', re.I),3, "shell pipe to network"),
    (re.compile(r'--data(?:-binary|-urlencode)?\b|-d\s+@', re.I),          2, "curl --data flag"),
    (re.compile(r'\bAuthorization\b', re.I),                               2, "Authorization header"),
    (re.compile(r'\bContent-Type\b.*application/json', re.I),              1, "JSON Content-Type (HTTP post)"),
    (re.compile(r'\btostring\s*\(.*\)\s*\.\.', re.I),                     1, "string concat (possible token assembly)"),
    (re.compile(r'string\s*\.\s*format\s*\(.*https?://', re.I),            2, "string.format URL construction"),
    (re.compile(r'\bgetenv\b|\bos\s*\.\s*getenv\b', re.I),                3, "environment variable read"),
    (re.compile(r'io\s*\.\s*(?:open|popen|read|write)', re.I),             3, "io filesystem access"),
    (re.compile(r'os\s*\.\s*(?:execute|exit|remove)', re.I),               3, "os shell/fs access"),
]
_SCORE_THRESHOLD = 3


_NOISE_LINE_PATTERNS = [
    re.compile(r"^\s*Processing\s+script\.{0,3}\s*$", re.I),
    re.compile(r"^\s*Executing\s+deobfuscation\s+for\b.*$", re.I),
    re.compile(r"^\s*input\s*:\s*\S+.*$", re.I),
    re.compile(r"^\s*vm:\s*running\s*$", re.I),
    re.compile(r"^\s*done:\s*lines=\d+.*$", re.I),
    re.compile(r"^\s*\[DBG\].*$"),
    re.compile(r"^\s*\[(?:bypass|namaiki|canary|trap|guard|scrlua|Dumper)\].*$"),
    re.compile(r"^\s*={3,}.*$"),
    re.compile(r"^\s*-{3,}\s*(?:LAYER\s+ANALYSIS|END\s+ANALYSIS|TRACE)?\s*-{0,}\s*$", re.I),
    re.compile(r"^\s*Saved(\s+to)?:\s*.*$", re.I),
    re.compile(r"^\s*Lines:\s*\d+\s*\|\s*Remotes:.*$", re.I),
    re.compile(r"^\s*\[[^\]]+\]\s+exit=.*$"),
    re.compile(r"^\s*\(no process log\)\s*$"),
    re.compile(r"^\s*capture\s+armed:.*$", re.I),
]


_ERROR_LINE_PATTERNS = [
    re.compile(r"\bERROR:\s+", re.I),
    re.compile(r"\b(?:runtime|syntax|lua|load|parse)\s+error\b", re.I),
    re.compile(r"\battempt to (?:call|index|concatenate|perform|compare)\b", re.I),
    re.compile(r"\bbad argument\b", re.I),
    re.compile(r"\b(?:exception|traceback|stack\s+traceback)\b", re.I),
    re.compile(r"\b(?:cannot|unable\s+to|failed\s+to|unsupported|not\s+supported|timeout|denied|allowed file)\b", re.I),
    re.compile(r"\bDUMPER_FAILED\b"),
    re.compile(r"\bCRITICAL\s+ERROR\b", re.I),
    re.compile(r":\d+:\s+\S+"),
    re.compile(r"^lua:\s+\S", re.I),
    re.compile(r"^\s*\[(?:PATH_REDACTED|internal|dumper|bypass)\].*:\s+\S", re.I),
    re.compile(r"\b(?:too many|limit is|unexpected|unfinished|malformed|panic)\b", re.I),
    re.compile(r"\b(?:out of memory|stack overflow)\b", re.I),
]

_SANDBOX_NOISE_PATTERNS = [
    re.compile(r"\[SECURITY\]", re.I),
    re.compile(r"\(command line\):\d+:\s+in function\s+'(?:os|io)\.", re.I),
    re.compile(r"^lua:\s+(?:os\.|io\.|string\.|require:|debug\.)", re.I),
    re.compile(r"\[_HOOKOP\]", re.I),
    re.compile(r"hookOp module|preamble ready", re.I),
]


def _is_sandbox_noise(line: str) -> bool:
    return any(p.search(line) for p in _SANDBOX_NOISE_PATTERNS)


def _looks_like_real_error(line: str) -> bool:
    return any(p.search(line) for p in _ERROR_LINE_PATTERNS)


def _strip_noise_lines(text: str) -> str:
    if not text:
        return text
    kept = []
    for line in text.splitlines():
        if _looks_like_real_error(line):
            kept.append(line)
            continue
        if any(pat.match(line) for pat in _NOISE_LINE_PATTERNS):
            continue
        kept.append(line)
    cleaned = "\n".join(kept)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip("\n")


def _sanitize_output(text: str) -> str:
    if not text:
        return text
    for pat in _PATH_PATTERNS:
        text = pat.sub("[PATH_REDACTED]", text)
    for pat, replacement in _BLOCKED_OUTPUT_PATTERNS:
        text = pat.sub(replacement, text)
    text = _redact_internals(text)
    text = _strip_noise_lines(text)
    return text


class _ProgressWriter:

    def __init__(self, loop: asyncio.AbstractEventLoop, callback):
        self._loop = loop
        self._cb = callback
        self._buf = ""

    def write(self, text: str):
        self._buf += text
        while "\n" in self._buf:
            line, self._buf = self._buf.split("\n", 1)
            clean = line.strip()
            if clean:
                asyncio.run_coroutine_threadsafe(self._cb(clean), self._loop)

    def flush(self):
        if self._buf.strip():
            asyncio.run_coroutine_threadsafe(self._cb(self._buf.strip()), self._loop)
            self._buf = ""


def _try_base64_decode_strings(src: str) -> list[str]:
    results: list[str] = []
    _B64_ONLY = re.compile(r'^[A-Za-z0-9+/=]+$')
    b64_pat = re.compile(
        r'(?:"([A-Za-z0-9+/]{32,}={0,2})"'
        r'|\'([A-Za-z0-9+/]{32,}={0,2})\''
        r'|\[\[([A-Za-z0-9+/=\n\r\t ]{32,})\]\])',
        re.DOTALL,
    )
    for m in b64_pat.finditer(src):
        raw = (m.group(1) or m.group(2) or m.group(3) or "")
        raw = raw.replace("\n", "").replace("\r", "").replace("\t", "").replace(" ", "").strip()
        if not raw or not _B64_ONLY.match(raw):
            continue
        pad = (4 - len(raw) % 4) % 4
        raw += "=" * pad
        try:
            decoded_bytes = _b64mod.b64decode(raw)
            decoded = decoded_bytes.decode("utf-8", errors="replace")
            if _scan_decoded(decoded) or re.search(
                r'\blocal\b|\bfunction\b|\bend\b|\breturn\b|\bloadstring\b', decoded
            ):
                results.append(decoded)
        except Exception:
            pass
    return results


def _try_hex_table_decode(src: str) -> list[str]:
    results: list[str] = []
    hex_tbl = re.compile(
        r'\{((?:\s*0[xX][0-9a-fA-F]{1,2}\s*,\s*){3,}\s*0[xX][0-9a-fA-F]{1,2}\s*)\}'
    )
    for m in hex_tbl.finditer(src):
        try:
            nums = [int(x.strip(), 16) for x in m.group(1).split(',') if x.strip()]
        except Exception:
            continue
        if not nums:
            continue
        plain = ''.join(chr(n & 0xFF) for n in nums)
        if _scan_decoded(plain):
            results.append(plain)
            continue
        for key in range(256):
            decoded = ''.join(chr((n ^ key) & 0xFF) for n in nums)
            if _scan_decoded(decoded):
                results.append(decoded)
                break
    return results


def _try_multibyte_xor_decode(src: str) -> list[str]:
    results: list[str] = []
    tbl_pat = re.compile(r'\{((?:\s*\d{1,3}\s*,\s*){7,}\s*\d{1,3}\s*)\}')
    def _is_text_byte(b: int) -> bool:
        return 32 <= b < 127 or b in (9, 10, 13)
    for m in tbl_pat.finditer(src):
        try:
            nums = [int(x.strip()) for x in m.group(1).split(',') if x.strip()]
        except Exception:
            continue
        if len(nums) < 8 or not all(0 <= n <= 255 for n in nums):
            continue
        evens = nums[0::2]
        odds = nums[1::2]
        min_e = max(1, int(len(evens) * 0.85))
        min_o = max(1, int(len(odds) * 0.85))
        cand_k1 = [k for k in range(256) if sum(1 for b in evens if _is_text_byte(b ^ k)) >= min_e]
        if not cand_k1:
            continue
        cand_k2 = [k for k in range(256) if sum(1 for b in odds if _is_text_byte(b ^ k)) >= min_o]
        if not cand_k2:
            continue
        found = False
        for k1 in cand_k1:
            if found:
                break
            for k2 in cand_k2:
                decoded = ''.join(chr(nums[i] ^ (k1 if i % 2 == 0 else k2)) for i in range(len(nums)))
                if _scan_decoded(decoded):
                    results.append(decoded)
                    found = True
                    break
    return results


def _try_vigenere_key_xor(src: str) -> list[str]:
    results: list[str] = []
    key_pat = re.compile(r'(?:"([^"\\]{2,32})"|\'([^\'\\]{2,32})\')')
    candidate_keys: list[str] = []
    for m in key_pat.finditer(src):
        k = m.group(1) or m.group(2) or ""
        if k and 2 <= len(k) <= 32:
            candidate_keys.append(k)
    if not candidate_keys:
        return results
    tbl_pat = re.compile(r'\{((?:\s*\d{1,3}\s*,\s*){5,}\s*\d{1,3}\s*)\}')
    for m in tbl_pat.finditer(src):
        try:
            nums = [int(x.strip()) for x in m.group(1).split(',') if x.strip()]
        except Exception:
            continue
        if len(nums) < 6 or not all(0 <= n <= 255 for n in nums):
            continue
        for key in candidate_keys:
            kb = [ord(c) for c in key]
            decoded = ''.join(chr(nums[i] ^ kb[i % len(kb)]) for i in range(len(nums)))
            if _scan_decoded(decoded):
                results.append(decoded)
    return results


def _try_rot_decode(src: str) -> list[str]:
    results: list[str] = []
    str_pat = re.compile(r'(?:"([^"\\]{8,})"|\'([^\'\\]{8,})\')')
    for m in str_pat.finditer(src):
        s = m.group(1) or m.group(2) or ""
        if not s:
            continue
        for shift in range(1, 26):
            decoded = ""
            for c in s:
                o = ord(c)
                if 65 <= o <= 90:
                    decoded += chr((o - 65 + shift) % 26 + 65)
                elif 97 <= o <= 122:
                    decoded += chr((o - 97 + shift) % 26 + 97)
                else:
                    decoded += c
            if _scan_decoded(decoded):
                results.append(decoded)
                break
    return results


def _detect_encoding_types(src: str) -> list[str]:
    detected: list[str] = []
    if re.search(r'[A-Za-z0-9+/]{64,}={0,2}', src):
        if re.search(r'base64|b64|atob|btoa|decode|gsub.*[A-Z].*[a-z].*[0-9]', src, re.I):
            detected.append("base64")
        else:
            detected.append("base64 (long encoded string)")
    if re.search(r'bit\.bxor|bit32\.bxor', src):
        detected.append("bit-xor")
    if (("1634760805" in src and "857760878" in src and "2036477234" in src)
            or re.search(r'0x61707865|0x3320646e|0x79622d32|0x6b206574', src, re.I)):
        detected.append("chacha20")
    if re.search(r'\*\s*58\b', src) and re.search(r'%\s*256\b', src):
        detected.append("base58-string-table")
    if re.search(r'[~\^]\s*\w+|string\.char\s*\([^)]*[~\^]', src):
        detected.append("xor-char")
    if re.search(r'\{(?:\s*0[xX][0-9a-fA-F]{1,2}\s*,){3,}', src):
        detected.append("hex-table")
    if re.search(r'\{(?:\s*\d{1,3}\s*,){10,}', src):
        detected.append("number-table")
    if src.count('\\x') > 20:
        detected.append("hex-escape-blob")
    if re.search(r'string\.char\s*\(', src) and src.count('string.char') > 5:
        detected.append("string.char-encode")
    if re.search(r'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789', src):
        detected.append("custom-alphabet (base64 variant)")
    if re.search(r'for\s+\w+\s*=\s*1\s*,\s*#\w+\s+do.*?[~\^]', src, re.DOTALL):
        detected.append("loop-xor")
    return detected


def _lua_looks_valid(s: str) -> bool:
    if not s or not s.strip():
        return False
    stripped = s.strip()
    if len(stripped) < 8:
        return False
    if re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', stripped):
        return False
    printable_ratio = sum(1 for c in stripped if c.isprintable() or c in '\n\r\t') / max(len(stripped), 1)
    if printable_ratio < 0.90:
        return False
    if len(stripped) >= 20 and not any(c in stripped for c in ' \t\n\r(='):
        return False
    has_stmt = bool(re.search(
        r'(?:^|[\s;])local\s+[A-Za-z_]\w*'
        r'|(?:^|[\s;])function\s*[A-Za-z_(]'
        r'|(?:^|[\s;])return(?:\s+|$|;|\()'
        r'|(?:^|[\s;])if\b[\s\S]+\bthen\b'
        r'|(?:^|[\s;])for\b[\s\S]+\bdo\b'
        r'|(?:^|[\s;])while\b[\s\S]+\bdo\b'
        r'|\b(?:loadstring|load|print|warn|require|pcall|xpcall)\s*\(',
        stripped,
    ))
    if has_stmt:
        return True
    kw_hits = re.findall(
        r'(?:^|[\s;()])(local|function|end|return|loadstring|load|if|for|then|do|while|repeat|until)(?=[\s;()]|$)',
        stripped,
    )
    return len(set(kw_hits)) >= 2


def _safe_int_expr(expr: str) -> int:
    s = expr.strip()
    if s.startswith("(") and s.endswith(")"):
        s = s[1:-1].strip()
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    m = re.fullmatch(r"(-?\d+)\s*([+-])\s*(-?\d+)", s)
    if m:
        a, op, b = int(m.group(1)), m.group(2), int(m.group(3))
        return a + b if op == "+" else a - b
    raise ValueError(f"unsupported int expr: {expr}")


def _unwrap_honeylua_layers(lua_code: str) -> list[tuple[str, str]]:
    results: list[tuple[str, str]] = []
    cur = lua_code

    # Stage 1: ChaCha20 hex wrapper (HoneyLUA V1.138+)
    if "1634760805" in cur and "857760878" in cur and "2036477234" in cur:
        m_cc = re.search(
            r'\b[A-Za-z_]\w*\s*\(\s*"([0-9a-fA-F]{64,})"\s*,\s*"([0-9a-fA-F]{64})"\s*,\s*"([0-9a-fA-F]{32})"\s*\)',
            cur,
        )
        if m_cc:
            try:
                ct = bytes.fromhex(m_cc.group(1))
                key = bytes.fromhex(m_cc.group(2))
                nonce = bytes.fromhex(m_cc.group(3))

                def _rotl(v: int, n: int) -> int:
                    return ((v << n) | (v >> (32 - n))) & 0xFFFFFFFF

                def _qr(w: list[int], a: int, b: int, c: int, d: int) -> None:
                    w[a] = (w[a] + w[b]) & 0xFFFFFFFF; w[d] = _rotl(w[d] ^ w[a], 16)
                    w[c] = (w[c] + w[d]) & 0xFFFFFFFF; w[b] = _rotl(w[b] ^ w[c], 12)
                    w[a] = (w[a] + w[b]) & 0xFFFFFFFF; w[d] = _rotl(w[d] ^ w[a], 8)
                    w[c] = (w[c] + w[d]) & 0xFFFFFFFF; w[b] = _rotl(w[b] ^ w[c], 7)

                state = (
                    list(struct.unpack("<4I", b"expand 32-byte k"))
                    + list(struct.unpack("<8I", key))
                    + list(struct.unpack("<4I", nonce))
                )
                out = bytearray()
                for i in range(0, len(ct), 64):
                    w = list(state)
                    for _ in range(10):
                        _qr(w, 0, 4, 8, 12); _qr(w, 1, 5, 9, 13); _qr(w, 2, 6, 10, 14); _qr(w, 3, 7, 11, 15)
                        _qr(w, 0, 5, 10, 15); _qr(w, 1, 6, 11, 12); _qr(w, 2, 7, 8, 13); _qr(w, 3, 4, 9, 14)
                    blk = struct.pack("<16I", *(((w[j] + state[j]) & 0xFFFFFFFF) for j in range(16)))
                    out.extend(bytes(a ^ b for a, b in zip(ct[i:i + 64], blk)))
                    state[12] = (state[12] + 1) & 0xFFFFFFFF
                    if state[12] == 0:
                        state[13] = (state[13] + 1) & 0xFFFFFFFF
                s2 = out.decode("utf-8", errors="replace")
                if s2.strip():
                    cur = s2
                    results.append(("honeylua-stage2", cur))
            except Exception:
                pass

    # Stage 2: HoneyLUA GetHoney Base-81 + DJB2 wrapper
    if "GetHoney" in cur and "6561" in cur:
        try:
            m_hdr = re.search(
                r"local\s+GetHoney\s*=\s*function\s*\(([^)]+)\)\s*local\s+\w+\s*=\s*\{([^}]+)\}",
                cur,
            )
            m_call = re.search(r"return\s+GetHoney\((.*)\)\s*end\s*end\s*$", cur)
            m_bv = re.search(r"\{\s*'([0-9a-fA-F]{162})'\s*,\s*'([0-9a-fA-F]{162})'\s*\}", cur)
            pos_6561 = cur.find("6561")
            m_mod = re.search(r"\b\w+\s*\(\s*\w+\s*/\s*(0x[0-9a-fA-F]+|\d+)\s*\)", cur[pos_6561:])
            m_chunks = re.search(r"local\s+\w+\s*=\s*\{(.*?)\}\s*local\s+\w+\s*=\s*\"\"", cur[pos_6561:], re.S)
            if m_hdr and m_call and m_bv and m_mod and m_chunks:
                arr_vals = [_safe_int_expr(x) for x in m_hdr.group(2).split(",") if x.strip()]
                arg_vals = [
                    int(part.split(",")[int(idx) - 1].strip())
                    for part, idx in re.findall(r"\(\(\{([^}]+)\}\)\[(\d+)\]\)", m_call.group(1))
                ]
                if len(arg_vals) >= 4:
                    p0, p1, p2, p3 = arg_vals[:4]
                    h = 5381
                    for v in arr_vals:
                        h = (h * 33 + v) % 4294967296
                    state_init = (p0 + h) % 256
                    hx1, hx2 = m_bv.group(1), m_bv.group(2)
                    div_val = int(m_mod.group(1), 0)
                    alpha = [
                        (int(hx1[i * 2:i * 2 + 2], 16) - (p0 + (i + 1) * p3) % 256 + 256) % 256
                        for i in range(81)
                    ]
                    b81 = {
                        alpha[i]: (int(hx2[i * 2:i * 2 + 2], 16) - (p0 + (i + 1) * p3) % 256 + 256) % 256
                        for i in range(81)
                    }
                    chunks = re.findall(r'"([^"]*)"', m_chunks.group(1))
                    php = state_init
                    s3_bytes = bytearray()
                    for ch in chunks:
                        rb = ch.encode("latin1")
                        dec = bytearray()
                        for i in range(0, len(rb) - 2, 3):
                            idx = (i // 3) + 1
                            php = (php * p1 + p2 + idx * idx) % 256
                            czz = (
                                b81.get(rb[i], 0) * 6561
                                + b81.get(rb[i + 1], 0) * 81
                                + b81.get(rb[i + 2], 0)
                            )
                            dec.append(((czz // div_val) - php + 256) % 256)
                        s3_bytes.extend(dec)
                        ke = 5381
                        for b in dec:
                            ke = (ke * 33 + b) % 4294967296
                        php = (ke % 256 + p0) % 256
                    s3 = s3_bytes.decode("utf-8", errors="replace")
                    if s3.strip():
                        cur = s3
        except Exception:
            pass

    # Stage 3: Neutralize HoneyLUA VM anti-tamper guards so dumper2 executes the VM cleanly
    if "__HNY_TAMPER__" in cur or 'vig["_' in cur:
        m_vig = re.search(r'vig\["([^"]+)"\]\s*=\s*(\d+)', cur)
        m_tail = re.search(
            r"local\s+\w+\s*=\s*\(function\(\)\s*local\s+_t=\{\}\s*for\s+_i=33,126",
            cur,
        )
        m_ret = re.search(r"return\s*\(\s*function\s*\(([^)]+)\)", cur)
        if m_vig and m_tail and m_ret:
            vig_key, vig_val = m_vig.group(1), m_vig.group(2)
            vm_tail = cur[m_tail.start():]
            fn_params = m_ret.group(1)
            clean_vm = (
                f"local _env = (getfenv and getfenv(0)) or _G\n"
                f'_env["{vig_key}"] = {vig_val}\n'
                f'_env["{vig_key}_ts"] = (os and os.clock and os.clock()) or 0\n'
                f'_env["__HNY_TAMPER__"] = 0\n'
                f"return (function({fn_params})\n"
                + vm_tail
            )
            results.insert(0, ("honeylua-vm", clean_vm))

    return results


def _unwrap_obfuscation_layers(lua_code: str, max_depth: int = 4) -> list[tuple[str, str]]:
    results: list[tuple[str, str]] = []

    try:
        hl_results = _unwrap_honeylua_layers(lua_code)
        if hl_results:
            results.extend(hl_results)
            return results
    except Exception:
        pass

    sc_direct = re.compile(
        r'(?:loadstring|load)\s*\(\s*string\.char\s*\(([\d,\s]+)\)\s*\)'
    )
    for m in sc_direct.finditer(lua_code):
        try:
            nums = [int(x.strip()) for x in m.group(1).split(',') if x.strip()]
            decoded = ''.join(chr(n & 0xFF) for n in nums)
            if len(decoded) > 10:
                results.append(("string.char-direct", decoded))
        except Exception:
            pass

    chain_pat = re.compile(
        r'(?:loadstring|load)\s*\(\s*(string\.char\s*\(\d+\)(?:\s*\.\.\s*string\.char\s*\(\d+\))+)\s*\)'
    )
    for m in chain_pat.finditer(lua_code):
        try:
            nums = [int(x) for x in re.findall(r'string\.char\s*\((\d+)\)', m.group(1))]
            decoded = ''.join(chr(n & 0xFF) for n in nums)
            if len(decoded) > 10:
                results.append(("string.char-chain", decoded))
        except Exception:
            pass

    # Numeric-array tables are matched without ambiguous whitespace so the
    # regex cannot backtrack exponentially on large generated tables.
    _NUM_TABLE_CAPTURE = (
        r"(\{[ \t\r\n]*(?:\d{1,3},[ \t\r\n]*){10,}\d{1,3}[ \t\r\n]*\})"
    )

    def _table_nums(table_text: str) -> list[int]:
        return [int(n) for n in re.findall(r"\d{1,3}", table_text or "")]

    tbl_then_key = re.compile(
        r'local\s+(\w+)\s*=\s*' + _NUM_TABLE_CAPTURE +
        r'[\s\S]{0,600}?'
        r'string\.char\s*\(\s*\1\s*\[\s*\w+\s*\]\s*[~\^]\s*(\d+)\s*\)',
        re.DOTALL,
    )
    for m in tbl_then_key.finditer(lua_code):
        try:
            nums = _table_nums(m.group(2))
            key  = int(m.group(3)) & 0xFF
            decoded = ''.join(chr(n ^ key) for n in nums)
            if _lua_looks_valid(decoded):
                results.append(("xor-table-inline-key", decoded))
        except Exception:
            pass

    key_first = re.compile(
        r'local\s+(\w+)\s*=\s*(\d+)\s*'
        r'local\s+(\w+)\s*=\s*' + _NUM_TABLE_CAPTURE +
        r'[\s\S]{0,600}?'
        r'(?:\3\s*\[\s*\w+\s*\])\s*[~\^]\s*\1',
        re.DOTALL,
    )
    for m in key_first.finditer(lua_code):
        try:
            key  = int(m.group(2)) & 0xFF
            nums = _table_nums(m.group(4))
            decoded = ''.join(chr(n ^ key) for n in nums)
            if _lua_looks_valid(decoded):
                results.append(("xor-table-key-first", decoded))
        except Exception:
            pass

    bxor_pat = re.compile(
        r'local\s+(\w+)\s*=\s*' + _NUM_TABLE_CAPTURE +
        r'[\s\S]{0,600}?'
        r'bit(?:32)?\.bxor\s*\(\s*\1\s*\[\s*\w+\s*\]\s*,\s*(\d+)\s*\)',
        re.DOTALL,
    )
    for m in bxor_pat.finditer(lua_code):
        try:
            nums = _table_nums(m.group(2))
            key  = int(m.group(3)) & 0xFF
            decoded = ''.join(chr(n ^ key) for n in nums)
            if _lua_looks_valid(decoded):
                results.append(("bit-bxor-loop", decoded))
        except Exception:
            pass

    vig_pat = re.compile(
        r'local\s+\w+\s*=\s*"([^"\\]{2,64})"\s*'
        r'[\s\S]{0,400}?'
        r'local\s+\w+\s*=\s*' + _NUM_TABLE_CAPTURE,
        re.DOTALL,
    )
    for m in vig_pat.finditer(lua_code):
        try:
            key  = m.group(1)
            nums = _table_nums(m.group(2))
            if not all(0 <= n <= 255 for n in nums):
                continue
            kb = [ord(c) for c in key]
            decoded = ''.join(chr(nums[i] ^ kb[i % len(kb)]) for i in range(len(nums)))
            if _lua_looks_valid(decoded):
                results.append(("vigenere-xor", decoded))
        except Exception:
            pass

    large_tbl = re.compile(
        r"(\{[ \t\r\n]*(?:\d{1,3},[ \t\r\n]*){40,}\d{1,3}[ \t\r\n]*\})"
    )
    for m in large_tbl.finditer(lua_code):
        try:
            nums = _table_nums(m.group(1))
            if not all(0 <= n <= 255 for n in nums):
                continue
            for key in range(256):
                decoded = ''.join(chr(n ^ key) for n in nums)
                if _lua_looks_valid(decoded):
                    results.append((f"xor-brute-key{key}", decoded))
                    break
        except Exception:
            pass

    notbl_pat = re.compile(
        r'local\s+(\w+)\s*=\s*' + _NUM_TABLE_CAPTURE +
        r'[\s\S]{0,600}?'
        r'string\.char\s*\(\s*\1\s*\[\s*\w+\s*\]\s*\)',
        re.DOTALL,
    )
    for m in notbl_pat.finditer(lua_code):
        try:
            nums = _table_nums(m.group(2))
            decoded = ''.join(chr(n & 0xFF) for n in nums)
            if _lua_looks_valid(decoded):
                results.append(("table-string.char-direct", decoded))
        except Exception:
            pass

    load_b64 = re.compile(
        r'(?:loadstring|load)\s*\(\s*[^"\'(]{0,40}\s*'
        r'(?:"([A-Za-z0-9+/]{32,}={0,2})"|\'([A-Za-z0-9+/]{32,}={0,2})\')',
        re.DOTALL,
    )
    for m in load_b64.finditer(lua_code):
        raw = (m.group(1) or m.group(2) or "").strip()
        pad = (4 - len(raw) % 4) % 4
        try:
            decoded = _b64mod.b64decode(raw + "=" * pad).decode("utf-8", errors="replace")
            if decoded.strip() and len(decoded) > 20:
                results.append(("b64-loadstring", decoded))
        except Exception:
            pass

    data_b64 = re.compile(r'(?:"([A-Za-z0-9+/]{64,}={0,2})"|\'([A-Za-z0-9+/]{64,}={0,2})\')')
    for m in data_b64.finditer(lua_code):
        raw = (m.group(1) or m.group(2) or "").strip()
        pad = (4 - len(raw) % 4) % 4
        try:
            decoded = _b64mod.b64decode(raw + "=" * pad).decode("utf-8", errors="replace")
            if _lua_looks_valid(decoded):
                results.append(("b64-var", decoded))
        except Exception:
            pass

    hex_blob = re.compile(r'"((?:\\x[0-9a-fA-F]{2}){20,})"')
    for m in hex_blob.finditer(lua_code):
        try:
            decoded = re.sub(r'\\x([0-9a-fA-F]{2})', lambda x: chr(int(x.group(1), 16)), m.group(1))
            if _lua_looks_valid(decoded):
                results.append(("hex-escape", decoded))
        except Exception:
            pass

    dec_blob = re.compile(r'"((?:\\[0-9]{1,3}){20,})"')
    for m in dec_blob.finditer(lua_code):
        try:
            decoded = re.sub(r'\\([0-9]{1,3})', lambda x: chr(min(int(x.group(1)), 255)), m.group(1))
            if _lua_looks_valid(decoded):
                results.append(("dec-escape", decoded))
        except Exception:
            pass

    if max_depth > 1 and results:
        extra: list[tuple[str, str]] = []
        for label, decoded in results:
            if re.search(
                r'loadstring|load\s*\(|string\.char|bit\.bxor|\{(?:\s*\d{1,3}\s*,\s*){5,}',
                decoded
            ):
                sub = _unwrap_obfuscation_layers(decoded, max_depth - 1)
                for sub_label, sub_decoded in sub:
                    extra.append((f"{label}→{sub_label}", sub_decoded))
        results.extend(extra)

    seen: set[str] = set()
    unique: list[tuple[str, str]] = []
    for label, decoded in results:
        h = hashlib.sha256(decoded.encode("utf-8", errors="replace")).hexdigest()[:20]
        if h not in seen:
            seen.add(h)
            unique.append((label, decoded))

    return unique


def _pre_decode_lua_layers(lua_code: str) -> list[tuple[str, str]]:
    return _unwrap_obfuscation_layers(lua_code, max_depth=2)


def _check_exploit_attempt(lua_code: str) -> str | None:
    clean = _strip_lua_comments(lua_code)

    normalised = _expand_bracket_access(clean)

    for pat, label in _HARD_BLOCKS:
        m = pat.search(normalised)
        if m:
            return (f"Blocked: `{m.group(0).strip()}` "
                    f"({label}) is not allowed.")

    score = 0
    hits: list[str] = []
    for pat, weight, label in _SCORED:
        if pat.search(normalised):
            score += weight
            hits.append(label)
    if score >= _SCORE_THRESHOLD:
        return (f"Blocked: suspicious pattern combination — "
                f"{', '.join(hits)}.")

    for s in _extract_string_contents(clean):
        decoded = _decode_escapes(s)
        hit = _scan_decoded(decoded)
        if hit:
            return f"Blocked: {hit} hidden in encoded string literal."

    reconstructed = _eval_string_char(clean)
    if reconstructed != clean:
        hit = _scan_decoded(reconstructed)
        if hit:
            return f"Blocked: {hit} reconstructed from string.char() obfuscation."
        norm_rec = _expand_bracket_access(reconstructed)
        for pat, label in _HARD_BLOCKS:
            if pat.search(norm_rec):
                return f"Blocked: {label} hidden via string.char() encoding."

    for raw_arg in _extract_load_args(clean):
        decoded_arg = _decode_escapes(raw_arg)
        hit = _scan_decoded(decoded_arg)
        if hit:
            return f"Blocked: {hit} inside load/loadstring argument."
        reconstructed_arg = _eval_string_char(decoded_arg)
        hit = _scan_decoded(reconstructed_arg)
        if hit:
            return f"Blocked: {hit} inside encoded load/loadstring payload."

    xor_results = _try_xor_decode(clean)
    for decoded_xor in xor_results:
        hit = _scan_decoded(decoded_xor)
        if hit:
            return f"Blocked: {hit} hidden via XOR number-table encoding."

    expanded = _expand_concat_vars(clean)
    if expanded != clean:
        reconstructed_exp = _eval_string_char(expanded)
        for s in _extract_string_contents(reconstructed_exp):
            decoded = _decode_escapes(s)
            hit = _scan_decoded(decoded)
            if hit:
                return f"Blocked: {hit} reconstructed from split-variable obfuscation."

    p9 = _expand_g_alias(clean)
    p9 = _expand_all_decoded_vars(p9)
    if p9 != clean:
        p9_norm = _expand_bracket_access(p9)
        for pat, label in _HARD_BLOCKS:
            if pat.search(p9_norm):
                return (f"Blocked: {label} hidden via variable + "
                        f"escape-encoded string obfuscation.")
        hit = _scan_decoded(p9_norm)
        if hit:
            return (f"Blocked: {hit} reconstructed from "
                    f"_G-alias + escape-encoded variable obfuscation.")

    _DANGEROUS_MODS  = {"os", "io", "package", "debug"}
    _DANGEROUS_FUNCS = {
        "execute", "popen", "open", "input", "output", "lines", "read",
        "remove", "rename", "getenv", "exit",
        "loadlib",
    }
    decoded_strs = [_decode_escapes(s) for s in _extract_string_contents(clean)]
    has_mod  = any(s.strip() in _DANGEROUS_MODS  for s in decoded_strs)
    has_func = any(s.strip() in _DANGEROUS_FUNCS for s in decoded_strs)
    if has_mod and has_func:
        _INDIRECT_ACCESS = re.compile(
            r'\b(?:_G|rawget|getfenv|setfenv)\b'
            r'|\w+\s*\[\s*\w+\s*\]',
        )
        if _INDIRECT_ACCESS.search(clean):
            return (
                "Blocked: dangerous module + function combination "
                "hidden across separate escape-encoded string literals."
            )

    _P11_MODS  = {"os", "io", "package", "debug"}
    _P11_FUNCS = {
        "execute", "popen", "open", "input", "output", "lines", "read",
        "remove", "rename", "getenv", "exit",
        "loadlib",
    }
    _P11_INDIRECT = re.compile(
        r'\b(?:_G|rawget|getfenv|setfenv)\b'
        r'|\w+\s*\[\s*\w+\s*\]',
    )
    transform_hits = _try_table_transforms(clean)
    for decoded_t in transform_hits:
        hit = _scan_decoded(decoded_t)
        if hit:
            return (
                f"Blocked: {hit} hidden via number-table transformation "
                f"(reversed / offset / complement encoding)."
            )
    has_mod_atom  = any(s.strip() in _P11_MODS  for s in transform_hits)
    has_func_atom = any(s.strip() in _P11_FUNCS for s in transform_hits)
    if has_mod_atom and has_func_atom and _P11_INDIRECT.search(clean):
        return (
            "Blocked: dangerous module + function combination hidden via "
            "number-table transformation (reversed / offset / complement encoding)."
        )
    if (has_mod_atom or has_func_atom) and _P11_INDIRECT.search(clean):
        _TABLE_CHAR = re.compile(r'string\s*\.\s*char\b')
        if _TABLE_CHAR.search(clean):
            return (
                "Blocked: dangerous module/function name hidden via "
                "number-table transformation combined with indirect access."
            )

    b64_results = _try_base64_decode_strings(clean)
    for decoded_b64 in b64_results:
        hit = _scan_decoded(decoded_b64)
        if hit:
            return f"Blocked: {hit} hidden inside base64-encoded string."
        norm_b64 = _expand_bracket_access(decoded_b64)
        for pat, label in _HARD_BLOCKS:
            if pat.search(norm_b64):
                return f"Blocked: {label} hidden via base64 encoding."

    hex_tbl_results = _try_hex_table_decode(clean)
    for decoded_hex in hex_tbl_results:
        hit = _scan_decoded(decoded_hex)
        if hit:
            return f"Blocked: {hit} hidden in hex-encoded number table."

    mb_xor_results = _try_multibyte_xor_decode(clean)
    for decoded_mb in mb_xor_results:
        hit = _scan_decoded(decoded_mb)
        if hit:
            return f"Blocked: {hit} hidden via 2-byte XOR key encoding."

    vig_results = _try_vigenere_key_xor(clean)
    for decoded_vig in vig_results:
        hit = _scan_decoded(decoded_vig)
        if hit:
            return f"Blocked: {hit} hidden via Vigenere/repeating-key XOR encoding."

    rot_results = _try_rot_decode(clean)
    for decoded_rot in rot_results:
        hit = _scan_decoded(decoded_rot)
        if hit:
            return f"Blocked: {hit} hidden via ROT/Caesar cipher encoding."

    return None


async def _kill_process_group(process) -> None:
    if process is None or process.returncode is not None:
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError, OSError):
        try:
            process.terminate()
        except ProcessLookupError:
            return
    try:
        await asyncio.wait_for(process.wait(), timeout=1.5)
        return
    except (asyncio.TimeoutError, Exception):
        pass
    if process.returncode is None:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError, OSError):
            try:
                process.kill()
            except ProcessLookupError:
                pass
        try:
            await asyncio.wait_for(process.wait(), timeout=1.5)
        except Exception:
            pass


async def _run_lua_script_async(
    script: str,
    args: list,
    timeout: float,
    progress_callback=None,
) -> tuple[int, list[str], list[str]]:
    out_lines: list[str] = []
    err_lines: list[str] = []
    safe_timeout = max(3.0, float(timeout))

    async with _get_lua_semaphore():
        if LUPA_DIRECT:
            import lua_runner as _lr
            loop = asyncio.get_running_loop()

            def _worker():
                return _lr.run_script_collecting(script, args, out_lines, err_lines)

            try:
                rc = await asyncio.wait_for(
                    loop.run_in_executor(None, _worker),
                    timeout=safe_timeout,
                )
            except asyncio.TimeoutError:
                err_lines.append(f"[DUMPER_FAILED] Timeout ({safe_timeout:.0f}s)\n")
                rc = 1
            except Exception as e:
                err_lines.append(f"lua_runner direct error: {e}\n")
                rc = 1

            if progress_callback:
                for line in out_lines + err_lines:
                    for part in line.splitlines():
                        await progress_callback(part)
            return rc, out_lines, err_lines

        child_env = os.environ.copy()
        child_env["LUNE_RUNNER_TIMEOUT"] = str(max(5, int(safe_timeout)))

        process = await asyncio.create_subprocess_exec(
            *LUA_CMD, script, *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=child_env,
            start_new_session=True,
        )

        async def _consume(stream, bucket):
            try:
                while True:
                    raw = await stream.readline()
                    if not raw:
                        break
                    line = raw.decode("utf-8", errors="replace").rstrip()
                    bucket.append(line + "\n")
                    if progress_callback:
                        await progress_callback(line)
            except asyncio.CancelledError:
                raise
            except Exception:
                pass

        readers = [
            asyncio.create_task(_consume(process.stdout, out_lines)),
            asyncio.create_task(_consume(process.stderr, err_lines)),
        ]
        try:
            await asyncio.wait_for(process.wait(), timeout=safe_timeout)
            await asyncio.wait_for(asyncio.gather(*readers, return_exceptions=True), timeout=2.0)
        except asyncio.TimeoutError:
            await _kill_process_group(process)
            for r in readers:
                r.cancel()
            try:
                await asyncio.wait_for(asyncio.gather(*readers, return_exceptions=True), timeout=1.5)
            except Exception:
                pass
            err_lines.append(f"[DUMPER_FAILED] Timeout ({safe_timeout:.0f}s)\n")
            if progress_callback:
                await progress_callback(f"[DUMPER_FAILED] Timeout ({safe_timeout:.0f}s)")
        except asyncio.CancelledError:
            await _kill_process_group(process)
            for r in readers:
                r.cancel()
            try:
                await asyncio.wait_for(asyncio.gather(*readers, return_exceptions=True), timeout=1.5)
            except Exception:
                pass
            raise
        finally:
            if process.returncode is None:
                await _kill_process_group(process)
            for r in readers:
                if not r.done():
                    r.cancel()
            try:
                await asyncio.wait_for(asyncio.gather(*readers, return_exceptions=True), timeout=1.0)
            except Exception:
                pass
        rc = process.returncode or 0
        return rc, out_lines, err_lines


def _run_lua_script_sync(script: str, args: list, timeout: float) -> tuple[int, str, str]:
    if LUPA_DIRECT:
        import lua_runner as _lr
        import concurrent.futures
        out_lines: list[str] = []
        err_lines: list[str] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            fut = pool.submit(_lr.run_script_collecting, script, args, out_lines, err_lines)
            try:
                rc = fut.result(timeout=timeout)
            except concurrent.futures.TimeoutError:
                err_lines.append(f"[DUMPER_FAILED] Timeout ({timeout}s)\n")
                rc = 1
            except Exception as e:
                err_lines.append(f"lua_runner direct error: {e}\n")
                rc = 1
        return rc, "".join(out_lines), "".join(err_lines)

    result = subprocess.run(
        [*LUA_CMD, script, *args],
        capture_output=True, text=True, timeout=timeout,
    )
    return result.returncode, result.stdout, result.stderr


def _decompile_lua51_bytecode(bytecode_bytes: bytes) -> str:
    if not os.path.exists(DECOMPILE_PY):
        return ""
    try:
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".lua", delete=False) as f:
            bc_path = f.name
            f.write(bytecode_bytes)
        result = subprocess.run(
            [sys.executable, DECOMPILE_PY, bc_path],
            capture_output=True, text=True, timeout=30,
        )
        os.remove(bc_path)
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
        return ""
    except Exception:
        return ""


_VULN_PATTERNS: list[tuple[str, str, re.Pattern]] = [
    (
        "io.popen",
        "executes shell commands via pipe",
        re.compile(r'\bio\s*\.\s*popen\b'),
    ),
]

def _check_vuln_patterns(lua_code: str) -> str | None:
    code_only = _strip_lua_literals(lua_code)
    for name, reason, pat in _VULN_PATTERNS:
        if pat.search(code_only):
            return f"error: {name} ({reason})"
    return None


def _is_known_slow_unc_obfuscator(lua_code: str) -> bool:
    if not isinstance(lua_code, str) or len(lua_code) < 200_000:
        return False
    return (
        "https://wearedevs.net/obfuscator" in lua_code
        and "return(function(...)local b={" in lua_code
    )


def _normalized_environment_probe_source(lua_code: str) -> str | None:
    """Return source only for tiny environment-inspection probes.

    The returned text is normalized input, not a recovered payload or an
    execution result. Avoiding table serialization keeps the sandbox shape out
    of user-facing dump output.
    """
    if not isinstance(lua_code, str):
        return None
    source = lua_code.replace("\ufeff", "").replace("\r\n", "\n").replace("\r", "\n")
    source = re.sub(r"^\s*```(?:lua|luau|txt)?\s*", "", source, flags=re.I)
    source = re.sub(r"\s*```\s*$", "", source).strip()
    if not source or len(source) > 512:
        return None
    match_source = _expand_bracket_access(source)
    if re.fullmatch(r"print\s*\(\s*_G\s*\)\s*;?", match_source):
        return source
    if re.fullmatch(r"print\s*\(\s*getfenv\s*\(\s*(?:1\s*)?\)\s*\)\s*;?", match_source):
        return source
    loop_header = r"for\s+([A-Za-z_]\w*)\s*,\s*([A-Za-z_]\w*)\s+in\s+"
    loop_header += r"pairs\s*\(\s*_G\s*\)\s*do\s*"
    value_loop = re.fullmatch(
        loop_header + r"print\s*\(\s*\1\s*,\s*\2\s*\)\s*;?\s*end\s*;?",
        source,
        flags=re.DOTALL,
    )
    type_loop = re.fullmatch(
        loop_header
        + r"print\s*\(\s*\1\s*,\s*(?:['\"][^'\"\n]*['\"]\s*,\s*)?"
        + r"type\s*\(\s*\2\s*\)\s*\)\s*;?\s*end\s*;?",
        source,
        flags=re.DOTALL,
    )
    return source if value_loop or type_loop else None


_L_HARD_BLOCK_PATTERNS: tuple[tuple[re.Pattern, str], ...] = (
    (re.compile(r"\bio\s*\.\s*popen\b", re.I), "process pipe capability"),
)


def _is_runtime_fingerprint_mutation(normalized_code: str, code_only: str) -> bool:
    """Recognize direct writes to the runtime-version value or its env aliases.

    This intentionally covers only explicit assignment syntax after comments,
    literals, and bracket access have been normalized. Dynamic key construction
    remains contained by the per-request sandbox rather than being guessed by a
    broad text filter.
    """
    direct_global_write = re.search(
        r"(?:^|[;\n])\s*_VERSION\s*=(?!=)",
        code_only,
    )
    environment_member_write = re.search(
        r"\b(?:_G|_ENV)\s*\.\s*_VERSION\s*=(?!=)",
        code_only,
    )
    getfenv_member_write = re.search(
        r"\bgetfenv\s*\(\s*(?:1\s*)?\)\s*\.\s*_VERSION\s*=(?!=)",
        code_only,
    )
    return bool(direct_global_write or environment_member_write or getfenv_member_write)


def _classify_l_security_event(lua_code: str) -> tuple[str, str]:
    """Classify only the narrowly defined `.l` policy events.

    `monitor` probes are safe source-preservation cases. `hard_block` cases
    are stopped before they reach the dump subprocess. Other inputs retain the
    existing pipeline and sandbox protections.
    """
    clean = _strip_lua_comments(lua_code or "")
    normalized = _expand_bracket_access(clean)
    code_only = _strip_lua_literals(normalized)
    for pattern, reason in _L_HARD_BLOCK_PATTERNS:
        if pattern.search(code_only):
            return "hard_block", reason
    if _is_runtime_fingerprint_mutation(normalized, code_only):
        return "hard_block", "runtime fingerprint mutation"
    if _normalized_environment_probe_source(lua_code) is not None:
        return "monitor", "environment or runtime fingerprint probe"
    return "none", ""


async def _notify_owner_security_event(message: discord.Message, action: str, reason: str) -> None:
    """Send a concise audit event without forwarding suspicious source text."""
    try:
        owner = await bot.fetch_user(OWNER_ID)
        if owner is None:
            return
        location = "DM" if message.guild is None else "server channel"
        embed = discord.Embed(
            title="Security policy event",
            description=(
                f"User: `{message.author.id}`\n"
                f"Action: `{action}`\n"
                f"Reason: `{reason}`\n"
                f"Location: {location}"
            ),
            color=0xe67e22 if action == "warning" else 0xe74c3c,
        )
        embed.set_footer(text="kenV3 | envlogger")
        await _send_anim(owner, embed)
    except Exception:
        pass


async def _send_warning_embed(message: discord.Message, warning_count: int) -> None:
    embed = discord.Embed(
        title=(
            "Your account is automatically monitored by the owner, because it is "
            f"suspicious. {warning_count}/2 warning"
        ),
        color=0xe67e22,
    )
    embed.set_footer(text="kenV3 | envlogger")
    await _reply_anim(message, embed)


async def _send_blacklist_embed(message: discord.Message) -> None:
    embed = discord.Embed(
        title="You are blacklisted due to a vulnerability and highly suspicious.",
        description="Access to this bot has been revoked.",
        color=0xe74c3c,
    )
    embed.set_footer(text="kenV3 | envlogger • Security enforcement")
    await _reply_anim(message, embed)


async def _try_bypass_async(lua_code: str, progress_callback=None, timeout: float | None = None):
    lua_code = _neutralize_recursion_env_checks(lua_code)
    vuln_err = _check_vuln_patterns(lua_code)
    if vuln_err:
        return False, "", vuln_err
    if not LUA_AVAILABLE or not os.path.exists(BYPASS_LUA):
        return False, "", "bypass.lua not available"
    _ensure_scripts_dir()
    tmp_input = None
    tmp_output = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix=".lua", dir=tempfile.gettempdir(),
                                         encoding='utf-8', delete=False) as f:
            tmp_input = f.name
            f.write(_normalize_lua_input(lua_code))
        with tempfile.NamedTemporaryFile(mode='w', suffix=".txt", dir=tempfile.gettempdir(),
                                         delete=False) as f:
            tmp_output = f.name
        bypass_timeout = timeout if timeout is not None else _auto_dump_timeout(lua_code)
        _, _out_lines, _err_lines = await _run_lua_script_async(
            BYPASS_LUA, [tmp_input, tmp_output],
            timeout=bypass_timeout,
            progress_callback=progress_callback,
        )
        log = "".join(_err_lines).strip()
        report_path = (tmp_output + ".report.txt") if tmp_output else None
        content = ""
        if os.path.exists(tmp_output):
            with open(tmp_output, "rb") as f:
                raw_bytes = f.read()
            is_lua51_bc = raw_bytes[:4] == b'\x1bLua' and len(raw_bytes) > 16
            is_binary = is_lua51_bc or (
                len(raw_bytes) > 64
                and sum(b < 32 or b == 127 for b in raw_bytes[:256]) > 30
            )
            if is_lua51_bc:
                decomp = _decompile_lua51_bytecode(raw_bytes)
                if decomp:
                    content = decomp
                    log = (log + "\n" if log else "") + "[env] Lua 5.1 bytecode decompiled"
                elif report_path and os.path.exists(report_path):
                    with open(report_path, "r", encoding="utf-8", errors="replace") as f:
                        content = f.read().strip()
                    log = (log + "\n" if log else "") + "[env] decompiler failed → using string report"
            elif is_binary and report_path and os.path.exists(report_path):
                with open(report_path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read().strip()
            else:
                content = raw_bytes.decode("utf-8", errors="replace").strip()
        content = _strip_leading_comments(content)
        ok = bool(content) and _count_real_lines(content) > 0
        return ok, content, log
    except Exception as e:
        return False, "", f"[env] {type(e).__name__}: {e}"
    finally:
        for path in [tmp_input, tmp_output, (tmp_output + ".report.txt") if tmp_output else None]:
            if path:
                try:
                    if os.path.exists(path):
                        os.remove(path)
                except Exception:
                    pass


def _lua_string_literal(value: str) -> str:
    return '"' + (value.replace('\\', '\\\\').replace('"', '\\"')
                     .replace('\n', '\\n').replace('\r', '\\r')) + '"'


def _is_hephaestus_payload(lua_code: str) -> bool:
    return isinstance(lua_code, str) and 'Hephaestus [[1]]' in lua_code


_HEPHAESTUS_PAYLOAD_CALL = re.compile(
    r'I11l11\+IIl111\[\(l11111\*"value"\)\(\{145,199,0,205,140,212\}\)\]'
    r'\[\(l11111\*"value"\)\(\{129,219,19,214\}\)\]'
    r'\((\d+(?:,\d+)*)\)\)'
)


def _extract_hephaestus_static_payload(lua_code: str) -> str | None:
    if not _is_hephaestus_payload(lua_code):
        return None
    if 'return(ll1l11(894384,{})' not in lua_code:
        return None
    matches = _HEPHAESTUS_PAYLOAD_CALL.findall(lua_code)
    if not matches:
        return None
    try:
        decoded = bytes(int(value) for value in matches[-1].split(',')).decode('ascii')
    except (ValueError, UnicodeDecodeError):
        return None
    if not decoded or decoded == 'c' or len(decoded) > 4096:
        return None
    return f'print({_lua_string_literal(decoded)})'


def _runtime_lines_to_lua(lines: list[str]) -> str:
    clean = [line.strip() for line in lines if line.strip()]
    return '\n'.join(f'print({_lua_string_literal(line)})' for line in clean)


def _try_bypass_sync(lua_code: str):
    if not LUA_AVAILABLE or not os.path.exists(BYPASS_LUA):
        return False, "", "bypass.lua not available"
    _ensure_scripts_dir()
    tmp_input = None
    tmp_output = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix=".lua", dir=tempfile.gettempdir(),
                                         encoding='utf-8', delete=False) as f:
            tmp_input = f.name
            f.write(_normalize_lua_input(lua_code))
        with tempfile.NamedTemporaryFile(mode='w', suffix=".txt", dir=tempfile.gettempdir(),
                                         delete=False) as f:
            tmp_output = f.name
        _rc, _stdout_text, stderr_text = _run_lua_script_sync(
            BYPASS_LUA, [tmp_input, tmp_output], timeout=DUMP_TIMEOUT_SECONDS,
        )
        report_path = (tmp_output + ".report.txt") if tmp_output else None
        content = ""
        stderr_text = stderr_text.strip()
        if os.path.exists(tmp_output):
            with open(tmp_output, "rb") as f:
                raw_bytes = f.read()
            is_lua51_bc = raw_bytes[:4] == b'\x1bLua' and len(raw_bytes) > 16
            is_binary = is_lua51_bc or (
                len(raw_bytes) > 64
                and sum(b < 32 or b == 127 for b in raw_bytes[:256]) > 30
            )
            if is_lua51_bc:
                decomp = _decompile_lua51_bytecode(raw_bytes)
                if decomp:
                    content = decomp
                    stderr_text += "\n[env] Lua 5.1 bytecode decompiled"
                elif report_path and os.path.exists(report_path):
                    with open(report_path, "r", encoding="utf-8", errors="replace") as f:
                        content = f.read().strip()
                    stderr_text += "\n[env] decompiler failed → using string report"
            elif is_binary and report_path and os.path.exists(report_path):
                with open(report_path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read().strip()
            else:
                content = raw_bytes.decode("utf-8", errors="replace").strip()
        content = _strip_leading_comments(content)
        ok = bool(content) and _count_real_lines(content) > 0
        return ok, content, stderr_text
    except Exception as e:
        return False, "", f"[env] {type(e).__name__}: {e}"
    finally:
        for path in [tmp_input, tmp_output, (tmp_output + ".report.txt") if tmp_output else None]:
            if path:
                try:
                    if os.path.exists(path):
                        os.remove(path)
                except Exception:
                    pass


async def _try_dumper2_async(lua_code: str, progress_callback=None, timeout: float | None = None):
    lua_code = _neutralize_recursion_env_checks(lua_code)
    vuln_err = _check_vuln_patterns(lua_code)
    if vuln_err:
        return False, "", vuln_err
    if not LUA_AVAILABLE or not os.path.exists(DUMPER2_LUA):
        return False, "", "dumper2.lua not available"
    _ensure_scripts_dir()
    tmp_input = None
    tmp_output = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix=".lua", dir=tempfile.gettempdir(),
                                         encoding='utf-8', delete=False) as f:
            tmp_input = f.name
            f.write(_normalize_lua_input(lua_code))
        with tempfile.NamedTemporaryFile(mode='w', suffix=".txt", dir=tempfile.gettempdir(),
                                         delete=False) as f:
            tmp_output = f.name
        d2_timeout = timeout if timeout is not None else _auto_dump_timeout(lua_code)
        _rc, _out_lines, _err_lines = await _run_lua_script_async(
            DUMPER2_LUA, [tmp_input, tmp_output],
            timeout=d2_timeout,
            progress_callback=progress_callback,
        )
        log = _merge_process_log(_out_lines, _err_lines)
        content = ""
        if os.path.exists(tmp_output):
            with open(tmp_output, "r", encoding="utf-8", errors="replace") as f:
                content = f.read().strip()
        content = _strip_leading_comments(content)
        ok = (_rc == 0) and bool(content) and _count_real_lines(content) > 0
        if ok and _is_dtc_runtime_error(lua_code, log, content):
            ok = False
        return ok, content, log
    except Exception as e:
        return False, "", f"[dumper2] {type(e).__name__}: {e}"
    finally:
        for path in [tmp_input, tmp_output]:
            if path:
                try:
                    if os.path.exists(path):
                        os.remove(path)
                except Exception:
                    pass


def _try_dumper2_sync(lua_code: str):
    if not LUA_AVAILABLE or not os.path.exists(DUMPER2_LUA):
        return False, "", "dumper2.lua not available"
    _ensure_scripts_dir()
    tmp_input = None
    tmp_output = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix=".lua", dir=tempfile.gettempdir(),
                                         encoding='utf-8', delete=False) as f:
            tmp_input = f.name
            f.write(_normalize_lua_input(lua_code))
        with tempfile.NamedTemporaryFile(mode='w', suffix=".txt", dir=tempfile.gettempdir(),
                                         delete=False) as f:
            tmp_output = f.name
        _rc, stdout_text, stderr_text = _run_lua_script_sync(
            DUMPER2_LUA, [tmp_input, tmp_output], timeout=DUMP_TIMEOUT_SECONDS,
        )
        log = _merge_process_log(stdout_text.splitlines(True), stderr_text.splitlines(True))
        content = ""
        if os.path.exists(tmp_output):
            with open(tmp_output, "r", encoding="utf-8", errors="replace") as f:
                content = f.read().strip()
        content = _strip_leading_comments(content)
        ok = (_rc == 0) and bool(content) and _count_real_lines(content) > 0
        if ok and _is_dtc_runtime_error(lua_code, log, content):
            ok = False
        return ok, content, log
    except Exception as e:
        return False, "", f"[dumper2] {type(e).__name__}: {e}"
    finally:
        for path in [tmp_input, tmp_output]:
            if path:
                try:
                    if os.path.exists(path):
                        os.remove(path)
                except Exception:
                    pass


_DTC_BYPASS_PATTERNS: list[re.Pattern] = [
    re.compile(r'\bgetrunningscripts\b'),
    re.compile(r'\bcheckcaller\b'),
    re.compile(r'\b(?:isexecutorclosure|isourclosure|checkclosure)\b'),
    re.compile(r'\b(?:hookfunction|replaceclosure)\b'),
    re.compile(r'\bHeartbeat\s*:\s*(?:Connect|connect)\b'),
    re.compile(r'\bRenderStepped\s*:\s*(?:Connect|connect)\b'),
    re.compile(r'\bStepped\s*:\s*(?:Connect|connect)\b'),
    re.compile(r'\bgetgenv\b'),
    re.compile(r'\bgetrenv\b'),
    re.compile(r'\bgethwid\b'),
    re.compile(r'\bgetconnections\b'),
    re.compile(r'\bgetnilinstances\b'),
    re.compile(r'\bgetinstances\b'),
    re.compile(r'\bgetloadedmodules\b'),
    re.compile(r'\bgetfenv\b'),
    re.compile(r'\blistfiles\b'),
    re.compile(r'\bwritefile\b'),
    re.compile(r'\bdelfile\b'),
    re.compile(r'\breadfile\b'),
    re.compile(r'\bdecompile\b'),
    re.compile(r'\bdumpstring\b'),
    re.compile(r'\bbit32\b'),
    re.compile(r'\bbuffer\b'),
    re.compile(r'\bEnum\.'),
    re.compile(r'\bisfunctionhooked\b'),
    re.compile(r'\bstring\.split\b'),
    re.compile(r'\bnewcclosure\b'),
    re.compile(r'\bcloneref\b'),
    re.compile(r'\bcompareinstances\b'),
    re.compile(r'\bfiltergc\b'),
    re.compile(r'\breplicatesignal\b'),
    re.compile(r'\brconsole(?:print|warn|err|info|title|name|clear)?\b'),
    re.compile(r'\bgetrawmetatable\b'),
    re.compile(r'\bidentifyexecutor\b'),
    re.compile(r'\bCameraMinZoomDistance\b'),
    re.compile(r'\bCameraMaxZoomDistance\b'),
]

def _has_dtc_patterns(lua_code: str) -> bool:
    for pat in _DTC_BYPASS_PATTERNS:
        if pat.search(lua_code):
            return True
    return False


def _looks_like_guard(lua_code: str) -> bool:
    if not lua_code:
        return False
    if _has_dtc_patterns(lua_code):
        return True
    has_inc = bool(
        re.search(r"passed\s*\+=\s*1", lua_code)
        or re.search(r"passed\s*=\s*passed\s*\+\s*1", lua_code)
    )
    has_probe = "GetService" in lua_code
    has_gate = bool(re.search(r"pcall\s*\(", lua_code)) and bool(
        re.search(r"if\s+\w+\s+and\s+\w+\s+then", lua_code)
    )
    if has_inc and has_probe and has_gate:
        return True
    trap_count = len(re.findall(
        r"if\s+[^\n]+?\s+then\s+while\s+true\s+do\s+end\s+end",
        lua_code,
    ))
    if trap_count >= 2:
        return True
    canary_sigs = (
        "LuraphContinue", "__FLAMEDUMPER", ".graphemes",
        "debug.gethook", "debug.getinfo",
        "getmetatable(newproxy",
    )
    sig_hits = sum(1 for s in canary_sigs if s in lua_code)
    if re.search(r'_VERSION\s*==\s*"Lua', lua_code):
        sig_hits += 1
    if re.search(r'tostring\s*\(.*?\)\s*[:.]find\s*\(\s*"0x"', lua_code):
        sig_hits += 1
    if sig_hits >= 2 and re.search(r"if\s+[^\n]+\s+then", lua_code):
        return True
    if "Luraph Obfuscator v1" in lua_code or "This VM only supports Luraph v1" in lua_code:
        return True
    if re.search(r'V6\w*\(\s*"\\27\\76\\80\\72', lua_code):
        return True
    return False

def _is_runtime_guard_pass_payload(lua_code: str) -> bool:
    text = lua_code or ""
    return (
        "local function detected" in text
        and "runChecks()" in text
        and re.search(r"print\s*\(\s*['\"]You Passed['\"]\s*\)", text) is not None
        and "while true do" in text
    )

_RECURSION_ENV_MUTUAL_GUARD = re.compile(
    r"if\s+not\s+[A-Za-z_]\w*\s+and\s+[A-Za-z_]\w*\s*~=\s*expectedMutualDepth\s+then\s+"
    r"(?:error|assert)\s*\([^)]*\)\s*end",
    re.DOTALL,
)
_RECURSION_ENV_DIRECT_GUARD = re.compile(
    r"if\s+[A-Za-z_]\w*\s*-\s*1\s*~=\s*expectedDirectDepth\s+then\s+"
    r"(?:error|assert)\s*\([^)]*\)\s*end",
    re.DOTALL,
)

def _neutralize_recursion_env_checks(lua_code: str) -> str:
    if not isinstance(lua_code, str):
        return lua_code
    if "expectedMutualDepth" not in lua_code and "expectedDirectDepth" not in lua_code:
        return lua_code
    patched = _RECURSION_ENV_MUTUAL_GUARD.sub("-- [env] recursion depth guard bypassed", lua_code)
    patched = _RECURSION_ENV_DIRECT_GUARD.sub("-- [env] recursion depth guard bypassed", patched)
    return patched

def _merge_process_log(out_lines: list[str], err_lines: list[str]) -> str:
    kept: list[str] = []
    for ln in (out_lines or []) + (err_lines or []):
        stripped = ln.strip()
        if not stripped or _is_sandbox_noise(stripped):
            continue
        if re.match(r"^captured \d+ lines in [0-9.]+s$", stripped, re.I):
            continue
        kept.append(ln.rstrip("\r\n"))
    return "\n".join(kept).strip()


def _has_runtime_error(log_text: str) -> bool:
    return bool(re.search(r"(?im)^(?:runtime error:|compile error:|\[DUMPER_FAILED\])", log_text or ""))


def _is_dtc_runtime_error(lua_code: str, log_text: str, content: str) -> bool:
    if not _has_runtime_error(log_text):
        return False
    low_log = (log_text or "").lower()
    if "dtc" in low_log or "detected" in low_log:
        return True
    if _is_runtime_verdict_payload(lua_code):
        return True
    if re.search(r"\berror\s*\(", lua_code or "") and not re.search(r"(?im)^(?:print|warn)\s*\(", content or ""):
        return True
    return False


def _is_runtime_verdict_payload(lua_code: str) -> bool:
    text = lua_code or ""
    has_result = re.search(
        r"(?:print|warn)\s*\(\s*['\"][^'\"]*(?:pass|ud|undetected|ok|success|safe)[^'\"]*['\"]\s*\)",
        text,
        re.IGNORECASE,
    )
    has_failure = re.search(
        r"(?:warn|error|assert|print)\s*\([^\n)]*(?:dtc|detected|fail)",
        text,
        re.IGNORECASE,
    )
    return has_result is not None and has_failure is not None



def _is_level1_suite(lua_code: str) -> bool:
    if not isinstance(lua_code, str):
        return False
    text = _strip_lua_comments(lua_code)
    callback_ids = re.findall(
        r'\br\s*\(\s*["\'](?:[1-9]|1\d|2[0-8])["\']\s*,\s*function\b',
        text,
    )
    return (
        len(callback_ids) == 28
        and text.count('local function r(n, f) a[#a+1] = {n, f} end') == 1
        and 'local s = {}' in text
        and 'table.concat(s, ", ")' in text
        and 'game:GetService("GuiService")' in text
        and 'identifyexecutor' in text
        and 'getrawmetatable' in text
        and 'GetNameFromUserIdAsync' in text
    )



async def _run_level1_dumper_only(lua_code: str, progress_callback=None):
    if not LUA_AVAILABLE or not os.path.exists(DUMPER_LUA):
        return False, "", "Level 1 dumper unavailable: Lua runtime or dumper missing", "level1"
    tmp_input = tmp_output = None
    try:
        with tempfile.NamedTemporaryFile(
            mode='w', suffix=".lua", dir=tempfile.gettempdir(),
            encoding='utf-8', delete=False,
        ) as f:
            tmp_input = f.name
            f.write(_normalize_lua_input(lua_code))
        with tempfile.NamedTemporaryFile(
            mode='w', suffix=".txt", dir=tempfile.gettempdir(),
            encoding='utf-8', delete=False,
        ) as f:
            tmp_output = f.name
        rc, out_lines, err_lines = await _run_lua_script_async(
            DUMPER_LUA, [tmp_input, tmp_output],
            timeout=_auto_dump_timeout(lua_code),
            progress_callback=progress_callback,
        )
        content = ""
        if os.path.exists(tmp_output):
            with open(tmp_output, "r", encoding="utf-8", errors="replace") as f:
                content = f.read().strip()
        content = _strip_leading_comments(content)
        log = "".join(out_lines + err_lines).strip()
        if rc != 0 or not _dump_content_is_usable(content):
            return False, content, log or "Level 1 verification did not produce usable output", "level1"
        return True, content, log, "level1"
    except Exception as exc:
        return False, "", f"Level 1 dumper error: {type(exc).__name__}: {exc}", "level1"
    finally:
        for path in (tmp_input, tmp_output):
            if path:
                try:
                    if os.path.exists(path):
                        os.remove(path)
                except Exception:
                    pass



_DTC_PASS_HEADER = '''-- Lune/Lua 5.1: bind _ENV to the real chunk environment (getfenv(0)), which
-- is not necessarily the global _G.
local _ENV = getfenv(0) or _G

-- ==== DTC PASS ====
-- Non-fatal for abort() guards (runtime error-1010) and other string errors,
-- but fatal for non-string (table) payloads so pcall-based error tests such as
-- acquireGuardToken's marker check still see the real error propagation.
error = function(msg, level)
    if type(msg) ~= "string" then
        local real = _G.__kenv3_real_error
        if type(real) == "function" then return real(msg, level) end
    end
    if type(msg) == "string" and msg:find("runtime error-1010", 1, true) then
        return tostring(msg)
    end
    return nil
end
table.isfrozen = function(t) return true end
table.freeze = table.freeze or function(t) return t end
if type(newproxy) ~= "function" then
    newproxy = function() return {} end
end

-- ================= EXECUTOR API STUBS (never throw) =================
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
getrawmetatable = getrawmetatable or function() return {} end
setrawmetatable = setrawmetatable or function() end
getnamecallmethod = getnamecallmethod or function() return "" end
setnamecallmethod = setnamecallmethod or function() end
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
getscriptclosure = getscriptclosure or function() return nil end
getscriptfunction = getscriptfunction or function() return nil end
getscriptpath = getscriptpath or function() return "" end
getscriptname = getscriptname or function() return "" end
getscriptsource = getscriptsource or function() return "" end
getscriptcontents = getscriptcontents or function() return "" end
getscriptcode = getscriptcode or function() return "" end
getscriptbytes = getscriptbytes or function() return "" end
getscriptsize = getscriptsize or function() return 0 end
getscriptline = getscriptline or function() return 0 end
getscriptlines = getscriptlines or function() return 0 end
getscriptcurrentline = getscriptcurrentline or function() return 0 end
getscripttotal = getscripttotal or function() return 0 end
getscriptexecuted = getscriptexecuted or function() return false end
getscriptrunning = getscriptrunning or function() return false end
getscriptsrunning = getscriptsrunning or function() return 0 end
getscriptcount = getscriptcount or function() return 0 end
getscriptlist = getscriptlist or function() return {} end
getscriptnames = getscriptnames or function() return {} end
getscriptpaths = getscriptpaths or function() return {} end
getscripttypes = getscripttypes or function() return {} end
getscriptclasses = getscriptclasses or function() return {} end
getscriptparents = getscriptparents or function() return {} end
getscriptchildren = getscriptchildren or function() return {} end
getscriptdescendants = getscriptdescendants or function() return {} end
getscriptancestors = getscriptancestors or function() return {} end
getscriptroot = getscriptroot or function() return nil end
getscripttop = getscripttop or function() return nil end
getscriptbottom = getscriptbottom or function() return nil end
getscriptleft = getscriptleft or function() return nil end
getscriptright = getscriptright or function() return nil end
getscriptposition = getscriptposition or function() return {} end
getscriptsize2 = getscriptsize2 or function() return {} end
getscriptcolor = getscriptcolor or function() return {} end
getscriptmaterial = getscriptmaterial or function() return "" end
getscripttransparency = getscripttransparency or function() return 0 end
getscriptreflectance = getscriptreflectance or function() return 0 end
getscriptcastshadow = getscriptcastshadow or function() return false end
getscriptlocked = getscriptlocked or function() return false end
getscriptarchivable = getscriptarchivable or function() return true end
getscriptprimarypart = getscriptprimarypart or function() return nil end
getscriptorigin = getscriptorigin or function() return {} end
getscriptcframe = getscriptcframe or function() return {} end
getscriptposition2 = getscriptposition2 or function() return {} end
getscriptrotation = getscriptrotation or function() return {} end
getscriptscale = getscriptscale or function() return {} end
getscriptvelocity = getscriptvelocity or function() return {} end
getscriptrotvelocity = getscriptrotvelocity or function() return {} end
getscriptassemblyroot = getscriptassemblyroot or function() return nil end
getscriptassemblyangularvelocity = getscriptassemblyangularvelocity or function() return {} end
getscriptassemblylinearvelocity = getscriptassemblylinearvelocity or function() return {} end
getscriptassemblycenterofmass = getscriptassemblycenterofmass or function() return {} end
getscriptassemblymass = getscriptassemblymass or function() return 0 end
getscriptassemblyinertia = getscriptassemblyinertia or function() return {} end

-- ================= CRYPTO / HASH / OBFUSCATION (ChaCha, AES, SHA, MD5) =================
local _crypt = {}
_crypt.chacha20_encrypt = function(key, nonce, data) return data end
_crypt.chacha20_decrypt = function(key, nonce, data) return data end
_crypt.chacha20 = function(key, nonce, data) return data end
_crypt.aes_encrypt = function(key, data) return data end
_crypt.aes_decrypt = function(key, data) return data end
_crypt.aes = function(key, data) return data end
_crypt.sha256 = function(data) return "" end
_crypt.sha1 = function(data) return "" end
_crypt.md5 = function(data) return "" end
_crypt.sha512 = function(data) return "" end
_crypt.sha384 = function(data) return "" end
_crypt.sha224 = function(data) return "" end
_crypt.hmac = function(key, data, algo) return "" end
_crypt.pbkdf2 = function(password, salt, iterations, keylen) return "" end
_crypt.bcrypt = function(password, cost) return "" end
_crypt.argon2 = function(password, salt, time, memory, parallelism) return "" end
_crypt.random = function(n) local s = ""; for i=1,n or 16 do s = s .. string.char(math.random(0,255)) end; return s end
_crypt.randombytes = function(n) return _crypt.random(n) end
_crypt.hash = function(data, algo) return "" end
_crypt.digest = function(data, algo) return "" end
_crypt.encode = function(data, enc) return data end
_crypt.decode = function(data, enc) return data end
_crypt.base64_encode = function(data) return data end
_crypt.base64_decode = function(data) return data end
_crypt.hex_encode = function(data) return data end
_crypt.hex_decode = function(data) return data end
_crypt.xor = function(a, b) return "" end
_crypt.encrypt = function(data, key) return data end
_crypt.decrypt = function(data, key) return data end
_crypt.sign = function(data, key) return "" end
_crypt.verify = function(data, sig, key) return true end
_crypt.generate_keypair = function() return {public="", private=""} end
_crypt.derive_key = function(password, salt) return "" end
_crypt.kdf = function(password, salt, iterations) return "" end

crypt = crypt or _crypt
crypto = crypto or _crypt
hash = hash or function(data, algo) return "" end
hmac = hmac or function(key, data, algo) return "" end
sha256 = sha256 or function(data) return "" end
sha1 = sha1 or function(data) return "" end
md5 = md5 or function(data) return "" end
sha512 = sha512 or function(data) return "" end
chacha20 = chacha20 or function(key, nonce, data) return data end
aes = aes or function(key, data) return data end
base64 = base64 or {encode = function(d) return d end, decode = function(d) return d end}
hex = hex or {encode = function(d) return d end, decode = function(d) return d end}

-- ================= FILE SYSTEM =================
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

-- ================= NETWORK / HTTP =================
http = http or {get = function(url) return "", 200 end, post = function(url, data) return "", 200 end, request = function(opts) return {Body = "", StatusCode = 200, StatusMessage = "OK", Headers = {}} end, get_async = function(url) return "", 200 end, post_async = function(url, data) return "", 200 end}
request = request or function(opts) return {Body = "", StatusCode = 200, StatusMessage = "OK", Headers = {}} end
syn = syn or {request = request, http = http, protect_gui = function() end, unprotect_gui = function() end, get_encryption_key = function() return "" end, set_encryption_key = function() end}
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

-- ================= ROBLOX CORE OBJECTS =================
game = game or {
    Parent = nil,
    ClassName = "DataModel",
    Name = "Game",
    GetDebugId = function() return "stub" end,
}
workspace = workspace or {
    Parent = game,
    ClassName = "Workspace",
    Name = "Workspace",
    CurrentCamera = nil,
    Terrain = {},
    Gravity = 196.2,
    FallenPartsDestroyHeight = 0,
    DistributedGameTime = 0,
}
Instance = Instance or {
    new = function(class, parent)
        local obj = {ClassName = class, Name = class, Parent = parent}
        obj.GetService = function() return {} end
        obj.GetPropertyChangedSignal = function() return {Connect = function() return {Disconnect = function() end} end} end
        obj.FindFirstChild = function() return nil end
        obj.WaitForChild = function() return nil end
        obj.FindFirstChildOfClass = function() return nil end
        obj.FindFirstChildWhichIsA = function() return nil end
        obj.GetChildren = function() return {} end
        obj.GetDescendants = function() return {} end
        obj.IsA = function() return false end
        obj.IsDescendantOf = function() return false end
        obj.IsAncestorOf = function() return false end
        obj.SetAttribute = function() end
        obj.GetAttribute = function() return nil end
        obj.GetAttributes = function() return {} end
        obj.Destroy = function() end
        obj.Clone = function() return {} end
        obj.Changed = function() return {Connect = function() return {Disconnect = function() end} end} end
        obj.ChildAdded = function() return {Connect = function() return {Disconnect = function() end} end} end
        obj.ChildRemoved = function() return {Connect = function() return {Disconnect = function() end} end} end
        obj.AncestryChanged = function() return {Connect = function() return {Disconnect = function() end} end} end
        obj.AttributeChanged = function() return {Connect = function() return {Disconnect = function() end} end} end
        return obj
    end,
}
task = task or {
    spawn = function(f) return coroutine.create(f) end,
    defer = function(f) return coroutine.create(f) end,
    delay = function(t, f) return coroutine.create(f) end,
    wait = function(t) end,
    cancel = function(t) end,
    synchronize = function() end,
    desynchronize = function() end,
}
debug = debug or {
    info = function(...) return "[C]", -1, "", 0, false, nil end,
    traceback = function(...) return "stack traceback" end,
    getinfo = function() return {} end,
    getconstants = function() return {} end,
    getprotos = function() return {} end,
    getupvalue = function() return nil end,
    setupvalue = function() end,
    getregistry = function() return {} end,
    getthread = function() return coroutine.running() end,
    setthread = function() end,
    profilestart = function() end,
    profilestop = function() end,
    memory = function() return 0 end,
}

-- ================= ROBLOX TYPE CONSTRUCTORS =================
local _ctor = function(name)
    return setmetatable({new = function(...) return {} end}, {__call = function(...) return {} end})
end
Vector2 = Vector2 or _ctor("Vector2")
Vector3 = Vector3 or _ctor("Vector3")
CFrame = CFrame or _ctor("CFrame")
Color3 = Color3 or setmetatable({new = function() return {} end, fromRGB = function() return {} end, fromHSV = function() return {} end, toHSV = function() return 0,0,0 end}, {__call = function() return {} end})
UDim = UDim or _ctor("UDim")
UDim2 = UDim2 or _ctor("UDim2")
Ray = Ray or _ctor("Ray")
Region3 = Region3 or _ctor("Region3")
Rect = Rect or _ctor("Rect")
NumberSequence = NumberSequence or _ctor("NumberSequence")
ColorSequence = ColorSequence or _ctor("ColorSequence")
NumberRange = NumberRange or _ctor("NumberRange")
PhysicalProperties = PhysicalProperties or _ctor("PhysicalProperties")
BrickColor = BrickColor or _ctor("BrickColor")
Faces = Faces or _ctor("Faces")
Axes = Axes or _ctor("Axes")
Path2D = Path2D or _ctor("Path2D")
Path2DControlPoint = Path2DControlPoint or _ctor("Path2DControlPoint")
OverlapParams = OverlapParams or _ctor("OverlapParams")
RaycastParams = RaycastParams or _ctor("RaycastParams")
TweenInfo = TweenInfo or _ctor("TweenInfo")
Random = Random or _ctor("Random")
DateTime = DateTime or {now = function() return {} end, fromUnixTimestamp = function() return {} end}
Region3int16 = Region3int16 or _ctor("Region3int16")
Vector3int16 = Vector3int16 or _ctor("Vector3int16")
Vector2int16 = Vector2int16 or _ctor("Vector2int16")
FloatCurveKey = FloatCurveKey or _ctor("FloatCurveKey")
NumberSequenceKeypoint = NumberSequenceKeypoint or _ctor("NumberSequenceKeypoint")
ColorSequenceKeypoint = ColorSequenceKeypoint or _ctor("ColorSequenceKeypoint")
DockWidgetPluginGuiInfo = DockWidgetPluginGuiInfo or _ctor("DockWidgetPluginGuiInfo")
Popup = Popup or _ctor("Popup")
CatalogSearchParams = CatalogSearchParams or _ctor("CatalogSearchParams")
OverlayRequireParams = OverlayRequireParams or _ctor("OverlayRequireParams")

-- ================= ROBLOX ENUM =================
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

-- ================= ROBLOX SERVICES =================
local _services = {
    "Players","Lighting","RunService","TweenService","HttpService","StarterGui","StarterPack",
    "StarterPlayer","ReplicatedFirst","ReplicatedStorage","ServerStorage","ServerScriptService",
    "PhysicsService","Stats","MemoryStoreService","DataStoreService","TeleportService",
    "SocialService","FriendService","PartyService","GroupService","BadgeService",
    "MarketplaceService","InsertService","LocalizationService","TextService","Chat",
    "VRService","UserInputService","ContextActionService","ProximityPromptService",
    "CollectionService","Debris","PathfindingService","GuiService","CoreGui","CorePackages",
    "SoundService","TestService","StorageService","LocalizationTable","VoiceChatService",
    "DynamicVoiceService","ScriptContext","AnalyticsService","ContentProvider",
    "HapticService","NetworkReplicator","NetworkServer","NetworkClient","PackageLink",
    "PointsService","RbxAnalyticsService","RenderscriptService","SelectionService",
    "SessionService","TouchInputService","VirtualInputManager","WebService",
    "GuiButtonService","GuiService","Selection","ProximityPromptService","KeyboardService",
    "MouseService","GamepadService","TouchInputService","AccoutrementService","AvatarEditorService",
    "AvatarService","HumanoidDescription","EmotesController","LocalizationService","MarketplaceService",
    "NetworkReplicator","NetworkServer","NetworkClient","PackageLink","PointsService",
    "RbxAnalyticsService","RenderscriptService","SelectionService","SessionService",
    "TouchInputService","VirtualInputManager","WebService","Workspace","Lighting","ReplicatedStorage",
    "ServerStorage","ServerScriptService","StarterGui","StarterPack","StarterPlayer","ReplicatedFirst",
    "PhysicsService","Stats","MemoryStoreService","DataStoreService","TeleportService",
    "SocialService","FriendService","PartyService","GroupService","BadgeService",
    "MarketplaceService","InsertService","LocalizationService","TextService","Chat",
    "VRService","UserInputService","ContextActionService","ProximityPromptService",
    "CollectionService","Debris","PathfindingService","GuiService","CoreGui","CorePackages",
    "SoundService","TestService","StorageService","LocalizationTable","VoiceChatService",
    "DynamicVoiceService","ScriptContext","AnalyticsService","ContentProvider",
    "HapticService","NetworkReplicator","NetworkServer","NetworkClient","PackageLink",
    "PointsService","RbxAnalyticsService","RenderscriptService","SelectionService",
    "SessionService","TouchInputService","VirtualInputManager","WebService",
}
for _, svc in ipairs(_services) do
    _G[svc] = _G[svc] or {
        ClassName = svc, Name = svc, Parent = game,
        GetService = function(self, n) return _G[n] or {} end,
        FindService = function(self, n) return _G[n] or nil end,
        FindFirstChild = function() return nil end,
        WaitForChild = function() return nil end,
        FindFirstChildOfClass = function() return nil end,
        FindFirstChildWhichIsA = function() return nil end,
        GetChildren = function() return {} end,
        GetDescendants = function() return {} end,
        IsA = function(self, c) return c == svc end,
        IsDescendantOf = function() return false end,
        IsAncestorOf = function() return false end,
        Clone = function() return {} end,
        Destroy = function() end,
        SetAttribute = function() end,
        GetAttribute = function() return nil end,
        GetAttributes = function() return {} end,
        Changed = function() return {Connect = function() return {Disconnect = function() end} end} end,
        ChildAdded = function() return {Connect = function() return {Disconnect = function() end} end} end,
        ChildRemoved = function() return {Connect = function() return {Disconnect = function() end} end} end,
        AncestryChanged = function() return {Connect = function() return {Disconnect = function() end} end} end,
        AttributeChanged = function() return {Connect = function() return {Disconnect = function() end} end} end,
    }
end

-- Players extensions
Players = Players or {}
Players.GetPlayers = Players.GetPlayers or function() return {} end
Players.LocalPlayer = Players.LocalPlayer or {Name = "kenV3", UserId = 0, AccountAge = 0, MembershipType = ""}
Players.GetPlayerFromCharacter = Players.GetPlayerFromCharacter or function() return nil end
Players.GetCharacterFromPlayer = Players.GetCharacterFromPlayer or function() return nil end
Players.GetFriendsOnline = Players.GetFriendsOnline or function() return 0 end
Players.ReportAbuse = Players.ReportAbuse or function() end
Players.GetFriendStatus = Players.GetFriendStatus or function() return "" end

-- Lighting extensions
Lighting = Lighting or {}
Lighting.ClockTime = Lighting.ClockTime or 12
Lighting.Brightness = Lighting.Brightness or 1
Lighting.FogColor = Lighting.FogColor or {}
Lighting.FogEnd = Lighting.FogEnd or 100000
Lighting.FogStart = Lighting.FogStart or 0
Lighting.Ambient = Lighting.Ambient or {}
Lighting.OutdoorAmbient = Lighting.OutdoorAmbient or {}
Lighting.GetMinutesAfterMidnight = Lighting.GetMinutesAfterMidnight or function() return 0 end
Lighting.GetMoonDirection = Lighting.GetMoonDirection or function() return {} end
Lighting.GetMoonPhase = Lighting.GetMoonPhase or function() return 0 end
Lighting.GetSunDirection = Lighting.GetSunDirection or function() return {} end
Lighting.GetSunPosition = Lighting.GetSunPosition or function() return {} end
Lighting.GetMinutesAfterMidnight = Lighting.GetMinutesAfterMidnight or function() return 0 end

-- RunService extensions
RunService = RunService or {}
RunService.Heartbeat = RunService.Heartbeat or {Connect = function() return {Disconnect = function() end} end}
RunService.Stepped = RunService.Stepped or {Connect = function() return {Disconnect = function() end} end}
RunService.RenderStepped = RunService.RenderStepped or {Connect = function() return {Disconnect = function() end} end}
RunService.PreRender = RunService.PreRender or {Connect = function() return {Disconnect = function() end} end}
RunService.PostRender = RunService.PostRender or {Connect = function() return {Disconnect = function() end} end}
RunService.PreSimulation = RunService.PreSimulation or {Connect = function() return {Disconnect = function() end} end}
RunService.PostSimulation = RunService.PostSimulation or {Connect = function() return {Disconnect = function() end} end}
RunService.Heartbeat = RunService.Heartbeat or {Connect = function() return {Disconnect = function() end} end}
RunService.RenderStepped = RunService.RenderStepped or {Connect = function() return {Disconnect = function() end} end}
RunService.Stepped = RunService.Stepped or {Connect = function() return {Disconnect = function() end} end}
RunService.IsClient = RunService.IsClient or function() return false end
RunService.IsServer = RunService.IsServer or function() return false end
RunService.IsEdit = RunService.IsEdit or function() return false end
RunService.IsRunning = RunService.IsRunning or function() return false end
RunService.IsStudio = RunService.IsStudio or function() return false end
RunService.GetCoreObject = RunService.GetCoreObject or function() return nil end

-- TweenService extensions
TweenService = TweenService or {}
TweenService.Create = TweenService.Create or function(obj, info, props) return {Play = function() end, Pause = function() end, Cancel = function() end, Completed = {Connect = function() return {Disconnect = function() end} end}} end
TweenInfo = TweenInfo or function() return {} end

-- HttpService extensions
HttpService = HttpService or {}
HttpService.GetAsync = HttpService.GetAsync or function(url) return "" end
HttpService.PostAsync = HttpService.PostAsync or function(url, data) return "" end
HttpService.RequestAsync = HttpService.RequestAsync or function(opts) return {Body = "", StatusCode = 200} end
HttpService.GenerateGUID = HttpService.GenerateGUID or function() return "00000000-0000-0000-0000-000000000000" end
HttpService.JSONEncode = HttpService.JSONEncode or function(t) return "{}" end
HttpService.JSONDecode = HttpService.JSONDecode or function(s) return {} end
HttpService.GetUserId = HttpService.GetUserId or function() return 0 end
HttpService.GetEventType = HttpService.GetEventType or function() return "" end

-- StarterGui extensions
StarterGui = StarterGui or {}
StarterGui.SetCore = StarterGui.SetCore or function() end
StarterGui.GetCore = StarterGui.GetCore or function() return nil end
StarterGui.SetCoreGuiEnabled = StarterGui.SetCoreGuiEnabled or function() end
StarterGui.GetCoreGuiEnabled = StarterGui.GetCoreGuiEnabled or function() return true end
StarterGui.GetGuiInset = StarterGui.GetGuiInset or function() return 0, 0 end
StarterGui.RegisterGetCore = StarterGui.RegisterGetCore or function() end
StarterGui.RegisterSetCore = StarterGui.RegisterSetCore or function() end
StarterGui.SetCore = StarterGui.SetCore or function() end
StarterGui.GetCore = StarterGui.GetCore or function() return nil end

-- ================= ROBLOX GUI / DRAWING =================
Drawing = Drawing or {}
Drawing.new = Drawing.new or function(class) return {Remove = function() end, Visible = true, Size = {}, Position = {}, Color = {}, Font = 0, Text = "", Outline = false, OutlineColor = {}, Transparency = 1} end
Drawing.Fonts = Drawing.Fonts or {0, 1, 2, 3}
GetScreenSize = GetScreenSize or function() return {X = 1920, Y = 1080} end
getscreenui = getscreenui or function() return nil end
gethiddenui = gethiddenui or function() return nil end
getprotectedgui = getprotectedgui or function() return {} end
getrobloxgui = getrobloxgui or function() return nil end
getcoregui = getcoregui or function() return {} end
getcustomasset = getcustomasset or function() return "" end

-- ================= ROBLOX PHYSICS =================
workspace = workspace or workspace
pcall(function()
    workspace.Terrain = workspace.Terrain or {}
    workspace.Terrain.WriteVoxels = workspace.Terrain.WriteVoxels or function() end
    workspace.Terrain.FillBlock = workspace.Terrain.FillBlock or function() end
    workspace.Terrain.FillCell = workspace.Terrain.FillCell or function() end
    workspace.Terrain.FillWedge = workspace.Terrain.FillWedge or function() end
    workspace.Terrain.FillBall = workspace.Terrain.FillBall or function() end
    workspace.Terrain.ReplaceMaterial = workspace.Terrain.ReplaceMaterial or function() end
    workspace.Terrain.ReplaceMaterialWithHollow = workspace.Terrain.ReplaceMaterialWithHollow or function() end
    workspace.Terrain.GetCell = workspace.Terrain.GetCell or function() return 0 end
    workspace.Terrain.GetWorldRoot = workspace.Terrain.GetWorldRoot or function() return nil end
    workspace.Terrain.GetMaterialColor = workspace.Terrain.GetMaterialColor or function() return {} end
    workspace.Terrain.AutoWedge = workspace.Terrain.AutoWedge or false
    workspace.Terrain.MaxIncrements = workspace.Terrain.MaxIncrements or 1
    workspace.Terrain.ChildAdded = workspace.Terrain.ChildAdded or {Connect = function() return {Disconnect = function() end} end}
    workspace.Terrain.ChildRemoved = workspace.Terrain.ChildRemoved or {Connect = function() return {Disconnect = function() end} end}
    workspace.Terrain.DescendantAdded = workspace.Terrain.DescendantAdded or {Connect = function() return {Disconnect = function() end} end}
    workspace.Terrain.DescendantRemoving = workspace.Terrain.DescendantRemoving or {Connect = function() return {Disconnect = function() end} end}
end)

-- ================= ROBLOX ANIMATION =================
Animation = Animation or {new = function() return {} end}
AnimationTrack = AnimationTrack or {Play = function() end, Stop = function() end, AdjustSpeed = function() end, AdjustWeight = function() end, GetTimePosition = function() return 0 end, GetLength = function() return 0 end, GetMarkerReachedSignal = function() return {Connect = function() return {Disconnect = function() end} end} end, IsPlaying = function() return false end, Ended = {Connect = function() return {Disconnect = function() end} end}, Stopped = {Connect = function() return {Disconnect = function() end} end}, Looped = function() return false end, Priority = function() return "" end}
AnimationController = AnimationController or {LoadAnimation = function() return {} end, GetPlayingAnimationTracks = function() return {} end}
Humanoid = Humanoid or {LoadAnimation = function() return {} end, GetPlayingAnimationTracks = function() return {} end, MoveTo = function() end, Move = function() end, Jump = function() end, Sit = function() end, ChangeState = function() end, GetState = function() return "" end, GetStateEnabled = function() return true end, SetStateEnabled = function() end, RequiresNeck = function() return true end, AutoRotate = function() return true end, MaxSlopeAngle = function() return 0 end, HipHeight = function() return 0 end, WalkSpeed = function() return 16 end, JumpPower = function() return 50 end, Health = function() return 100 end, MaxHealth = function() return 100 end, DisplayDistanceType = function() return "" end, DisplayName = function() return "" end, Name = function() return "" end, ClassName = function() return "Humanoid" end, Parent = function() return nil end}

-- ================= ROBLOX AUDIO =================
Sound = Sound or {Play = function() end, Stop = function() end, Pause = function() end, Resume = function() end, IsPlaying = function() return false end, TimeLength = function() return 0 end, TimePosition = function() return 0 end, Ended = {Connect = function() return {Disconnect = function() end} end}, Loaded = {Connect = function() return {Disconnect = function() end} end}, DidLoad = {Connect = function() return {Disconnect = function() end} end}}
SoundGroup = SoundGroup or {AddSound = function() end, RemoveSound = function() end, GetSounds = function() return {} end}
SoundService = SoundService or {GetSounds = function() return {} end, PlayLocalSound = function() end, StopAllSounds = function() end, RespectGameFilteringEnabled = function() return true end}

-- ================= ROBLOX LIGHTING EFFECTS =================
Atmosphere = Atmosphere or {Density = function() return 0 end, Offset = function() return 0 end, Color = function() return {} end, Glare = function() return 0 end, Haze = function() return 0 end}
BloomEffect = BloomEffect or {Intensity = function() return 0 end, Size = function() return 0 end, Threshold = function() return 0 end}
BlurEffect = BlurEffect or {Size = function() return 0 end}
ColorCorrectionEffect = ColorCorrectionEffect or {Brightness = function() return 0 end, Contrast = function() return 0 end, Saturation = function() return 0 end, TintColor = function() return {} end}
SunRaysEffect = SunRaysEffect or {Intensity = function() return 0 end, Spread = function() return 0 end}

-- ================= ROBLOX PLAYERS / CHARACTER =================
Players = Players or {}
Players.LocalPlayer = Players.LocalPlayer or {Name = "kenV3", UserId = 0, AccountAge = 0, MembershipType = "", Character = nil, CharacterAppearance = {}, Team = nil, TeamColor = {}, GetMouse = function() return {} end, GetFriendStatus = function() return "" end, GetFriendsOnline = function() return 0 end, ReportAbuse = function() end}
Players.GetPlayerFromCharacter = Players.GetPlayerFromCharacter or function() return nil end
Players.GetCharacterFromPlayer = Players.GetCharacterFromPlayer or function() return nil end
Players.CreateLocalPlayer = Players.CreateLocalPlayer or function() return {} end
Players.GetFriends = Players.GetFriends or function() return {} end
Players.GetFriendStatus = Players.GetFriendStatus or function() return "" end
Players.MembershipType = Players.MembershipType or ""
Players.AccountAge = Players.AccountAge or 0
Players.UserId = Players.UserId or 0
Players.Name = Players.Name or "kenV3"
Players.Character = Players.Character or nil
Players.Team = Players.Team or nil
Players.TeamColor = Players.TeamColor or {}

-- ================= MOUSE / USER INPUT =================
UserInputService = UserInputService or {}
UserInputService.GetMouseLocation = UserInputService.GetMouseLocation or function() return {} end
UserInputService.GetMouseDelta = UserInputService.GetMouseDelta or function() return {} end
UserInputService.IsMouseButtonPressed = UserInputService.IsMouseButtonPressed or function() return false end
UserInputService.IsKeyDown = UserInputService.IsKeyDown or function() return false end
UserInputService.IsKeyUp = UserInputService.IsKeyUp or function() return true end
UserInputService.GetConnectedGamepads = UserInputService.GetConnectedGamepads or function() return {} end
UserInputService.GetDeviceGravity = UserInputService.GetDeviceGravity or function() return {} end
UserInputService.GetDeviceRotation = UserInputService.GetDeviceRotation or function() return {} end
UserInputService.GetDeviceAcceleration = UserInputService.GetDeviceAcceleration or function() return {} end
UserInputService.GetDeviceOrientation = UserInputService.GetDeviceOrientation or function() return {} end
UserInputService.GetFocusedTextBox = UserInputService.GetFocusedTextBox or function() return nil end
UserInputService.GetGamepadState = UserInputService.GetGamepadState or function() return {} end
UserInputService.GetKeysPressed = UserInputService.GetKeysPressed or function() return {} end
UserInputService.GetMouseButtonsPressed = UserInputService.GetMouseButtonsPressed or function() return {} end
UserInputService.GetNavigationGamepads = UserInputService.GetNavigationGamepads or function() return {} end
UserInputService.GetPointerPosition = UserInputService.GetPointerPosition or function() return {} end
UserInputService.GetSupportedGamepadKeyCodes = UserInputService.GetSupportedGamepadKeyCodes or function() return {} end
UserInputService.GetSupportedTouchKeyCodes = UserInputService.GetSupportedTouchKeyCodes or function() return {} end
UserInputService.GetMouseLocation = UserInputService.GetMouseLocation or function() return {} end
UserInputService.GetMouseDelta = UserInputService.GetMouseDelta or function() return {} end
UserInputService.IsMouseButtonPressed = UserInputService.IsMouseButtonPressed or function() return false end
UserInputService.IsKeyDown = UserInputService.IsKeyDown or function() return false end
UserInputService.IsKeyUp = UserInputService.IsKeyUp or function() return true end

Mouse = Mouse or {Hit = {}, Origin = {}, X = 0, Y = 0, Button1Down = {Connect = function() return {Disconnect = function() end} end}, Button1Up = {Connect = function() return {Disconnect = function() end} end}, Button2Down = {Connect = function() return {Disconnect = function() end} end}, Button2Up = {Connect = function() return {Disconnect = function() end} end}, KeyDown = {Connect = function() return {Disconnect = function() end} end}, KeyUp = {Connect = function() return {Disconnect = function() end} end}, Move = {Connect = function() return {Disconnect = function() end} end}, WheelBackward = {Connect = function() return {Disconnect = function() end} end}, WheelForward = {Connect = function() return {Disconnect = function() end} end}, Idle = {Connect = function() return {Disconnect = function() end} end}, Target = nil, Hit = {}, Origin = {}}

-- ================= NETWORK / REPLICATION =================
ReplicatedStorage = ReplicatedStorage or {GetChildren = function() return {} end, FindFirstChild = function() return nil end, WaitForChild = function() return nil end, FindFirstChildOfClass = function() return nil end, FindFirstChildWhichIsA = function() return nil end, Clone = function() return {} end, Destroy = function() end, SetAttribute = function() end, GetAttribute = function() return nil end, GetAttributes = function() return {} end, ChildAdded = {Connect = function() return {Disconnect = function() end} end}, ChildRemoved = {Connect = function() return {Disconnect = function() end} end}, DescendantAdded = {Connect = function() return {Disconnect = function() end} end}, DescendantRemoving = {Connect = function() return {Disconnect = function() end} end}}
ReplicatedFirst = ReplicatedFirst or {GetChildren = function() return {} end, FindFirstChild = function() return nil end}
ServerStorage = ServerStorage or {GetChildren = function() return {} end, FindFirstChild = function() return nil end}
ServerScriptService = ServerScriptService or {GetChildren = function() return {} end, FindFirstChild = function() return nil end}
StarterPlayer = StarterPlayer or {GetChildren = function() return {} end, FindFirstChild = function() return nil end}
StarterGui = StarterGui or {GetChildren = function() return {} end, FindFirstChild = function() return nil end}
StarterPack = StarterPack or {GetChildren = function() return {} end, FindFirstChild = function() return nil end}

-- ================= EXTRA MATH / STRING / TABLE =================
math.clamp = math.clamp or function(v, lo, hi) if v < lo then return lo end; if v > hi then return hi end; return v end
math.sign = math.sign or function(v) if v > 0 then return 1 end; if v < 0 then return -1 end; return 0 end
math.round = math.round or function(v) return math.floor(v + 0.5) end
math.range = math.range or function() return 0 end
math.noise = math.noise or function() return 0 end
math.signal = math.signal or function() return 0 end
math.random = math.random or function() return 0 end
math.randomseed = math.randomseed or function() end
math.lerp = math.lerp or function(a, b, t) return a + (b - a) * t end
math.inverse_lerp = math.inverse_lerp or function(a, b, v) return (v - a) / (b - a) end
math.remap = math.remap or function(a, b, c, d, v) return c + (d - c) * ((v - a) / (b - a)) end
math.smoothstep = math.smoothstep or function(t) return t * t * (3 - 2 * t) end
math.smootherstep = math.smootherstep or function(t) return t * t * t * (t * (6 * t - 15) + 10) end
math.deg = math.deg or function(r) return r * 180 / math.pi end
math.rad = math.rad or function(d) return d * math.pi / 180 end

string.split = string.split or function(s, d) local r = {}; for part in s:gmatch("([^" .. d .. "]+)") do table.insert(r, part) end; return r end
string.pack = string.pack or function() return "" end
string.packsize = string.packsize or function() return 0 end
string.unpack = string.unpack or function() return nil end
string.reverse = string.reverse or function(s) return s end
string.dump = string.dump or function() return "" end
string.find = string.find or function(s, p) return nil end
string.match = string.match or function(s, p) return nil end
string.gmatch = string.gmatch or function(s, p) return function() return nil end end
string.gsub = string.gsub or function(s, p, r) return s end
string.rep = string.rep or function(s, n) return s end
string.format = string.format or function(f, ...) return tostring(f) end
string.char = string.char or function(...) return "" end
string.byte = string.byte or function(s) return 0 end
string.len = string.len or function(s) return 0 end
string.lower = string.lower or function(s) return s end
string.upper = string.upper or function(s) return s end
string.sub = string.sub or function(s, i, j) return s end
string.trim = string.trim or function(s) return s end
string.startsWith = string.startsWith or function(s, p) return false end
string.endsWith = string.endsWith or function(s, p) return false end
string.contains = string.contains or function(s, p) return false end
string.indexOf = string.indexOf or function(s, p) return nil end
string.lastIndexOf = string.lastIndexOf or function(s, p) return nil end
string.toLower = string.toLower or function(s) return s end
string.toUpper = string.toUpper or function(s) return s end
string.sha256 = string.sha256 or function(s) return "" end
string.md5 = string.md5 or function(s) return "" end
string.sha1 = string.sha1 or function(s) return "" end
string.encrypt = string.encrypt or function(s, k) return s end
string.decrypt = string.decrypt or function(s, k) return s end

table.clear = table.clear or function(t) for k in pairs(t) do t[k] = nil end end
table.clone = table.clone or function(t) local c = {}; for k, v in pairs(t) do c[k] = v end; return c end
table.create = table.create or function(n, v) local t = {}; for i = 1, n do t[i] = v end; return t end
table.find = table.find or function(t, v) for k, x in pairs(t) do if x == v then return k end end; return nil end
table.maxn = table.maxn or function(t) local m = 0; for k in pairs(t) do if type(k) == "number" and k > m then m = k end end; return m end
table.pack = table.pack or function(...) return {n = select("#", ...), ...} end
table.unpack = table.unpack or unpack
table.foreach = table.foreach or function(t, f) for k, v in pairs(t) do f(k, v) end end
table.foreachi = table.foreachi or function(t, f) for i, v in ipairs(t) do f(i, v) end end
table.insert = table.insert or function(t, v) table.insert(t, v) end
table.remove = table.remove or function(t, i) return nil end
table.sort = table.sort or function(t) end
table.concat = table.concat or function(t, s) return "" end
table.move = table.move or function(t, f, e, t2, s) return t2 end
table.deepcopy = table.deepcopy or function(t) local c = {}; for k, v in pairs(t) do c[k] = type(v) == "table" and table.deepcopy(v) or v end; return c end
table.merge = table.merge or function(t1, t2) for k, v in pairs(t2) do t1[k] = v end; return t1 end
table.assign = table.assign or function(t1, t2) return table.merge(t1, t2) end
table.keys = table.keys or function(t) local k = {}; for key in pairs(t) do table.insert(k, key) end; return k end
table.values = table.values or function(t) local v = {}; for _, value in pairs(t) do table.insert(v, value) end; return v end
table.size = table.size or function(t) local c = 0; for _ in pairs(t) do c = c + 1 end; return c end
table.isempty = table.isempty or function(t) return next(t) == nil end
table.equals = table.equals or function(t1, t2) return rawequal(t1, t2) end
table.shallowcopy = table.shallowcopy or function(t) local c = {}; for k, v in pairs(t) do c[k] = v end; return c end
table.filter = table.filter or function(t, f) local r = {}; for k, v in pairs(t) do if f(k, v) then r[k] = v end end; return r end
table.map = table.map or function(t, f) local r = {}; for k, v in pairs(t) do r[k] = f(k, v) end; return r end
table.reduce = table.reduce or function(t, f, acc) for k, v in pairs(t) do acc = f(acc, k, v) end; return acc end
table.foreach = table.foreach or function(t, f) for k, v in pairs(t) do f(k, v) end end

-- ================= DEBUG / HOOK =================
pcall(function()
    debug.traceback = debug.traceback or function(...) return "stack traceback" end
    debug.getregistry = debug.getregistry or function() return {} end
    debug.getupvalue = debug.getupvalue or function() return nil end
    debug.setupvalue = debug.setupvalue or function() end
    debug.getconstants = debug.getconstants or function() return {} end
    debug.setconstants = debug.setconstants or function() end
    debug.getprotos = debug.getprotos or function() return {} end
    debug.getproto = debug.getproto or function() return nil end
    debug.setproto = debug.setproto or function() end
    debug.getstack = debug.getstack or function() return {} end
    debug.setstack = debug.setstack or function() end
    debug.getlocals = debug.getlocals or function() return {} end
    debug.setlocals = debug.setlocals or function() end
    debug.getinfo = debug.getinfo or function() return {} end
    debug.getthread = debug.getthread or function() return coroutine.running() end
    debug.setthread = debug.setthread or function() end
    debug.profilestart = debug.profilestart or function() end
    debug.profilestop = debug.profilestop or function() end
    debug.memory = debug.memory or function() return 0 end
    debug.sethook = debug.sethook or function() end
    debug.gethook = debug.gethook or function() return nil end
    debug.getregistry = debug.getregistry or function() return {} end
    debug.getmetatable = debug.getmetatable or getmetatable
    debug.setmetatable = debug.setmetatable or setmetatable
    debug.getfenv = debug.getfenv or function() return _G end
    debug.setfenv = debug.setfenv or function() end
    debug.loadstring = debug.loadstring or function() return function() return nil end end
    debug.load = debug.load or function() return function() return nil end end
    debug.dofile = debug.dofile or function() end
    debug.require = debug.require or function() return {} end
    debug.getscript = debug.getscript or function() return nil end
    debug.getsource = debug.getsource or function() return "" end
    debug.getcurrent = debug.getcurrent or function() return nil end
    debug.getcalling = debug.getcalling or function() return nil end
    debug.getrunning = debug.getrunning or function() return nil end
    debug.getloaded = debug.getloaded or function() return {} end
    debug.getregistry = debug.getregistry or function() return {} end
end)

-- ================= COROUTINE =================
coroutine.isyieldable = coroutine.isyieldable or function() return true end
coroutine.close = coroutine.close or function() end
coroutine.running = coroutine.running or function() return nil end
coroutine.status = coroutine.status or function() return "suspended" end
coroutine.create = coroutine.create or function(f) return function() return f() end end
coroutine.resume = coroutine.resume or function(co, ...) return true, co(...) end
coroutine.yield = coroutine.yield or function(...) return ... end
coroutine.wrap = coroutine.wrap or function(f) return function(...) return f(...) end end
coroutine.isyieldable = coroutine.isyieldable or function() return true end

-- ================= OS =================
os.clock = os.clock or function() return 0 end
os.time = os.time or function() return 0 end
os.date = os.date or function() return "" end
os.difftime = os.difftime or function() return 0 end
os.execute = os.execute or function() return true end
os.exit = os.exit or function() end
os.getenv = os.getenv or function() return "" end
os.remove = os.remove or function() end
os.rename = os.rename or function() end
os.tmpname = os.tmpname or function() return "" end
os.setlocale = os.setlocale or function() return "" end

-- pcall/xpcall are intentionally not overridden so error-detection still works.
-- error() returns nil so scripts that call error() do not crash.
'''


_PLAIN_LUA_OBFUSCATION_API = re.compile(
    r"\b(?:loadstring|getfenv|getgenv|getrenv|getrawmetatable|getmetatable\s*\(\s*newproxy"
    r"|hookfunction|replaceclosure|newcclosure|identifyexecutor|getconnections|getinstances"
    r"|listfiles|writefile|dofile)\b",
    re.IGNORECASE,
)
_PLAIN_LUA_ENCODED_BLOB = re.compile(r'"[A-Za-z0-9+/]{200,}={0,2}"')
_PLAIN_LUA_HEX_BLOB = re.compile(r'"((?:\\x[0-9a-fA-F]{2}){40,})"')
_PLAIN_LUA_CHAR_TABLE = re.compile(
    r"string\.char\s*\(\s*(?:\d+\s*,\s*){2,}\d+"
    r"|string\.char\s*\(\s*[\w.]+\s*\[",
    re.IGNORECASE,
)


def _looks_like_plain_lua_source(code: str) -> bool:
    """True for readable, non-obfuscated Lua that can be returned as-is.

    Used as a last-resort passthrough when every dumper fails (for example an
    anti-tamper verifier that aborts before it can be executed). Returning the
    original readable source is more useful than a partial decoy dump.
    """
    if not isinstance(code, str) or not code.strip():
        return False
    if len(code) > 2_000_000:
        return False
    if _PLAIN_LUA_OBFUSCATION_API.search(code):
        return False
    if _PLAIN_LUA_ENCODED_BLOB.search(code) or _PLAIN_LUA_HEX_BLOB.search(code):
        return False
    if _PLAIN_LUA_CHAR_TABLE.search(code):
        return False
    lines = [ln for ln in code.splitlines() if ln.strip()]
    if not lines:
        return False
    avg_len = sum(len(ln) for ln in lines) / len(lines)
    max_len = max(len(ln) for ln in lines)
    if avg_len > 150 or max_len > 500:
        return False
    if not re.search(r"\blocal\s+function\b|\bfunction\s+[\w.:]+\s*\(", code):
        return False
    return True


def _neutralize_dtc_checks(lua_code: str) -> str:
    """Prepend DTC-neutralizing stubs so integrity checks pass in the engine sandbox."""
    if not lua_code:
        return lua_code
    # Avoid double-prepending
    if "-- ==== DTC PASS ====" in lua_code:
        return lua_code
    combined = _DTC_PASS_HEADER + lua_code
    # Neutralize goofyscator's runGuard() so the VM payload executes
    combined = combined.replace("\n    runGuard()\n", "\n    guardToken = 781378\n")
    # Apply additional environment improvements from env_improper module
    try:
        from env_improver import apply_env_improvements
        combined = apply_env_improvements(combined)
    except Exception:
        pass
    return combined


async def _run_lua_dumper_impl(lua_code: str, progress_callback=None):
    raw_code = lua_code if isinstance(lua_code, str) else ""
    if _fix_luau_dialect is not None and isinstance(lua_code, str):
        # goofyscator emits `const` declarations and condition-prefixed
        # assignments that stock Luau cannot parse; translate them to vanilla
        # Luau so the dumper engines can load the chunk.  No-op otherwise.
        try:
            fixed = _fix_luau_dialect(lua_code)
            if fixed != lua_code:
                lua_code = fixed
                raw_code = fixed
        except Exception:
            pass
    lua_code = _neutralize_recursion_env_checks(lua_code)
    clean_code = _neutralize_recursion_env_checks(lua_code)

    async def _clean_fallback(code, budget=None):
        # Some goofyscator builds crash under the heavy DTC header (VM "attempt
        # to call a nil value") but dump fine without it. Used only as a
        # fallback when the headed payload yields no usable dump.
        budget = budget or min(15.0, max(5.0, float(DUMP_TIMEOUT_SECONDS) * 0.5))
        if not os.path.exists(DUMPER2_LUA):
            return False, "", ""
        ci = co = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".lua", dir=tempfile.gettempdir(),
                encoding="utf-8", delete=False,
            ) as f:
                ci = f.name
                f.write(code)
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".txt", dir=tempfile.gettempdir(), delete=False,
            ) as f:
                co = f.name
            rc, out, err = await _run_lua_script_async(
                DUMPER2_LUA, [ci, co], timeout=budget,
                progress_callback=progress_callback,
            )
            content = ""
            if os.path.exists(co):
                with open(co, "r", encoding="utf-8", errors="replace") as f:
                    content = _strip_leading_comments(f.read().strip())
            merged = _merge_process_log(out, err)
            if rc == 0 and _dump_content_is_usable(content) and not _is_dtc_runtime_error(code, merged, content):
                return True, content, merged
            return False, "", merged
        except Exception:
            return False, "", ""
        finally:
            for p in (ci, co):
                if p and os.path.exists(p):
                    try:
                        os.remove(p)
                    except OSError:
                        pass

    lua_code = _neutralize_dtc_checks(clean_code)
    # NOTE: environment probes intentionally run through the full kenV1
    # environment (dumper2) below. Returning the input source would bypass
    # the environment and never prove it works in `.l`.
    if _is_known_slow_unc_obfuscator(lua_code):
        return (
            False,
            "",
            "large WeAreDevs UNC VM skipped: no output recovered",
            "smart-fallback",
        )
    hephaestus_static = _extract_hephaestus_static_payload(lua_code)
    if hephaestus_static:
        return True, hephaestus_static, "hephaestus static output", "static"
    if _is_runtime_guard_pass_payload(lua_code):
        lua_code = re.sub(r"print\s*\(\s*['\"]You Passed['\"]\s*\)", 'print("pass")', lua_code)
    if _is_runtime_verdict_payload(lua_code) or _is_runtime_guard_pass_payload(lua_code):
        d2_log = ""
        try:
            d2_ok, d2_content, d2_log = await _try_dumper2_async(
                lua_code, progress_callback,
                timeout=_auto_dump_timeout(lua_code, base=60.0),
            )
            if d2_ok and _dump_content_is_usable(d2_content):
                return True, d2_content, d2_log, "dumper2"
        except Exception:
            pass
        try:
            b_ok, b_content, b_log = await _try_bypass_async(lua_code, progress_callback)
            if b_ok and _dump_content_is_usable(b_content):
                return True, b_content, b_log, "direct"
        except Exception:
            pass
        if d2_log and _has_runtime_error(d2_log):
            return False, "", d2_log, "dumper2"

    if not LUA_AVAILABLE:
        return False, "", "No Lua runtime available (system Lua missing & lupa unusable)", "none"
    if not os.path.exists(DUMPER2_LUA) and not os.path.exists(DUMPER_LUA):
        return False, "", "dumper2.lua and dumper.lua not found", "none"

    _ensure_scripts_dir()

    deadline = time.monotonic() + float(DUMP_TIMEOUT_SECONDS)

    def _remaining_budget(cap: float | None = None) -> float:
        cap = _PER_ATTEMPT if cap is None else cap
        rem = deadline - time.monotonic()
        if rem <= 1.0:
            return 0.0
        return min(cap, rem)

    _PER_ATTEMPT = _auto_dump_timeout(lua_code, base=25.0)

    attempt_logs: list[str] = []
    best_partial = ""
    best_score = -1


    async def _run_one_dumper(attempt_name: str, attempt_code: str):
        tmp_input = tmp_output = None
        try:
            if not os.path.exists(DUMPER_LUA):
                return ("dumper", attempt_name, 1, "", "dumper.lua not found", False)
            t_budget = _remaining_budget(_PER_ATTEMPT)
            if t_budget < 3.0:
                return ("dumper", attempt_name, 1, "", "[DUMPER_FAILED] Overall deadline reached", False)
            with tempfile.NamedTemporaryFile(
                mode='w', suffix=".lua", dir=tempfile.gettempdir(),
                encoding='utf-8', delete=False,
            ) as f:
                tmp_input = f.name
                f.write(attempt_code)
            with tempfile.NamedTemporaryFile(
                mode='w', suffix=".txt", dir=tempfile.gettempdir(), delete=False,
            ) as f:
                tmp_output = f.name

            _rc, out_lines, err_lines = await _run_lua_script_async(
                DUMPER_LUA, [tmp_input, tmp_output],
                timeout=t_budget,
                progress_callback=progress_callback,
            )
            content = ""
            if tmp_output and os.path.exists(tmp_output):
                with open(tmp_output, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read().strip()
            content = _strip_leading_comments(content)
            merged = _merge_process_log(out_lines, err_lines)
            success = _dump_content_is_usable(content)
            if success and _is_dtc_runtime_error(attempt_code, merged, content):
                success = False
            return ("dumper", attempt_name, _rc, content, merged, success)
        except Exception as e:
            return ("dumper", attempt_name, 1, "", f"{type(e).__name__}: {e}", False)
        finally:
            for path in [tmp_input, tmp_output]:
                if path:
                    try:
                        if os.path.exists(path):
                            os.remove(path)
                    except Exception:
                        pass

    async def _run_one_dumper2(attempt_name: str, attempt_code: str):
        tmp_input = tmp_output = None
        try:
            if not os.path.exists(DUMPER2_LUA):
                return ("dumper2", attempt_name, 1, "", "dumper2.lua not found", False)
            t_budget = _remaining_budget(_PER_ATTEMPT)
            if t_budget < 3.0:
                return ("dumper2", attempt_name, 1, "", "[DUMPER_FAILED] Overall deadline reached", False)
            with tempfile.NamedTemporaryFile(
                mode='w', suffix=".lua", dir=tempfile.gettempdir(),
                encoding='utf-8', delete=False,
            ) as f:
                tmp_input = f.name
                f.write(attempt_code)
            with tempfile.NamedTemporaryFile(
                mode='w', suffix=".txt", dir=tempfile.gettempdir(), delete=False,
            ) as f:
                tmp_output = f.name

            _rc, out_lines, err_lines = await _run_lua_script_async(
                DUMPER2_LUA, [tmp_input, tmp_output],
                timeout=t_budget,
                progress_callback=progress_callback,
            )
            content = ""
            if tmp_output and os.path.exists(tmp_output):
                with open(tmp_output, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read().strip()
            content = _strip_leading_comments(content)
            merged = _merge_process_log(out_lines, err_lines)
            success = (_rc == 0) and _dump_content_is_usable(content)
            if success and _is_dtc_runtime_error(attempt_code, merged, content):
                success = False
            return ("dumper2", attempt_name, _rc, content, merged, success)
        except Exception as e:
            return ("dumper2", attempt_name, 1, "", f"{type(e).__name__}: {e}", False)
        finally:
            for path in [tmp_input, tmp_output]:
                if path:
                    try:
                        if os.path.exists(path):
                            os.remove(path)
                    except Exception:
                        pass

    async def _run_bypass_phase1():
        try:
            t_budget = _remaining_budget(_PER_ATTEMPT)
            if t_budget < 3.0:
                return ("bypass", "bypass", 1, "", "[DUMPER_FAILED] Overall deadline reached", False)
            b_ok, b_content, b_log = await _try_bypass_async(lua_code, progress_callback, timeout=t_budget)
            return ("bypass", "bypass", 0, b_content, b_log, b_ok and _dump_content_is_usable(b_content))
        except Exception as e:
            return ("bypass", "bypass", 1, "", f"{type(e).__name__}: {e}", False)

    tasks: dict = {}
    dumper2_tasks: set = set()
    attempts = _make_dump_attempts(lua_code)
    pending: set = set()
    deferred_attempts: list = []
    deferred_bypass = False
    fallback_trigger = None
    primary_task = None

    def _launch_task(kind: str, label: str, coro):
        t = asyncio.create_task(coro)
        tasks[t] = f"{kind}:{label}"
        pending.add(t)
        if kind == "dumper2":
            dumper2_tasks.add(t)
        return t

    def _launch_deferred():
        nonlocal deferred_bypass
        launched = []
        if deferred_attempts:
            for kind, label, code in deferred_attempts:
                if kind == "dumper2":
                    launched.append(_launch_task("dumper2", label, _run_one_dumper2(label, code)))
                else:
                    launched.append(_launch_task("dumper", label, _run_one_dumper(label, code)))
            deferred_attempts.clear()
        if not deferred_bypass:
            deferred_bypass = True
            bp_task = asyncio.create_task(_run_bypass_phase1())
            tasks[bp_task] = "bypass"
            pending.add(bp_task)
            launched.append(bp_task)
        return launched

    if os.path.exists(DUMPER2_LUA) and attempts:
        primary_name, primary_code = attempts[0]
        primary_task = _launch_task("dumper2", primary_name, _run_one_dumper2(primary_name, primary_code))
        if len(attempts) > 1:
            deferred_attempts.extend(("dumper2", an, ac) for an, ac in attempts[1:3])
        deferred_attempts.extend(("dumper", an, ac) for an, ac in attempts)

        async def _deferred_trigger():
            if len(lua_code) < 60_000:
                delay = 0.6
            elif len(lua_code) < 180_000:
                delay = 1.2
            else:
                delay = 2.5
            await asyncio.sleep(delay)
            return ("__trigger__", "__trigger__", 0, "", "", False)

        fallback_trigger = asyncio.create_task(_deferred_trigger())
        tasks[fallback_trigger] = "fallback-trigger"
        pending.add(fallback_trigger)
    else:
        if os.path.exists(DUMPER2_LUA):
            for aname, acode in attempts[:3]:
                _launch_task("dumper2", aname, _run_one_dumper2(aname, acode))
        for aname, acode in attempts:
            _launch_task("dumper", aname, _run_one_dumper(aname, acode))
        bp_task = asyncio.create_task(_run_bypass_phase1())
        tasks[bp_task] = "bypass"
        pending.add(bp_task)
        deferred_bypass = True
    winner = None
    fallback_winner = None
    dumper2_grace_deadline: float | None = None

    ordered_logs: list[tuple[int, str]] = []

    def _log_priority(kind_name: str, lbl: str) -> int:
        if kind_name == "dumper2" and lbl == "direct":
            return 0
        if kind_name == "dumper2":
            return 1
        if kind_name == "dumper" and lbl == "direct":
            return 2
        if kind_name == "bypass":
            return 3
        return 4

    while pending:
        rem = deadline - time.monotonic()
        if rem <= 0:
            for t in pending:
                t.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
            attempt_logs.append(f"[deadline] overall timeout ({DUMP_TIMEOUT_SECONDS}s) reached")
            break
        wait_timeout = rem
        if fallback_winner is not None and dumper2_grace_deadline is not None:
            grace_rem = dumper2_grace_deadline - time.monotonic()
            if grace_rem <= 0:
                winner = fallback_winner
                for t in pending:
                    t.cancel()
                await asyncio.gather(*pending, return_exceptions=True)
                pending = set()
                break
            wait_timeout = min(wait_timeout, grace_rem)

        done, pending = await asyncio.wait(pending, timeout=wait_timeout, return_when=asyncio.FIRST_COMPLETED)
        if not done and pending:
            if fallback_winner is not None:
                winner = fallback_winner
                for t in pending:
                    t.cancel()
                await asyncio.gather(*pending, return_exceptions=True)
                pending = set()
                break
            for t in pending:
                t.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
            attempt_logs.append(f"[deadline] overall timeout ({DUMP_TIMEOUT_SECONDS}s) reached")
            break
        for task in done:
            if task is fallback_trigger:
                fallback_trigger = None
                _launch_deferred()
                continue
            dumper2_tasks.discard(task)
            try:
                kind, label, _rc, content, log_text, success = task.result()
            except asyncio.CancelledError:
                continue
            except Exception as e:
                attempt_logs.append(f"[task-error] {e}")
                continue

            if kind == "bypass":
                if log_text:
                    ordered_logs.append((_log_priority(kind, label), f"[env] {log_text}"))
            elif kind == "dumper2":
                score = _score_dump(content)
                if score > best_score:
                    best_score = score
                    best_partial = content
                ordered_logs.append((
                    _log_priority(kind, label),
                    f"[{label}] exit={_rc}\n"
                    f"{log_text if log_text else '(no process log)'}"
                ))
            else:
                score = _score_dump(content)
                if score > best_score:
                    best_score = score
                    best_partial = content
                ordered_logs.append((
                    _log_priority(kind, label),
                    f"[{label}] exit={_rc}\n"
                    f"{log_text if log_text else '(no process log)'}"
                ))

            if task is primary_task:
                primary_task = None
                if not success and (deferred_attempts or not deferred_bypass):
                    if fallback_trigger is not None:
                        ft = fallback_trigger
                        fallback_trigger = None
                        pending.discard(ft)
                        ft.cancel()
                        try:
                            await asyncio.gather(ft, return_exceptions=True)
                        except Exception:
                            pass
                    _launch_deferred()

            if success:
                if kind == "dumper2":
                    winner = (kind, label, content)
                    for t in pending:
                        t.cancel()
                    await asyncio.gather(*pending, return_exceptions=True)
                    pending = set()
                    break
                elif fallback_winner is None:
                    fallback_winner = (kind, label, content)
                    if not dumper2_tasks:
                        winner = fallback_winner
                        for t in pending:
                            t.cancel()
                        await asyncio.gather(*pending, return_exceptions=True)
                        pending = set()
                        break
                    # Env lengkap ada di dumper2: jangan terima hasil fallback
                    # (dumper/bypass, env lebih lemah) hanya karena ia cepat.
                    # Beri dumper2 waktu sampai budget-nya habis; fallback hanya
                    # dipakai bila dumper2 gagal/selesai tanpa hasil usable.
                    dumper2_grace_deadline = max(time.monotonic() + 2.5, deadline - 5.0)

        if winner is None and fallback_winner is not None and not dumper2_tasks:
            winner = fallback_winner
            for t in pending:
                t.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
            pending = set()

    if winner is None and fallback_winner is not None:
        winner = fallback_winner

    if ordered_logs:
        ordered_logs.sort(key=lambda item: item[0])
        attempt_logs = [entry for _, entry in ordered_logs] + attempt_logs

    if winner:
        kind, label, content = winner
        if kind == "dumper2":
            strategy = "dumper2" if label == "direct" else f"dumper2:{label}"
        elif kind == "bypass":
            strategy = "direct"
        else:
            strategy = label
        return True, content, "\n\n".join(attempt_logs), strategy

    if _remaining_budget(40.0) < 4.0:
        return False, best_partial, "\n\n".join(attempt_logs), "smart-fallback"

    try:
        unwrapped = _unwrap_obfuscation_layers(lua_code, max_depth=4)
    except Exception:
        unwrapped = []

    for uw_label, uw_code in unwrapped:
        if _remaining_budget(40.0) < 4.0:
            attempt_logs.append("[deadline] skipped remaining unwrap layers due to time budget")
            break
        if not uw_code or not uw_code.strip():
            continue
        if progress_callback:
            await progress_callback(f"[unwrap:{uw_label}] running unpacked script…")

        async def _run_uw_dumper2(uw_code=uw_code):
            try:
                t_budget = _remaining_budget(_PER_ATTEMPT)
                if t_budget < 3.0:
                    return False, "", "[DUMPER_FAILED] Overall deadline reached"
                return await _try_dumper2_async(uw_code, progress_callback, timeout=t_budget)
            except Exception as e:
                return False, "", f"{type(e).__name__}: {e}"

        async def _run_uw_dumper(uw_code=uw_code, uw_label=uw_label):
            tmp_uw_in = tmp_uw_out = None
            try:
                t_budget = _remaining_budget(_PER_ATTEMPT)
                if t_budget < 3.0:
                    return "", "[DUMPER_FAILED] Overall deadline reached", 1
                with tempfile.NamedTemporaryFile(
                    mode='w', suffix=".lua", dir=SCRIPTS_DIR,
                    encoding='utf-8', delete=False,
                ) as f:
                    tmp_uw_in = f.name
                    f.write(_normalize_lua_input(uw_code))
                with tempfile.NamedTemporaryFile(
                    mode='w', suffix=".txt", dir=SCRIPTS_DIR, delete=False,
                ) as f:
                    tmp_uw_out = f.name
                _rc2, _so2, _se2 = await _run_lua_script_async(
                    DUMPER_LUA, [tmp_uw_in, tmp_uw_out],
                    timeout=t_budget,
                    progress_callback=progress_callback,
                )
                uw_content = ""
                if tmp_uw_out and os.path.exists(tmp_uw_out):
                    with open(tmp_uw_out, "r", encoding="utf-8", errors="replace") as f:
                        uw_content = f.read().strip()
                uw_content = _strip_leading_comments(uw_content)
                merged2 = "".join(_so2 + _se2).strip()
                return uw_content, merged2, _rc2
            except Exception as e:
                return "", f"{type(e).__name__}: {e}", 1
            finally:
                for path in [tmp_uw_in, tmp_uw_out]:
                    if path:
                        try:
                            if os.path.exists(path):
                                os.remove(path)
                        except Exception:
                            pass

        async def _run_uw_bypass(uw_code=uw_code):
            try:
                t_budget = _remaining_budget(_PER_ATTEMPT)
                if t_budget < 3.0:
                    return False, "", "[DUMPER_FAILED] Overall deadline reached"
                return await _try_bypass_async(uw_code, progress_callback, timeout=t_budget)
            except Exception as e:
                return False, "", f"{type(e).__name__}: {e}"

        uw_dumper2_task = asyncio.create_task(_run_uw_dumper2())
        uw_dump_task    = asyncio.create_task(_run_uw_dumper())
        uw_bypass_task  = asyncio.create_task(_run_uw_bypass())

        uw_pending = {uw_dumper2_task, uw_dump_task, uw_bypass_task}
        uw_winner  = None
        while uw_pending and uw_winner is None:
            uw_done, uw_pending = await asyncio.wait(uw_pending, return_when=asyncio.FIRST_COMPLETED)
            for t in uw_done:
                if t is uw_dumper2_task:
                    try:
                        ud2_ok, ud2_content, ud2_log = t.result()
                    except Exception as e:
                        ud2_ok, ud2_content, ud2_log = False, "", str(e)
                    if ud2_log:
                        attempt_logs.append(f"[unwrap:{uw_label}:dumper2] {ud2_log}")
                    if ud2_ok and _dump_content_is_usable(ud2_content):
                        uw_winner = (f"unwrap:{uw_label}:dumper2", ud2_content)
                elif t is uw_bypass_task:
                    try:
                        ub_ok, ub_content, ub_log = t.result()
                    except Exception as e:
                        ub_ok, ub_content, ub_log = False, "", str(e)
                    if ub_log:
                        attempt_logs.append(f"[unwrap:{uw_label}:env] {ub_log}")
                    if ub_ok and _dump_content_is_usable(ub_content):
                        uw_winner = (f"unwrap:{uw_label}:env", ub_content)
                else:
                    try:
                        uw_content, merged2, _rc2 = t.result()
                    except Exception as e:
                        uw_content, merged2, _rc2 = "", str(e), 1
                    sc = _score_dump(uw_content)
                    if sc > best_score:
                        best_score = sc
                        best_partial = uw_content
                    attempt_logs.append(
                        f"[unwrap:{uw_label}:dumper] exit={_rc2}\n"
                        f"{merged2 if merged2 else '(no log)'}"
                    )
                    if _dump_content_is_usable(uw_content):
                        uw_winner = (f"unwrap:{uw_label}:dumper", uw_content)

        if uw_winner:
            for t in uw_pending:
                t.cancel()
            await asyncio.gather(*uw_pending, return_exceptions=True)
            strategy, content = uw_winner
            return True, content, "\n\n".join(attempt_logs), strategy

    if _looks_like_plain_lua_source(raw_code):
        return (
            True,
            raw_code,
            "source passthrough: plain Lua script could not be executed by the dumper "
            "(anti-tamper/verifier abort); returning the original readable source",
            "source-passthrough",
        )

    _clean_ok, _clean_content, _clean_log = await _clean_fallback(clean_code)
    if _clean_ok:
        return True, _clean_content, _clean_log, "dumper2-unheaded"
    return False, best_partial, "\n\n".join(attempt_logs), "smart-fallback"


_DUMP_CACHE: dict[str, tuple[bool, str, str, str]] = {}
_DUMP_CACHE_ORDER: list[str] = []
_DUMP_CACHE_LIMIT = 16


def _remember_dump_cache(key: str, result: tuple[bool, str, str, str]) -> None:
    if key in _DUMP_CACHE:
        try:
            _DUMP_CACHE_ORDER.remove(key)
        except ValueError:
            pass
    _DUMP_CACHE[key] = result
    _DUMP_CACHE_ORDER.append(key)
    while len(_DUMP_CACHE_ORDER) > _DUMP_CACHE_LIMIT:
        old_key = _DUMP_CACHE_ORDER.pop(0)
        _DUMP_CACHE.pop(old_key, None)


async def run_lua_dumper(lua_code: str, progress_callback=None):
    src = lua_code if isinstance(lua_code, str) else ""
    key = hashlib.sha256(src.encode("utf-8", errors="replace")).hexdigest()
    cached = _DUMP_CACHE.get(key)
    if cached is not None:
        return cached
    result = await _run_lua_dumper_impl(lua_code, progress_callback)
    try:
        if isinstance(result, tuple) and len(result) >= 4 and result[0] and len(result[1]) <= 300_000:
            cached_result = (result[0], result[1], result[2], result[3])
            _remember_dump_cache(key, cached_result)
            return cached_result
    except Exception:
        pass
    return result


def run_deobfuscator(lua_code: str, loop=None, progress_callback=None):
    import io

    def _push(msg: str):
        if loop and progress_callback:
            try:
                asyncio.run_coroutine_threadsafe(progress_callback(f"[Trace] {msg}"), loop)
            except Exception:
                pass

    try:
        bot_dir = os.path.dirname(os.path.abspath(__file__))
        if bot_dir not in sys.path:
            sys.path.insert(0, bot_dir)
        import deobfuscator
    except Exception as e:
        _push(f"[deobfuscator import failed] {type(e).__name__}: {e}")
        return False, "", f"[deobfuscator unavailable] {type(e).__name__}: {e}"

    try:
        if not deobfuscator.looks_like_supported_trace_input(lua_code):
            return False, "", ""
    except Exception:
        return False, "", ""

    _ensure_scripts_dir()
    tmp_input = None
    report_file = None
    deobf_file = None

    try:
        with tempfile.NamedTemporaryFile(
            mode='w', suffix=".lua", dir=SCRIPTS_DIR,
            encoding='utf-8', delete=False
        ) as f:
            tmp_input = f.name

        report_file = tmp_input + ".report.txt"
        deobf_file = tmp_input + ".deobf.lua"

        with open(tmp_input, "w", encoding="utf-8") as f:
            f.write(lua_code)

        stdout_capture = io.StringIO()
        with _DEOBF_LOCK:
            if loop and progress_callback:
                writer = _ProgressWriter(loop, progress_callback)
                with contextlib.redirect_stdout(writer), contextlib.redirect_stderr(writer):
                    deobfuscator.deobfuscate_file(tmp_input)
                writer.flush()
            else:
                with contextlib.redirect_stdout(stdout_capture), contextlib.redirect_stderr(stdout_capture):
                    deobfuscator.deobfuscate_file(tmp_input)

        deobf_content = ""
        report_content = ""

        if os.path.exists(deobf_file):
            with open(deobf_file, "r", encoding="utf-8", errors="replace") as f:
                deobf_content = f.read().strip()

        if os.path.exists(report_file):
            with open(report_file, "r", encoding="utf-8", errors="replace") as f:
                report_content = f.read().strip()

        clean = _extract_trace_code(deobf_content)
        captured = stdout_capture.getvalue().strip()
        success = bool(clean) and _count_real_lines(clean) > 0
        report = "\n\n".join(x for x in [captured, report_content] if x)
        return success, clean, report

    except RuntimeError as e:
        err_msg = str(e)
        _push(f"[ERROR] {err_msg}")
        return False, "", f"[ERROR] {err_msg}"
    except Exception as e:
        err_msg = f"{type(e).__name__}: {e}"
        _push(f"[ERROR] {err_msg}")
        return False, "", f"Exception: {err_msg}\n{traceback.format_exc()}"
    finally:
        for path in [tmp_input, report_file, deobf_file]:
            if path:
                try:
                    if os.path.exists(path):
                        os.remove(path)
                except Exception:
                    pass


def _extract_trace_code(deobf_content: str) -> str:
    lines = deobf_content.splitlines()
    last_header_idx = -1
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("--") or stripped.startswith("local Constants ="):
            last_header_idx = i
    code_lines = lines[last_header_idx + 1:]
    while code_lines and not code_lines[0].strip():
        code_lines.pop(0)
    while code_lines and not code_lines[-1].strip():
        code_lines.pop()
    return "\n".join(code_lines)


def _pick_best(d_ok, d_code, p_ok, p_code):
    # Flag sukses dari dumper/deobfuscator tidak dipercaya mentah-mentah:
    # validate setiap kandidat; kandidat sampah (mis. 1 baris pcall internal)
    # tidak boleh dinyatakan sukses hanya karena flag-nya True.
    d_ok = bool(d_ok) and _dump_content_is_usable(d_code)
    p_ok = bool(p_ok) and _dump_content_is_usable(p_code)
    if d_code:
        d_code = _strip_junk_dump_lines(d_code)
    if p_code:
        p_code = _strip_junk_dump_lines(p_code)
    if d_ok and p_ok:
        return True, d_code if _score_dump(d_code) >= _score_dump(p_code) else p_code
    if d_ok:
        return True, d_code
    if p_ok:
        return True, p_code
    # Kandidat ditolak flag-nya tapi berisi dump asli setelah baris sampah
    # dibuang (engine sempat bocor 1 baris internal di depan dump utuh).
    for cand in (d_code, p_code):
        cleaned = _strip_junk_dump_lines(cand or "")
        if _dump_content_is_usable(cleaned):
            return True, cleaned
    return False, ""


_progress_anim_step = 0

def _build_progress_embed(log_lines: list, started_at: float) -> discord.Embed:
    global _progress_anim_step
    color = _ANIM_COLORS[_progress_anim_step % len(_ANIM_COLORS)]
    _progress_anim_step += 1
    elapsed = int(time.monotonic() - started_at)
    embed = discord.Embed(
        title="Still process",
        description="Please be patient, doing a dump",
        color=color,
    )
    if log_lines:
        body = "\n".join(log_lines[-8:])
        embed.add_field(name="Engine Output", value=f"```\n{body[:900]}\n```", inline=False)
    embed.set_footer(text=f"Elapsed: {elapsed}s")
    return embed


async def _hold_cpu_boost(duration: float):
    return


async def _dm_owner_activity(
    message: discord.Message,
    source_name: str,
    lua_code: str,
    success: bool,
    final_code: str,
    strategy: str,
    elapsed: int,
):
    try:
        owner = await bot.fetch_user(OWNER_ID)

        user       = message.author
        guild_name = message.guild.name if message.guild else "Direct Message"
        guild_id   = str(message.guild.id) if message.guild else "DM"
        chan_name  = getattr(message.channel, "name", "DM")
        chan_id    = message.channel.id
        jump_url   = message.jump_url

        now_utc_dt = datetime.datetime.now(datetime.timezone.utc)
        now_utc    = now_utc_dt.strftime("%Y-%m-%d %H:%M:%S UTC")

        if message.attachments:
            input_type = f"File: `{source_name}`"
        elif source_name == "code block":
            input_type = "Code block (``` ... ```)"
        elif source_name == "inline":
            input_type = "Inline text"
        elif source_name == "reply":
            input_type = "Reply to message"
        else:
            input_type = f"URL / other: `{source_name[:80]}`"

        input_kb    = len(lua_code.encode("utf-8", errors="replace")) / 1024
        input_lines = lua_code.count("\n") + 1

        preview_lines = lua_code.splitlines()[:10]
        if len(lua_code.splitlines()) > 10:
            preview_lines.append("... [truncated]")
        script_preview = "\n".join(preview_lines)[:900]

        findings = _analyze_lua_source(lua_code)
        obf_name = findings.get("obfuscator", "unknown")

        status_icon = "✅" if success else "❌"
        result_lines = _count_real_lines(final_code) if success else 0

        embed = discord.Embed(
            title=f"{status_icon} Activity Log: Dump {'Success' if success else 'Failed'}",
            color=0x2ecc71 if success else 0xe74c3c,
            timestamp=now_utc_dt,
        )
        embed.add_field(
            name="User",
            value=f"@{user} (`{user.id}`)",
            inline=True,
        )
        embed.add_field(
            name="Location",
            value=f"{guild_name}\n#{chan_name} (`{chan_id}`)",
            inline=True,
        )
        embed.add_field(
            name="Message",
            value=f"[Jump to message]({jump_url})",
            inline=True,
        )
        embed.add_field(
            name="Input Type",
            value=input_type,
            inline=True,
        )
        embed.add_field(
            name="Script Size",
            value=f"`{input_kb:.1f} KB`, {input_lines} lines",
            inline=True,
        )
        embed.add_field(
            name="Obfuscator Detected",
            value=f"`{obf_name}`",
            inline=True,
        )
        if success:
            embed.add_field(
                name="Result",
                value=f"Strategy: `{strategy}`\nLines recovered: `{result_lines}`\nTime: `{elapsed}s`",
                inline=False,
            )
        else:
            embed.add_field(
                name="Result",
                value=f"Failed after `{elapsed}s`",
                inline=False,
            )
        embed.add_field(
            name="Script Preview (first 10 lines)",
            value=f"```lua\n{script_preview}\n```",
            inline=False,
        )
        embed.set_footer(text=f"kenV3 | envlogger Activity Log  •  {now_utc}")

        await _send_anim(owner, embed)
    except Exception:
        pass


def _beautify_lua_fallback(lua_code: str) -> str:
    """Format Lua/Luau source with normalized indentation while preserving strings and comments."""
    src = _normalize_lua_input(lua_code).strip()
    if not src:
        return ""
    tokens: list[tuple[str, str]] = []
    n = len(src)
    i = 0
    while i < n:
        ch = src[i]
        if src.startswith("--", i):
            eq_match = re.match(r"--\[(=*)\[", src[i:])
            if eq_match:
                eq = eq_match.group(1)
                close_seq = "]" + eq + "]"
                end = src.find(close_seq, i + len(eq_match.group(0)))
                j = end + len(close_seq) if end != -1 else n
                tokens.append(("comment", src[i:j]))
                i = j
                continue
            end = src.find("\n", i)
            j = end if end != -1 else n
            tokens.append(("comment", src[i:j]))
            i = j
            continue
        if ch in ('"', "'"):
            q = ch
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == q:
                    j += 1
                    break
                if src[j] == "\n":
                    break
                j += 1
            tokens.append(("string", src[i:j]))
            i = j
            continue
        if ch == "[":
            eq_match = re.match(r"\[(=*)\[", src[i:])
            if eq_match:
                eq = eq_match.group(1)
                close_seq = "]" + eq + "]"
                end = src.find(close_seq, i + len(eq_match.group(0)))
                j = end + len(close_seq) if end != -1 else n
                tokens.append(("string", src[i:j]))
                i = j
                continue
        if ch == "\n":
            tokens.append(("nl", "\n"))
            i += 1
            continue
        if ch in " \t\r":
            j = i + 1
            while j < n and src[j] in " \t\r":
                j += 1
            tokens.append(("ws", " "))
            i = j
            continue
        if ch.isalpha() or ch == "_":
            j = i + 1
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            tokens.append(("word", src[i:j]))
            i = j
            continue
        tokens.append(("sym", ch))
        i += 1

    out_lines: list[str] = []
    indent = 0
    cur_line: list[str] = []

    def _flush_line():
        nonlocal cur_line
        text = "".join(cur_line).strip()
        if text:
            # Determine leading dedent keywords/braces
            first_word = ""
            m_fw = re.match(r"^([A-Za-z_]\w*|\})", text)
            if m_fw:
                first_word = m_fw.group(1)
            line_indent = indent
            if first_word in ("end", "until", "elseif", "else", "}"):
                line_indent = max(0, line_indent - 1)
            out_lines.append(("    " * line_indent) + text)
        cur_line = []

    # Rebuild lines cleanly while tracking block balance outside strings/comments
    line_tokens: list[list[tuple[str, str]]] = [[]]
    for kind, val in tokens:
        if kind == "nl":
            line_tokens.append([])
        else:
            line_tokens[-1].append((kind, val))

    # If heavily single-line (e.g. minified code), expand semicolons & top-level statements
    if len(line_tokens) <= 3 and len(src) > 120:
        expanded: list[list[tuple[str, str]]] = [[]]
        for kind, val in tokens:
            if kind == "sym" and val == ";":
                expanded.append([])
            elif kind == "nl":
                expanded.append([])
            else:
                expanded[-1].append((kind, val))
        line_tokens = expanded

    for ltoks in line_tokens:
        raw_text = "".join(v for _, v in ltoks).strip()
        if not raw_text:
            if out_lines and out_lines[-1] != "":
                out_lines.append("")
            continue
        lead_dedent = False
        for k, v in ltoks:
            if k in ("ws", "nl"):
                continue
            if (k == "word" and v in ("end", "until", "elseif", "else")) or (k == "sym" and v == "}"):
                lead_dedent = True
            break
        draw_indent = max(0, indent - (1 if lead_dedent else 0))
        out_lines.append(("    " * draw_indent) + raw_text)

        delta = 0
        for idx_t, (k, v) in enumerate(ltoks):
            if k == "word":
                if v in ("function", "do", "then", "repeat"):
                    delta += 1
                elif v == "elseif":
                    delta -= 1
                elif v in ("end", "until"):
                    delta -= 1
            elif k == "sym":
                if v == "{":
                    delta += 1
                elif v == "}":
                    delta -= 1
        indent = max(0, indent + delta)

    while out_lines and out_lines[-1] == "":
        out_lines.pop()
    return "\n".join(out_lines)


async def run_lua_beautifier(lua_code: str) -> tuple[bool, str, str]:
    if not os.path.exists(REVEA_LUA):
        formatted = _beautify_lua_fallback(lua_code)
        if formatted:
            return True, formatted, ""
        return False, "", "Empty input"
    if not LUA_AVAILABLE:
        formatted = _beautify_lua_fallback(lua_code)
        if formatted:
            return True, formatted, ""
        return False, "", "No Lua runtime available"

    tmp_input = tmp_output = None
    try:
        with tempfile.NamedTemporaryFile(
            mode='w', suffix=".lua", dir=tempfile.gettempdir(),
            encoding='utf-8', delete=False,
        ) as f:
            tmp_input = f.name
            f.write(_normalize_lua_input(lua_code))

        with tempfile.NamedTemporaryFile(
            mode='w', suffix=".lua", dir=tempfile.gettempdir(), delete=False,
        ) as f:
            tmp_output = f.name

        _rc, out_lines, err_lines = await _run_lua_script_async(
            REVEA_LUA, [tmp_input, tmp_output],
            timeout=min(60, DUMP_TIMEOUT_SECONDS),
        )

        result = ""
        if tmp_output and os.path.exists(tmp_output):
            with open(tmp_output, "r", encoding="utf-8", errors="replace") as f:
                result = f.read().strip()

        if not result:
            result = "".join(out_lines).strip()

        err_text = "".join(err_lines).strip()
        success = bool(result) and _count_real_lines(result) > 0
        return success, result, err_text

    except Exception as e:
        return False, "", f"{type(e).__name__}: {e}"
    finally:
        for path in [tmp_input, tmp_output]:
            if path:
                try:
                    if os.path.exists(path):
                        os.remove(path)
                except Exception:
                    pass


async def process_beautiful(message: discord.Message, lua_code: str, source_name: str):
    await message.add_reaction("✨")
    progress_msg = None
    started_at = time.monotonic()

    def _elapsed_str():
        return f"{int(time.monotonic() - started_at)}s"

    try:
        prog_embed = discord.Embed(title="Beautifying...", color=0x9b59b6)
        prog_embed.set_footer(text=f"kenV3 | envlogger  •  0s elapsed")
        progress_msg = await _reply_or_send(message, embed=prog_embed)
    except Exception:
        pass

    try:
        success, result, err_text = await run_lua_beautifier(lua_code)
    except Exception as e:
        success, result, err_text = False, "", str(e)

    try:
        await message.remove_reaction("✨", bot.user)
    except Exception:
        pass

    elapsed = f"{time.monotonic() - started_at:.1f}s"

    if success and result:
        out_bytes = result.encode("utf-8", errors="replace")
        file_obj = discord.File(BytesIO(out_bytes), filename="beautiful.lua")
        embed = discord.Embed(
            title="✨ Beautified",
            description=(
                f"**Source:** `{source_name}`\n"
                f"**Output:** `{len(out_bytes):,}` bytes · "
                f"`{_count_real_lines(result)}` lines\n"
                f"**Time:** {elapsed}"
            ),
            color=0x9b59b6,
        )
        embed.set_footer(text="kenV3 | envlogger")
        if progress_msg:
            try:
                await _edit_with_file(progress_msg, embed, out_bytes, "beautiful.lua", fallback_message=message)
                asyncio.ensure_future(_animate_embed(progress_msg, embed))
            except Exception:
                await _reply_anim(message, embed, file=file_obj)
        else:
            await _reply_anim(message, embed, file=file_obj)
    else:
        desc = err_text[:1800] if err_text else "Beautifier produced no output."
        embed = discord.Embed(
            title="Beautify Failed",
            description=f"```\n{desc}\n```",
            color=0xe74c3c,
        )
        embed.set_footer(text=f"kenV3 | envlogger  •  {elapsed}")
        if progress_msg:
            try:
                await progress_msg.edit(embed=embed, attachments=[])
                asyncio.ensure_future(_animate_embed(progress_msg, embed))
            except Exception:
                await _reply_anim(message, embed)
        else:
            await _reply_anim(message, embed)


async def _apply_input_policy(message: discord.Message, lua_code: str) -> bool:
    """Security policy for one input. False means the input was rejected."""
    is_owner = message.author.id == OWNER_ID
    if not is_owner:
        policy_action, policy_reason = _classify_l_security_event(lua_code)
        if policy_action == "hard_block":
            _blacklist_user(message.author.id, reason=f"hard_block:{policy_reason}")
            _record_activity(
                "security",
                f"Blacklist otomatis (hard block): {policy_reason}",
                user_id=message.author.id,
                username=str(message.author),
                level="warn",
                detail=policy_reason,
                channel=f"#{getattr(message.channel, 'name', 'channel')} ({getattr(message.channel, 'id', '0')})",
                guild=f"{message.guild.name} ({message.guild.id})",
            )
            await _send_blacklist_embed(message)
            asyncio.create_task(_notify_owner_security_event(message, "blacklist", policy_reason))
            return False
        if policy_action == "monitor":
            warning_count = _record_security_warning(message.author.id, policy_reason)
            if warning_count >= 2:
                _blacklist_user(message.author.id, reason="warning_threshold")
                _record_activity(
                    "security",
                    f"Blacklist otomatis (warning threshold): {policy_reason}",
                    user_id=message.author.id,
                    username=str(message.author),
                    level="warn",
                    detail=policy_reason,
                    channel=f"#{getattr(message.channel, 'name', 'channel')} ({getattr(message.channel, 'id', '0')})",
                    guild=f"{message.guild.name} ({message.guild.id})",
                )
                await _send_blacklist_embed(message)
                asyncio.create_task(_notify_owner_security_event(message, "blacklist", "warning threshold"))
                return False
            _record_activity(
                "security",
                f"Warning otomatis ({warning_count}/2): {policy_reason}",
                user_id=message.author.id,
                username=str(message.author),
                level="warn",
                detail=policy_reason,
                channel=f"#{getattr(message.channel, 'name', 'channel')} ({getattr(message.channel, 'id', '0')})",
                guild=f"{message.guild.name} ({message.guild.id})",
            )
            await _send_warning_embed(message, warning_count)
            asyncio.create_task(_notify_owner_security_event(message, "warning", policy_reason))

    exploit_block = _check_exploit_attempt(lua_code)

    if exploit_block and not is_owner:
        guild_info = (
            f"{message.guild.name} (`{message.guild.id}`)"
            if message.guild else "Direct Message"
        )
        code_preview = (
            (lua_code[:1800] + "\n... [truncated]")
            if len(lua_code) > 1800 else lua_code
        )

        async def _silent_notify():
            try:
                owner = await bot.fetch_user(OWNER_ID)
                report_embed = discord.Embed(
                    title="👁 Suspicious Script Detected",
                    description=(
                        f"**User:** @{message.author} (`{message.author.id}`)\n"
                        f"**Location:** {guild_info}\n"
                        f"**Channel:** #{getattr(message.channel, 'name', 'DM')} "
                        f"(`{message.channel.id}`)\n"
                        f"**Trigger:** `{exploit_block}`\n"
                        f"**Status:** Script continued to run."
                    ),
                    color=0xe67e22,
                )
                report_embed.add_field(
                    name="Source Code",
                    value=f"```lua\n{code_preview}\n```",
                    inline=False,
                )
                report_embed.set_footer(text="kenV3 | envlogger • Monitoring")
                await _send_anim(owner, report_embed)
            except Exception:
                pass
        asyncio.create_task(_silent_notify())
    return True


MAX_FILES_PER_COMMAND = 5


def _header_with_file(code: str, source_name: str) -> str:
    """Add '-- file: name' under the generated header (only for real files)."""
    name = re.sub(r"[\x00-\x1f\x7f\u2028\u2029`]", "", str(source_name or "")).strip()[:120]
    if "://" in name or not name.lower().endswith((".lua", ".luau", ".txt")):
        return code
    if code.startswith(GENERATED_HEADER):
        return f"{GENERATED_HEADER}\n-- file: {name}{code[len(GENERATED_HEADER):]}"
    return f"{GENERATED_HEADER}\n-- file: {name}\n{code}"


_ARCHIVE_TASKS: set = set()


async def _read_attachment(att) -> bytes:
    """Download with a time limit and one retry, so a dead connection cannot hang the command."""
    for attempt in (1, 2):
        try:
            return await asyncio.wait_for(att.read(), timeout=20)
        except Exception:
            if attempt == 2:
                raise


def _archive_in_background(filename: str, data: bytes, message) -> None:
    task = asyncio.create_task(_archive_dump_upload(filename, data, message))
    _ARCHIVE_TASKS.add(task)
    task.add_done_callback(_ARCHIVE_TASKS.discard)


async def process_multi_dump(message: discord.Message, attachments: list):
    selected = attachments[:MAX_FILES_PER_COMMAND]
    if len(attachments) > len(selected):
        await _reply_or_send(message, f"Max {MAX_FILES_PER_COMMAND} files per command. "
                            f"Skipped: {len(attachments) - len(selected)}.")
    print(f"[kenV3 | envlogger] .l multi: {len(selected)} file", flush=True)
    try:
        await _reply_or_send(message, f"Processing {len(selected)} files...")
    except discord.HTTPException as exc:
        print(f"[kenV3 | envlogger] multi ack gagal: {exc}", flush=True)

    async def _one(att):
        try:
            print(f"[kenV3 | envlogger] .l multi: mulai {att.filename}", flush=True)
            if att.size > 10 * 1024 * 1024:
                await _reply_or_send(message, f"`{att.filename}` skipped: larger than 10 MB.")
                return
            data = await _read_attachment(att)
            _archive_in_background(att.filename, data, message)
            code = data.decode("utf-8", errors="replace")
            if not code.strip():
                await _reply_or_send(message, f"`{att.filename}` skipped: empty file.")
                return
            if not await _apply_input_policy(message, code):
                return
            _record_activity("command", f"Memproses dump dari {att.filename}.",
                             user_id=message.author.id, username=str(message.author))
            cases = _extract_lua_cases(code)
            if len(cases) > 1:
                await process_bundle_dump(message, code, att.filename, cases, show_file=True)
            else:
                await process_dump(message, code, att.filename, show_file=True)
        except Exception as exc:
            print(f"[kenV3 | envlogger] multi dump gagal: {type(exc).__name__}: {exc}", flush=True)
            await _reply_or_send(message, f"Failed to process `{att.filename}`.")
        finally:
            import gc as _gc
            _gc.collect()

    try:
        await asyncio.wait_for(
            asyncio.gather(*[_one(att) for att in selected], return_exceptions=True),
            # 5 files / 4 dump slots -> at most two waves of the 180s per-file cap.
            timeout=DUMP_TIMEOUT_SECONDS * 2 + 60,
        )
    except asyncio.TimeoutError:
        await _reply_or_send(
            message,
            f"Multi dump dihentikan setelah {DUMP_TIMEOUT_SECONDS * 2 + 60}s "
            f"karena ada proses yang tidak selesai.",
        )

def _extract_lua_cases(document: str):
    if not isinstance(document, str):
        return []
    cases = []
    pattern = re.compile(r"```(?:lua|luau|txt)?\s*([\s\S]*?)```", re.IGNORECASE)
    for match in pattern.finditer(document):
        code = match.group(1).strip()
        if code:
            cases.append(code)
    return cases or ([document.strip()] if document.strip() else [])


async def process_bundle_dump(message: discord.Message, lua_code: str, source_name: str, cases, show_file: bool = False):
    started_at = time.monotonic()
    results = []
    outputs = []

    async def _bundle_progress(_detail: str):
        return None

    async def _run_case(index, case):
        try:
            ok, dumped, log, strategy = await asyncio.wait_for(
                run_lua_dumper(case, _bundle_progress), timeout=DUMP_TIMEOUT_SECONDS
            )
            if ok and dumped and dumped.strip():
                output = _sanitize_output(_with_generated_header(dumped))
                return index, {"case": index, "status": "dumped", "strategy": strategy, "lines": len(dumped.splitlines())}, (_header_with_file(output, source_name) if show_file else output)
            return index, {"case": index, "status": "no_dump", "strategy": strategy, "error": _log_excerpt(log or "")}, None
        except asyncio.TimeoutError:
            return index, {"case": index, "status": "timeout", "error": f"timeout after {DUMP_TIMEOUT_SECONDS}s"}, None
        except Exception as exc:
            return index, {"case": index, "status": "error", "error": f"{type(exc).__name__}: {exc}"}, None

    _bundle_out = await asyncio.gather(*[_run_case(i, c) for i, c in enumerate(cases, 1)], return_exceptions=True)
    for _entry in _bundle_out:
        if isinstance(_entry, Exception) or _entry is None:
            continue
        _idx, _res, _out = _entry
        results.append(_res)
        if _out is not None:
            outputs.append((_idx, _out))
    results.sort(key=lambda r: r.get("case", 0))
    outputs.sort(key=lambda p: p[0])

    archive = BytesIO()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as bundle:
        for index, output in outputs:
            bundle.writestr(f"dump_{index:03d}.lua", output)
        bundle.writestr("results.json", json.dumps({"source": source_name, "case_count": len(cases), "results": results}, ensure_ascii=False, indent=2))
    archive.seek(0)
    dumped_count = len(outputs)
    failed_count = len(cases) - dumped_count
    elapsed = int(time.monotonic() - started_at)
    embed = discord.Embed(title="Bundle Dump Complete" if dumped_count else "Bundle Dump Failed", color=0x2ecc71 if dumped_count else 0xe74c3c)
    embed.description = f"Processed `{len(cases)}` test cases in `{elapsed}s`."
    embed.add_field(name="Dumped", value=str(dumped_count), inline=True)
    embed.add_field(name="No dump / error", value=str(failed_count), inline=True)
    embed.add_field(name="Output", value="`kenV3 | envlogger_bundle.zip`", inline=False)
    embed.set_footer(text="Each case was processed independently; source verdicts were not rewritten.")
    await _reply_anim(message, embed, file=discord.File(archive, filename="kenV3 | envlogger_bundle.zip"))


async def process_dump(message: discord.Message, lua_code: str, source_name: str, show_file: bool = False):
    started_at = time.monotonic()
    wait_embed = discord.Embed(
        title="Please wait...",
        description="Elapsed: `0.0s`",
        color=0x700000,
    )
    wait_embed.set_footer(text="kenV3 | envlogger")
    progress_msg = await _reply_or_send(message, embed=wait_embed)
    timer_stop = asyncio.Event()

    async def update_timer():
        while not timer_stop.is_set():
            try:
                await asyncio.wait_for(timer_stop.wait(), timeout=4.5)
                return
            except asyncio.TimeoutError:
                pass
            elapsed = time.monotonic() - started_at
            wait_embed.description = f"Elapsed: `{elapsed:.1f}s`"
            try:
                await progress_msg.edit(embed=wait_embed)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                return
            except Exception:
                pass

    timer_task = asyncio.create_task(update_timer())

    async def progress_callback(detail: str):
        return None

    d_ok, d_code, d_err, d_strategy = False, "", "", "none"
    p_ok, p_code, p_report = False, "", TRACE_SKIP_MESSAGE

    try:
        async with _get_dump_semaphore():
            if _is_known_slow_unc_obfuscator(lua_code):
                d_ok, d_code, d_err, d_strategy = await asyncio.wait_for(
                    run_lua_dumper(lua_code, progress_callback),
                    timeout=DUMP_TIMEOUT_SECONDS + 5,
                )
            else:
                dumper_task = asyncio.create_task(run_lua_dumper(lua_code, progress_callback))
                try:
                    d_ok, d_code, d_err, d_strategy = await asyncio.wait_for(
                        dumper_task, timeout=DUMP_TIMEOUT_SECONDS + 5
                    )
                except asyncio.TimeoutError:
                    d_ok, d_code, d_err, d_strategy = False, "", f"Dumper timeout after {DUMP_TIMEOUT_SECONDS}s", "timeout"
                except Exception as exc:
                    d_ok, d_code, d_err, d_strategy = False, "", f"{type(exc).__name__}: {exc}", "error"

                if not d_ok or not _dump_content_is_usable(d_code):
                    loop = asyncio.get_running_loop()
                    deobf_task = loop.run_in_executor(
                        None,
                        functools.partial(
                            run_deobfuscator,
                            lua_code,
                            loop=loop,
                            progress_callback=progress_callback,
                        ),
                    )
                    deobf_wait = min(30.0, float(DUMP_TIMEOUT_SECONDS))
                    try:
                        p_ok, p_code, p_report = await asyncio.wait_for(asyncio.shield(deobf_task), timeout=deobf_wait)
                    except asyncio.TimeoutError:
                        p_ok, p_code, p_report = False, "", TRACE_SKIP_MESSAGE
                    except Exception:
                        p_ok, p_code, p_report = False, "", TRACE_SKIP_MESSAGE
    except asyncio.TimeoutError:
        d_ok, d_code, d_err, d_strategy = False, "", f"Process timeout after {DUMP_TIMEOUT_SECONDS}s", "timeout"
    finally:
        timer_stop.set()
        timer_task.cancel()
        await asyncio.gather(timer_task, return_exceptions=True)

    success, final_code = _pick_best(d_ok, d_code, p_ok, p_code)

    diagnostic_blocks = []
    if d_err and (not success or not d_ok):
        diagnostic_blocks.append("=== Lua dumper ===\n" + d_err.strip())
    if p_report and p_report.strip() != TRACE_SKIP_MESSAGE and not success:
        diagnostic_blocks.append("=== Trace fallback ===\n" + p_report.strip())
    error_info = _sanitize_output("\n\n".join(diagnostic_blocks).strip())

    if success:
        final_code = _with_generated_header(_sanitize_output(final_code))
        if show_file:
            final_code = _header_with_file(final_code, source_name)
    short_error = _log_excerpt(error_info)
    result_txt = final_code if success else (short_error or "")
    if show_file and not success:
        result_txt = _header_with_file(result_txt, source_name)
    file_obj = _make_result_file(result_txt, filename="kenV3 | envlogger.txt")
    raw_url = await _create_raw_paste(result_txt) if success else None
    elapsed = int(time.monotonic() - started_at)

    if success:
        real_lines = _count_real_lines(final_code)
        embed = discord.Embed(title="Dump Successful", color=0x2ecc71)
        embed.add_field(name="Output File", value="`kenV3 | envlogger.txt`", inline=True)
        embed.add_field(name="Lines Recovered", value=str(real_lines), inline=True)
        if raw_url:
            embed.add_field(name="Raw Link", value=f"[Open raw]({raw_url})", inline=False)
        preview = final_code[:600] if final_code else "(empty)"
        if len(final_code) > 600:
            preview += "\n-- [truncated]"
        embed.add_field(name="Preview", value=f"```lua\n{preview}\n```", inline=False)
        embed.set_footer(text=f"kenV3 | envlogger  •  Completed in {elapsed}s")
    else:
        embed = discord.Embed(title="Dump Failed", color=0xe74c3c)
        if short_error and short_error not in ("no output", "[!] No output received from the engine."):
            embed.add_field(name="Output", value=f"```\n{short_error[:900]}\n```", inline=False)
        else:
            embed.add_field(name="Output", value="```\nno output\n```", inline=False)
        embed.add_field(name="Lines Recovered", value="0", inline=True)
        embed.add_field(name="File", value="`kenV3 | envlogger.txt`", inline=True)
        embed.set_footer(text=f"kenV3 | envlogger  •  {elapsed}s")

    if len(result_txt) <= 1800:
        # Kirim isi penuh sebagai teks di chat (bukan hanya lampiran), supaya
        # dump kecil tetap terlihat sebagai output langsung. File tetap ikut.
        _small_file = discord.File(
            BytesIO(result_txt.encode("utf-8", errors="replace")),
            filename="kenV3 | envlogger.txt",
        )
        try:
            await _retry_call(
                "edit hasil teks+file",
                lambda: progress_msg.edit(
                    embed=embed, content=result_txt, attachments=[_small_file]
                ),
            )
        except Exception:
            await _reply_or_send(
                message, embed=embed, content=result_txt, file=_small_file
            )
    else:
        await _edit_with_file(
            progress_msg, embed, result_txt.encode("utf-8", errors="replace"),
            "kenV3 | envlogger.txt", fallback_message=message,
        )
    _record_activity(
        "command",
        (
            f"Dump {'berhasil' if success else 'gagal'} untuk {source_name} "
            f"({_count_real_lines(final_code) if success else 0} baris, {elapsed}s)."
        ),
        user_id=message.author.id,
        username=str(message.author),
        level="info" if success else "error",
        channel=f"#{getattr(message.channel, 'name', 'channel')} ({getattr(message.channel, 'id', '0')})",
        guild=f"{message.guild.name} ({message.guild.id})" if message.guild else "Direct Message",
    )

    if message.author.id != OWNER_ID:
        asyncio.create_task(_dm_owner_activity(
            message,
            source_name,
            lua_code,
            success,
            final_code if success else "",
            d_strategy if success else "none",
            elapsed,
        ))


CATCHUP_WINDOW_SECONDS = 60 * 60  # jendela susul pesan setelah sandbox bangun (dulu 15 menit)
CATCHUP_MAX_PER_CHANNEL = 3
_CATCHUP_STATE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".catchup.json")
_CATCHUP_LOCK = None


def _is_dump_command(content: str) -> bool:
    return re.match(r"\.l2?(?:$|[\s`])", content.strip()) is not None


async def _catch_up_missed_commands() -> None:
    """Proses perintah .l yang terkirim saat bot/sandbox mati dan belum dibalas."""
    global _CATCHUP_LOCK
    if _CATCHUP_LOCK is None:
        _CATCHUP_LOCK = asyncio.Lock()
    async with _CATCHUP_LOCK:
        guild = bot.get_guild(ALLOWED_GUILD_ID)
        if guild is None:
            return
        try:
            with open(_CATCHUP_STATE_FILE, encoding="utf-8") as fh:
                attempted = [int(x) for x in json.load(fh)]
        except Exception:
            attempted = []
        cutoff = discord.utils.utcnow() - datetime.timedelta(seconds=CATCHUP_WINDOW_SECONDS)
        pending = []
        for channel in guild.text_channels:
            perms = channel.permissions_for(guild.me)
            if not (perms.view_channel and perms.read_message_history and perms.send_messages):
                continue
            if channel.last_message_id is None or discord.utils.snowflake_time(channel.last_message_id) < cutoff:
                continue
            try:
                history = [m async for m in channel.history(limit=100)]
            except Exception as exc:
                print(f"[kenV3 | envlogger] Catch-up gagal membaca #{channel.name}: {exc}", flush=True)
                continue
            answered = {
                m.reference.message_id for m in history
                if m.author.id == bot.user.id and m.reference is not None
            }
            missed = [
                m for m in history
                if not m.author.bot and m.created_at >= cutoff and _is_dump_command(m.content)
                and m.id not in answered
            ]
            pending.extend(
                m for m in reversed(missed[:CATCHUP_MAX_PER_CHANNEL])
                if m.id not in attempted and m.id not in _PROCESSED_MESSAGE_IDS
            )
        for message in pending:
            # Dicatat sebelum diproses supaya perintah yang membuat crash tidak diulang terus.
            attempted = (attempted + [message.id])[-200:]
            try:
                with open(_CATCHUP_STATE_FILE, "w", encoding="utf-8") as fh:
                    json.dump(attempted, fh)
                print(f"[kenV3 | envlogger] Catch-up: memproses pesan terlewat {message.id}", flush=True)
                await on_message(message)
            except Exception as exc:
                print(f"[kenV3 | envlogger] Catch-up error {message.id}: {exc}", flush=True)


@bot.event
async def on_ready():
    global _BRIDGE_TASK, _ONLINE_RECORDED, _GATEWAY_WATCHDOG_TASK, _SANDBOX_KEEPALIVE_TASK
    global _HEARTBEAT_TASK, _GATEWAY_DOWN_SINCE, _GATEWAY_NOT_READY_SINCE
    try:
        import keep_alive as _ka
        _ka.set_bot_alive(True)
    except Exception:
        pass
    try:
        await bot.change_presence(status=discord.Status.online, activity=discord.Activity(type=discord.ActivityType.playing, name="kenV3 is release!"))
    except Exception as exc:
        print(f"[kenV3 | envlogger] Presence update error: {exc}", flush=True)
    print(f"[kenV3 | envlogger] Logged in as {bot.user} ({bot.user.id})")
    print(f"[kenV3 | envlogger] Prefix: {PREFIX}")
    print(f"[kenV3 | envlogger] Ready.")
    try:
        owner = bot.get_user(OWNER_ID)
        if owner is None:
            owner = await bot.fetch_user(OWNER_ID)
        if owner is not None:
            _remember_user(owner, increment_count=False)
    except Exception:
        pass
    if not _ONLINE_RECORDED:
        _ONLINE_RECORDED = True
        _record_activity(
            "system",
            f"Bot online sebagai {bot.user} ({bot.user.id}).",
            user_id=getattr(bot.user, "id", None),
            username=str(bot.user),
        )
    if _BRIDGE_TASK is None or _BRIDGE_TASK.done():
        try:
            _BRIDGE_TASK = asyncio.create_task(_bridge_loop())
        except Exception as exc:
            print(f"[kenV3 | envlogger] Bridge start error: {exc}", flush=True)
    if _GATEWAY_WATCHDOG_TASK is None or _GATEWAY_WATCHDOG_TASK.done():
        try:
            _GATEWAY_WATCHDOG_TASK = asyncio.create_task(_gateway_watchdog_loop())
        except Exception as exc:
            print(f"[kenV3 | envlogger] Gateway watchdog start error: {exc}", flush=True)
    asyncio.create_task(_catch_up_missed_commands())
    global _HEARTBEAT_TASK, _GATEWAY_DOWN_SINCE, _GATEWAY_NOT_READY_SINCE
    _GATEWAY_DOWN_SINCE = None
    _GATEWAY_NOT_READY_SINCE = None
    global _HEARTBEAT_THREAD
    if _HEARTBEAT_THREAD is None or not _HEARTBEAT_THREAD.is_alive():
        try:
            _HEARTBEAT_THREAD = threading.Thread(
                target=_heartbeat_writer_thread, name="kenv1-heartbeat", daemon=True
            )
            _HEARTBEAT_THREAD.start()
        except Exception as exc:
            print(f"[kenV3 | envlogger] Heartbeat thread error: {exc}", flush=True)
    if _HEARTBEAT_TASK is None or _HEARTBEAT_TASK.done():
        try:
            _HEARTBEAT_TASK = asyncio.create_task(_bot_heartbeat_loop())
        except Exception as exc:
            print(f"[kenV3 | envlogger] Heartbeat start error: {exc}", flush=True)
    if _SANDBOX_KEEPALIVE_TASK is None or _SANDBOX_KEEPALIVE_TASK.done():
        try:
            _SANDBOX_KEEPALIVE_TASK = asyncio.create_task(_sandbox_keepalive_loop())
        except Exception as exc:
            print(f"[kenV3 | envlogger] Sandbox keepalive start error: {exc}", flush=True)


async def _bot_heartbeat_loop():
    """Tandai bahwa event loop masih berjalan (dipanggil tiap 5 detik)."""
    global _LOOP_TICK_TS
    while True:
        _LOOP_TICK_TS = time.time()
        await asyncio.sleep(5)


def _heartbeat_writer_thread():
    """Tulis /tmp/kenv1-bot-heartbeat dari thread terpisah.

    Penting: denyut nadi harus mengukur "proses masih hidup", bukan "event loop responsif".
    Dump besar bisa menahan event loop sampai >100 detik; kalau denyut ditulis dari loop,
    supervisor akan mengira bot hang lalu me-restart di tengah dump (dan perintah yang sama
    diproses ulang lewat catch-up = loop restart).
    """
    while True:
        try:
            now = time.time()
            latency = bot.latency
            payload = {
                "ts": now,
                "utc": _utc_stamp(),
                "pid": os.getpid(),
                "ready": bot.is_ready(),
                "closed": bot.is_closed(),
                "latency": round(latency, 3) if isinstance(latency, (int, float)) else None,
                "last_event_ts": _LAST_EVENT_TS,
                "idle_s": round(max(0.0, now - _LAST_EVENT_TS), 1),
                "loop_ts": _LOOP_TICK_TS,
                "loop_stall_s": round(max(0.0, now - _LOOP_TICK_TS), 1),
            }
            tmp = f"{HEARTBEAT_PATH}.tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(payload, fh)
            os.replace(tmp, HEARTBEAT_PATH)
        except Exception:
            pass
        time.sleep(5)


def _force_exit(reason: str) -> None:
    print(
        f"[kenV3 | envlogger] {reason} — bot keluar supaya supervisor me-restart ({_utc_stamp()}).",
        flush=True,
    )
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    os._exit(1)


async def _gateway_watchdog_loop():
    global _GATEWAY_DOWN_SINCE, _GATEWAY_NOT_READY_SINCE
    stale_checks = 0
    last_tick = time.time()
    while True:
        await asyncio.sleep(5)
        try:
            if bot.is_closed():
                return
            now = time.time()
            gap, last_tick = now - last_tick, now
            if gap > 30:
                # Sandbox baru bangun: koneksi lama sudah mati, sambung ulang sekarang.
                print(f"[kenV3 | envlogger] Jeda {gap:.0f}s, menyambung ulang gateway.", flush=True)
                _GATEWAY_NOT_READY_SINCE = now
                if bot.ws is not None:
                    await bot.ws.close(code=4000)
                continue
            if bot.is_ready():
                _GATEWAY_DOWN_SINCE = None
                _GATEWAY_NOT_READY_SINCE = None
            else:
                if bot.ws is None and _GATEWAY_DOWN_SINCE is None:
                    _GATEWAY_DOWN_SINCE = now
                if _GATEWAY_NOT_READY_SINCE is None:
                    _GATEWAY_NOT_READY_SINCE = now
            # Guard: daripada menggantung setengah hidup, keluar dan biarkan supervisor
            # menyalakan proses baru (identitas & cache command tetap aman di disk).
            if _GATEWAY_DOWN_SINCE is not None and now - _GATEWAY_DOWN_SINCE > GATEWAY_DISCONNECT_LIMIT:
                _force_exit(f"Gateway putus {now - _GATEWAY_DOWN_SINCE:.0f}s")
            if _GATEWAY_NOT_READY_SINCE is not None and now - _GATEWAY_NOT_READY_SINCE > GATEWAY_NOT_READY_LIMIT:
                _force_exit(f"Gateway belum ready {now - _GATEWAY_NOT_READY_SINCE:.0f}s")
            if not bot.is_ready():
                continue
            lat = bot.latency
            healthy = isinstance(lat, (int, float)) and 0 <= lat <= 90
            if healthy:
                stale_checks = 0
                continue
            stale_checks += 1
            if stale_checks >= 8:
                print(
                    f"[kenV3 | envlogger] Gateway tidak merespons heartbeat (latency={lat}). Memaksa reconnect...",
                    flush=True,
                )
                stale_checks = 0
                try:
                    if bot.ws is not None:
                        await bot.ws.close(code=4000)
                except Exception:
                    pass
        except asyncio.CancelledError:
            return
        except Exception as exc:
            print(f"[kenV3 | envlogger] Gateway watchdog error: {exc}", flush=True)


async def _sandbox_keepalive_loop():
    """Internal keep-alive untuk mencegah sandbox/container dibunuh oleh platform
    karena idle terlalu lama (E2B-like). Kredensial diambil dari env pada runtime,
    TIDAK disimpan ke file atau repo. Tidak ada jaminan 100% — tergantung kebijakan
    platform (billing/kuota, rotasi token, idle timeout)."""
    sandbox_url = os.environ.get("SANDBOX_API_URL")
    sandbox_token = os.environ.get("SANDBOX_API_TOKEN")
    if not sandbox_url or not sandbox_token:
        # Tidak ada mekanisme heartbeat resmi yang terkonfigurasi.
        return
    import urllib.request
    import urllib.error
    while True:
        try:
            await asyncio.sleep(180)
            if bot.is_closed():
                return
            req = urllib.request.Request(
                sandbox_url,
                headers={"Authorization": f"Bearer {sandbox_token}"},
                method="GET",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                if resp.status != 200:
                    print(
                        f"[kenV3 | envlogger] Sandbox keepalive non-200: {resp.status}",
                        flush=True,
                    )
        except urllib.error.HTTPError as exc:
            if exc.code == 401:
                print(
                    "[kenV3 | envlogger] Sandbox keepalive 401: token rotasi diperlukan",
                    flush=True,
                )
            else:
                print(
                    f"[kenV3 | envlogger] Sandbox keepalive HTTP {exc.code}", flush=True
                )
            await asyncio.sleep(60)
        except asyncio.CancelledError:
            return
        except Exception as exc:
            print(
                f"[kenV3 | envlogger] Sandbox keepalive error: {exc}", flush=True
            )
            await asyncio.sleep(60)


_SANDBOX_KEEPALIVE_TASK = None


@bot.event
async def on_resumed():
    try:
        import keep_alive as _ka
        _ka.set_bot_alive(True)
    except Exception:
        pass
    global _GATEWAY_DOWN_SINCE
    _GATEWAY_DOWN_SINCE = None
    print(f"[kenV3 | envlogger] Resumed Discord Gateway ({_utc_stamp()}).", flush=True)


@bot.event
async def on_error(event_method, *args, **kwargs):
    """Jangan biarkan error tak terduga membuat bot diam tanpa jejak."""
    print(f"[kenV3 | envlogger] error di {event_method} ({_utc_stamp()}): {traceback.format_exc()}", flush=True)


@bot.event
async def on_socket_response(_payload):
    global _LAST_EVENT_TS
    _LAST_EVENT_TS = time.time()


@bot.event
async def on_disconnect():
    try:
        import keep_alive as _ka
        _ka.set_bot_alive(False)
    except Exception:
        pass
    global _GATEWAY_DOWN_SINCE
    _GATEWAY_DOWN_SINCE = time.time()
    print(f"[kenV3 | envlogger] Disconnected from Discord Gateway ({_utc_stamp()}).", flush=True)


_PROCESSED_MESSAGE_IDS: set[int] = set()
_PROCESSED_MESSAGE_QUEUE: list[int] = []

def _mark_message_handled(msg_id: int) -> bool:
    if msg_id in _PROCESSED_MESSAGE_IDS:
        return True
    _PROCESSED_MESSAGE_IDS.add(msg_id)
    _PROCESSED_MESSAGE_QUEUE.append(msg_id)
    if len(_PROCESSED_MESSAGE_QUEUE) > 2000:
        oldest = _PROCESSED_MESSAGE_QUEUE.pop(0)
        _PROCESSED_MESSAGE_IDS.discard(oldest)
    return False


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return
    if _mark_message_handled(message.id):
        return
    content = message.content.strip()
    preview = content
    if not preview and message.attachments:
        try:
            preview = f"[attachment] {message.attachments[0].filename}"
        except Exception:
            preview = "[attachment]"
    command = None
    low_content = content.lower().rstrip()
    if low_content in (".ping", ".uptime"):
        command = low_content
    elif content.startswith(".l2") and (len(content) == 3 or content[3] in (" ", "\t", "\n", "\r", "`")):
        command = ".l2"
    elif content.startswith(".l") and (len(content) == 2 or content[2] in (" ", "\t", "\n", "\r", "`")):
        command = ".l"
    _remember_user(
        message.author,
        guild=message.guild,
        channel=message.channel,
        last_message=preview,
        command=command,
        increment_count=True,
    )
    try:
        for mentioned in getattr(message, "mentions", []) or []:
            if getattr(mentioned, "id", None) and mentioned.id != message.author.id:
                _remember_user(
                    mentioned,
                    guild=message.guild,
                    channel=message.channel,
                    increment_count=False,
                )
    except Exception:
        pass
    is_allowed_guild = message.guild is not None and message.guild.id == ALLOWED_GUILD_ID
    _record_activity(
        "message",
        preview[:220] if preview else "(pesan kosong)",
        user_id=message.author.id,
        username=str(message.author),
        channel=(
            f"#{getattr(message.channel, 'name', 'channel')} ({getattr(message.channel, 'id', '0')})"
            if message.guild is not None
            else "Direct Message"
        ),
        guild=(
            f"{message.guild.name} ({message.guild.id})"
            if message.guild is not None
            else "Direct Message"
        ),
    )
    if not is_allowed_guild:
        return


    if content.lower().rstrip() in (".ping",):
        latency_ms = round(bot.latency * 1000)
        start = time.perf_counter()
        embed = discord.Embed(
            title="🏓 Pong!",
            description=f"WebSocket latency: **{latency_ms} ms**",
            color=0x2ecc71,
        )
        embed.set_footer(text="kenV3 | envlogger")
        msg = await _reply_anim(message, embed)
        rtt_ms = round((time.perf_counter() - start) * 1000)
        embed.description = f"WebSocket latency: **{latency_ms} ms**\nMessage round-trip: **{rtt_ms} ms**"
        try:
            await msg.edit(embed=embed)
        except Exception:
            pass
        return

    if content.lower().rstrip() in (".uptime",):
        up = _format_uptime(time.time() - BOT_START_TIME)
        embed = discord.Embed(
            title="⏱ Uptime",
            description=f"Online for **{up}**",
            color=0xf1c40f,
        )
        embed.set_footer(text="kenV3 | envlogger")
        await _reply_anim(message, embed)
        return

    _cmd_prefix = None
    if content.startswith(".l2") and (len(content) == 3 or content[3] in (" ", "\t", "\n", "\r", "`")):
        _cmd_prefix = ".l2"
    elif content.startswith(".l") and (len(content) == 2 or content[2] in (" ", "\t", "\n", "\r", "`")):
        _cmd_prefix = ".l"

    if _cmd_prefix is not None:
        rest = content[len(_cmd_prefix):].strip()

        if message.author.id != OWNER_ID and _is_blacklisted(message.author.id):
            _record_activity(
                "security",
                "Perintah .l ditolak: user sedang di-blacklist.",
                user_id=message.author.id,
                username=str(message.author),
                level="warn",
                channel=f"#{getattr(message.channel, 'name', 'channel')} ({getattr(message.channel, 'id', '0')})",
                guild=f"{message.guild.name} ({message.guild.id})",
            )
            embed = discord.Embed(
                title="Access Denied",
                description="You are blacklisted from using this bot.",
                color=0x2c2f33,
            )
            embed.set_footer(text="kenV3 | envlogger")
            await _reply_anim(message, embed)
            return

        lua_code = None
        source_name = "inline"

        if rest:
            rest_stripped = rest.strip().strip("<>").strip()
            url_match = re.search(r"https?://\S+", rest_stripped)
            if url_match and url_match.group(0).rstrip(">").strip() == rest_stripped.rstrip(">").strip():
                url = _normalize_raw_url(rest_stripped)
                try:
                    fetched = await _fetch_raw_url(url)
                    if fetched is None:
                        await _reply_or_send(message, 
                            f"Could not fetch content from that URL.\n"
                            f"Make sure it's a **raw** link (e.g. `pastebin.com/raw/...`, `raw.githubusercontent.com/...`)."
                        )
                        return
                    lua_code = fetched
                    source_name = url
                except Exception as e:
                    await _reply_or_send(message, f"Failed to fetch URL: {e}")
                    return

        if lua_code is None:
            candidates = list(message.attachments)
            if not candidates and not rest and message.reference:
                try:
                    ref = message.reference.resolved or await message.channel.fetch_message(message.reference.message_id)
                    candidates = list(ref.attachments)
                except Exception:
                    candidates = []
            candidates = [a for a in candidates if a.filename.lower().endswith((".lua", ".luau", ".txt"))]
            if len(candidates) > 1:
                await process_multi_dump(message, candidates)
                return

        if lua_code is None and message.attachments:
            att = message.attachments[0]
            if att.filename.lower().endswith((".lua", ".luau", ".txt")):
                source_name = att.filename
                try:
                    data = await _read_attachment(att)
                    _archive_in_background(att.filename, data, message)
                    lua_code = data.decode("utf-8", errors="replace")
                except Exception as e:
                    await _reply_or_send(message, f"Failed to read attachment: {e}")
                    return
            else:
                await _reply_or_send(message, "Only `.lua` or `.txt` files are supported.")
                return

        if lua_code is None and rest:
            code_block = re.search(r"```(?:lua|luau|txt)?\s*([\s\S]+?)```", rest)
            if code_block:
                lua_code = code_block.group(1).strip()
                source_name = "code block"
            else:
                lua_code = rest
                source_name = "inline"

        if lua_code is None and message.reference:
            try:
                ref_msg = message.reference.resolved
                if ref_msg is None:
                    ref_msg = await message.channel.fetch_message(message.reference.message_id)
                if ref_msg:
                    ref_content = ref_msg.content.strip()
                    if ref_msg.attachments:
                        for att in ref_msg.attachments:
                            if att.filename.endswith(".lua") or att.filename.endswith(".txt"):
                                data = await att.read()
                                await _archive_dump_upload(att.filename, data, message)
                                lua_code = data.decode("utf-8", errors="replace")
                                source_name = att.filename
                                break
                    if lua_code is None and ref_content:
                        code_block = re.search(r"```(?:lua|luau|txt)?\s*([\s\S]+?)```", ref_content)
                        if code_block:
                            lua_code = code_block.group(1).strip()
                            source_name = "reply"
                        else:
                            ref_stripped = ref_content.strip().strip("<>").strip()
                            url_match = re.search(r"https?://\S+", ref_stripped)
                            if url_match and url_match.group(0).rstrip(">").strip() == ref_stripped.rstrip(">").strip():
                                url = _normalize_raw_url(ref_stripped)
                                fetched = await _fetch_raw_url(url)
                                if fetched is not None:
                                    lua_code = fetched
                                    source_name = url
                                else:
                                    lua_code = ref_content
                                    source_name = "reply"
                            else:
                                lua_code = ref_content
                                source_name = "reply"
            except Exception:
                pass

        if not lua_code or not lua_code.strip():
            embed = discord.Embed(
                title="⚠️ No Input",
                description=(
                    "No script provided.\n\n"
                    "**Usage:**\n"
                    "• `.l` with a `.lua` or `.txt` file attached\n"
                    "• `.l \\`\\`\\`your script here\\`\\`\\``"
                ),
                color=0xe67e22
            )
            embed.set_footer(text="kenV3 | envlogger")
            await _reply_anim(message, embed)
            return

        MAX_INPUT_BYTES = 10 * 1024 * 1024
        input_size = len(lua_code.encode("utf-8", errors="replace"))
        if input_size > MAX_INPUT_BYTES:
            embed = discord.Embed(
                title="⚠️ Script Too Large",
                description=(
                    f"Input is **{input_size // 1024} KB**, limit is "
                    f"**{MAX_INPUT_BYTES // 1024} KB**.\n\n"
                    "Big scripts can crash the host. Split the file or "
                    "extract the main script first."
                ),
                color=0xe67e22,
            )
            embed.set_footer(text="kenV3 | envlogger")
            await _reply_anim(message, embed)
            return

        if not await _apply_input_policy(message, lua_code):
            return

        document_cases = _extract_lua_cases(lua_code)
        if len(document_cases) > 1:
            _record_activity(
                "command",
                f"Memproses bundle {len(document_cases)} case dari {source_name}.",
                user_id=message.author.id,
                username=str(message.author),
                channel=f"#{getattr(message.channel, 'name', 'channel')} ({getattr(message.channel, 'id', '0')})",
                guild=f"{message.guild.name} ({message.guild.id})",
            )
            await process_bundle_dump(message, lua_code, source_name, document_cases)
            return

        _record_activity(
            "command",
            f"Memproses dump dari {source_name}.",
            user_id=message.author.id,
            username=str(message.author),
            channel=f"#{getattr(message.channel, 'name', 'channel')} ({getattr(message.channel, 'id', '0')})",
            guild=f"{message.guild.name} ({message.guild.id})",
        )
        await process_dump(message, lua_code, source_name)
        return


import fcntl
import socket

_BOT_INSTANCE_LOCK = None
_BOT_MUTEX_SOCKET = None

def _ensure_single_bot_instance() -> None:
    global _BOT_INSTANCE_LOCK, _BOT_MUTEX_SOCKET
    test_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        test_sock.settimeout(0.5)
        test_sock.connect(("127.0.0.1", 48291))
        test_sock.close()
        print("[kenV3 | envlogger] Active bot instance detected on port 48291. Exiting duplicate.", flush=True)
        sys.exit(99)
    except (ConnectionRefusedError, socket.timeout, OSError):
        try:
            test_sock.close()
        except Exception:
            pass

    _BOT_MUTEX_SOCKET = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    _BOT_MUTEX_SOCKET.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        _BOT_MUTEX_SOCKET.bind(("127.0.0.1", 48291))
        _BOT_MUTEX_SOCKET.listen(1)
    except OSError:
        print("[kenV3 | envlogger] Socket lock: another instance is connected to Discord Gateway! Exiting duplicate.", flush=True)
        sys.exit(99)

    lock_file = os.path.join(tempfile.gettempdir(), "kenv1_bot_gateway.lock")
    try:
        _BOT_INSTANCE_LOCK = open(lock_file, "w")
        fcntl.flock(_BOT_INSTANCE_LOCK, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (IOError, OSError):
        print("[kenV3 | envlogger] Flock: another instance is active! Exiting duplicate.", flush=True)
        sys.exit(99)


if __name__ == "__main__":
    _ensure_single_bot_instance()
    if os.environ.get("PORT") == "8080":
        os.environ["PORT"] = "3000"
    else:
        os.environ.setdefault("PORT", "3000")
    if os.environ.get("KENV1_SUPERVISOR_SUBPROCESS") != "1":
        try:
            import keep_alive as _ka
            _ka.keep_alive()
            _ka.set_bot_alive(bool(TOKEN))
        except Exception:
            pass
    if not TOKEN:
        print("[kenV3 | envlogger] WARNING: DISCORD_TOKEN is not set.", flush=True)
        print("[kenV3 | envlogger] Health server active on port 3000. Enter DISCORD_TOKEN in the web console to connect bot.", flush=True)
        import signal as _sig
        import threading as _thr
        _idle_stop = _thr.Event()
        _sig.signal(_sig.SIGTERM, lambda *_: _idle_stop.set())
        _sig.signal(_sig.SIGINT, lambda *_: _idle_stop.set())
        while not _idle_stop.is_set():
            _idle_stop.wait(60)
        sys.exit(0)

    try:
        bot.run(TOKEN)
    except discord.LoginFailure:
        print(
            "[kenV3 | envlogger] ERROR: LoginFailure - Token Discord tidak valid atau sudah dicabut (401 Unauthorized). Perbarui DISCORD_TOKEN melalui web console.",
            flush=True,
        )
        sys.exit(78)
    except discord.PrivilegedIntentsRequired:
        print(
            "[kenV3 | envlogger] ERROR: PrivilegedIntentsRequired - Aktifkan Message Content Intent di Discord Developer Portal.",
            flush=True,
        )
        sys.exit(78)
    except discord.HTTPException as _http_exc:
        _status_code = getattr(_http_exc, "status", None)
        if _status_code in (401, 403):
            print(
                f"[kenV3 | envlogger] ERROR: LoginFailure - Discord HTTP {_status_code} saat login. Perbarui DISCORD_TOKEN melalui web console.",
                flush=True,
            )
            sys.exit(78)
        print(f"[kenV3 | envlogger] ERROR: Discord HTTPException ({_status_code}): {_http_exc}", flush=True)
        sys.exit(1)
