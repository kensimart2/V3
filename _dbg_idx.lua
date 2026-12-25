-- DEBUG: log missing globals on _G (returns nil to preserve behavior)
local existing = getmetatable(_G)
local base_idx = existing and existing.__index
setmetatable(_G, {
    __index = function(t, k)
        io.write("MISSING_GLOBAL: ", tostring(k), "\n")
        if type(base_idx) == "function" then return base_idx(t, k) end
        if type(base_idx) == "table" then return base_idx[k] end
        return nil
    end,
})