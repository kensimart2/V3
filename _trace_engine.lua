-- DEBUG engine: run the input chunk with traceback and dump any loaded chunks
local inputPath = arg[1]
local outputPath = arg[2]
local src = io.open(inputPath, "r"):read("*a")

local chunks = {}
local function dump(tag, s)
    if type(s) ~= "string" then return end
    if #s < 200 then return end
    chunks[#chunks + 1] = "=== CHUNK " .. tostring(tag) .. " len=" .. #s .. " ===\n" .. s .. "\n=== END ===\n"
end
local function wrap(name)
    local orig = rawget(_G, name)
    if type(orig) ~= "function" then return end
    _G[name] = function(s, ...)
        dump(name, s)
        return orig(s, ...)
    end
end
wrap("load")
wrap("loadstring")

local ok, res = xpcall(function()
    local chunk = load(src)
    return chunk()
end, function(e)
    return debug.traceback(tostring(e), 2)
end)

local out = io.open(outputPath, "w")
out:write("OK:", tostring(ok), "\n")
out:write("RES:", tostring(res), "\n")
if #chunks > 0 then
    out:write("=== CHUNKS: ", #chunks, " ===\n")
    for _, c in ipairs(chunks) do out:write(c) end
end
out:close()