local f = io.open(arg[1], "r")
local src = f:read("*a")
f:close()
local fn, err = load(src)
local out = io.open(arg[2], "w")
out:write("ERR:", tostring(err), "\n")
if fn then out:write("OK\n") end
out:close()
