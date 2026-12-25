-- inserted AFTER the DTC/env_improver headers, in the same chunk (same _ENV)
local e = _ENV
local function log(s) io.write("DBG:", s, "\n") end
local existing = getmetatable(e)
local base = existing and existing.__index
setmetatable(e, {
    __index = function(t, k)
        log("ENV_MISSING: " .. tostring(k))
        if type(base) == "function" then return base(t, k) end
        if type(base) == "table" then return base[k] end
        return nil
    end,
})
local function wrap(name)
    local orig = e[name]
    if type(orig) == "function" then
        e[name] = function(...)
            log("ENV_CALL " .. name)
            return orig(...)
        end
    end
end
wrap("getfenv"); wrap("setfenv"); wrap("load"); wrap("loadstring"); wrap("getgenv"); wrap("getrenv")
log("ENV_INSTR_READY")