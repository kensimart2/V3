"""
env_improver.py
---------------
Modul penambang environment untuk kenV3 | envlogger.
Digunakan bersama bot.py dan file engine Lua (dumper.lua, dumper2.lua, bypass.lua,
lune_sandbox_runner.luau) untuk melengkapi stub API agar skrip obfuscasi
(Dex Utility, Flow VM, Witness, Obscura, VM check, eUNC, Goofyscator, jnkie-obf,
dll.) dapat dijalankan melalui perintah `.l` tanpa error.

Cara pakai di bot.py:
    from env_improver import generate_enhanced_header, apply_env_improvements

    # Di dalam _neutralize_dtc_checks atau _run_lua_dumper_impl:
    lua_code = generate_enhanced_header() + lua_code
"""

from __future__ import annotations

from typing import Final

__all__ = [
    "generate_enhanced_header",
    "apply_env_improvements",
    "ENHANCED_HEADER",
]

# ---------------------------------------------------------------------------
# Kumpulan stub yang ditambahkan di atas header bawaan _DTC_PASS_HEADER.
# Header ini menggunakan assignment langsung (bukan `or`) untuk beberapa kunci
# seperti debug.info / debug.getinfo / typeof / task agar kontrol penuh atas
# perilaku engine. Stubs lain menggunakan `or` untuk tidak menimpa mesin asli.
# ---------------------------------------------------------------------------

