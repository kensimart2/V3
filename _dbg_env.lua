-- DEBUG: hook setfenv/getfenv/load and log lines near the payload error
local function log(s) io.write("DBG:", s, "\n") end
local function wrap(name)
    local orig = rawget(_G, name)
    if type(orig) ~= "function" then return end
    _G[name] = function(...)
        local a = ...
        log(name .. " arg0type=" .. type(a) .. " len=" .. (type(a)=="string" and #a or -1))
        if name == "setfenv" and select("#", ...) >= 2 then
            local env = select(2, ...)
            if type(env) == "table" then
                local existing = getmetatable(env)
                local base = existing and existing.__index
                setmetatable(env, { __index = function(t, k)
                    log("ENV_MISSING: " .. tostring(k))
                    if type(base)=="function" then return base(t,k) end
                    if type(base)=="table" then return base[k] end
                    return nil
                end })
            end
        end
        return orig(...)
    end
end
wrap("setfenv"); wrap("getfenv"); wrap("load"); wrap("loadstring")
-- line hook: log lines >= 2400 and the last 40 lines always
local buf = {}
debug.sethook(function(event, line)
    local info = debug.info(2, "lnl")
    if line and line >= 2400 then
        log("LINE " .. tostring(line) .. " " .. tostring(info and info.name) .. " src=" .. tostring(info and info.src))
    end
    buf[#buf + 1] = tostring(line) .. ":" .. tostring(info and info.name)
    if #buf > 40 then table.remove(buf, 1) end
end, "l")