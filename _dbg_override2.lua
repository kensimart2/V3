-- post-DTC diagnostic: log to /tmp/loaded.lua, override getgenv/getrenv/getfenv to return stubbed _ENV
local e = _ENV
local lf = io.open("/tmp/loaded.lua", "w")
local function log(s) if lf then lf:write(tostring(s), "\n"); lf:flush() end end
log("READY env=" .. tostring(e) .. " _G=" .. tostring(_G))
local og = e.getgenv
local of = e.getfenv
local orv = e.getrenv
pcall(function()
    e.getgenv = function(...) return e end
    e.getrenv = function(...) return e end
    e.getfenv = function(f)
        if f == nil then return e end
        if of then local ok, r = pcall(of, f); if ok then return r end end
        return e
    end
end)
log("OVERRIDE_DONE og=" .. tostring(og) .. " of=" .. tostring(of))
-- also log what getgenv returns now
local g = e.getgenv
log("getgenv()==" .. tostring(e) .. " -> " .. tostring(g() == e))
log("DONE")