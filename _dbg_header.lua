-- DEBUG: wrap load/loadstring to dump chunk sources to stdout
local function _dbg_dump(tag, s)
    if type(s) ~= "string" then return end
    if #s < 400 then return end
    local hf = io.open("/tmp/dbg_chunks.txt", "w")
    if hf then hf:write("=== CHUNK ", tag, " len=", #s, " ===\n", s, "\n=== END CHUNK ===\n"); hf:close() end
    io.write("DBG_CHUNK ", tag, " len=", #s, "\n")
end
local function _wrap(name)
    local orig = rawget(_G, name)
    if type(orig) ~= "function" then return end
    _G[name] = function(s, ...)
        _dbg_dump(name, s)
        return orig(s, ...)
    end
end
_wrap("load")
_wrap("loadstring")
io.write("DBG load=", type(load), " loadstring=", type(loadstring), "\n")