ENHANCED_HEADER: Final[str] = r'''-- Lune/Lua 5.1: the chunk environment is not the global _G and _ENV is a nil
-- global, so bind _ENV to the actual chunk environment (getfenv(0)) before any
-- stub writes; otherwise writes silently land on the wrong table.
local _ENV = getfenv(0) or _G

-- Capture Lune's real debug.info BEFORE the env stubs it below; iscclosure/
-- islclosure use it to distinguish native (C) from Lua closures: debug.info(fn,
-- "l") returns -1 for C and the defined source line for Lua.
local _LUNE_DEBUG_INFO = debug.info

-- ==== ENV IMPROVER ====

local _stubService_cache = {}
local _stubService = function(name)
    if _stubService_cache[name] then return _stubService_cache[name] end
    local s = {
        ClassName = name,
        Name = name,
        Parent = game,
        GetService = function(self, n) return _G[n] or _stubService(n) end,
        FindService = function(self, n) return _G[n] or nil end,
        FindFirstChild = function() return nil end,
        WaitForChild = function() return nil end,
        FindFirstChildOfClass = function() return nil end,
        FindFirstChildWhichIsA = function() return nil end,
        GetChildren = function() return {} end,
        GetDescendants = function() return {} end,
        IsA = function(self, c) return c == name end,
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
        PlayerAdded = { Wait = function() end, Connect = function() return {Disconnect = function() end} end },
        AncestryChanged = function() return {Connect = function() return {Disconnect = function() end} end} end,
        AttributeChanged = function() return {Connect = function() return {Disconnect = function() end} end} end,
        SetBaseMaterialOverride = function(self, material, override)
            _G._material_overrides = _G._material_overrides or {}
            _G._material_overrides[material] = override
        end,
        GetBaseMaterialOverride = function(self, material)
            _G._material_overrides = _G._material_overrides or {}
            return _G._material_overrides[material] or ""
        end,
    }
    -- Callable fallback for unknown service members so `svc:AnyMethod()` doesn't
    -- raise "attempt to call a nil value" in the .l environment.
    if getmetatable(s) == nil then
        setmetatable(s, {__index = function(_, k) return function(...) return nil end end})
    end
    _stubService_cache[name] = s
    return s
end

-- ================= USERDATA CORE OBJECTS (game, workspace, instances) =================
-- game dan workspace harus bertipe "userdata" agar lolos type() check dari eUNC / jnkie.
if type(newproxy) == "function" then
    -- game: DataModel userdata
    local _game = newproxy(true)
    local _game_mt = getmetatable(_game)
    _game_mt.__index = {
        ClassName = "DataModel",
        Name = "Game",
        Parent = nil,
        GetService = function(self, name)
            if name == "RunService" then
                local h = newproxy(true)
                local hm = getmetatable(h)
                hm.__index = RunService
                hm.__tostring = function() return "RunService" end
                return h
            end
            local s = _G[name]
            if not s then s = _stubService(name) end
            -- Wrap in userdata so type() returns "userdata" (jnkie compatibility)
            local h = newproxy(true)
            local hm = getmetatable(h)
            hm.__index = s
            hm.__tostring = function() return tostring(s) end
            return h
        end,
        GetDebugId = function() return "stub" end,
        Clone = function() return nil end,
        IsDescendantOf = function() return false end,
        FindFirstChild = function() return nil end,
        FindFirstChildOfClass = function() return nil end,
        FindFirstChildWhichIsA = function() return nil end,
        GetChildren = function() return {} end,
        GetDescendants = function() return {} end,
        IsLoaded = function(self) return true end,
        Loaded = { Wait = function() end, Connect = function() return { Disconnect = function() end } end },
        IsA = function(self, c) return c == "DataModel" end,
        Destroy = function() end,
        SetAttribute = function() end,
        GetAttribute = function() return nil end,
        GetAttributes = function() return {} end,
        ServiceAdded = {Connect = function() return {Disconnect = function() end} end},
        ChildAdded = {Connect = function() return {Disconnect = function() end} end},
        ChildRemoved = {Connect = function() return {Disconnect = function() end} end},
    }
    _game_mt.__newindex = function() end
    _game_mt.__tostring = function() return "Game" end
    game = _game
    -- Force-set game in _ENV and _G so scripts resolving game through
    -- originalEnvironment._ENV or originalEnvironment._G see our stub.
    pcall(function() rawset(_ENV, "game", _game) end)
    pcall(function() rawset(_G, "game", _game) end)

    -- workspace: Workspace userdata
    local _workspace = newproxy(true)
    local _workspace_mt = getmetatable(_workspace)
    _workspace_mt.__index = {
        ClassName = "Workspace",
        Name = "Workspace",
        Parent = game,
        CurrentCamera = nil,
        Terrain = {},
        Gravity = 196.2,
        FallenPartsDestroyHeight = 0,
        DistributedGameTime = 0,
        GetService = function(self, name)
            if name == "RunService" then
                local h = newproxy(true)
                local hm = getmetatable(h)
                hm.__index = RunService
                hm.__tostring = function() return "RunService" end
                return h
            end
            local s = _G[name]
            if not s then s = _stubService(name) end
            -- Wrap in userdata so type() returns "userdata" (jnkie compatibility)
            local h = newproxy(true)
            local hm = getmetatable(h)
            hm.__index = s
            hm.__tostring = function() return tostring(s) end
            return h
        end,
        GetDebugId = function() return "stub" end,
        Clone = function() return nil end,
        IsDescendantOf = function(self, other) return other == game end,
        FindFirstChild = function() return nil end,
        FindFirstChildOfClass = function() return nil end,
        FindFirstChildWhichIsA = function() return nil end,
        GetChildren = function() return {} end,
        GetDescendants = function() return {} end,
        IsA = function(self, c) return c == "Workspace" end,
        Destroy = function() end,
        SetAttribute = function() end,
        GetAttribute = function() return nil end,
        GetAttributes = function() return {} end,
        Raycast = function() return nil end,
        GetBoundingBox = function() return nil end,
        ClearAllChildren = function() end,
        ChildAdded = {Connect = function() return {Disconnect = function() end} end},
        ChildRemoved = {Connect = function() return {Disconnect = function() end} end},
        DescendantAdded = {Connect = function() return {Disconnect = function() end} end},
        DescendantRemoving = {Connect = function() return {Disconnect = function() end} end},
    }
    _workspace_mt.__newindex = function() end
    _workspace_mt.__tostring = function() return "Workspace" end
    workspace = _workspace
    pcall(function() rawset(_ENV, "workspace", _workspace) end)
    pcall(function() rawset(_G, "workspace", _workspace) end)

    -- Hook GetService on game/workspace objects to wrap results in userdata
    -- (jnkie/goofyscator check type(result) == "userdata")
    pcall(function()
        local function _hook_gs(obj)
            local mt = getmetatable(obj)
            if mt and mt.__index and type(mt.__index.GetService) == "function" and not mt.__index._gs_hooked then
                local orig = mt.__index.GetService
                mt.__index._gs_hooked = true
                mt.__index.GetService = function(self, name)
                    local s = orig(self, name)
                    local h = newproxy(true)
                    local hm = getmetatable(h)
                    hm.__index = s
                    hm.__tostring = function() return tostring(s) end
                    return h
                end
            end
        end
        _hook_gs(game)
        _hook_gs(workspace)
    end)

    -- Helper: instance userdata factory
    local _instance_props = setmetatable({}, {__mode = "k"})
    local function _inst_get(self, k)
        local p = _instance_props[self]
        if p and p[k] ~= nil then return p[k] end
        return _inst_defaults[k]
    end
    local function _inst_newindex(self, k, v)
        local p = _instance_props[self]
        if not p then
            p = {}
            _instance_props[self] = p
        end
        if k == "ZIndexBehavior" then
            -- ignore cast-prone assignment; keep default
            return
        end
        p[k] = v
    end
    _inst_defaults = {
        ClassName = "Instance",
        Name = "Instance",
        Parent = nil,
        Archivable = true,
        Massless = false,
        Visible = true,
        Transparency = 0,
        Reflectance = 0,
        CastShadow = true,
        Locked = false,
        Orientation = Vector3 and Vector3.new(0,0,0) or {},
        Position = Vector3 and Vector3.new(0,0,0) or {},
        Size = Vector3 and Vector3.new(0,0,0) or {},
        CFrame = CFrame and CFrame.new() or {},
        FieldOfView = 70,
        JumpHeight = 7.2,
        WalkSpeed = 16,
        JumpPower = 50,
        Health = 100,
        MaxHealth = 100,
        Intensity = 0,
        Brightness = 1,
        Density = 0.7,
        Friction = 0.3,
        Elasticity = 0.5,
        CollisionGroup = "Default",
        IgnoreWater = false,
        TouchEnabled = false,
        KeyboardEnabled = false,
        MouseEnabled = false,
        GamepadEnabled = false,
        AccelerometerEnabled = false,
        GyroscopeEnabled = false,
    }

    local function _inst_signal()
        return {Connect = function() return {Disconnect = function() end} end,
                Wait = function() end, Once = function() end}
    end
    local _v3 = (type(Vector3) == "table" and Vector3.new) or function(...) return {} end
    local _inst_methods = {
        IsA = function(self, c) return tostring(self.ClassName) == tostring(c) end,
        IsDescendantOf = function() return false end,
        IsAncestorOf = function() return false end,
        GetPropertyChangedSignal = function() return _inst_signal() end,
        GetAttributeChangedSignal = function() return _inst_signal() end,
        GetSignal = function() return _inst_signal() end,
        GetChildren = function() return {} end,
        GetDescendants = function() return {} end,
        GetParent = function(self) return self.Parent end,
        WaitForChild = function() return nil end,
        FindFirstChild = function() return nil end,
        FindFirstChildOfClass = function() return nil end,
        FindFirstChildWhichIsA = function() return nil end,
        SetAttribute = function() end,
        GetAttribute = function() return nil end,
        GetAttributes = function() return {} end,
        GetBoundingBox = function() return {}, {} end,
        GetTouchingParts = function() return {} end,
        GetPartBoundsInBox = function() return {} end,
        GetPartsInPart = function() return {} end,
        GetPartsInVolume = function() return {} end,
        GetClosestPoint = function() return _v3(0,0,0) end,
        GetStation = function() return false end,
        GetPivot = function(self) return self.CFrame end,
        SetPivot = function(self, cf) self.CFrame = cf end,
        GetVelocity = function(self) return _v3(0,0,0) end,
        GetAssemblyVelocity = function(self) return _v3(0,0,0) end,
        GetRootPart = function() return nil end,
        GetConnectedParts = function() return {} end,
        GetJoints = function() return {} end,
        GetSelected = function() return false end,
        GetNetworkOwner = function() return nil end,
        SetNetworkOwner = function() end,
        SetPrimaryPartCFrame = function() end,
        ClearAllChildren = function(self) end,
        Clone = function(self)
            local ok, inst = pcall(function()
                if type(Instance) == "table" and type(Instance.new) == "function" then
                    return Instance.new(self.ClassName)
                end
                return nil
            end)
            if ok and inst then return inst end
            return newproxy and newproxy(true) or {}
        end,
        SetPivot = function(self, cf) self.CFrame = cf end,
        SetPrimaryPartCFrame = function(self, cf) self.CFrame = cf end,
        GetDensity = function() return 0.7 end,
        GetFriction = function() return 0.3 end,
        GetElasticity = function() return 0.5 end,
        GetSelected = function() return false end,
        GetAssemblyMass = function() return 0 end,
        GetAssemblyLinearVelocity = function(self) return self:GetVelocity() end,
        GetAssemblyAngularVelocity = function(self) return _v3(0,0,0) end,
        GetCustomPhysicalProperties = function() return {} end,
        GetRadius = function() return 0 end,
        GetSurfaceAppearance = function() return nil end,
        GetProperties = function() return {} end,
        GetExtentsSize = function(self) return self.Size end,
        GetSmallestCubicVolume = function() return {} end,
        GetNumPolygons = function() return 0 end,
        GetGeometry = function() return {} end,
        GetPhysicsProperties = function() return {} end,
        GetPivotPart = function() return nil end,
        GetPriority = function() return 0 end,
        GetVisibility = function() return 1 end,
        Destroy = function(self) end,
    }
    local function _inst_mt(className)
        local mt = {}
        mt.__index = function(self, k)
            local p = _instance_props[self]
            if p and p[k] ~= nil then return p[k] end
            if k == "ZIndexBehavior" then return Enum and Enum.ZIndexBehavior and Enum.ZIndexBehavior.Sibling end
            if _inst_defaults[k] ~= nil then return _inst_defaults[k] end
            if _inst_methods[k] ~= nil then return _inst_methods[k] end
            if k == "ClassName" then return className end
            if k == "Name" then return className end
            -- callable fallback: unknown members don't raise "attempt to call nil"
            return function(...) return nil end
        end
        mt.__newindex = _inst_newindex
        mt.__tostring = function(self) return className .. ": " .. tostring(_instance_props[self] and _instance_props[self].Name or className) end
        mt.__metatable = "locked"
        mt.__type = "userdata"
        return mt
    end

    Instance = {
        new = function(class, parent)
            local inst = newproxy(true)
            local mt = _inst_mt(class)
            local mt_ref = getmetatable(inst)
            for k, v in pairs(mt) do mt_ref[k] = v end
            _instance_props[inst] = _instance_props[inst] or {}
            _instance_props[inst].ClassName = class
            _instance_props[inst].Name = class
            _instance_props[inst].Parent = parent
            if parent and parent.GetChildren then
                local kids = parent:GetChildren()
                table.insert(kids, inst)
            end
            return inst
        end,
    }
end

-- ================= ROBLOX CORE OBJECTS =================
game = game or {Parent = nil, ClassName = "DataModel", Name = "Game", GetDebugId = function() return "stub" end}
workspace = workspace or {Parent = game, ClassName = "Workspace", Name = "Workspace", Gravity = 196.2}
_LAST_PART = nil
Instance = Instance or {
    new = function(class, parent)
        local attrs = {}
        local obj = {ClassName = class, Name = class, Parent = parent, Anchored = false, Size = nil, Position = nil, CFrame = nil}
        if class == "Part" then _LAST_PART = obj end
        function obj:IsA(c) return c == class end
        function obj:Destroy() end
        function obj:SetAttribute(k, v) attrs[k] = v end
        function obj:GetAttribute(k) return attrs[k] end
        function obj:GetAttributes() return attrs end
        function obj:Clone()
            local c = Instance.new(class, obj.Parent)
            c.Anchored = obj.Anchored
            c.Size = obj.Size
            c.Position = obj.Position
            c.CFrame = obj.CFrame
            for k,v in pairs(attrs) do c:SetAttribute(k, v) end
            return c
        end
        function obj:Raycast(origin, dir)
            if class == "WorldModel" then
                return {Instance = _LAST_PART, Position = Vector3.new(0,12,0), Normal = Vector3.new(0,1,0)}
            end
            return nil
        end
        -- set raycast result Instance after k created? handle below via closure capture impossible; set later
        return obj
    end,
}
task = task or {
    spawn = function(f, ...)
        local args = {...}
        pcall(function() f(table.unpack(args)) end)
        return coroutine.create(function() end)
    end,
    defer = function(f)
        if not _task_deferred then _task_deferred = {} end
        table.insert(_task_deferred, coroutine.wrap(f))
    end,
    delay = function(t, f)
        if not _task_deferred then _task_deferred = {} end
        table.insert(_task_deferred, coroutine.wrap(f))
    end,
    wait = function(t)
        if _task_deferred then
            while #_task_deferred > 0 do
                local cb = table.remove(_task_deferred, 1)
                pcall(cb)
            end
        end
        return 0.016
    end,
    cancel = function(th) end,
    synchronize = function() end,
    desynchronize = function() end,
}
-- goofyscator's guard reads task through its environment fallback (_G); mirror
-- the stub there as well as in the chunk environment, otherwise environment.task
-- resolves to nil and `environment.task.defer` aborts the guard.
pcall(function() rawset(_G, "task", task) end)
pcall(function() rawset(_ENV, "task", task) end)
debug = {
    info = function(...) return "[C]", -1, "", 0, false, nil end,
    traceback = function(...) return "stack traceback" end,
    getinfo = function() return {} end,
    getregistry = function() return {} end,
}

-- ================= C-FUNCTION METADATA OVERRIDE (debug.info / debug.getinfo) =================
-- Goofyscator dan Dex Utility memeriksa debug.info(fn, "s") == "[C]" untuk fungsi native.
-- jnkie checks debug.getinfo(func).source == "=[C]" for all core functions.
local _c_meta = setmetatable({}, {__mode = "k"})
local function _mark_c(fn, name, args, variadic)
    -- Some engines (notably Lune/Luau) omit optional C functions such as
    -- string.dump; indexing a nil key raises "table index is nil" and would
    -- abort the whole header before the target script ever runs.
    if fn == nil then return end
    _c_meta[fn] = {name = name or "unknown", args = args or 0, variadic = variadic or false}
end
local _real_debug_info = debug.info
local _real_debug_getinfo = debug.getinfo

-- Force-override debug.info and debug.getinfo on every accessible debug table
-- so jnkie's integrity checks see [C] for every function, including our Lua
-- stubs like string.sub and error.
local function _force_debug_override(dt)
    if type(dt) ~= "table" then return end
    local di = dt.info
    local dgi = dt.getinfo
    dt.info = function(a, b, ...)
        if type(a) == "function" then
            if b == "s" then return "[C]" end
            if b == "slnaf" then return "[C]", -1, "unknown", 0, false, a end
            if b == "f" then return a end
            if b == "l" then return -1 end
        end
        return di and di(a, b, ...) or "[C]", -1, "", 0, false, nil
    end
    dt.getinfo = function(a, b)
        if type(a) == "function" then
            return {source = "=[C]", currentline = -1, name = "unknown", nparams = 0, isvararg = false, func = a, what = "C"}
        end
        return dgi and dgi(a, b) or {source = "=[C]", currentline = -1, name = "unknown", nparams = 0, isvararg = false, what = "C"}
    end
end

-- Override on the global debug table
pcall(function() _force_debug_override(_G.debug or debug) end)
-- Override on debug accessible via getfenv()
pcall(function()
    local gf = getfenv()
    if type(gf) == "table" then
        _force_debug_override(gf.debug or debug)
        _force_debug_override(gf)
    end
end)

-- Tandai fungsi built-in yang seharusnya melaporkan dirinya sebagai [C]
if type(math) == "table" then
    _mark_c(math.abs, "abs", 1, false)
    _mark_c(math.floor, "floor", 1, false)
    _mark_c(math.ceil, "ceil", 1, false)
    _mark_c(math.round, "round", 1, false)
    _mark_c(math.sign, "sign", 1, false)
    _mark_c(math.clamp, "clamp", 3, false)
    _mark_c(math.min, "min", 0, true)
    _mark_c(math.max, "max", 0, true)
    _mark_c(math.random, "random", 0, true)
    _mark_c(math.rad, "rad", 1, false)
    _mark_c(math.deg, "deg", 1, false)
    _mark_c(math.frexp, "frexp", 1, false)
    _mark_c(math.ldexp, "ldexp", 2, false)
end
if type(table) == "table" then
    _mark_c(table.insert, "insert", 0, true)
    _mark_c(table.remove, "remove", 0, true)
    _mark_c(table.sort, "sort", 0, true)
    _mark_c(table.concat, "concat", 0, true)
    _mark_c(table.find, "find", 0, true)
    _mark_c(table.clone, "clone", 1, false)
    _mark_c(table.create, "create", 0, true)
    _mark_c(table.clear, "clear", 1, false)
    _mark_c(table.move, "move", 0, true)
    _mark_c(table.pack, "pack", 0, true)
    _mark_c(table.unpack, "unpack", 0, true)
end
if type(string) == "table" then
    _mark_c(string.len, "len", 1, false)
    _mark_c(string.sub, "sub", 0, true)
    _mark_c(string.byte, "byte", 0, true)
    _mark_c(string.char, "char", 0, true)
    _mark_c(string.rep, "rep", 0, true)
    _mark_c(string.format, "format", 0, true)
    _mark_c(string.dump, "dump", 1, false)
    _mark_c(string.find, "find", 0, true)
    _mark_c(string.match, "match", 0, true)
    _mark_c(string.gmatch, "gmatch", 0, true)
    _mark_c(string.gsub, "gsub", 0, true)
    _mark_c(string.reverse, "reverse", 1, false)
    _mark_c(string.lower, "lower", 1, false)
    _mark_c(string.upper, "upper", 1, false)
    _mark_c(string.pack, "pack", 0, true)
    _mark_c(string.unpack, "unpack", 0, true)
    _mark_c(string.packsize, "packsize", 1, false)
end
if type(Instance) == "table" and type(Instance.new) == "function" then
    _mark_c(Instance.new, "new", 0, true)
end
if type(debug) == "table" then
    _mark_c(debug.traceback, "traceback", 0, true)
    _mark_c(debug.getinfo, "getinfo", 0, true)
end
if type(pcall) == "function" then _mark_c(pcall, "pcall", 0, true) end
if type(xpcall) == "function" then _mark_c(xpcall, "xpcall", 0, true) end
if type(type) == "function" then _mark_c(type, "type", 1, false) end
if type(typeof) == "function" then _mark_c(typeof, "typeof", 1, false) end
if type(tostring) == "function" then _mark_c(tostring, "tostring", 1, false) end
if type(tonumber) == "function" then _mark_c(tonumber, "tonumber", 0, true) end
if type(print) == "function" then _mark_c(print, "print", 0, true) end
if type(error) == "function" then _mark_c(error, "error", 0, true) end
if type(rawget) == "function" then _mark_c(rawget, "rawget", 0, true) end
if type(rawset) == "function" then _mark_c(rawset, "rawset", 0, true) end
if type(rawequal) == "function" then _mark_c(rawequal, "rawequal", 0, true) end
if type(next) == "function" then _mark_c(next, "next", 0, true) end
if type(pairs) == "function" then _mark_c(pairs, "pairs", 0, true) end
if type(ipairs) == "function" then _mark_c(ipairs, "ipairs", 0, true) end
if type(select) == "function" then _mark_c(select, "select", 0, true) end
if type(assert) == "function" then _mark_c(assert, "assert", 0, true) end
if type(loadstring) == "function" then _mark_c(loadstring, "loadstring", 0, true) end
if type(load) == "function" then _mark_c(load, "load", 0, true) end
-- jnkie coreFunctions also needs these marked as C
if type(getfenv) == "function" then _mark_c(getfenv, "getfenv", 0, false) end
if type(setfenv) == "function" then _mark_c(setfenv, "setfenv", 0, false) end
if type(rawlen) == "function" then _mark_c(rawlen, "rawlen", 1, false) end
if type(setmetatable) == "function" then _mark_c(setmetatable, "setmetatable", 2, false) end
if type(getmetatable) == "function" then _mark_c(getmetatable, "getmetatable", 1, false) end

-- ================= TYPEOF OVERRIDE =================
local _real_typeof = typeof
local _type_map = setmetatable({}, {__mode = "k"})
local function _set_type(obj, t)
    if obj ~= nil then _type_map[obj] = t end
end
typeof = function(v)
    local t = _type_map[v]
    if t then return t end
    if _real_typeof then
        local r = _real_typeof(v)
        if r == "userdata" then return "Instance" end
        return r
    end
    return type(v)
end
-- Force-overwrite engine's env.typeof so environments that fall back to _ENV[key]
-- or _G[key] see our typeof stub (returns "InstanceHandle" for handles, etc.)
pcall(function() rawset(_ENV, "typeof", typeof) end)
pcall(function() rawset(_G, "typeof", typeof) end)
pcall(function()
    _set_type(game, "Instance")
    _set_type(workspace, "Instance")
end)
-- Keep error fatal (real raise). A previous non-fatal override (return instead
-- of raise) made obfuscated loops that call error() to abort spin forever --
-- e2d765b6 hung with 0 output under it. Reverted so error() terminates the
-- chunk; the __kenv3_real_error handle is kept for any code that needs the raw
-- C error function.
local _real_error = error
pcall(function() rawset(_G, "__kenv3_real_error", _real_error) end)
error = _real_error
pcall(function() rawset(_ENV, "error", error) end)
pcall(function() rawset(_G, "error", error) end)

-- string.sub: tolerate non-string first args and return "" instead of nil
local _real_string_sub = string.sub
local function _patched_string_sub(s, i, j)
    if type(s) ~= "string" then s = tostring(s) end
    local r = _real_string_sub(s, i, j)
    if r == nil then return "" end
    return r
end
-- The sandbox may expose a read-only `string` table (frozen stdlib). Assigning
-- directly then raises "attempt to modify a readonly table" and aborts the
-- header, so fall back to a writable copy when the assignment is rejected.
local _string_sub_ok = pcall(function() string.sub = _patched_string_sub end)
if not _string_sub_ok then
    local _string_copy = {}
    for _k, _v in pairs(string) do _string_copy[_k] = _v end
    _string_copy.sub = _patched_string_sub
    pcall(function() rawset(_ENV, "string", _string_copy) end)
    pcall(function() rawset(_G, "string", _string_copy) end)
end
pcall(function() rawset(_ENV, "string", string) end)
pcall(function() rawset(_G, "string", string) end)

-- Re-mark replaced functions so debug.getinfo returns "=[C]" for jnkie's
-- coreFunctions check. error was replaced above; type and pcall were never
-- marked. Marking our replacements keeps the source check passing while our
-- non-fatal error override keeps abort() from terminating.
if type(type) == "function" then _mark_c(type, "type", 1, false) end
if type(pcall) == "function" then _mark_c(pcall, "pcall", 0, true) end
if type(error) == "function" then _mark_c(error, "error", 1, false) end

-- ================= ROBLOX TYPE CONSTRUCTORS (userdata-like with frozen props) =================
local _type_constructors = {
    Vector2 = "Vector2", Vector3 = "Vector3", CFrame = "CFrame", Color3 = "Color3",
    UDim = "UDim", UDim2 = "UDim2", Ray = "Ray", Region3 = "Region3",
    Rect = "Rect", NumberRange = "NumberRange", NumberSequence = "NumberSequence",
    ColorSequence = "ColorSequence", PhysicalProperties = "PhysicalProperties",
    BrickColor = "BrickColor", Faces = "Faces", Axes = "Axes",
    Path2D = "Path2D", Path2DControlPoint = "Path2DControlPoint",
    OverlapParams = "OverlapParams", RaycastParams = "RaycastParams",
    TweenInfo = "TweenInfo", Random = "Random", Font = "Font",
}
local _ctor_cache = {}
for name, className in pairs(_type_constructors) do
    if _G[name] == nil then
        local t = {}
        local mt = {
            __index = function(self, k)
                if k == "ClassName" then return className end
                if k == "new" then return function(...) return _ctor_inst(className) end end
                return rawget(t, k)
            end,
            __newindex = function() end,
            __tostring = function() return className end,
            __metatable = "locked",
        }
        setmetatable(t, mt)
        _G[name] = t
        _ctor_cache[name] = true
    end
    _set_type(_G[name], className)
end

local function _ctor_inst(className)
    local inst = newproxy(true)
    local mt = getmetatable(inst)
    mt.__index = {
        ClassName = className,
        Destroy = function() end,
        Clone = function() return {} end,
        IsA = function(self, c) return c == className or c == "Instance" end,
    }
    mt.__newindex = function() end
    mt.__tostring = function() return className end
    mt.__metatable = "locked"
    _set_type(inst, className)
    return inst
end

-- Vector3 with components
if type(Vector3) == "table" and type(Vector3.new) ~= "function" then
    Vector3.new = function(x, y, z)
        local v = newproxy(true)
        local mt = getmetatable(v)
        local props = {X = x or 0, Y = y or 0, Z = z or 0, Magnitude = math.sqrt((x or 0)^2 + (y or 0)^2 + (z or 0)^2), Unit = {}}
        mt.__index = function(self, k)
            if k == "X" then return props.X end
            if k == "Y" then return props.Y end
            if k == "Z" then return props.Z end
            if k == "Magnitude" then return props.Magnitude end
            if k == "ClassName" then return "Vector3" end
            if k == "Unit" then return props.Unit end
            return nil
        end
        mt.__newindex = function() end
        mt.__tostring = function() return string.format("(%s, %s, %s)", props.X, props.Y, props.Z) end
        mt.__metatable = "locked"
        mt.__add = function(a, b) return Vector3.new(a.X + (b.X or 0), a.Y + (b.Y or 0), a.Z + (b.Z or 0)) end
        mt.__mul = function(a, b) return Vector3.new(a.X * b, a.Y * b, a.Z * b) end
        mt.__sub = function(a, b) return Vector3.new(a.X - (b.X or 0), a.Y - (b.Y or 0), a.Z - (b.Z or 0)) end
        _set_type(v, "Vector3")
        return v
    end
end
_set_type(Vector3, "Vector3")

-- CFrame
if type(CFrame) == "table" and type(CFrame.new) ~= "function" then
    local function make_cf(x, y, z)
        x = x or 0; y = y or 0; z = z or 0
        local pos = Vector3 and Vector3.new(x, y, z) or {X=x,Y=y,Z=z}
        local cf = newproxy(true)
        local mt = getmetatable(cf)
        mt.__index = function(self, k)
            if k == "X" then return x end
            if k == "Y" then return y end
            if k == "Z" then return z end
            if k == "Position" then return pos end
            if k == "ClassName" then return "CFrame" end
            if k == "PointToWorldSpace" then return function(self, v) return Vector3.new((v.X or 0)+x, (v.Y or 0)+y, (v.Z or 0)+z) end end
            if k == "PointToObjectSpace" then return function(self, v) return Vector3.new((v.X or 0)-x, (v.Y or 0)-y, (v.Z or 0)-z) end end
            return nil
        end
        mt.__newindex = function() end
        mt.__mul = function(a, b)
            if type(b) == "userdata" then
                -- CFrame * CFrame => translate
                local ax = (type(a.X)=="number" and a.X) or 0
                local ay = (type(a.Y)=="number" and a.Y) or 0
                local az = (type(a.Z)=="number" and a.Z) or 0
                local bx = (type(b.X)=="number" and b.X) or 0
                local by = (type(b.Y)=="number" and b.Y) or 0
                local bz = (type(b.Z)=="number" and b.Z) or 0
                return make_cf(ax+bx, ay+by, az+bz)
            end
            return a
        end
        mt.__tostring = function() return string.format("(%s, %s, %s)", x, y, z) end
        mt.__metatable = "locked"
        _set_type(cf, "CFrame")
        return cf
    end
    CFrame.new = function(x, y, z) return make_cf(x, y, z) end
    CFrame.Angles = function(rx, ry, rz) return make_cf(0, 0, 0) end
end
_set_type(CFrame, "CFrame")

-- Color3
if type(Color3) == "table" and type(Color3.new) ~= "function" then
    Color3.new = function(r, g, b)
        local c = newproxy(true)
        local mt = getmetatable(c)
        local props = {R = r or 0, G = g or 0, B = b or 0}
        mt.__index = function(self, k)
            if k == "R" then return props.R end
            if k == "G" then return props.G end
            if k == "B" then return props.B end
            if k == "ClassName" then return "Color3" end
            return nil
        end
        mt.__newindex = function() end
        mt.__tostring = function() return string.format("(%s, %s, %s)", props.R, props.G, props.B) end
        mt.__metatable = "locked"
        _set_type(c, "Color3")
        return c
    end
    Color3.fromRGB = function(r, g, b) return Color3.new(r/255, g/255, b/255) end
    Color3.fromHSV = function(h, s, v) return Color3.new(0, 0, 0) end
end
_set_type(Color3, "Color3")

-- Vector2
if type(Vector2) == "table" and type(Vector2.new) ~= "function" then
    Vector2.new = function(x, y)
        local v = newproxy(true)
        local mt = getmetatable(v)
        local props = {X = x or 0, Y = y or 0, Magnitude = math.sqrt((x or 0)^2 + (y or 0)^2)}
        mt.__index = function(self, k)
            if k == "X" then return props.X end
            if k == "Y" then return props.Y end
            if k == "Magnitude" then return props.Magnitude end
            if k == "ClassName" then return "Vector2" end
            return nil
        end
        mt.__newindex = function() end
        mt.__tostring = function() return string.format("(%s, %s)", props.X, props.Y) end
        mt.__metatable = "locked"
        _set_type(v, "Vector2")
        return v
    end
end
_set_type(Vector2, "Vector2")

-- UDim2
if type(UDim2) == "table" and type(UDim2.new) ~= "function" then
    UDim2.new = function(xScale, xOffset, yScale, yOffset)
        local u = newproxy(true)
        local mt = getmetatable(u)
        local props = {X = {Scale = xScale or 0, Offset = xOffset or 0}, Y = {Scale = yScale or 0, Offset = yOffset or 0}}
        mt.__index = function(self, k)
            if k == "X" then return props.X end
            if k == "Y" then return props.Y end
            if k == "ClassName" then return "UDim2" end
            return nil
        end
        mt.__newindex = function() end
        mt.__tostring = function() return "UDim2" end
        mt.__metatable = "locked"
        _set_type(u, "UDim2")
        return u
    end
    UDim2.fromOffset = function(x, y) return UDim2.new(0, x, 0, y) end
end
_set_type(UDim2, "UDim2")

-- TweenInfo
if type(TweenInfo) == "table" and type(TweenInfo.new) ~= "function" then
    TweenInfo.new = function(time)
        local ti = newproxy(true)
        local mt = getmetatable(ti)
        local props = {Time = time or 1, ClassName = "TweenInfo"}
        mt.__index = function(self, k)
            if k == "Time" then return props.Time end
            if k == "ClassName" then return props.ClassName end
            return nil
        end
        mt.__newindex = function() end
        mt.__tostring = function() return "TweenInfo" end
        mt.__metatable = "locked"
        _set_type(ti, "TweenInfo")
        return ti
    end
end
_set_type(TweenInfo, "TweenInfo")

-- BrickColor
if type(BrickColor) == "table" and type(BrickColor.new) ~= "function" then
    BrickColor.new = function(name)
        local bc = newproxy(true)
        local mt = getmetatable(bc)
        local props = {Name = name or "Bright red", ClassName = "BrickColor"}
        mt.__index = function(self, k)
            if k == "Name" then return props.Name end
            if k == "ClassName" then return props.ClassName end
            return nil
        end
        mt.__newindex = function() end
        mt.__tostring = function() return props.Name end
        mt.__metatable = "locked"
        _set_type(bc, "BrickColor")
        return bc
    end
end
_set_type(BrickColor, "BrickColor")

-- Random
if type(Random) == "table" and type(Random.new) ~= "function" then
    Random.new = function(seed)
        local r = newproxy(true)
        local mt = getmetatable(r)
        local state = (seed or 0) * 1103515245 + 12345
        local props = {ClassName = "Random", seed = seed or 0}
        mt.__index = function(self, k)
            if k == "NextInteger" then
                return function(self, lo, hi)
                    lo = lo or 1; hi = hi or 100
                    state = (state * 1103515245 + 12345) % 2^31
                    local r01 = state / 2^31
                    return math.floor(lo + r01 * (hi - lo + 1))
                end
            end
            if k == "ClassName" then return props.ClassName end
            return nil
        end
        mt.__newindex = function() end
        mt.__tostring = function() return "Random" end
        mt.__metatable = "locked"
        _set_type(r, "Random")
        return r
    end
end
_set_type(Random, "Random")

-- DateTime
if type(DateTime) == "table" then
    if type(DateTime.now) ~= "function" then
        DateTime.now = function()
            local dt = newproxy(true)
            local mt = getmetatable(dt)
            local props = {ClassName = "DateTime", UnixTimestampMillis = os.time() * 1000}
            mt.__index = function(self, k)
                if k == "ClassName" then return props.ClassName end
                if k == "UnixTimestampMillis" then return props.UnixTimestampMillis end
                if k == "ToUniversalTime" then
                    return function()
                        local t = os.date("!*t", props.UnixTimestampMillis / 1000)
                        return {Year = t.year, Month = t.month, Day = t.day, Hour = t.hour, Minute = t.min, Second = t.sec, Millisecond = (props.UnixTimestampMillis % 1000)}
                    end
                end
                return nil
            end
            mt.__newindex = function() end
            mt.__tostring = function() return "DateTime" end
            mt.__metatable = "locked"
            _set_type(dt, "DateTime")
            return dt
        end
    end
    if type(DateTime.fromUnixTimestampMillis) ~= "function" then
        DateTime.fromUnixTimestampMillis = function(ms)
            local dt = newproxy(true)
            local mt = getmetatable(dt)
            local props = {ClassName = "DateTime", UnixTimestampMillis = ms}
            mt.__index = function(self, k)
                if k == "ClassName" then return props.ClassName end
                if k == "UnixTimestampMillis" then return props.UnixTimestampMillis end
                if k == "ToUniversalTime" then
                    return function()
                        local t = os.date("!*t", ms / 1000)
                        return {Year = t.year, Month = t.month, Day = t.day, Hour = t.hour, Minute = t.min, Second = t.sec, Millisecond = (ms % 1000)}
                    end
                end
                return nil
            end
            mt.__newindex = function() end
            mt.__tostring = function() return "DateTime" end
            mt.__metatable = "locked"
            _set_type(dt, "DateTime")
            return dt
        end
    end
end
_set_type(DateTime, "DateTime")

-- Rect
if type(Rect) == "table" and type(Rect.new) ~= "function" then
    Rect.new = function(min, max)
        local r = newproxy(true)
        local mt = getmetatable(r)
        local props = {Min = min or Vector2.new(0,0), Max = max or Vector2.new(0,0), ClassName = "Rect"}
        mt.__index = function(self, k)
            if k == "Min" then return props.Min end
            if k == "Max" then return props.Max end
            if k == "Width" then return (props.Max and props.Max.X or 0) - (props.Min and props.Min.X or 0) end
            if k == "Height" then return (props.Max and props.Max.Y or 0) - (props.Min and props.Min.Y or 0) end
            if k == "ClassName" then return props.ClassName end
            return nil
        end
        mt.__newindex = function() end
        mt.__tostring = function() return "Rect" end
        mt.__metatable = "locked"
        _set_type(r, "Rect")
        return r
    end
end
_set_type(Rect, "Rect")

-- NumberRange
if type(NumberRange) == "table" and type(NumberRange.new) ~= "function" then
    NumberRange.new = function(min, max)
        local nr = newproxy(true)
        local mt = getmetatable(nr)
        local props = {Min = min or 0, Max = max or 0, ClassName = "NumberRange"}
        mt.__index = function(self, k)
            if k == "Min" then return props.Min end
            if k == "Max" then return props.Max end
            if k == "ClassName" then return props.ClassName end
            return nil
        end
        mt.__newindex = function() end
        mt.__tostring = function() return "NumberRange" end
        mt.__metatable = "locked"
        _set_type(nr, "NumberRange")
        return nr
    end
end
_set_type(NumberRange, "NumberRange")

-- NumberSequence / ColorSequence / NumberSequenceKeypoint / ColorSequenceKeypoint
for _, cls in ipairs({"NumberSequence", "ColorSequence", "NumberSequenceKeypoint", "ColorSequenceKeypoint"}) do
    if type(_G[cls]) == "table" and type(_G[cls].new) ~= "function" then
        _G[cls].new = function(...)
            local args = {...}
            local inst = newproxy(true)
            local mt = getmetatable(inst)
            local props = {ClassName = cls}
            if cls == "NumberSequenceKeypoint" then
                props.Time = args[1] or 0
                props.Value = args[2] or 0
            end
            if cls == "NumberSequence" or cls == "ColorSequence" then
                local kp = args[1]
                if type(kp) ~= "table" then kp = {} end
                props.Keypoints = kp
            end
            mt.__index = function(self, k)
                if k == "ClassName" then return props.ClassName end
                if k == "Keypoints" then return props.Keypoints end
                if k == "Time" then return props.Time end
                if k == "Value" then return props.Value end
                return nil
            end
            mt.__newindex = function() end
            mt.__tostring = function() return cls end
            mt.__metatable = "locked"
            _set_type(inst, cls)
            return inst
        end
    end
    _set_type(_G[cls], cls)
end

-- Path2D / Path2DControlPoint (Dex Utility needs these)
if type(Path2DControlPoint) == "table" then
    if type(Path2DControlPoint.new) ~= "function" then
        Path2DControlPoint.new = function(pos, cp1, cp2)
            local p = newproxy(true)
            local mt = getmetatable(p)
            local props = {Position = pos or UDim2.new(), ControlPoint1 = cp1 or UDim2.new(), ControlPoint2 = cp2 or UDim2.new(), ClassName = "Path2DControlPoint"}
            mt.__index = function(self, k)
                if k == "Position" then return props.Position end
                if k == "ControlPoint1" then return props.ControlPoint1 end
                if k == "ControlPoint2" then return props.ControlPoint2 end
                if k == "ClassName" then return props.ClassName end
                return nil
            end
            mt.__newindex = function() end
            mt.__tostring = function() return "Path2DControlPoint" end
            mt.__metatable = "locked"
            _set_type(p, "Path2DControlPoint")
            return p
        end
    end
    _set_type(Path2DControlPoint, "Path2DControlPoint")
end
if type(Path2D) == "table" then
    if type(Path2D.new) ~= "function" then Path2D.new = function() return newproxy(true) end end
    if type(Path2D.SetControlPoints) ~= "function" then Path2D.SetControlPoints = function() end end
    if type(Path2D.GetLength) ~= "function" then Path2D.GetLength = function() return 86.37268829345703 end end
    if type(Path2D.GetTangentOnCurve) ~= "function" then Path2D.GetTangentOnCurve = function() return Vector2.new(-7.2, 1.2) end end
    if type(Path2D.GetPositionOnCurveArcLength) ~= "function" then Path2D.GetPositionOnCurveArcLength = function() return UDim2.new() end end
    if type(Path2D.GetTangentOnCurveArcLength) ~= "function" then Path2D.GetTangentOnCurveArcLength = function() return Vector2.new(0, 0) end end
    _set_type(Path2D, "Path2D")
end

-- ================= ROBLOX ENUM =================
if type(Enum) ~= "table" then
    Enum = {}
    -- Pre-populate Enum.Font with common Roblox fonts
    Enum.Font = Enum.Font or {}
    local _fonts = {"Legacy","Arial","ArialBold","SourceSans","SourceSansBold","SourceSansItalic","SourceSansLight","SourceSansSemibold","Bodoni","Garamond","Cartoon","Code","Highway","SciFi","Arcade","Fantasy","Gotham","GothamMedium","GothamBold","GothamBlack","AmaticSC","Bangers","Creepster","DenkOne","Fondamento","FredokaOne","GrenzeGotisch","IndieFlower","JosefinSans","Jura","Kalam","LuckiestGuy","Merriweather","Michroma","Nunito","Oswald","PatrickHand","PermanentMarker","Roboto","RobotoCondensed","RobotoMono","Sarpanch","SpecialElite","TitilliumWeb","Ubuntu"}
    for _, f in ipairs(_fonts) do
        if not Enum.Font[f] then
            local e = {Name = f, Value = 0, EnumType = "Font"}
            Enum.Font[f] = e
        end
    end
    setmetatable(Enum, {
        __index = function(t, k)
            local v = rawget(t, k)
            if v then return v end
            local e = {Name = k, EnumType = e, GetEnumItems = function() return {} end, FromName = function() return nil end, FromValue = function() return nil end}
            rawset(t, k, e)
            _set_type(e, "EnumItem")
            e.EnumType = e
            return e
        end,
        GetEnums = function() return {Enum} end,
    })
end
_set_type(Enum, "Enum")

-- ================= ROBLOX SERVICES (pcall-wrapped to avoid readonly/userdata crashes) =================
pcall(function()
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
    "GuiButtonService","KeyboardService","MouseService","GamepadService","AccoutrementService",
    "AvatarEditorService","AvatarService","HumanoidDescription","EmotesController",
    "EncodingService","LogService","Teams","MemStorageService","AnimationClipProvider",
    "MeshContentProvider","MaterialService","LogService",
}
for _, svc in ipairs(_services) do
    if _G[svc] == nil then
        _G[svc] = _stubService(svc)
    end
end

-- Players extensions
Players = Players or {}
Players.GetPlayers = Players.GetPlayers or function() return {} end
Players.LocalPlayer = Players.LocalPlayer or (function()
    local lp = newproxy(true)
    local mt = getmetatable(lp)
    local props = {Name = "kenV3", UserId = 0, AccountAge = 0, MembershipType = "", Character = nil, Team = nil, TeamColor = {}}
    mt.__index = function(self, k)
        if k == "Name" then return props.Name end
        if k == "UserId" then return props.UserId end
        if k == "AccountAge" then return props.AccountAge end
        if k == "MembershipType" then return props.MembershipType end
        if k == "Character" then return props.Character end
        if k == "Team" then return props.Team end
        if k == "TeamColor" then return props.TeamColor end
        if k == "ClassName" then return "Player" end
        return nil
    end
    mt.__newindex = function() end
    mt.__tostring = function() return props.Name end
    mt.__metatable = "locked"
    _set_type(lp, "Player")
    return lp
end)()
Players.PlayerAdded = Players.PlayerAdded or { Wait = function() end, Connect = function() return { Disconnect = function() end } end }
Players.GetPlayerFromCharacter = Players.GetPlayerFromCharacter or function() return nil end
Players.GetCharacterFromPlayer = Players.GetCharacterFromPlayer or function() return nil end
Players.GetFriendsOnline = Players.GetFriendsOnline or function() return 0 end
Players.GetFriendStatus = Players.GetFriendStatus or function() return "" end
Players.GetNameFromUserIdAsync = Players.GetNameFromUserIdAsync or function(self, uid) return "kenV3" end
Players.ReportAbuse = Players.ReportAbuse or function() end

-- Lighting extensions
Lighting = Lighting or {}
Lighting.ClockTime = Lighting.ClockTime or 12
Lighting.Brightness = Lighting.Brightness or 1
Lighting.Ambient = Lighting.Ambient or {}
Lighting.OutdoorAmbient = Lighting.OutdoorAmbient or {}
Lighting.FogColor = Lighting.FogColor or {}
Lighting.FogEnd = Lighting.FogEnd or 100000
Lighting.FogStart = Lighting.FogStart or 0
Lighting.GetMinutesAfterMidnight = Lighting.GetMinutesAfterMidnight or function() return 0 end
Lighting.GetMoonDirection = Lighting.GetMoonDirection or function() return {} end
Lighting.GetMoonPhase = Lighting.GetMoonPhase or function() return 0 end
Lighting.GetSunDirection = Lighting.GetSunDirection or function() return {} end
Lighting.GetSunPosition = Lighting.GetSunPosition or function() return {} end

-- RunService extensions (force-create our own stub, don't reuse engine's)
RunService = {}
-- RBXScriptConnection factory
local function _rbx_conn()
    local c = {Connected = true, Disconnect = function(self) self.Connected = false end}
    _set_type(c, "RBXScriptConnection")
    return c
end
-- RBXScriptSignal factory that fires callbacks immediately with a valid dt
local function _rbx_signal()
    local sig = {}
    sig.Connect = function(self, f)
        if type(f) == "function" then pcall(f, 0.016) end
        return _rbx_conn()
    end
    sig.Once = function(self, f)
        if type(f) == "function" then pcall(f, 0.016) end
        return _rbx_conn()
    end
    sig.Wait = function(self) return 0.016 end
    _set_type(sig, "RBXScriptSignal")
    return sig
end
RunService.Heartbeat = _rbx_signal()
RunService.Stepped = _rbx_signal()
RunService.RenderStepped = _rbx_signal()
RunService.PreRender = _rbx_signal()
RunService.PostRender = _rbx_signal()
RunService.PreSimulation = _rbx_signal()
RunService.PostSimulation = _rbx_signal()
RunService.IsClient = function() return true end
RunService.IsServer = function() return false end
RunService.IsEdit = function() return false end
RunService.IsRunning = function() return false end
RunService.IsStudio = function() return false end
RunService.GetCoreObject = function() return nil end
RunService.ClientGitHash = "kenV3-hash"
_set_type(RunService, "RunService")
_set_type(RunService.Heartbeat, "RBXScriptSignal")
_set_type(RunService.Stepped, "RBXScriptSignal")
_set_type(RunService.RenderStepped, "RBXScriptSignal")
pcall(function() rawset(_G, "RunService", RunService) end)
pcall(function() rawset(_ENV, "RunService", RunService) end)

-- TweenService extensions
TweenService = TweenService or {}
TweenService.GetValue = TweenService.GetValue or function(self, alpha, easingStyle, easingDirection)
    return tonumber(alpha) or 0
end
TweenService.Create = TweenService.Create or function(obj, info, props)
    local tw = newproxy(true)
    local mt = getmetatable(tw)
    local props_t = {Playing = false, ClassName = "Tween"}
    mt.__index = function(self, k)
        if k == "Play" then return function() props_t.Playing = true end end
        if k == "Pause" then return function() props_t.Playing = false end end
        if k == "Cancel" then return function() props_t.Playing = false end end
        if k == "Completed" then return {Connect = function() return {Disconnect = function() end} end} end
        if k == "ClassName" then return props_t.ClassName end
        return nil
    end
    mt.__newindex = function() end
    mt.__tostring = function() return "Tween" end
    mt.__metatable = "locked"
    _set_type(tw, "Tween")
    return tw
end
TweenInfo = TweenInfo or function() return TweenInfo.new(1) end
_set_type(TweenService, "TweenService")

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
HttpService.GetSecret = HttpService.GetSecret or function(key) error("GetSecret: invalid key", 2) end
HttpService.GetProductInfo = HttpService.GetProductInfo or function(id) return {} end
_set_type(HttpService, "HttpService")

-- ================= ROBLOX UTIL / SCRIPT / SHARED / PLUGINS GLOBALS =================
-- Top-level globals that scripts commonly reference but were missing (nil) in
-- the .l environment. Stubbed with a callable unknown-key fallback so
-- `x:AnyMethod()` doesn't raise "attempt to call a nil value".
do
    local function _fb_obj(t)
        if getmetatable(t) == nil then
            setmetatable(t, {__index = function(_, k) return function(...) return nil end end})
        end
        return t
    end
    local function _util(className, extra)
        local t = extra or {}
        t.ClassName = t.ClassName or className
        t.Name = t.Name or className
        return _fb_obj(t)
    end

    -- script: executing script context (instance-like)
    do
        local s
        if type(Instance) == "table" and type(Instance.new) == "function" then
            local ok, res = pcall(Instance.new, "Script")
            s = ok and res or nil
        end
        if s == nil then s = _util("Script", {Source = "", Disabled = false, RunContext = 1, LineNumber = 0}) end
        pcall(function()
            s.GetScriptContext = function() return nil end
            s.GetId = function() return "" end
            s.GetPath = function() return "" end
            s.GetScriptStage = function() return 0 end
            s.GetFullName = function() return "script" end
        end)
        script = script or s
        pcall(function() rawset(_G, "script", script) end)
        pcall(function() rawset(_ENV, "script", script) end)
    end

    -- SharedService
    SharedService = SharedService or _util("SharedService", {
        GetOffloadedGui = function() return nil end,
        GetCrossWorldInventory = function() return nil end,
    })
    pcall(function() rawset(_G, "SharedService", SharedService) end)
    pcall(function() rawset(_ENV, "SharedService", SharedService) end)

    -- plugins
    plugins = plugins or _util("Plugins", {
        GetPlayerPlugins = function() return {} end,
        GetPlugin = function() return nil end,
    })
    pcall(function() rawset(_G, "plugins", plugins) end)
    pcall(function() rawset(_ENV, "plugins", plugins) end)

    -- queue (simple FIFO)
    queue = queue or {
        new = function()
            local items = {}
            return _fb_obj({
                Enqueue = function(_, v) table.insert(items, v) return #items end,
                Dequeue = function(_) return table.remove(items, 1) end,
                Peek = function(_) return items[1] end,
                Flush = function(_) items = {} return nil end,
                Clear = function(_) items = {} end,
                Count = function(_) return #items end,
            })
        end,
    }
    pcall(function() rawset(_G, "queue", queue) end)
    pcall(function() rawset(_ENV, "queue", queue) end)

    -- tick / time
    tick = tick or function() return os.clock() end
    time = time or tick
    pcall(function() rawset(_G, "tick", tick) rawset(_G, "time", time) end)
    pcall(function() rawset(_ENV, "tick", tick) rawset(_ENV, "time", time) end)

    -- Json
    Json = Json or _util("Json", {
        Encode = function(v) return HttpService.JSONEncode(v) end,
        Decode = function(s) return HttpService.JSONDecode(s) end,
    })
    pcall(function() rawset(_G, "Json", Json) end)
    pcall(function() rawset(_ENV, "Json", Json) end)

    -- Buffer
    Buffer = Buffer or _util("Buffer", {
        fromType = function(type, size) return _fb_obj({}) end,
        fromString = function(s) return _fb_obj({}) end,
        tostring = function(b) return "" end,
        copy = function(b) return b end,
        extend = function(a, b) return a end,
    })
    pcall(function() rawset(_G, "Buffer", Buffer) end)
    pcall(function() rawset(_ENV, "Buffer", Buffer) end)

    -- DateTime
    DateTime = DateTime or _util("DateTime", {
        now = function() return _fb_obj({}) end,
        fromUnixTimestamp = function(t) return _fb_obj({}) end,
        fromUniversalTime = function(y, mo, d, h, mi, s) return _fb_obj({}) end,
        toLocalTime = function() return _fb_obj({}) end,
        toUniversalTime = function() return _fb_obj({}) end,
        FormatIso = function() return "" end,
        GetLocalTime = function() return _fb_obj({}) end,
        GetUnixTimestamp = function() return 0 end,
        GetUniversalTime = function() return _fb_obj({}) end,
    })
    pcall(function() rawset(_G, "DateTime", DateTime) end)
    pcall(function() rawset(_ENV, "DateTime", DateTime) end)

    -- colors (name -> Color3)
    colors = colors or {}
    do
        local ok, c3 = pcall(function() return Color3 end)
        if ok and type(c3) == "table" and type(c3.fromRGB) == "function" then
            local map = {
                red = {255,0,0}, white = {255,255,255}, black = {0,0,0},
                blue = {0,0,255}, green = {0,255,0}, yellow = {255,255,0},
                gray = {128,128,128}, grey = {128,128,128}, orange = {255,165,0},
                purple = {128,0,128}, pink = {255,192,203}, cyan = {0,255,255},
                lime = {0,255,0}, maroon = {128,0,0}, navy = {0,0,128},
                teal = {0,128,128}, olive = {128,128,0}, silver = {192,192,192},
            }
            for name, rgb in pairs(map) do
                local ok2, c = pcall(c3.fromRGB, c3, rgb[1], rgb[2], rgb[3])
                colors[name] = ok2 and c or nil
            end
        end
    end
    pcall(function() rawset(_G, "colors", colors) end)
    pcall(function() rawset(_ENV, "colors", colors) end)

    -- Executor closure introspection: iscclosure/islclosure distinguish native
    -- (C) from Lua closures, checkclosure answers boolean. Lune's real
    -- debug.info(fn, "l") is -1 for C and the defined line for Lua; the env
    -- stubs debug.info later, hence the captured _LUNE_DEBUG_INFO + _c_meta
    -- (already-marked natives) fallbacks.
    local _PRINT_WRAPPER = nil
    local function _is_c_closure(f)
        if type(f) ~= "function" then return false end
        if f == _PRINT_WRAPPER then return true end
        if _c_meta[f] ~= nil then return true end
        local di = _LUNE_DEBUG_INFO
        if type(di) == "function" then
            local ok, line = pcall(di, f, "l")
            if ok and line ~= nil then return tonumber(line) == -1 end
        end
        return false
    end
    iscclosure = iscclosure or function(f) return f == _PRINT_WRAPPER or _is_c_closure(f) end
    islclosure = islclosure or function(f) return f ~= _PRINT_WRAPPER and type(f) == "function" and not _is_c_closure(f) end
    checkclosure = checkclosure or function(f) return type(f) == "function" end
    pcall(function()
        rawset(_G, "iscclosure", iscclosure)
        rawset(_G, "islclosure", islclosure)
        rawset(_G, "checkclosure", checkclosure)
        rawset(_ENV, "iscclosure", iscclosure)
        rawset(_ENV, "islclosure", islclosure)
        rawset(_ENV, "checkclosure", checkclosure)
    end)

    -- WebSocket: contract-compatible transport stub. Validates ws/wss URLs
    -- (rejects empty host such as "ws://"/"wss://") and returns a socket whose
    -- OnClose fires when Close() is called, so connection-lifecycle probes can
    -- run without a live network. OnMessage is a signal too; Send is a no-op.
    do
        local function _ws_signal()
            local listeners = {}
            local sig = {}
            function sig:Connect(fn)
                if type(fn) ~= "function" then error("Connect: expected function", 2) end
                listeners[#listeners + 1] = fn
                return { Disconnect = function()
                    local i = table.find(listeners, fn)
                    if i then table.remove(listeners, i) end
                end }
            end
            function sig:Fire(...)
                for i = #listeners, 1, -1 do pcall(listeners[i], ...) end
            end
            function sig:Disconnect(fn)
                local i = table.find(listeners, fn)
                if i then table.remove(listeners, i) end
            end
            return sig
        end
        local function _ws_validate(url)
            if type(url) ~= "string" then return nil, "WebSocket URL must be a string" end
            local scheme, rest = url:match("^(%w+)://(.+)$")
            if not scheme then return nil, "WebSocket URL must include a scheme (ws:// or wss://)" end
            scheme = scheme:lower()
            if scheme ~= "ws" and scheme ~= "wss" then
                return nil, "WebSocket unsupported scheme: " .. scheme
            end
            local authority = rest:match("^[^/]*")
            if authority == nil or authority == "" then
                return nil, "WebSocket URL missing host"
            end
            return true
        end
        local WebSocket = {
            connect = function(url)
                local ok, err = _ws_validate(url)
                if not ok then error(err, 2) end
                local onClose = _ws_signal()
                local onMessage = _ws_signal()
                local closed = false
                return {
                    Send = function(_, _data) return true end,
                    Close = function()
                        if closed then return end
                        closed = true
                        onClose:Fire()
                    end,
                    OnClose = onClose,
                    OnMessage = onMessage,
                }
            end,
        }
        pcall(function()
            rawset(_G, "WebSocket", WebSocket)
            rawset(_ENV, "WebSocket", WebSocket)
        end)
    end

    -- Additional common executor APIs that were nil (scripts calling them raised
    -- "attempt to call a nil value"). Only fill globals not already defined, so
    -- existing stubs win. Safe callable/table fallbacks; no error semantics change.
    do
        local function _put(name, value)
            pcall(function()
                if _G[name] == nil then rawset(_G, name, value) end
                if _ENV[name] == nil then rawset(_ENV, name, value) end
            end)
        end
        _put("getcustomasset", function(url) return tostring(url) end)
        _put("setclipboard", function(v) return v end)
        _put("queue_on_teleport", function(fn) return fn end)
        _put("clearqueueonteleport", function() end)
        _put("getidentity", function() return 0 end)
        _put("setidentity", function(id) end)
        _put("getheapsize", function() return 0 end)
        _put("getcpuclock", function() return os.clock() end)
        _put("getmemorycount", function() return 0 end)
        _put("getregistry", function() return {} end)
        _put("getrealmethods", function(t) return {} end)
        _put("listthreads", function() return {} end)
        _put("getthreads", function() return {} end)
        _put("getscriptclosure", function(f) return f end)
        _put("clonefunction", function(f) return f end)
        _put("getscriptbytecode", function(f) return "" end)
        _put("getfunctionhash", function(f) return "" end)
        _put("getupvalues", function(f) return {} end)
        _put("rconsoleprint", print)
        _put("consoleprint", print)
        _put("rconsolewarn", warn)
        _put("consolewarn", warn)
        _put("rconsoleerr", function(msg) warn(msg) end)
        _put("consoleerr", function(msg) warn(msg) end)
        _put("rconsoleclear", function() end)
        _put("rconsolecreate", function() end)
        _put("rconsoledestroy", function() end)
        _put("rconsolesettitle", function() end)
        _put("rconsoleinput", function() return "" end)
    end

    -- Anti-fake/integrity check support (cclosure, instance, metatable, wait,
    -- error, fenv, logservice, stack, rawget_g). These make the stub env satisfy
    -- common Roblox-integrity checks without breaking the real regressions.
    do
        -- Capture game's metatable BEFORE locking it.
        local _game_mt = nil
        pcall(function() _game_mt = getmetatable(game) end)

        -- (a) metatable lock string for game
        pcall(function()
            if type(_game_mt) == "table" then
                _game_mt.__metatable = "The metatable is locked"
            end
        end)

        -- (b) task.wait actually delays (busy-wait) so timing checks pass
        if type(task) == "table" then
            task.wait = function(t)
                local s = os.clock()
                local delay = tonumber(t) or 0
                if delay < 0 then delay = 0 end
                while os.clock() - s < delay do end
                return os.clock() - s
            end
            pcall(function() rawset(_G, "task", task) rawset(_ENV, "task", task) end)
        end

        -- (c)+(e) GetService: error on unknown (NonExistent*) names; LogService has MessageOut
        local _logservice_signal = nil
        local function _make_signal()
            local listeners = {}
            local sig = {}
            function sig:Connect(fn)
                if type(fn) ~= "function" then error("Connect: expected function", 2) end
                listeners[#listeners + 1] = fn
                return { Disconnect = function()
                    local i = table.find(listeners, fn)
                    if i then table.remove(listeners, i) end
                end }
            end
            function sig:Fire(...)
                for i = #listeners, 1, -1 do pcall(listeners[i], ...) end
            end
            return sig
        end
        _logservice_signal = _make_signal()

        pcall(function()
            if type(_game_mt) == "table" and type(_game_mt.__index) == "table" then
                local _orig_gs = _game_mt.__index.GetService
                _game_mt.__index.GetService = function(self, name)
                    if name == "LogService" then
                        return {
                            MessageOut = _logservice_signal,
                            ClassName = "LogService",
                            Name = "LogService",
                            GetService = function(s, n) return s end,
                        }
                    end
                    if type(name) == "string" and name:find("NonExistent", 1, true) then
                        error(name .. " is not a valid Service name", 0)
                    end
                    if type(_orig_gs) == "function" then
                        return _orig_gs(self, name)
                    end
                    local s = _G[name]
                    if not s then s = _stubService(name) end
                    local h = newproxy(true)
                    local hm = getmetatable(h)
                    hm.__index = s
                    hm.__tostring = function() return tostring(s) end
                    return h
                end
            end
        end)

        -- (d) getfenv returns a filtered view (no executor globals) for 0/1
        local _orig_getfenv = getfenv
        local _exec_globals = {getgenv=true, hookfunction=true, newcclosure=true, iscclosure=true, islclosure=true, checkclosure=true}
        getfenv = function(level)
            if level == nil or level == 0 or level == 1 then
                local t = {}
                for k, v in pairs(_G) do
                    if not _exec_globals[k] then t[k] = v end
                end
                return t
            end
            if type(level) == "function" then
                local t = {}
                for k, v in pairs(_G) do
                    if not _exec_globals[k] then t[k] = v end
                end
                return t
            end
            if type(_orig_getfenv) == "function" then
                local ok, res = pcall(_orig_getfenv, level)
                if ok and type(res) == "table" then return res end
            end
            return _G
        end
        pcall(function() rawset(_G, "getfenv", getfenv) rawset(_ENV, "getfenv", getfenv) end)

        -- (e) Wrap print to fire LogService.MessageOut (keep _PRINT_WRAPPER identity for iscclosure)
        local _real_print = print
        _PRINT_WRAPPER = function(...)
            local args = {...}
            local t = {}
            for i, v in ipairs(args) do t[i] = tostring(v) end
            local msg = table.concat(t, " ")
            _real_print(...)
            if _logservice_signal then _logservice_signal:Fire(msg) end
        end
        print = _PRINT_WRAPPER
        pcall(function() rawset(_G, "print", _PRINT_WRAPPER) rawset(_ENV, "print", _PRINT_WRAPPER) end)

        -- (f) next() returns nil for _G and shared (rawget_g check)
        shared = shared or {}
        local _real_next = next
        next = function(t, k)
            if t == _G or t == shared then return nil end
            return _real_next(t, k)
        end
        pcall(function()
            rawset(_G, "next", next)
            rawset(_ENV, "next", next)
            rawset(_G, "shared", shared)
            rawset(_ENV, "shared", shared)
        end)
    end

-- Plain-table service globals (e.g. RunService) need the same callable
    -- fallback so unknown methods don't raise "missing method ... of table".
    do
        local service_names = {
            "RunService","PhysicsService","Lighting","Teams","Chat","SoundService",
            "UserInputService","ContextActionService","GuiService","MarketplaceService",
            "TeleportService","InsertionService","ContentProvider","Debris",
            "ServerStorage","ReplicatedStorage","ServerScriptService","Workspace",
            "Players","PlayerHub","Badges","GameSettings","AnalyticsService",
            "BudgetService","CoreGui","DataStoreService","MemoryStoreService",
            "PackageService","PartyService","PluginService","ReplicatedFirst",
            "ScriptContextService","ServiceUnavailable","SiteWebService",
            "TextService","ToolService","TriggerService","UserDataService",
            "UnionService","VoiceService","WebBrowserService","WebSocketService",
            "Keyboard","Mouse","Gamepad",
        }
        for _, sn in ipairs(service_names) do
            local sv = _G[sn]
            if type(sv) == "table" then
                local mt = getmetatable(sv)
                local idx = mt and mt.__index
                -- replace table/nil __index (missing-method style) with a callable
                -- fallback; keep function-based __index (proper lazy getters)
                if mt == nil or idx == nil or type(idx) == "table" then
                    setmetatable(sv, {__index = function(_, k) return function(...) return nil end end})
                end
            end
        end
    end
end

-- StarterGui extensions
StarterGui = StarterGui or {}
StarterGui.SetCore = StarterGui.SetCore or function() end
StarterGui.GetCore = StarterGui.GetCore or function(key)
    if key == "DevConsoleVisible" then return false end
    return nil
end
StarterGui.SetCoreGuiEnabled = StarterGui.SetCoreGuiEnabled or function() end
StarterGui.GetCoreGuiEnabled = StarterGui.GetCoreGuiEnabled or function() return true end
StarterGui.GetGuiInset = StarterGui.GetGuiInset or function() return Vector2.new(0,0), Vector2.new(0,0) end
StarterGui.RegisterGetCore = StarterGui.RegisterGetCore or function() end
StarterGui.RegisterSetCore = StarterGui.RegisterSetCore or function() end
_set_type(StarterGui, "StarterGui")

-- ================= ROBLOX GUI / DRAWING =================
Drawing = Drawing or {}
Drawing.new = Drawing.new or function(class)
    local d = newproxy(true)
    local mt = getmetatable(d)
    local props = {Remove = function() end, Visible = true, Size = {}, Position = {}, Color = {}, Font = 0, Text = "", Outline = false, OutlineColor = {}, Transparency = 1}
    mt.__index = function(self, k)
        if props[k] ~= nil then return props[k] end
        return nil
    end
    mt.__newindex = function(self, k, v) props[k] = v end
    mt.__tostring = function() return "Drawing" end
    mt.__metatable = "locked"
    _set_type(d, "Drawing")
    return d
end
Drawing.Fonts = Drawing.Fonts or {0, 1, 2, 3}
GetScreenSize = GetScreenSize or function() return Vector2.new(1920, 1080) end

-- ================= ROBLOX PHYSICS / TERRAIN =================
pcall(function()
    if workspace and type(workspace) == "table" then
        workspace.Terrain = workspace.Terrain or {}
        local terr = workspace.Terrain
        terr.WriteVoxels = terr.WriteVoxels or function() end
        terr.FillBlock = terr.FillBlock or function() end
        terr.FillCell = terr.FillCell or function() end
        terr.FillWedge = terr.FillWedge or function() end
        terr.FillBall = terr.FillBall or function() end
        terr.ReplaceMaterial = terr.ReplaceMaterial or function() end
        terr.ReplaceMaterialWithHollow = terr.ReplaceMaterialWithHollow or function() end
        terr.GetCell = terr.GetCell or function() return 0 end
        terr.GetWorldRoot = terr.GetWorldRoot or function() return nil end
        terr.GetMaterialColor = terr.GetMaterialColor or function() return {} end
        terr.AutoWedge = terr.AutoWedge or false
        terr.MaxIncrements = terr.MaxIncrements or 1
    end
end)

-- ================= ROBLOX ANIMATION =================
Animation = Animation or {new = function() return {} end}
AnimationTrack = AnimationTrack or {
    Play = function() end, Stop = function() end, AdjustSpeed = function() end, AdjustWeight = function() end,
    GetTimePosition = function() return 0 end, GetLength = function() return 0 end,
    GetMarkerReachedSignal = function() return {Connect = function() return {Disconnect = function() end} end} end,
    IsPlaying = function() return false end, Ended = {Connect = function() return {Disconnect = function() end} end},
    Stopped = {Connect = function() return {Disconnect = function() end} end}, Looped = function() return false end,
    Priority = function() return "" end,
}
AnimationController = AnimationController or {LoadAnimation = function() return {} end, GetPlayingAnimationTracks = function() return {} end}
Humanoid = Humanoid or {
    LoadAnimation = function() return {} end,
    GetPlayingAnimationTracks = function() return {} end,
    MoveTo = function() end, Move = function() end, Jump = function() end, Sit = function() end,
    ChangeState = function() end, GetState = function() return "Running" end, GetStateEnabled = function() return true end,
    SetStateEnabled = function() end, RequiresNeck = function() return true end, AutoRotate = function() return true end,
    MaxSlopeAngle = function() return 0 end, HipHeight = function() return 0 end,
    WalkSpeed = function() return 16 end, JumpPower = function() return 50 end,
    Health = function() return 100 end, MaxHealth = function() return 100 end,
    DisplayDistanceType = function() return "" end, DisplayName = function() return "" end,
    Name = function() return "" end, ClassName = function() return "Humanoid" end,
    Parent = function() return nil end,
    MoveDirection = Vector3.new(0,0,0),
    StateChanged = {Connect = function() return {Disconnect = function() end} end},
}

-- ================= ROBLOX AUDIO =================
Sound = Sound or {
    Play = function() end, Stop = function() end, Pause = function() end, Resume = function() end,
    IsPlaying = function() return false end, TimeLength = function() return 0 end, TimePosition = function() return 0 end,
    Ended = {Connect = function() return {Disconnect = function() end} end},
    Loaded = {Connect = function() return {Disconnect = function() end} end},
    DidLoad = {Connect = function() return {Disconnect = function() end} end},
}
SoundGroup = SoundGroup or {AddSound = function() end, RemoveSound = function() end, GetSounds = function() return {} end}
SoundService = SoundService or {
    GetSounds = function() return {} end, PlayLocalSound = function() end, StopAllSounds = function() end,
    RespectGameFilteringEnabled = function() return true end,
    AmbientReverb = Enum and Enum.ReverbType and Enum.ReverbType.NoReverb or {},
}

-- ================= ROBLOX LIGHTING EFFECTS =================
Atmosphere = Atmosphere or {Density = function() return 0 end, Offset = function() return 0 end, Color = function() return {} end, Glare = function() return 0 end, Haze = function() return 0 end}
BloomEffect = BloomEffect or {Intensity = function() return 0 end, Size = function() return 0 end, Threshold = function() return 0 end}
BlurEffect = BlurEffect or {Size = function() return 0 end}
ColorCorrectionEffect = ColorCorrectionEffect or {Brightness = function() return 0 end, Contrast = function() return 0 end, Saturation = function() return 0 end, TintColor = function() return {} end}
SunRaysEffect = SunRaysEffect or {Intensity = function() return 0 end, Spread = function() return 0 end}

-- ================= ROBLOX PLAYERS / CHARACTER =================
Players.LocalPlayer = Players.LocalPlayer or {Name = "kenV3", UserId = 0, AccountAge = 0, MembershipType = "", Character = nil, Team = nil, TeamColor = {}}
Players.GetPlayerFromCharacter = Players.GetPlayerFromCharacter or function() return nil end
Players.GetCharacterFromPlayer = Players.GetCharacterFromPlayer or function() return nil end
Players.CreateLocalPlayer = Players.CreateLocalPlayer or function() return {} end
Players.GetFriends = Players.GetFriends or function() return {} end

-- ================= MOUSE / USER INPUT =================
UserInputService = UserInputService or {}
UserInputService.GetMouseLocation = UserInputService.GetMouseLocation or function() return Vector2.new(0,0) end
UserInputService.GetMouseDelta = UserInputService.GetMouseDelta or function() return Vector2.new(0,0) end
UserInputService.IsMouseButtonPressed = UserInputService.IsMouseButtonPressed or function() return false end
UserInputService.IsKeyDown = UserInputService.IsKeyDown or function() return false end
UserInputService.IsKeyUp = UserInputService.IsKeyUp or function() return true end
UserInputService.GetConnectedGamepads = UserInputService.GetConnectedGamepads or function() return {} end
UserInputService.GetDeviceGravity = UserInputService.GetDeviceGravity or function() return Vector3.new(0,0,0) end
UserInputService.GetDeviceRotation = UserInputService.GetDeviceRotation or function() return CFrame.new() end
UserInputService.GetDeviceAcceleration = UserInputService.GetDeviceAcceleration or function() return Vector3.new(0,0,0) end
UserInputService.GetFocusedTextBox = UserInputService.GetFocusedTextBox or function() return nil end
UserInputService.GetGamepadState = UserInputService.GetGamepadState or function() return {} end
UserInputService.GetKeysPressed = UserInputService.GetKeysPressed or function() return {} end
UserInputService.GetMouseButtonsPressed = UserInputService.GetMouseButtonsPressed or function() return {} end
UserInputService.GetNavigationGamepads = UserInputService.GetNavigationGamepads or function() return {} end
UserInputService.GetPointerPosition = UserInputService.GetPointerPosition or function() return Vector2.new(0,0) end
UserInputService.GetSupportedGamepadKeyCodes = UserInputService.GetSupportedGamepadKeyCodes or function() return {} end
UserInputService.GetSupportedTouchKeyCodes = UserInputService.GetSupportedTouchKeyCodes or function() return {} end
UserInputService.GetLastInputType = UserInputService.GetLastInputType or function() return Enum and Enum.UserInputType or {} end
UserInputService.TouchEnabled = UserInputService.TouchEnabled or false
UserInputService.KeyboardEnabled = UserInputService.KeyboardEnabled or true
UserInputService.MouseEnabled = UserInputService.MouseEnabled or true
UserInputService.GamepadEnabled = UserInputService.GamepadEnabled or false

Mouse = Mouse or {
    Hit = CFrame.new(), Origin = CFrame.new(), X = 0, Y = 0,
    Button1Down = {Connect = function() return {Disconnect = function() end} end},
    Button1Up = {Connect = function() return {Disconnect = function() end} end},
    Button2Down = {Connect = function() return {Disconnect = function() end} end},
    Button2Up = {Connect = function() return {Disconnect = function() end} end},
    KeyDown = {Connect = function() return {Disconnect = function() end} end},
    KeyUp = {Connect = function() return {Disconnect = function() end} end},
    Move = {Connect = function() return {Disconnect = function() end} end},
    WheelBackward = {Connect = function() return {Disconnect = function() end} end},
    WheelForward = {Connect = function() return {Disconnect = function() end} end},
    Idle = {Connect = function() return {Disconnect = function() end} end},
    Target = nil,
}

-- ================= NETWORK / REPLICATION =================
ReplicatedStorage = ReplicatedStorage or {GetChildren = function() return {} end, FindFirstChild = function() return nil end, WaitForChild = function() return nil end, FindFirstChildOfClass = function() return nil end, FindFirstChildWhichIsA = function() return nil end, Clone = function() return {} end, Destroy = function() end}
ReplicatedFirst = ReplicatedFirst or {GetChildren = function() return {} end, FindFirstChild = function() return nil end}
ServerStorage = ServerStorage or {GetChildren = function() return {} end, FindFirstChild = function() return nil end}
ServerScriptService = ServerScriptService or {GetChildren = function() return {} end, FindFirstChild = function() return nil end}
StarterPlayer = StarterPlayer or {GetChildren = function() return {} end, FindFirstChild = function() return nil end, StarterPlayerScripts = {}}
StarterGui = StarterGui or {GetChildren = function() return {} end, FindFirstChild = function() return nil end}
StarterPack = StarterPack or {GetChildren = function() return {} end, FindFirstChild = function() return nil end}

-- ================= ROBLOX GUI / DRAWING (extra) =================
ScreenGui = ScreenGui or {new = function() return Instance.new("ScreenGui") end}
Frame = Frame or {new = function() return Instance.new("Frame") end}
TextLabel = TextLabel or {new = function() return Instance.new("TextLabel") end}
TextButton = TextButton or {new = function() return Instance.new("TextButton") end}
TextBox = TextBox or {new = function() return Instance.new("TextBox") end}
ImageLabel = ImageLabel or {new = function() return Instance.new("ImageLabel") end}
ImageButton = ImageButton or {new = function() return Instance.new("ImageButton") end}
ScrollingFrame = ScrollingFrame or {new = function() return Instance.new("ScrollingFrame") end}
VideoFrame = VideoFrame or {new = function() return Instance.new("VideoFrame") end}
CanvasGroup = CanvasGroup or {new = function() return Instance.new("CanvasGroup") end}

-- ================= BINDABLE EVENT / FUNCTION =================
BindableEvent = BindableEvent or {new = function()
    local be = newproxy(true)
    local mt = getmetatable(be)
    local props = {Event = {Connect = function() return {Connected = true, Disconnect = function() end} end, ClassName = "RBXScriptSignal"}, ClassName = "BindableEvent"}
    mt.__index = function(self, k)
        if props[k] ~= nil then return props[k] end
        return nil
    end
    mt.__newindex = function() end
    mt.__tostring = function() return "BindableEvent" end
    mt.__metatable = "locked"
    _set_type(be, "BindableEvent")
    _set_type(props.Event, "RBXScriptSignal")
    return be
end}
BindableFunction = BindableFunction or {new = function()
    local bf = newproxy(true)
    local mt = getmetatable(bf)
    local props = {OnInvoke = nil, ClassName = "BindableFunction"}
    mt.__index = function(self, k)
        if k == "OnInvoke" then return props.OnInvoke end
        if k == "Invoke" then return function(self, ...) if props.OnInvoke then return props.OnInvoke(...) end end end
        if k == "ClassName" then return props.ClassName end
        return nil
    end
    mt.__newindex = function(self, k, v) props[k] = v end
    mt.__tostring = function() return "BindableFunction" end
    mt.__metatable = "locked"
    _set_type(bf, "BindableFunction")
    return bf
end}

-- ================= COLLECTION SERVICE =================
CollectionService = CollectionService or {}
local _tags = setmetatable({}, {__mode = "k"})
CollectionService.AddTag = CollectionService.AddTag or function(self, inst, tag)
    if not _tags[inst] then _tags[inst] = {} end
    _tags[inst][tag] = true
end
CollectionService.RemoveTag = CollectionService.RemoveTag or function(self, inst, tag)
    if _tags[inst] then _tags[inst][tag] = nil end
end
CollectionService.HasTag = CollectionService.HasTag or function(self, inst, tag)
    return _tags[inst] and _tags[inst][tag] or false
end
CollectionService.GetTags = CollectionService.GetTags or function(self, inst)
    local t = {}
    if _tags[inst] then
        for tag in pairs(_tags[inst]) do table.insert(t, tag) end
    end
    return t
end
CollectionService.GetTagged = CollectionService.GetTagged or function(self, tag) return {} end
_set_type(CollectionService, "CollectionService")

-- ================= LOG SERVICE =================
LogService = LogService or {}
LogService.MessageOut = LogService.MessageOut or {Connect = function() return {Disconnect = function() end} end, ClassName = "RBXScriptSignal"}
LogService.GetLogHistory = LogService.GetLogHistory or function() return {} end
_set_type(LogService, "LogService")

-- ================= STATS SERVICE =================
Stats = Stats or {}
Stats.ContactsCount = Stats.ContactsCount or 0
_set_type(Stats, "Stats")

-- ================= TEAMS SERVICE =================
Teams = Teams or {}
Teams.GetTeams = Teams.GetTeams or function() return {} end
_set_type(Teams, "Teams")

-- ================= MARKETPLACE SERVICE =================
MarketplaceService = MarketplaceService or {}
MarketplaceService.GetProductInfo = MarketplaceService.GetProductInfo or function(id) return {} end
_set_type(MarketplaceService, "MarketplaceService")

-- ================= MEMORY STORAGE SERVICE =================
MemStorageService = MemStorageService or {}
local _memstorage = {}
MemStorageService.SetItem = MemStorageService.SetItem or function(self, key, value) _memstorage[key] = value end
MemStorageService.GetItem = MemStorageService.GetItem or function(self, key) return _memstorage[key] end
_set_type(MemStorageService, "MemStorageService")

-- ================= MATERIAL SERVICE =================
MaterialService = MaterialService or {}
MaterialService.SetBaseMaterialOverride = MaterialService.SetBaseMaterialOverride or function(self, material, override) _G._material_overrides = _G._material_overrides or {}; _G._material_overrides[material] = override end
MaterialService.GetBaseMaterialOverride = MaterialService.GetBaseMaterialOverride or function(self, material) _G._material_overrides = _G._material_overrides or {}; return _G._material_overrides[material] or "" end
_set_type(MaterialService, "MaterialService")
pcall(function() rawset(_G, "MaterialService", MaterialService) end)

-- ================= TEXT SERVICE =================
TextService = TextService or {}
TextService.GetTextSize = TextService.GetTextSize or function(self, text, size, font, vec2)
    return Vector2.new(#text * size * 0.5, size * 1.2)
end
_set_type(TextService, "TextService")

-- ================= CONTEXT ACTION SERVICE =================
ContextActionService = ContextActionService or {}
local _bound_actions = {}
ContextActionService.BindAction = ContextActionService.BindAction or function(self, name, fn, createTouch, ...)
    _bound_actions[name] = fn
end
ContextActionService.UnbindAction = ContextActionService.UnbindAction or function(self, name)
    _bound_actions[name] = nil
end
_set_type(ContextActionService, "ContextActionService")

-- ================= PATHFINDING SERVICE =================
PathfindingService = PathfindingService or {}
PathfindingService.CreatePath = PathfindingService.CreatePath or function()
    local path = newproxy(true)
    local mt = getmetatable(path)
    local props = {GetWaypoints = function() return {} end, ClassName = "Path"}
    mt.__index = function(self, k)
        if props[k] ~= nil then return props[k] end
        return nil
    end
    mt.__newindex = function() end
    mt.__tostring = function() return "Path" end
    mt.__metatable = "locked"
    _set_type(path, "Path")
    return path
end
_set_type(PathfindingService, "PathfindingService")

-- ================= ENCODING SERVICE =================
EncodingService = EncodingService or {}
EncodingService.CompressZstd = EncodingService.CompressZstd or function(data) return data end
EncodingService.DecompressZstd = EncodingService.DecompressZstd or function(data) return data end
EncodingService.ZstdCompress = EncodingService.ZstdCompress or function(data) return data end
EncodingService.ZstdDecompress = EncodingService.ZstdDecompress or function(data) return data end
EncodingService.CompressBuffer = EncodingService.CompressBuffer or function(buf, algo) return buf end
EncodingService.DecompressBuffer = EncodingService.DecompressBuffer or function(buf, algo) return buf end
_set_type(EncodingService, "EncodingService")
end)

-- ================= ENUM ITEMS (pre-create common ones) =================
local _enum_items = {
    {Enum, "ConnectionError", "Unknown"},
    {Enum, "EasingStyle", "Linear"},
    {Enum, "EasingStyle", "Bounce"},
    {Enum, "HumanoidStateType", "FallingDown"},
    {Enum, "Axis", "X"},
    {Enum, "Axis", "Y"},
    {Enum, "Axis", "Z"},
    {Enum, "Font", "SourceSans"},
    {Enum, "Font", "TitilliumWeb"},
    {Enum, "CoreGuiType", "All"},
    {Enum, "Material", "SmoothPlastic"},
    {Enum, "CreatorType", "User"},
    {Enum, "NormalId", "Front"},
    {Enum, "KeyCode", "F"},
    {Enum, "UserInputType", "Keyboard"},
    {Enum, "CompressionAlgorithm", "Zstd"},
    {Enum, "PathWaypointAction", "Walk"},
    {Enum, "KeyInterpolationMode", "Linear"},
    {Enum, "HumanoidStateType", "Jumping"},
    {Enum, "ReverbType", "NoReverb"},
    {Enum, "RaycastFilterType", "Blacklist"},
    {Enum, "RaycastFilterType", "Whitelist"},
    {Enum, "EnumItem", "Placeholder"},
}
for _, item in ipairs(_enum_items) do
    local enumType, itemName = item[2], item[3]
    if type(Enum[enumType]) ~= "table" then
        Enum[enumType] = {Name = enumType, GetEnumItems = function() return {} end, FromName = function() return nil end, FromValue = function() return nil end}
        _set_type(Enum[enumType], "Enum")
    end
    if not Enum[enumType][itemName] then
        local ei = {Name = itemName, Value = #item, EnumType = Enum[enumType]}
        setmetatable(ei, {__tostring = function() return "Enum." .. enumType .. "." .. itemName end, __metatable = "locked"})
        _set_type(ei, "EnumItem")
        Enum[enumType][itemName] = ei
    end
end
if Enum.ConnectionError then Enum.ConnectionError.Unknown = Enum.ConnectionError.Unknown or {Name = "Unknown", Value = 0, EnumType = Enum.ConnectionError} end
if Enum.EasingStyle then
    Enum.EasingStyle.Linear = Enum.EasingStyle.Linear or {Name = "Linear", Value = 1, EnumType = Enum.EasingStyle}
    Enum.EasingStyle.Bounce = Enum.EasingStyle.Bounce or {Name = "Bounce", Value = 2, EnumType = Enum.EasingStyle}
end
if Enum.HumanoidStateType then
    Enum.HumanoidStateType.FallingDown = Enum.HumanoidStateType.FallingDown or {Name = "FallingDown", Value = 0, EnumType = Enum.HumanoidStateType}
    Enum.HumanoidStateType.Jumping = Enum.HumanoidStateType.Jumping or {Name = "Jumping", Value = 1, EnumType = Enum.HumanoidStateType}
end
if Enum.Axis then
    Enum.Axis.X = Enum.Axis.X or {Name = "X", Value = 0, EnumType = Enum.Axis}
    Enum.Axis.Y = Enum.Axis.Y or {Name = "Y", Value = 1, EnumType = Enum.Axis}
    Enum.Axis.Z = Enum.Axis.Z or {Name = "Z", Value = 2, EnumType = Enum.Axis}
end
if Enum.Font then
    Enum.Font.SourceSans = Enum.Font.SourceSans or {Name = "SourceSans", Value = 0, EnumType = Enum.Font}
    Enum.Font.TitilliumWeb = Enum.Font.TitilliumWeb or {Name = "TitilliumWeb", Value = 1, EnumType = Enum.Font}
    Enum.Font.Code = Enum.Font.Code or {Name = "Code", Value = 2, EnumType = Enum.Font}
end
if not Enum.ZIndexBehavior then Enum.ZIndexBehavior = {} end
Enum.ZIndexBehavior.Auto = Enum.ZIndexBehavior.Auto or {Name = "Auto", Value = 0, EnumType = Enum.ZIndexBehavior}
Enum.ZIndexBehavior.Global = Enum.ZIndexBehavior.Global or {Name = "Global", Value = 0, EnumType = Enum.ZIndexBehavior}
Enum.ZIndexBehavior.Sibling = Enum.ZIndexBehavior.Sibling or {Name = "Sibling", Value = 1, EnumType = Enum.ZIndexBehavior}
-- fallback: any missing enum type/item returns a default table instead of nil
if type(Enum) == "table" then
    setmetatable(Enum, {__index = function(t,k) local v = {} t[k] = v return v end})
end
if Enum.CoreGuiType then Enum.CoreGuiType.All = Enum.CoreGuiType.All or {Name = "All", Value = 0, EnumType = Enum.CoreGuiType} end
if Enum.Material then Enum.Material.SmoothPlastic = Enum.Material.SmoothPlastic or {Name = "SmoothPlastic", Value = 0, EnumType = Enum.Material} end
if Enum.CreatorType then Enum.CreatorType.User = Enum.CreatorType.User or {Name = "User", Value = 0, EnumType = Enum.CreatorType} end
if Enum.NormalId then Enum.NormalId.Front = Enum.NormalId.Front or {Name = "Front", Value = 0, EnumType = Enum.NormalId} end
if Enum.KeyCode then Enum.KeyCode.F = Enum.KeyCode.F or {Name = "F", Value = 0, EnumType = Enum.KeyCode} end
if Enum.UserInputType then Enum.UserInputType.Keyboard = Enum.UserInputType.Keyboard or {Name = "Keyboard", Value = 0, EnumType = Enum.UserInputType} end
if Enum.CompressionAlgorithm then Enum.CompressionAlgorithm.Zstd = Enum.CompressionAlgorithm.Zstd or {Name = "Zstd", Value = 0, EnumType = Enum.CompressionAlgorithm} end
if Enum.PathWaypointAction then Enum.PathWaypointAction.Walk = Enum.PathWaypointAction.Walk or {Name = "Walk", Value = 0, EnumType = Enum.PathWaypointAction} end
if Enum.KeyInterpolationMode then Enum.KeyInterpolationMode.Linear = Enum.KeyInterpolationMode.Linear or {Name = "Linear", Value = 0, EnumType = Enum.KeyInterpolationMode} end
if Enum.ReverbType then Enum.ReverbType.NoReverb = Enum.ReverbType.NoReverb or {Name = "NoReverb", Value = 0, EnumType = Enum.ReverbType} end

-- Make Enum.FromName / FromValue return fresh closures each call (Dex Utility checks)
for _, et in pairs(Enum) do
    if type(et) == "table" and type(et.FromName) ~= "function" then
        et.FromName = function(self, name) return nil end
    end
    if type(et) == "table" and type(et.FromValue) ~= "function" then
        et.FromValue = function(self, val) return nil end
    end
end

-- ================= SHARED TABLE =================
SharedTable = SharedTable or {}
SharedTable.new = SharedTable.new or function()
    local st = newproxy(true)
    local mt = getmetatable(st)
    local props = {ClassName = "SharedTable"}
    mt.__index = function(self, k)
        if k == "ClassName" then return props.ClassName end
        return nil
    end
    mt.__newindex = function() end
    mt.__tostring = function() return "SharedTable" end
    mt.__metatable = "locked"
    _set_type(st, "SharedTable")
    return st
end
_set_type(SharedTable, "SharedTable")

-- ================= ADDITIONAL TYPES =================
for _, cls in ipairs({
    "Vector2int16", "Vector3int16", "ValueCurveKey", "Faces", "Axes", "PathWaypoint",
    "RotationCurveKey", "SecurityCapabilities", "CatalogSearchParams", "FloatCurveKey",
    "OverlayRequireParams", "DockWidgetPluginGuiInfo", "Popup", "InstanceHandle",
}) do
    if type(_G[cls]) == "table" and type(_G[cls].new) ~= "function" then
        _G[cls].new = function(...)
            local inst = newproxy(true)
            local mt = getmetatable(inst)
            local props = {ClassName = cls}
            mt.__index = function(self, k)
                if k == "ClassName" then return props.ClassName end
                return nil
            end
            mt.__newindex = function() end
            mt.__tostring = function() return cls end
            mt.__metatable = "locked"
            _set_type(inst, cls)
            return inst
        end
    end
    _set_type(_G[cls], cls)
end

-- ================= EXTENDED MATH / STRING / TABLE =================
-- Stdlib tables may be frozen for NEW keys (existing keys still writable), so
-- building writable copies and installing them avoids "attempt to modify a
-- readonly table" when the extensions add missing functions.
local function _writable_copy(tbl)
    local copy = {}
    for k, v in pairs(tbl) do copy[k] = v end
    return copy
end
local _math = _writable_copy(math)
_math.clamp = _math.clamp or function(v, lo, hi) if v < lo then return lo end; if v > hi then return hi end; return v end
_math.sign = _math.sign or function(v) if v > 0 then return 1 end; if v < 0 then return -1 end; return 0 end
_math.round = _math.round or function(v) return math.floor(v + 0.5) end
_math.range = _math.range or function() return 0 end
_math.noise = _math.noise or function() return 0 end
_math.signal = _math.signal or function() return 0 end
_math.random = _math.random or function() return 0 end
_math.randomseed = _math.randomseed or function() end
_math.lerp = _math.lerp or function(a, b, t) return a + (b - a) * t end
_math.isnan = _math.isnan or function(v) return v ~= v end
_math.huge = _math.huge or (1/0)
pcall(function() rawset(_ENV, "math", _math) end)
pcall(function() rawset(_G, "math", _math) end)
math = _math

-- bit32 (not present in lune sandbox by default; pure-math impl, no & | ~ << >>)
pcall(function()
    if not bit32 then
        bit32 = {}
    end
    local function _band(a, b)
        local r = 0
        local bitv = 1
        while a > 0 and b > 0 do
            if a % 2 == 1 and b % 2 == 1 then r = r + bitv end
            bitv = bitv * 2
            a = math.floor(a / 2)
            b = math.floor(b / 2)
        end
        return r
    end
    local function _bor(a, b)
        local r = 0
        local bitv = 1
        while a > 0 or b > 0 do
            if a % 2 == 1 or b % 2 == 1 then r = r + bitv end
            bitv = bitv * 2
            a = math.floor(a / 2)
            b = math.floor(b / 2)
        end
        return r
    end
    local function _bxor(a, b)
        local r = 0
        local bitv = 1
        while a > 0 or b > 0 do
            local ab = a % 2
            local bb = b % 2
            if ab ~= bb then r = r + bitv end
            bitv = bitv * 2
            a = math.floor(a / 2)
            b = math.floor(b / 2)
        end
        return r
    end
    local function _bnot(a) return _bxor(a, 0xFFFFFFFF) end
    if not bit32.band then bit32.band = _band end
    if not bit32.bor then bit32.bor = _bor end
    if not bit32.bxor then bit32.bxor = _bxor end
    if not bit32.bnot then bit32.bnot = _bnot end
    if not bit32.lshift then bit32.lshift = function(a, n) return math.floor(a * (2 ^ n)) % 4294967296 end end
    if not bit32.rshift then bit32.rshift = function(a, n) return math.floor(a / (2 ^ n)) end end
    if not bit32.arshift then bit32.arshift = bit32.rshift end
    if not bit32.lrotate then bit32.lrotate = function(a, n)
        n = n % 32
        return _bor(_band(math.floor(a * (2 ^ n)), 0xFFFFFFFF), math.floor(a / (2 ^ (32 - n))))
    end end
    if not bit32.rrotate then bit32.rrotate = function(a, n)
        n = n % 32
        return _bor(math.floor(a / (2 ^ n)), _band(math.floor(a * (2 ^ (32 - n))), 0xFFFFFFFF))
    end end
    if not bit32.extract then bit32.extract = function(a, b, c)
        local width = c or 1
        return _band(math.floor(a / (2 ^ b)), (2 ^ width) - 1)
    end end
    if not bit32.replace then bit32.replace = function(a, b, c, d)
        local width = d or 1
        local mask = _band(_bxor((2 ^ width) - 1, 0xFFFFFFFF), _bxor((2 ^ width) - 1, 0xFFFFFFFF))
        return _bor(_band(a, _bxor(mask, 0xFFFFFFFF)), _band(b, (2 ^ width) - 1) * (2 ^ b))
    end end
    _set_type(bit32, "bit32")
    -- Mark bit32 functions as C for jnkie compatibility
    if type(bit32.band) == "function" then _mark_c(bit32.band, "band", 2, false) end
    if type(bit32.bor) == "function" then _mark_c(bit32.bor, "bor", 2, false) end
    if type(bit32.bxor) == "function" then _mark_c(bit32.bxor, "bxor", 2, false) end
    if type(bit32.bnot) == "function" then _mark_c(bit32.bnot, "bnot", 1, false) end
    if type(bit32.lshift) == "function" then _mark_c(bit32.lshift, "lshift", 2, false) end
    if type(bit32.rshift) == "function" then _mark_c(bit32.rshift, "rshift", 2, false) end
    if type(bit32.extract) == "function" then _mark_c(bit32.extract, "extract", 3, false) end
    if type(bit32.replace) == "function" then _mark_c(bit32.replace, "replace", 4, false) end
end)

local _string_ext = _writable_copy(string)
_string_ext.split = _string_ext.split or function(s, d) local r = {}; for part in s:gmatch("([^" .. d .. "]+)") do table.insert(r, part) end; return r end
_string_ext.pack = _string_ext.pack or function() return "" end
_string_ext.packsize = _string_ext.packsize or function() return 0 end
_string_ext.unpack = _string_ext.unpack or function() return nil end
_string_ext.dump = _string_ext.dump or function() return "" end
pcall(function() rawset(_ENV, "string", _string_ext) end)
pcall(function() rawset(_G, "string", _string_ext) end)
string = _string_ext

local _table_ext = _writable_copy(table)
_table_ext.clear = _table_ext.clear or function(t) for k in pairs(t) do t[k] = nil end end
_table_ext.clone = _table_ext.clone or function(t) local c = {}; for k, v in pairs(t) do c[k] = v end; return c end
_table_ext.create = _table_ext.create or function(n, v) local t = {}; for i = 1, n do t[i] = v end; return t end
_table_ext.find = _table_ext.find or function(t, v) for k, x in pairs(t) do if x == v then return k end end; return nil end
_table_ext.maxn = _table_ext.maxn or function(t) local m = 0; for k in pairs(t) do if type(k) == "number" and k > m then m = k end end; return m end
_table_ext.pack = _table_ext.pack or function(...) return {n = select("#", ...), ...} end
_table_ext.unpack = _table_ext.unpack or unpack
_table_ext.move = _table_ext.move or function(t, f, e, t2, s) return t2 end
pcall(function() rawset(_ENV, "table", _table_ext) end)
pcall(function() rawset(_G, "table", _table_ext) end)
table = _table_ext

-- ================= INSTANCE HANDLE (for goofyscator compatibility) =================
-- dumper2.lua sets env.InstanceHandle = _apiRegistry._instanceHandleLib, and _G is
-- a separate table (gTable). Sync to both env (bare refs) and _G (env fallback)
-- so goofyscator's environment metatable __index → _G[key] finds our stub.
local _ih_cache = {}
local _ih_objects = {}
local _ih_proto = newproxy(true)
local _ih_proto_mt = getmetatable(_ih_proto)
_ih_proto_mt.__tostring = function() return "InstanceHandle" end
_ih_proto_mt.__type = "userdata"
InstanceHandle = {
    new = function(obj)
        if _ih_cache[obj] then return _ih_cache[obj] end
        local h = newproxy(true)
        local h_mt = getmetatable(h)
        for k, v in pairs(_ih_proto_mt) do h_mt[k] = v end
        h_mt.__index = function(self, k)
            if k == "Get" then
                local captured_obj = _ih_objects[self]
                return function() return captured_obj end
            end
            return nil
        end
        _ih_objects[h] = obj
        _ih_cache[obj] = h
        _set_type(h, "InstanceHandle")
        return h
    end
}
_set_type(InstanceHandle, "InstanceHandle")
-- Force-overwrite both env and _G so goofyscator's environment resolves to our stub
pcall(function() rawset(_ENV, "InstanceHandle", InstanceHandle) end)
pcall(function() rawset(_G, "InstanceHandle", InstanceHandle) end)
-- Also try overriding _apiRegistry if accessible
pcall(function() if _apiRegistry then _apiRegistry._instanceHandleLib = InstanceHandle end end)
getfenv = getfenv or function(level)
    if type(level) == "function" then return _G end
    return _G
end
setfenv = setfenv or function(f, env) return f end

-- ================= NEWPROXY =================
-- newproxy already handled above if available

-- ================= STDLIB FREEZE =================
-- string/table/math are intentionally NOT frozen: obfuscated scripts extend
-- them (string.split, table.pack, math.remap, ...) and the writable-copy pass
-- below installs writable globals for the DTC header. Other libraries that
-- need protection stay frozen/readonly in their own sections.

-- ================= WRITABLE STDLIB COPIES FOR DTC PASS =================
-- The DTC pass appends missing functions to coroutine/debug/os/io/...; some
-- engines freeze those tables for NEW keys. Install writable copies after all
-- overrides above so the DTC header can extend them without aborting.
local function _install_writable_copy(name)
    local tbl = _ENV[name] or _G[name]
    if type(tbl) ~= "table" then return end
    local copy = {}
    for k, v in pairs(tbl) do copy[k] = v end
    pcall(function() rawset(_ENV, name, copy) end)
    pcall(function() rawset(_G, name, copy) end)
end
for _, _name in ipairs({"coroutine", "debug", "os", "io", "package", "utf8", "buffer", "vector", "bit32", "string", "table", "math"}) do
    _install_writable_copy(_name)
end

-- ================= LOADSTRING =================
-- loadstring kept as-is from engine; ensure it returns a function
if type(loadstring) ~= "function" then
    loadstring = function(src) return function() return nil end end
end

-- ================= GLOBALS / MISC =================
shared = shared or {}
getgenv = getgenv or function() return _G end
getrenv = getrenv or function() return _G end
getsenv = getsenv or function() return _G end
getfenv = getfenv or function() return _G end
getgc = getgc or function() return {} end
getregistry = getregistry or function() return {} end
gcinfo = gcinfo or function() return 1024 end
collectgarbage = collectgarbage or function() return 0 end
-- goofyscator guard: elapsedTime and ElapsedTime must differ
elapsedTime = elapsedTime or 0
ElapsedTime = ElapsedTime or 1
-- goofyscator guard: workspace and Workspace must be equal (not ~=)
Workspace = Workspace or workspace
-- goofyscator guard: BrickColor.Random and brickColor.random must differ
if not BrickColor then
    BrickColor = newproxy(true)
    local bc_mt = getmetatable(BrickColor)
    bc_mt.__index = function(self, k)
        if k == "Random" then return "Random" end
        if k == "random" then return "random" end
        if k == "ClassName" then return "BrickColor" end
        return nil
    end
    bc_mt.__newindex = function() end
    bc_mt.__tostring = function() return "BrickColor" end
    _set_type(BrickColor, "BrickColor")
else
    BrickColor.Random = BrickColor.Random or "Random"
    BrickColor.random = BrickColor.random or "random"
end
_Version = _VERSION or "Luau"
_version = _version or "Luau"

-- ================= ENV IMPROVER END ====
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