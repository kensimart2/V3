-- inserted AFTER the DTC/env_improver headers, before the payload code
local e = _ENV
local function log(s) io.write("DBG:", s, "\n") end
log("POSTDTC_OVERRIDE_READY")
local ok1, err1 = pcall(function()
    e.getgenv = function(...) return e end
    e.getrenv = function(...) return e end
    local of = e.getfenv
    e.getfenv = function(f)
        if f == nil then return e end
        if of then local ok, r = pcall(of, f); if ok then return r end end
        return e
    end
end)
log("OVERRIDE ok=" .. tostring(ok1) .. " err=" .. tostring(err1))