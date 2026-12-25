local f = io.open(arg[1], "r")
local src = f:read("*a")
f:close()
local function err(s)
  local fn, e = load(s)
  return e
end
local full = err(src)
print("FULL ERR:", full)
local marker = "Incomplete statement: expected assignment or a function call"
-- binary search smallest S such that truncating at S removes the marker error
local lo, hi = 1, #src
if not string.find(full or "", "Incomplete statement", 1, true) then
  print("full error differs; abort bisection")
  return
end
while lo < hi do
  local mid = math.floor((lo + hi) / 2)
  local e = err(src:sub(1, mid) .. "\n--")
  if e and string.find(e, "Incomplete statement", 1, true) then
    lo = mid + 1
  else
    hi = mid
  end
end
print("FIRST S WITHOUT MARKER:", lo, "of", #src)
print("CONTEXT:")
print(src:sub(math.max(1, lo - 300), lo + 300))
-- linear refine: smallest offset in [lo-200, lo+200] whose truncation removes marker
local start = math.max(1, lo - 200)
local found = nil
for s = start, math.min(#src, lo + 200) do
  local e = err(src:sub(1, s) .. "\n--")
  if not (e and string.find(e, "Incomplete statement", 1, true)) then
    found = s; break
  end
end
print("REFINED:", found)
if found then
  print("TOKEN CONTEXT:")
  print(src:sub(math.max(1, found - 120), found + 120))
end
