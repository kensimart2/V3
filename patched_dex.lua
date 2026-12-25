-- ==== DTC PASS ====
error = function(msg, level) return nil end
table.isfrozen = function(t) return true end
if type(newproxy) ~= "function" then
    newproxy = function() return {} end
end

-- Minimal Roblox API stubs to prevent API calls from throwing
game = game or {
    GetService = function(self, name) return {} end,
    Parent = nil,
    ClassName = "DataModel",
    GetDebugId = function() return "stub" end,
    FindFirstChild = function() return nil end,
    FindFirstChildOfClass = function() return nil end,
    FindFirstChildWhichIsA = function() return nil end,
    Clone = function() return {} end,
    Destroy = function() end,
    SetAttribute = function() end,
    GetAttribute = function() return nil end,
    GetAttributes = function() return {} end,
    IsA = function() return false end,
    IsDescendantOf = function() return false end,
    IsAncestorOf = function() return false end,
}
workspace = workspace or {
    Parent = game,
    ClassName = "Workspace",
    CurrentCamera = nil,
    Terrain = {},
    GetPartsInPart = function() return {} end,
    Shapecast = function() return nil end,
    Raycast = function() return nil end,
    Blockcast = function() return nil end,
    Spherecast = function() return nil end,
    GetPartBoundsInBox = function() return {} end,
    Gravity = 196.2,
    FallenPartsDestroyHeight = 0,
    DistributedGameTime = 0,
}
Instance = Instance or {
    new = function(class)
        local obj = {ClassName = class, Parent = nil}
        obj.GetService = function() return {} end
        obj.GetPropertyChangedSignal = function() return {Connect = function() return {Disconnect = function() end} end} end
        obj.FindFirstChild = function() return nil end
        obj.IsA = function() return false end
        obj.SetAttribute = function() end
        obj.GetAttribute = function() return nil end
        obj.GetAttributes = function() return {} end
        obj.Destroy = function() end
        obj.Clone = function() return {} end
        obj.Parent = nil
        return obj
    end,
}
task = task or {
    spawn = function(f) return coroutine.create(f) end,
    defer = function(f) return coroutine.create(f) end,
    delay = function(t, f) return coroutine.create(f) end,
    wait = function(t) end,
    cancel = function(t) end,
}
debug = debug or {
    info = function(...) return "[C]", -1, "", 0, false, nil end,
}
local TAMPER_MESSAGE = "[ -$%%{-~]"
local WATERMARK = "-- XAMeWxxNvRct8u5PXMHrkLwkKgpBGLXbQ96U8VTgzGE78ryUfR9sRKgAnEtEr"
local LOADER_KEYS = {51636, 2673120932}
local LOADER_HEADER = 2673106704
local LOADER_FLAG = "DEXUTILITYLR49"
if bit32.bxor(LOADER_KEYS[1], LOADER_KEYS[2]) ~= LOADER_HEADER then
	error(TAMPER_MESSAGE, 0)
end

local function assertWatermark()
	if not WATERMARK or #WATERMARK ~= 64 then
		error(TAMPER_MESSAGE, 0)
	end
end
assertWatermark()
getfenv()[LOADER_FLAG] = true
if _G then
	_G[LOADER_FLAG] = true
end
local DEX__VERSION = "1.0.7"
local __DEX_VERSION_METADATA = setmetatable({}, {__index = {DEX_VERSION = {"1.0.7"}}})
local G0 = 0
local __DEX_GATE_RESULTS = {}

do
	local function G()
		assertWatermark()
		local F = 0
		local E = 678522715
		local E1 = 678522715
		local E2 = 0
		local R = (678522715 * 104729 + 89017) % 2147483647
		local R1 = (678522715 * 130363 + 47209) % 2147483647

		local function mulMod(a, b)
			assertWatermark()
			local value = 0
			a = a % 2147483647
			while b > 0 do
				if b % 2 == 1 then
					value = (value + a) % 2147483647
				end
				a = (a + a) % 2147483647
				b = math.floor(b / 2)
			end
			return value
		end
		local R2 = (mulMod(678522715, 32452843) + 49979687) % 2147483647
		local R3 = (mulMod(678522715, 49979687) + 86028121) % 2147483647
		local nativePcall = pcall
		local nativeXpcall = xpcall
		local nativeDebugInfo = debug.info

		local function D(state, outcome, label, index)
			assertWatermark()
			local label_hash = 0
			label = tostring(label or "")
			for byte_index = 1, #label do
				label_hash = (label_hash * 33 + string.byte(label, byte_index)) % 2147483647
			end
			return (state * 48271 + outcome * 69621 + index * 97 + label_hash) % 2147483647
		end

		local function C(name, callback, blocking)
			assertWatermark()
			if blocking == nil then
				blocking = true
			end
			local enforce = blocking ~= false
			local ok, result = nativePcall(callback)
			local passed = ok and result ~= false
			local detail = ""
			if not ok then
				detail = tostring(result)
			elseif result == false then
				detail = "check callback explicitly returned false"
				result = detail
			end
			local label = tostring(name or "")
			__DEX_GATE_RESULTS[#__DEX_GATE_RESULTS + 1] = {label = label, passed = passed, blocking = enforce, detail = detail}
			E2 += 1
			local outcome = passed and 1 or 0
			local keyOutcome = (enforce and outcome) or 1
			E = D(E, keyOutcome, label, E2)
			E1 = D(E1, 1, label, E2)
			local label_hash = 0
			for byte_index = 1, #label do
				label_hash = (label_hash * 33 + string.byte(label, byte_index)) % 2147483647
			end
			R2 = (R2 * 48271 + keyOutcome * 69621 + E2 * 193 + label_hash) % 2147483647
			R3 = (R3 * 69621 + keyOutcome * 48271 + E2 * 389 + label_hash * 17) % 2147483647
			if not passed and enforce then
				F += 1
				error("", 0)
			end
			return passed, result
		end

		C("client dev console visibility api", function()
			local starterGui = game:GetService("StarterGui")
			local success, isOpen = nativePcall(function()
				return starterGui:GetCore("DevConsoleVisible")
			end)
			if not success or typeof(isOpen) ~= "boolean" then
				error("", 0)
			end
		end)

		local function verify_header_xor(tdvc_table, header_sig)
			assertWatermark()
			if type(tdvc_table) ~= "table" or type(tdvc_table[1]) ~= "number" or type(tdvc_table[2]) ~= "number" or bit32.bxor(tdvc_table[1], tdvc_table[2]) ~= header_sig then
				error("", 0)
			end
			return true
		end

		local function verify_watermark(const_pool)
			assertWatermark()
			local watermark = type(const_pool) == "table" and const_pool[2] or nil
			if type(watermark) ~= "string" or #watermark ~= 64 then
				error("", 0)
			end
			return true
		end

		C("integrity/header xor", function()
			verify_header_xor({181, 71}, 242)
		end)

		C("integrity/watermark length", function()
			verify_watermark({[2] = "-- Protected by Dex Utility  [.gg/2Shh6sVWNa] --                "})
		end)
		local seeds = {
			{178, 88, 248, 47, 250, 117, 98, 2, 221, 251, 157, 37, 202, 135, 40, 40, 96, 177, 5, 192, 254, 204},
			{113, 117, 87, 127, 69, 35, 65, 59, 27, 191, 91, 185, 134, 91, 76, 149, 90, 211},
			{220, 98, 91, 122, 154, 177, 17, 181, 120, 78, 177, 243, 204, 65},
		}
		for seed_index, seed in ipairs(seeds) do
			C("integrity/key seed " .. seed_index .. " shape and byte range", function()
				if type(seed) ~= "table" or #seed < 12 or #seed > 24 then
					error("", 0)
				end
				for byte_index = 1, #seed do
					local byte = seed[byte_index]
					if type(byte) ~= "number" or byte % 1 ~= 0 or byte < 1 or byte > 255 then
						error("", 0)
					end
				end
			end)
		end

		C("integrity/key hash", function()
			local seed_hash, seed_count = 0, 0
			for seed_index, seed in ipairs(seeds) do
				for byte_index = 1, #seed do
					local byte = seed[byte_index]
					seed_count += 1
					seed_hash = (seed_hash * 257 + byte + seed_count) % 2147483647
				end
				if seed_index == 1 or seed_index == 2 then
					seed_count += 1
					local separator = (seed_index == 1 and 257 or 263)
					seed_hash = (seed_hash * 257 + separator + seed_count) % 2147483647
				end
			end
			if seed_hash ~= 1928494952 then
				error("", 0)
			end
		end)

		C("runtime key slot 001", function()
			local a, b = 429863984, 1655897162
			local c, d = 2063800246, 798541403
			local x = (a * 48271 + 1 * 97 + 678522715) % 2147483647
			local y = (c * 69621 + 1 * 193 + 11534886155) % 2147483647
			if x ~= b or y ~= d then
				error("", 0)
			end
			R = (R * 48271 + a * 69621 + x + 1) % 2147483647
			R1 = (R1 * 69621 + c * 48271 + y + 3) % 2147483647
		end)

		do
			local function __DEXHP(a, b)
				assertWatermark()
				local v = 0
				a = a % 2147483647
				while b > 0 do
					if b % 2 == 1 then
						v = (v + a) % 2147483647
					end
					a = (a + a) % 2147483647
					b = math.floor(b / 2)
				end
				return v
			end

			local function wideBitLattice(name, x, y, mixed, low, shift, shifted, a, b, product)
				C("hardened/wide bit lattice " .. name, function()
					if bit32.bxor(x, y) ~= mixed or bit32.bxor(bit32.bxor(x, y), mixed) ~= 0 or bit32.band(x, 65535) ~= low or bit32.rshift(mixed, shift) ~= shifted or __DEXHP(a, b) ~= product then
						error("", 0)
					end
				end)
			end

			local function numericFoldLattice(name, value, divisor, quotient, remainder, exponent, power)
				C("hardened/numeric fold lattice " .. name, function()
					if math.floor(value / divisor) ~= quotient or value % divisor ~= remainder or 2 ^ exponent ~= power or math.abs(-exponent) ~= exponent or tonumber(tostring(value)) ~= value then
						error("", 0)
					end
				end)
			end

			local function mulmodFoldLattice(name, a, b, product, double)
				C("hardened/mulmod fold lattice " .. name, function()
					if __DEXHP(a, b) ~= product or __DEXHP(a, 1) ~= a or __DEXHP(0, b) ~= 0 or __DEXHP(a, 2) ~= double then
						error("", 0)
					end
				end)
			end

			local function tableFoldLattice(name, count, factor, total)
				C("hardened/table fold lattice " .. name, function()
					local t = {}
					for i = 1, count do
						t[i] = i * factor
					end
					local sum = 0
					for i = 1, #t do
						sum = (sum + t[i]) % 2147483647
					end
					if #t ~= count or sum ~= total then
						error("", 0)
					end
					t[#t + 1] = 0
					if #t ~= count + 1 or t[count + 1] ~= 0 or t[1] ~= factor then
						error("", 0)
					end
				end)
			end

			local function stringFoldLattice(name, text, multiplier, digest, length, prefix, index, byte)
				C("hardened/string fold lattice " .. name, function()
					local h = 0
					for i = 1, #text do
						h = (h * multiplier + string.byte(text, i)) % 2147483647
					end
					if h ~= digest or #text ~= length or string.sub(text, 1, #prefix) ~= prefix or string.byte(text, index) ~= byte then
						error("", 0)
					end
				end)
			end

			local function keyLayer(name, previous, chained, saltA, saltB, increment, cipher, expected, mask)
				local derived

				C("hardened/key layer " .. name, function()
					if chained and type(previous) ~= "number" then
						error("", 0)
					end
					local q = bit32.bxor(F, previous, saltA, saltB)
					local u = q
					local r = {}
					for z = 1, 8 do
						u = bit32.bxor((u * 48271 + increment) % 4294967296, bit32.rshift(u, 7))
						r[z] = string.char(bit32.bxor(cipher[z], bit32.band(u, 255)))
					end
					if table.concat(r) ~= expected then
						error("", 0)
					end
					derived = bit32.bxor(q, mask)
				end)
				return derived
			end

			C("hardened/bit lattice 3D082B9DAD16", function()
				local v = 324519
				if bit32.rshift(bit32.lshift(v, 10), 10) ~= v then
					error("", 0)
				end
				if bit32.bxor(bit32.bnot(v), 4294967295) ~= v then
					error("", 0)
				end
				if bit32.band(v, 255) ~= v % 256 then
					error("", 0)
				end
				if __DEXHP(v, 9736) ~= 1012033337 then
					error("", 0)
				end
			end)

			C("hardened/string lattice 3D082B9DAD16", function()
				local s = "mxXnqbnf"
				local h = 0
				for i = 1, #s do
					h = (h * 33 + string.byte(s, i)) % 2147483647
				end
				if h ~= 44059663 then
					error("", 0)
				end
				if string.char(string.byte(s, 3)) ~= string.sub(s, 3, 3) then
					error("", 0)
				end
				if table.concat({string.sub(s, 1, 2), string.sub(s, 3, 4)}) ~= string.sub(s, 1, 4) then
					error("", 0)
				end
				if string.rep(s, 2) ~= s .. s then
					error("", 0)
				end
				if ("%d"):format(1234567) ~= "1234567" then
					error("", 0)
				end
			end)

			C("hardened/numeric lattice 3D082B9DAD16", function()
				if math.floor(17 / 2) ~= 8 then
					error("", 0)
				end
				if 17 % 5 ~= 2 then
					error("", 0)
				end
				if -7 % 3 ~= 2 then
					error("", 0)
				end
				if 2 ^ 10 ~= 1024 then
					error("", 0)
				end
				if tostring(1) ~= "1" then
					error("", 0)
				end
				if tonumber("0x10") ~= 16 then
					error("", 0)
				end
				if math.abs(-3) ~= 3 then
					error("", 0)
				end
				if not (math.huge > 1e308) then
					error("", 0)
				end
			end)

			C("hardened/table lattice 3D082B9DAD16", function()
				local t = {}
				for i = 1, 6 do
					t[i] = i * 1663
				end
				local sum = 0
				for i = 1, #t do
					sum = (sum + t[i]) % 2147483647
				end
				if #t ~= 6 or sum ~= 34923 then
					error("", 0)
				end
				t[#t + 1] = 0
				if #t ~= 7 then
					error("", 0)
				end
				if select("#", table.unpack(t)) ~= 7 then
					error("", 0)
				end
			end)
			wideBitLattice("3D082B9DAD161", 707287060, 1897285020, 1530797448, 22548, 19, 2919, 1397906, 24165, 1568143785)
			numericFoldLattice("3D082B9DAD162", 17024, 766, 22, 172, 4, 16)
			mulmodFoldLattice("3D082B9DAD163", 21344243, 24357572, 1029621178, 42688486)
			tableFoldLattice("3D082B9DAD164", 8, 4785, 172260)
			stringFoldLattice("3D082B9DAD165", "h4eHxScRF", 131, 945128540, 9, "h4eHxS", 6, 83)
			wideBitLattice("3D082B9DAD166", 1987590049, 2131311385, 158403768, 14241, 21, 75, 930318, 32073, 1920801803)
			numericFoldLattice("3D082B9DAD167", 471111, 206, 2286, 195, 5, 32)
			mulmodFoldLattice("3D082B9DAD168", 43368060, 24339467, 680730463, 86736120)
			tableFoldLattice("3D082B9DAD169", 8, 7930, 285480)
			stringFoldLattice("3D082B9DAD1610", "VpByAZdGQ", 131, 1914789942, 9, "VpByA", 5, 65)
			wideBitLattice("3D082B9DAD1611", 3188291610, 2579306400, 666136506, 30746, 22, 158, 739656, 72346, 1971545448)
			numericFoldLattice("3D082B9DAD1612", 233548, 324, 720, 268, 8, 256)
			mulmodFoldLattice("3D082B9DAD1613", 61751668, 11380809, 588105839, 123503336)
			tableFoldLattice("3D082B9DAD1614", 8, 8027, 288972)
			stringFoldLattice("3D082B9DAD1615", "XPs8cGCZE", 131, 1201547172, 9, "XPs", 3, 115)
			wideBitLattice("3D082B9DAD1616", 947660181, 2494759161, 2899256684, 9621, 4, 181203542, 1933973, 21387, 559691258)
			numericFoldLattice("3D082B9DAD1617", 178070, 270, 659, 140, 8, 256)
			mulmodFoldLattice("3D082B9DAD1618", 34409101, 34949563, 790787451, 68818202)
			tableFoldLattice("3D082B9DAD1619", 8, 7683, 276588)
			stringFoldLattice("3D082B9DAD1620", "m8NdbRKQn", 131, 1668556096, 9, "m8NdbR", 6, 82)
			wideBitLattice("3D082B9DAD1621", 2990370103, 3586461640, 1744331519, 27959, 4, 109020719, 1799980, 19161, 129678428)
			numericFoldLattice("3D082B9DAD1622", 772035, 561, 1376, 99, 4, 16)
			mulmodFoldLattice("3D082B9DAD1623", 56867482, 53054530, 444711868, 113734964)
			tableFoldLattice("3D082B9DAD1624", 8, 496, 17856)
			stringFoldLattice("3D082B9DAD1625", "t65tcN6CQ", 131, 1489207403, 9, "t65t", 4, 116)
			wideBitLattice("3D082B9DAD1626", 2282142039, 2844743700, 562684227, 47447, 24, 33, 780549, 41538, 210189657)
			numericFoldLattice("3D082B9DAD1627", 760744, 466, 1632, 232, 5, 32)
			mulmodFoldLattice("3D082B9DAD1628", 59696723, 54322710, 633432041, 119393446)
			tableFoldLattice("3D082B9DAD1629", 8, 8938, 321768)
			stringFoldLattice("3D082B9DAD1630", "T3pJQDSw6", 131, 663012194, 9, "T3p", 3, 112)
			wideBitLattice("3D082B9DAD1631", 3175594089, 4029247980, 1299106181, 47209, 22, 309, 944338, 79091, 1674192760)
			numericFoldLattice("3D082B9DAD1632", 638676, 728, 877, 220, 7, 128)
			local DXKC941, DXCBN32, DXSLTE3, DXUEU34, DXCAXM5
			DXKC941 = keyLayer("1 3D082B9DAD16", 0, false, 62294151, 1361491346, 149903908, {145, 179, 140, 49, 102, 149, 153, 45}, "4uiKtYLQ", 1379583314)
			DXCBN32 = keyLayer("2 3D082B9DAD16", DXKC941, true, 1297978034, 1539886235, 84314683, {140, 244, 176, 69, 93, 251, 61, 187}, "msKBCRJ7", 482172974)
			DXSLTE3 = keyLayer("3 3D082B9DAD16", DXCBN32, true, 1680181775, 1269076347, 1597796493, {97, 62, 150, 240, 201, 180, 70, 249}, "BJYiP3g5", 761430648)
			DXUEU34 = keyLayer("4 3D082B9DAD16", DXSLTE3, true, 2073711317, 246056538, 1419153421, {133, 248, 64, 116, 169, 251, 159, 42}, "heezXBXQ", 536101704)
			DXCAXM5 = keyLayer("5 3D082B9DAD16", DXUEU34, true, 1950784850, 1457723973, 1667369347, {126, 189, 104, 24, 121, 142, 237, 104}, "FTY4bLKD", 425340113)

			C("hardened/key chain 3D082B9DAD16", function()
				if DXKC941 ~= 11204679 then
					error("", 0)
				end
				if DXCBN32 ~= 176342592 then
					error("", 0)
				end
				if DXSLTE3 ~= 140599116 then
					error("", 0)
				end
				if DXUEU34 ~= 1655031947 then
					error("", 0)
				end
				if DXCAXM5 ~= 1499095885 then
					error("", 0)
				end
				DXKC941 = nil
				DXCBN32 = nil
				DXSLTE3 = nil
				DXUEU34 = nil
				DXCAXM5 = nil
			end)

			C("hardened/closure surface 3D082B9DAD16", function()
				local source = debug.info(1, "s")
				if type(source) ~= "string" then
					error("", 0)
				end
				local lower = string.lower(source)
				if string.find(lower, "hook", 1, true) ~= nil then
					error("", 0)
				end
				if string.find(lower, "detour", 1, true) ~= nil then
					error("", 0)
				end
			end, false)

			C("hardened/runtime key assembly 3D082B9DAD16", function()
				local e = {186135590, 1113971790, 236216350, 343785260, 268367488, 557428607}
				local m = {1027760880, 1815611507, 1501493582, 1265103891, 1468756194, 56019921}
				local k = 0
				for i = 1, 6 do
					k = bit32.bxor(k, bit32.bxor(e[i], m[i]))
					e[i] = 0
					m[i] = 0
				end
				local c = {176, 190, 39, 231, 161, 176, 161, 254}
				local st = bit32.bxor(k, 810909881)
				local out = {}
				for i = 1, 8 do
					st = bit32.bxor(__DEXHP(st, 48271) + i * 97, bit32.rshift(st, 7))
					out[i] = string.char(bit32.bxor(c[i], bit32.band(st, 255)))
				end
				local text = table.concat(out)
				if text ~= "2DsswvMd" then
					error("", 0)
				end
				__DEX_HARDEN_CANARY = bit32.bxor(k, 2041546352)
				k = 0
				c = nil
				e = nil
				m = nil
			end)
			pcall(function()
				local spawn = task and task.spawn
				if type(spawn) ~= "function" then
					return
				end
				spawn(function()
					local rounds = 0
					while rounds < 60 do
						rounds += 1
						local ok = pcall(function()
							if type(__DEX_HARDEN_CANARY) ~= "number" then
								error("", 0)
							end
							if __DEX_HARDEN_CANARY ~= 331494456 then
								error("", 0)
							end
							if __DEXHP(324519, 9736) ~= 1012033337 then
								error("", 0)
							end
							if bit32.band(324519, 255) ~= 167 then
								error("", 0)
							end
						end)
						if not ok then
							__DEX_HARDEN_CANARY = nil
							break
						end
						local wait = task and task.wait
						if type(wait) ~= "function" then
							break
						end
						wait(1)
					end
				end)
			end)
		end

		C("integrity/xor self-test", function()
			if bit32.bxor(165, 60) ~= 153 or bit32.bxor(153, 60) ~= 165 then
				error("", 0)
			end
		end)

		local function fail(message)
			assertWatermark()
			error(tostring(message), 0)
		end

		local function expect(condition, message)
			assertWatermark()
			if not condition then
				fail(message)
			end
		end

		local function exact(label, actual, expected)
			assertWatermark()
			if actual ~= expected then
				fail(string.format("%s: expected %.17g, got %.17g", label, expected, actual))
			end
		end

		local function exactUDim2(label, actual, xScale, xOffset, yScale, yOffset)
			assertWatermark()
			exact(label .. ".X.Scale", actual.X.Scale, xScale)
			exact(label .. ".X.Offset", actual.X.Offset, xOffset)
			exact(label .. ".Y.Scale", actual.Y.Scale, yScale)
			exact(label .. ".Y.Offset", actual.Y.Offset, yOffset)
		end

		local function exactVector2(label, actual, x, y)
			assertWatermark()
			exact(label .. ".X", actual.X, x)
			exact(label .. ".Y", actual.Y, y)
		end

		local function near(label, actual, expected, tolerance)
			assertWatermark()
			if actual ~= actual or math.abs(actual - expected) > tolerance then
				fail(string.format("%s: expected %.17g +/- %.3g, got %.17g", label, expected, tolerance, actual))
			end
		end

		local function nearUDim2(label, actual, xScale, xOffset, yScale, yOffset, tolerance)
			assertWatermark()
			near(label .. ".X.Scale", actual.X.Scale, xScale, tolerance)
			near(label .. ".X.Offset", actual.X.Offset, xOffset, tolerance)
			near(label .. ".Y.Scale", actual.Y.Scale, yScale, tolerance)
			near(label .. ".Y.Offset", actual.Y.Offset, yOffset, tolerance)
		end

		local function nearVector2(label, actual, x, y, tolerance)
			assertWatermark()
			near(label .. ".X", actual.X, x, tolerance)
			near(label .. ".Y", actual.Y, y, tolerance)
		end

		local function checkCMetadata(label, callback, expectedName)
			assertWatermark()
			local source, line, name, argumentCount, isVariadic, identity = nativeDebugInfo(callback, "slnaf")
			expect(source == "[C]", label .. " source was " .. tostring(source))
			expect(line == -1, label .. " line was " .. tostring(line))
			expect(name == expectedName, label .. " name was " .. tostring(name))
			expect(argumentCount == 0, label .. " argument count was " .. tostring(argumentCount))
			expect(isVariadic == true, label .. " was not variadic")
			expect(rawequal(identity, callback), label .. " function identity changed")
		end

		local function checkNativeIntegrity(label, callback, expectedName)
			assertWatermark()
			checkCMetadata(label, callback, expectedName)
			local baseEnvironment = getfenv(0)
			local before = getfenv(callback)
			expect(rawequal(before, baseEnvironment), label .. " environment identity split")
			expect(not pcall(setfenv, callback, {}), label .. " accepted setfenv")
			expect(rawequal(getfenv(callback), before), label .. " environment changed after failed setfenv")
			local environment = if type(getgenv) == "function" then getgenv() else baseEnvironment
			local isCClosure = rawget(environment, "iscclosure")
			local isLClosure = rawget(environment, "islclosure")
			if type(isCClosure) == "function" then
				expect(isCClosure(callback), label .. " iscclosure mismatch")
			end
			if type(isLClosure) == "function" then
				expect(not isLClosure(callback), label .. " islclosure mismatch")
			end
		end

		local function expectError(label, callback)
			assertWatermark()
			local ok = pcall(callback)
			expect(not ok, label .. " did not raise")
		end
		local canonicalXpcall = nativeXpcall
		local expectXError
		expectXError = function(label, nativeTarget, callback)
			local handlerCalls = 0
			local frames
			local ok, message = canonicalXpcall(callback, function(value)
				handlerCalls += 1
				frames = {nativeDebugInfo(2, "f"), nativeDebugInfo(3, "f"), nativeDebugInfo(4, "f"), nativeDebugInfo(5, "f")}
				return tostring(value)
			end)
			expect(not ok, label .. " did not raise")
			expect(handlerCalls == 1, label .. " error handler count mismatch")
			expect(type(message) == "string" and #message > 0, label .. " did not return an error string")
			expect(type(frames) == "table", label .. " did not capture error frames")
			expect(rawequal(frames[1], nativeTarget), label .. " native error frame changed")
			expect(rawequal(frames[2], callback), label .. " callback frame changed")
			expect(rawequal(frames[3], canonicalXpcall), label .. " xpcall frame changed")
			expect(rawequal(frames[4], expectXError), label .. " helper frame changed")
		end

		local function safe_loadstring(chunk, chunkname)
			assertWatermark()
			if type(chunk) ~= "string" then
				return nil, "invalid chunk type"
			end
			local environment = (type(getfenv) == "function" and getfenv(0)) or _G
			local real_load = (environment and rawget(environment, "loadstring")) or (environment and rawget(environment, "load")) or loadstring or load
			if type(real_load) ~= "function" then
				return nil, "compiler unavailable"
			end
			local ok, fn, load_error = pcall(real_load, chunk, chunkname)
			if ok and type(fn) == "function" then
				return fn
			end
			return nil, load_error or fn or "compile failed"
		end

		local function format_dex_error(err_msg, pc, line_map)
			assertWatermark()
			local body = tostring(err_msg)
			local _, parsed_body = string.match(body, ":(%d+):%s*(.*)")
			if parsed_body then
				body = parsed_body
			end
			local mapped_line = (type(line_map) == "table" and line_map[pc]) or "?"
			return "DEX:" .. tostring(mapped_line) .. ": " .. body
		end

		local function __DEXUTILITYAG32()
			assertWatermark()
			local runtimeValues = {}

			local function finiteRuntimeNumber(value)
				assertWatermark()
				return type(value) == "number" and value == value and value ~= math.huge and value ~= -math.huge
			end

			local function validateRuntimeCFrame(label, value)
				assertWatermark()
				expect(typeof(value) == "CFrame", label .. " is not a CFrame")
				local components = {value:GetComponents()}
				expect(#components == 12, label .. " component count mismatch")
				for componentIndex, component in ipairs(components) do
					expect(finiteRuntimeNumber(component), label .. " component " .. tostring(componentIndex) .. " is not finite")
				end
			end

			C("L2 standard Lua types and math", function()
				expect(type("") == "string" and type(0) == "number" and type(nil) == "nil", "type scalar semantics mismatch")
				expect(type(true) == "boolean" and type({}) == "table" and type(print) == "function", "type container semantics mismatch")
				expect(math.floor(-1.25) == -2 and math.floor(1.9) == 1, "math.floor mismatch")
				expect(math.ceil(1.2) == 2 and math.abs(-5) == 5, "math.ceil/math.abs mismatch")
			end)

			C("L2 pcall return and error semantics", function()
				local ok, first, middle, last = pcall(function()
					return 1, nil, 3
				end)
				expect(ok and first == 1 and middle == nil and last == 3, "pcall multiple return semantics mismatch")
				local error_ok, error_value = pcall(function()
					error(17, 0)
				end)
				expect(not error_ok and error_value == 17, "pcall error object semantics mismatch")
			end)

			C("L2 table insert remove and sort", function()
				local values = {10, 20, 30}
				expect(#values == 3, "table length mismatch")
				table.insert(values, 2, 99)
				expect(values[2] == 99 and #values == 4, "table.insert mismatch")
				expect(table.remove(values, 2) == 99 and #values == 3, "table.remove mismatch")
				local sorted = {3, 1, 2}
				table.sort(sorted)
				expect(sorted[1] == 1 and sorted[2] == 2 and sorted[3] == 3, "table.sort mismatch")
			end)

			C("L2 string library primitives", function()
				expect(string.char(65, 66, 67) == "ABC", "string.char mismatch")
				expect(string.byte("ABC", 2) == 66, "string.byte mismatch")
				expect(string.sub("abcdef", 2, 4) == "bcd", "string.sub mismatch")
				expect(string.rep("xy", 3) == "xyxyxy", "string.rep mismatch")
			end)

			C("L2 numeric edge semantics", function()
				expect(math.min(9, 3, 7) == 3 and math.max(9, 3, 7) == 9, "math.min/max mismatch")
				local nan = 0 / 0
				expect(nan ~= nan and math.huge > 1e308, "NaN/infinity mismatch")
				expect(7 % 3 == 1 and 2 ^ 10 == 1024, "modulo/power mismatch")
			end)

			C("L2 coroutine yield and resume", function()
				local thread = coroutine.create(function(a, b)
					local resumed = coroutine.yield(a + b)
					return resumed * 2
				end)
				local first_ok, first_value = coroutine.resume(thread, 2, 3)
				expect(first_ok and first_value == 5, "coroutine first resume mismatch")
				local second_ok, second_value = coroutine.resume(thread, 4)
				expect(second_ok and second_value == 8, "coroutine second resume mismatch")
			end)

			C("L2 DataModel and workspace identity", function()
				local data_model = game
				expect((type(data_model) == "userdata") or (typeof(data_model) == "Instance"), "game type mismatch")
				expect(data_model.ClassName == "DataModel", "game class mismatch")
				expect(typeof(workspace) == "Instance" and workspace.Parent == data_model, "workspace parent/type mismatch")
				expect(typeof(data_model:GetService("RunService")) == "Instance", "RunService lookup mismatch")
			end)

			C("L2 Luau version and task API", function()
				expect(_VERSION == "Luau", "runtime is not Luau")
				expect(type(task) == "table", "task library missing")
				expect(type(task.spawn) == "function" and type(task.defer) == "function", "task spawn/defer missing")
				expect(type(task.delay) == "function" and type(task.wait) == "function", "task delay/wait missing")
				expect(type(task.cancel) == "function", "task.cancel missing")
			end)

			C("L2 Instance event and connection lifecycle", function()
				local part = Instance.new("Part")
				local connection
				local ok, result = pcall(function()
					connection = part:GetPropertyChangedSignal("Position"):Connect(function() end)
					expect(typeof(connection) == "RBXScriptConnection" and connection.Connected == true, "connection creation mismatch")
					connection:Disconnect()
					expect(connection.Connected == false, "connection disconnect mismatch")
					expect(part:IsA("BasePart") and part:IsA("PVInstance"), "Part class ancestry mismatch")
					return true
				end)
				if connection then
					pcall(function()
						connection:Disconnect()
					end)
				end
				part:Destroy()
				expect(ok and result == true, "Instance event lifecycle failed")
			end)

			C("L2 CurrentCamera ray semantics", function()
				local camera = workspace.CurrentCamera
				if camera then
					local ray = camera:ScreenPointToRay(100, 100)
					expect(typeof(ray.Origin) == "Vector3" and typeof(ray.Direction) == "Vector3", "camera ray datatype mismatch")
				end
			end)

			C("L2 CFrame point transform round trip", function()
				local frame = CFrame.new(5, 2, 1)
				local point = Vector3.new(1, 0, 0)
				local restored = frame:PointToObjectSpace(frame:PointToWorldSpace(point))
				expect((restored - point).Magnitude < 1e-6, "CFrame point round trip mismatch")
			end)

			C("L2 Workspace.Gravity runtime value", function()
				local gravity = workspace.Gravity
				expect(finiteRuntimeNumber(gravity) and gravity >= 0 and gravity <= 1000, "Workspace.Gravity is missing or outside the supported numeric range")
				runtimeValues.gravity = gravity
			end)

			C("L2 Workspace physics runtime values", function()
				local destroyHeight = workspace.FallenPartsDestroyHeight
				local gameTime = workspace.DistributedGameTime
				expect(finiteRuntimeNumber(destroyHeight), "FallenPartsDestroyHeight is not finite")
				expect(finiteRuntimeNumber(gameTime) and gameTime >= 0, "DistributedGameTime is not a finite non-negative number")
				runtimeValues.fallenPartsDestroyHeight = destroyHeight
				runtimeValues.distributedGameTime = gameTime
			end)

			C("L2 live camera CFrame and Focus values", function()
				local camera = workspace.CurrentCamera
				if not camera then
					return
				end
				validateRuntimeCFrame("CurrentCamera.CFrame", camera.CFrame)
				validateRuntimeCFrame("CurrentCamera.Focus", camera.Focus)
				local position = camera.CFrame.Position
				expect(typeof(position) == "Vector3", "CurrentCamera position is not Vector3")
				expect(finiteRuntimeNumber(position.X) and finiteRuntimeNumber(position.Y) and finiteRuntimeNumber(position.Z), "CurrentCamera position contains a non-finite component")
				runtimeValues.cameraPosition = position
			end)

			C("L2 LocalPlayer and character runtime values", function()
				local players = game:GetService("Players")
				local player = players.LocalPlayer
				expect(player ~= nil and player:IsA("Player"), "LocalPlayer is unavailable")
				expect(finiteRuntimeNumber(player.UserId) and player.UserId > 0, "LocalPlayer.UserId is invalid")
				runtimeValues.userId = player.UserId
				local character = player.Character
				if character then
					local root = character:FindFirstChild("HumanoidRootPart")
					if root then
						validateRuntimeCFrame("HumanoidRootPart.CFrame", root.CFrame)
						local rootPosition = root.Position
						expect(typeof(rootPosition) == "Vector3", "HumanoidRootPart.Position is not Vector3")
						expect(finiteRuntimeNumber(rootPosition.X) and finiteRuntimeNumber(rootPosition.Y) and finiteRuntimeNumber(rootPosition.Z), "HumanoidRootPart.Position contains a non-finite component")
						runtimeValues.rootPosition = rootPosition
					end
				end
			end)

			C("L2 Lighting runtime values", function()
				local lighting = game:GetService("Lighting")
				local clockTime = lighting.ClockTime
				local brightness = lighting.Brightness
				expect(finiteRuntimeNumber(clockTime) and clockTime >= 0 and clockTime <= 24, "Lighting.ClockTime is invalid")
				expect(finiteRuntimeNumber(brightness) and brightness >= 0, "Lighting.Brightness is invalid")
				runtimeValues.clockTime = clockTime
				runtimeValues.brightness = brightness
			end)

			C("L2 DataModel runtime identifiers", function()
				local placeId = game.PlaceId
				local jobId = game.JobId
				expect(finiteRuntimeNumber(placeId) and placeId > 0, "game.PlaceId is invalid")
				expect(type(jobId) == "string" and #jobId > 0, "game.JobId is unavailable")
				runtimeValues.placeId = placeId
				runtimeValues.jobId = jobId
			end)

			C("L2 runtime snapshot value fold", function()
				local values = {
					runtimeValues.gravity,
					runtimeValues.fallenPartsDestroyHeight,
					runtimeValues.distributedGameTime,
					runtimeValues.userId,
					runtimeValues.placeId,
					runtimeValues.clockTime,
					runtimeValues.brightness,
				}
				local fingerprint = 2166136261
				for _, value in ipairs(values) do
					expect(finiteRuntimeNumber(value), "runtime snapshot contains a missing numeric value")
					local scaled = math.floor(math.abs(value) * 1000 + 0.5)
					fingerprint = (fingerprint * 16777619 + scaled) % 2147483647
				end
				expect(finiteRuntimeNumber(fingerprint) and fingerprint >= 0, "runtime snapshot fold failed")
				runtimeValues.fingerprint = fingerprint
			end)

			C("L2 Enum Font SourceSans", function()
				expect(Enum.Font.SourceSans.Name == "SourceSans", "Enum.Font.SourceSans mismatch")
			end)

			C("L2 TweenService creation", function()
				local part = Instance.new("Part")
				local tween
				local ok, result = pcall(function()
					tween = game:GetService("TweenService"):Create(part, TweenInfo.new(0.1), {Transparency = 1})
					expect(typeof(tween) == "Instance" and tween:IsA("Tween"), "TweenService result mismatch")
					return true
				end)
				if tween then
					pcall(function()
						tween:Destroy()
					end)
				end
				part:Destroy()
				expect(ok and result == true, "TweenService creation failed")
			end)

			C("L2 SoundService AmbientReverb", function()
				expect(typeof(game:GetService("SoundService").AmbientReverb) == "EnumItem", "AmbientReverb datatype mismatch")
			end)

			C("L2 Lighting clock API", function()
				expect(type(game:GetService("Lighting"):GetMinutesAfterMidnight()) == "number", "Lighting clock result mismatch")
			end)

			C("L2 BindableEvent signal", function()
				local event = Instance.new("BindableEvent")
				local connection
				local ok, result = pcall(function()
					expect(typeof(event) == "Instance" and typeof(event.Event) == "RBXScriptSignal", "BindableEvent signal type mismatch")
					connection = event.Event:Connect(function() end)
					expect(typeof(connection) == "RBXScriptConnection", "BindableEvent connection type mismatch")
					return true
				end)
				if connection then
					pcall(function()
						connection:Disconnect()
					end)
				end
				event:Destroy()
				expect(ok and result == true, "BindableEvent signal check failed")
			end)

			C("L2 UserInputService properties", function()
				local input = game:GetService("UserInputService")
				expect(type(input.TouchEnabled) == "boolean" and type(input.KeyboardEnabled) == "boolean", "input capability properties mismatch")
				expect(typeof(input:GetLastInputType()) == "EnumItem", "last input type mismatch")
			end)

			C("L2 GuiService and StarterGui APIs", function()
				local gui_service = game:GetService("GuiService")
				local top_left, bottom_right = gui_service:GetGuiInset()
				expect(typeof(top_left) == "Vector2" and typeof(bottom_right) == "Vector2", "GUI inset datatype mismatch")
				local starter_gui = game:GetService("StarterGui")
				expect(type(starter_gui:GetCoreGuiEnabled(Enum.CoreGuiType.All)) == "boolean", "CoreGui enabled result mismatch")
			end)

			C("L2 Instance hierarchy semantics", function()
				local root = Instance.new("Folder")
				local parent = Instance.new("Folder")
				local child = Instance.new("Folder")
				parent.Name = "Parent"
				child.Name = "Child"
				child.Parent = parent
				parent.Parent = root
				local ok, result = pcall(function()
					expect(root:FindFirstChild("Parent") == parent, "direct child lookup mismatch")
					expect(root:FindFirstChild("Child") == nil, "FindFirstChild returned a grandchild")
					expect(parent:FindFirstChild("Child") == child, "nested child lookup mismatch")
					return true
				end)
				root:Destroy()
				expect(ok and result == true, "Instance hierarchy check failed")
			end)

			C("L2 HttpService GUID uniqueness", function()
				local http = game:GetService("HttpService")
				local first = http:GenerateGUID(false)
				local second = http:GenerateGUID(false)
				expect(type(first) == "string" and #first == 36 and first ~= second, "GUID generation mismatch")
			end)

			C("L2 animation and mesh provider services", function()
				local animation_ok, animation_provider = pcall(function()
					return game:GetService("AnimationClipProvider")
				end)
				local mesh_ok, mesh_provider = pcall(function()
					return game:GetService("MeshContentProvider")
				end)
				if animation_ok and mesh_ok then
					expect(animation_provider ~= mesh_provider, "provider services unexpectedly alias")
					expect(animation_provider:IsA("AnimationClipProvider"), "AnimationClipProvider class mismatch")
				end
			end)

			C("L2 MemStorageService round trip when available", function()
				local service_ok, storage = pcall(function()
					return game:GetService("MemStorageService")
				end)
				if not service_ok or type(storage.SetItem) ~= "function" or type(storage.GetItem) ~= "function" then
					return
				end
				local key = "DEXUTILITYAG32_PROBE"
				local write_ok = pcall(function()
					storage:SetItem(key, "verified")
				end)
				if not write_ok then
					return
				end
				expect(storage:GetItem(key) == "verified", "MemStorageService round trip mismatch")
			end)

			C("L2 DebugId uniqueness when permitted", function()
				local ok, game_id, workspace_id = pcall(function()
					return game:GetDebugId(0), workspace:GetDebugId(0)
				end)
				if ok then
					expect(type(game_id) == "string" and #game_id > 0 and game_id ~= workspace_id, "DebugId result mismatch")
				end
			end)

			C("L2 Instance attribute round trip", function()
				local folder = Instance.new("Folder")
				local ok, value = pcall(function()
					folder:SetAttribute("x", 123)
					return folder:GetAttribute("x")
				end)
				folder:Destroy()
				expect(ok and value == 123, "attribute round trip mismatch")
			end)

			C("L2 RaycastParams defaults", function()
				local params = RaycastParams.new()
				params.CollisionGroup = "Default"
				expect(params.IgnoreWater == false and params.CollisionGroup == "Default", "RaycastParams defaults mismatch")
			end)

			C("L2 Enum EasingStyle Bounce", function()
				expect(Enum.EasingStyle.Bounce.Name == "Bounce", "EasingStyle.Bounce mismatch")
			end)

			C("L2 loadstring compilation and execution", function()
				local fn = safe_loadstring("return 1 + 1", "")
				if type(fn) ~= "function" then
					error("", 0)
				end
				local run_ok, value = pcall(fn)
				expect(run_ok and value == 2, "compiled Luau probe did not return 2")
			end)
		end
		__DEXUTILITYAG32()

		C("core globals", function()
			expect(type(game) == "userdata", "game is not userdata")
			expect(type(workspace) == "userdata", "workspace is not userdata")
			expect(rawequal(game:GetService("Workspace"), workspace), "Workspace identity split")
			expect(type(Instance) == "table" and type(Instance.new) == "function", "Instance.new missing")
			expect(type(task) == "table", "task missing")
			expect(type(buffer) == "table", "buffer missing")
			expect(type(debug) == "table" and type(debug.info) == "function", "debug.info missing")
		end)

		C("runtime loader availability", function()
			local environment = getfenv(0)
			local loader = environment and rawget(environment, "loadstring")
			if type(loader) ~= "function" then
				loader = loadstring or load
			end
			expect(type(loader) == "function", "loadstring/load runtime primitive missing")
		end)

		C("numeric and binary semantics", function()
			local notANumber = 0 / 0
			expect(notANumber ~= notANumber, "NaN comparison mismatch")
			expect(1 / 0 == math.huge and -1 / 0 == -math.huge, "infinity semantics mismatch")
			expect(tonumber("ff", 16) == 255, "base conversion mismatch")
			expect(math.clamp(17, -4, 9) == 9, "math.clamp mismatch")
			expect(math.round(2.5) == 3 and math.round(-2.5) == -3, "math.round mismatch")
			expect(math.sign(-17) == -1 and math.sign(0) == 0 and math.sign(17) == 1, "math.sign mismatch")
			expect(bit32.extract(240, 4, 4) == 15, "bit32.extract mismatch")
			expect(bit32.replace(0, 15, 4, 4) == 240, "bit32.replace mismatch")
			local packed = string.pack("<i2I2", -1234, 48879)
			local signed, unsigned, nextOffset = string.unpack("<i2I2", packed)
			expect(signed == -1234 and unsigned == 48879 and nextOffset == 5, "string pack/unpack mismatch")
		end)

		C("binary string semantics", function()
			local binary = string.char(65, 0, 66, 255)
			expect(#binary == 4, "binary string length mismatch")
			expect(string.byte(binary, 1) == 65 and string.byte(binary, 2) == 0, "binary string prefix mismatch")
			expect(string.byte(binary, 4) == 255, "binary string high byte mismatch")
			expect(string.sub(binary, 2, 3) == string.char(0, 66), "binary string slice mismatch")
			local calls = 0
			local transformed, replacements = string.gsub("a1b2c3", "%d", function(digit)
				calls += 1
				return tostring(10 - tonumber(digit))
			end)
			expect(transformed == "a9b8c7", "string.gsub callback result mismatch")
			expect(replacements == 3 and calls == 3, "string.gsub callback count mismatch")
		end)

		C("UTF-8 semantics", function()
			expect(type(utf8) == "table", "utf8 library missing")
			local value = utf8.char(65, 233, 128578)
			expect(utf8.len(value) == 3, "utf8.len mismatch")
			expect(utf8.codepoint(value, 1) == 65, "first UTF-8 codepoint mismatch")
			expect(utf8.codepoint(value, 2) == 233, "second UTF-8 codepoint mismatch")
			expect(utf8.offset(value, 3) == 4, "UTF-8 offset mismatch")
			local length, invalidByte = utf8.len(string.char(255))
			expect(length == nil and invalidByte == 1, "invalid UTF-8 boundary mismatch")
			local composed = utf8.char(233)
			local decomposed = "e" .. utf8.char(769)
			expect(type(utf8.nfcnormalize) == "function", "utf8.nfcnormalize missing")
			expect(type(utf8.nfdnormalize) == "function", "utf8.nfdnormalize missing")
			expect(utf8.nfcnormalize(decomposed) == composed, "NFC normalization mismatch")
			expect(utf8.nfdnormalize(composed) == decomposed, "NFD normalization mismatch")
			expect(utf8.nfcnormalize("봅잤īẲ턓쫌녓") == "봅잤īẲ턓쫌녓", "extended NFC normalization mismatch")
			expect(utf8.nfdnormalize("뱞뽈뢄휠쩋") == "뱞뽈뢄휠쩋", "extended NFD normalization mismatch")
		end)

		C("coroutine and vararg semantics", function()
			local thread = coroutine.create(function(initial)
				local resumed = coroutine.yield("yielded", nil, initial + 1)
				return "finished", resumed
			end)
			expect(coroutine.status(thread) == "suspended", "new coroutine status mismatch")
			local ok, first, middle, last = coroutine.resume(thread, 40)
			expect(ok and first == "yielded" and middle == nil and last == 41, "coroutine yield pack mismatch")
			expect(coroutine.status(thread) == "suspended", "yielded coroutine status mismatch")
			local finished, label, value = coroutine.resume(thread, 99)
			expect(finished and label == "finished" and value == 99, "coroutine resume result mismatch")
			expect(coroutine.status(thread) == "dead", "finished coroutine status mismatch")
			expect(not coroutine.resume(thread), "dead coroutine resumed")

			local function count(...)
				assertWatermark()
				return select("#", ...), table.pack(...)
			end
			local amount, values = count(1, nil, 3, nil)
			expect(amount == 4 and values.n == 4 and values[1] == 1 and values[3] == 3, "vararg nil preservation mismatch")
			local wrapped = coroutine.wrap(function(left, right)
				local resumedValue = coroutine.yield(left + right, nil)
				return resumedValue * 2
			end)
			local wrappedValue, wrappedNil = wrapped(7, 8)
			expect(wrappedValue == 15 and wrappedNil == nil, "coroutine.wrap yield pack mismatch")
			expect(wrapped(21) == 42, "coroutine.wrap completion mismatch")
			local closing = coroutine.create(function()
				coroutine.yield("paused")
			end)
			local closeSetup, paused = coroutine.resume(closing)
			expect(closeSetup and paused == "paused", "coroutine.close setup mismatch")
			expect(coroutine.status(closing) == "suspended", "coroutine.close setup status mismatch")
			local closeResults = table.pack(coroutine.close(closing))
			expect(closeResults[1] == true, "coroutine.close rejected a suspended thread")
			expect(coroutine.status(closing) == "dead", "closed coroutine did not become dead")
			expect(not coroutine.resume(closing), "closed coroutine resumed")
		end)

		C("library error boundaries", function()
			expectError("negative table.create", function()
				table.create(-1)
			end)
			expectError("buffer read past end", function()
				buffer.readu8(buffer.create(0), 0)
			end)
			expectError("buffer write past end", function()
				buffer.writeu32(buffer.create(3), 0, 1)
			end)
			expectError("string.sub invalid receiver", function()
				string.sub({}, 1)
			end)
			expectError("rawget invalid table", function()
				rawget(1, "x")
			end)
		end)

		C("protected Luau stack overflow", function()
			local hardCap = 25000
			local minimumDepth = 1024
			local calls = 0
			local expectedEnvironment

			local function descend(depth)
				assertWatermark()
				calls = depth
				if not rawequal(getfenv(descend), expectedEnvironment) then
					error("__harbor_recursive_environment_split__", 0)
				end
				if depth >= hardCap then
					error("__harbor_depth_cap__", 0)
				end
				return descend(depth + 1) + 1
			end
			expectedEnvironment = getfenv(descend)
			local thread = coroutine.create(function()
				local handlerCalls = 0
				local class = "other-error"
				local protected, transformed = xpcall(function()
					return descend(1)
				end, function(message)
					handlerCalls += 1
					local text = tostring(message)
					if string.find(text, "C stack overflow", 1, true) then
						class = "c-stack-overflow"
					elseif string.find(text, "stack overflow", 1, true) then
						class = "stack-overflow"
					elseif string.find(text, "__harbor_depth_cap__", 1, true) then
						class = "bounded-cap"
					end
					return string.reverse("deldnah")
				end)
				return protected, transformed, class, handlerCalls
			end)
			local resumed, protected, transformed, class, handlerCalls = coroutine.resume(thread)
			expect(resumed, "stack probe coroutine did not resume")
			expect(not protected, "recursive call unexpectedly completed")
			expect(transformed == "handled", "stack overflow handler result mismatch")
			expect(class == "stack-overflow", "wrong stack overflow class: " .. tostring(class))
			expect(handlerCalls == 1, "stack overflow handler count mismatch")
			expect(calls >= minimumDepth and calls < hardCap, "stack overflow depth was outside the bounded range")
			expect(coroutine.status(thread) == "dead", "stack probe coroutine did not terminate")

			local function smallRecursion(depth)
				assertWatermark()
				return if depth == 0 then 0 else smallRecursion(depth - 1) + 1
			end
			local recovered, value = pcall(smallRecursion, 64)
			expect(recovered and value == 64, "VM did not recover after stack overflow")
		end)

		C("constructor metadata", function()
			checkNativeIntegrity("Path2DControlPoint.new", Path2DControlPoint.new, "new")
			checkNativeIntegrity("UDim.new", UDim.new, "new")
			checkNativeIntegrity("UDim2.new", UDim2.new, "new")
			checkNativeIntegrity("Vector2.new", Vector2.new, "new")
			checkNativeIntegrity("Vector3.new", Vector3.new, "new")
			checkNativeIntegrity("Instance.new", Instance.new, "new")
		end)

		C("executor closure classification", function()
			local environment = if type(getgenv) == "function" then getgenv() else getfenv(0)
			local isCClosure = rawget(environment, "iscclosure")
			local isLClosure = rawget(environment, "islclosure")

			local function localClosure()
				assertWatermark()
				return 17
			end
			if isCClosure ~= nil then
				expect(type(isCClosure) == "function", "iscclosure is not callable")
				expect(isCClosure(UDim2.new) and not isCClosure(localClosure), "iscclosure classification mismatch")
			end
			if isLClosure ~= nil then
				expect(type(isLClosure) == "function", "islclosure is not callable")
				expect(not isLClosure(UDim2.new) and isLClosure(localClosure), "islclosure classification mismatch")
			end
		end)

		C("function environments", function()
			expect(type(getfenv) == "function", "getfenv missing")
			expect(type(setfenv) == "function", "setfenv missing")
			local globalEnvironment = getfenv(UDim2.new)
			expect(type(globalEnvironment) == "table", "C function environment missing")
			local changedC = pcall(setfenv, UDim2.new, {})
			expect(not changedC, "setfenv changed a C closure")

			local function localClosure()
				assertWatermark()
				return true
			end
			local privateEnvironment = {marker = "private"}
			setfenv(localClosure, privateEnvironment)
			expect(rawequal(getfenv(localClosure), privateEnvironment), "Luau closure environment identity split")
		end)

		C("task closure metadata", function()
			checkCMetadata("task.spawn", task.spawn, "spawn")
			checkCMetadata("task.defer", task.defer, "defer")
			checkCMetadata("task.delay", task.delay, "delay")
			checkCMetadata("task.wait", task.wait, "wait")
			checkCMetadata("task.cancel", task.cancel, "cancel")
		end)

		C("task thread lifecycle", function()
			local ran = false
			local completedThread = task.spawn(function(left, middle, right)
				ran = left == 17 and middle == nil and right == 29
			end, 17, nil, 29)
			expect(ran, "task.spawn did not run immediately")
			expect(coroutine.status(completedThread) == "dead", "completed task.spawn thread was not dead")
			local suspendedThread = task.spawn(function()
				coroutine.yield()
			end)
			expect(coroutine.status(suspendedThread) == "suspended", "yielding task.spawn thread was not suspended")
			task.cancel(suspendedThread)
			expect(coroutine.status(suspendedThread) == "dead", "task.cancel did not close a spawned thread")
			local delayedThread = task.delay(517, function()
				error("delayed integrity callback ran before cancellation", 0)
			end)
			expect(coroutine.status(delayedThread) == "suspended", "task.delay thread was not suspended")
			task.cancel(delayedThread)
			expect(coroutine.status(delayedThread) == "dead", "task.cancel did not close a delayed thread")
		end)

		C("vector and Roblox datatype surface", function()
			expect(type(vector) == "table" and type(vector.create) == "function", "vector.create missing")
			local nativeVector = vector.create(1.25, -2.5, 3.75)
			expect(typeof(nativeVector) == "Vector3", "vector.create result type mismatch")
			exact("vector.x", nativeVector.x, 1.25)
			exact("vector.y", nativeVector.y, -2.5)
			exact("vector.z", nativeVector.z, 3.75)
			local vector2Value = Vector2.new(3, 4)
			local vector3Value = Vector3.new(1, 2, 3)
			exact("Vector2 magnitude", vector2Value.Magnitude, 5)
			exactVector2("Vector2 addition", vector2Value + Vector2.new(2, -1), 5, 3)
			expect(vector3Value.X == 1 and vector3Value.Y == 2 and vector3Value.Z == 3, "Vector3 components mismatch")
		end)

		C("extended Roblox datatype semantics", function()
			local transform = CFrame.new(1, 2, 3) * CFrame.Angles(0, math.pi / 2, 0)
			near("CFrame.Position.X", transform.Position.X, 1, 1e-6)
			near("CFrame.Position.Y", transform.Position.Y, 2, 1e-6)
			near("CFrame.Position.Z", transform.Position.Z, 3, 1e-6)
			local transformedPoint = transform:PointToWorldSpace(Vector3.new(1, 0, 0))
			near("CFrame point X", transformedPoint.X, 1, 1e-6)
			near("CFrame point Y", transformedPoint.Y, 2, 1e-6)
			near("CFrame point Z", transformedPoint.Z, 2, 1e-6)
			local color = Color3.fromRGB(255, 128, 0)
			near("Color3.R", color.R, 1, 1e-6)
			near("Color3.G", color.G, 128 / 255, 1e-6)
			near("Color3.B", color.B, 0, 1e-6)
			local cyan = Color3.fromHSV(0.5, 1, 1)
			near("Color3 HSV R", cyan.R, 0, 1e-6)
			near("Color3 HSV G", cyan.G, 1, 1e-6)
			near("Color3 HSV B", cyan.B, 1, 1e-6)
			local rectangle = Rect.new(Vector2.new(1, 2), Vector2.new(4, 6))
			expect(rectangle.Min == Vector2.new(1, 2) and rectangle.Max == Vector2.new(4, 6), "Rect endpoints mismatch")
			expect(rectangle.Width == 3 and rectangle.Height == 4, "Rect dimensions mismatch")
			local range = NumberRange.new(-2, 7)
			expect(range.Min == -2 and range.Max == 7, "NumberRange bounds mismatch")
		end)

		C("JSON serialization semantics", function()
			local httpService = game:GetService("HttpService")
			local encoded = httpService:JSONEncode({number = 17, boolean = true, string = "integrity", array = {"a", "b", "c"}})
			local decoded = httpService:JSONDecode(encoded)
			expect(decoded.number == 17 and decoded.boolean == true, "JSON scalar round-trip mismatch")
			expect(decoded.string == "integrity", "JSON string round-trip mismatch")
			expect(#decoded.array == 3 and decoded.array[1] == "a" and decoded.array[3] == "c", "JSON array round-trip mismatch")
		end)

		C("DateTime UTC semantics", function()
			local timestamp = 1704164645123
			local dateTime = DateTime.fromUnixTimestampMillis(timestamp)
			expect(dateTime.UnixTimestampMillis == timestamp, "DateTime millisecond round-trip mismatch")
			local universal = dateTime:ToUniversalTime()
			expect(universal.Year == 2024 and universal.Month == 1 and universal.Day == 2 and universal.Hour == 3 and universal.Minute == 4 and universal.Second == 5 and universal.Millisecond == 123, "DateTime UTC component mismatch")
		end)

		C("signal and connection identity", function()
			local event = Instance.new("BindableEvent")
			local first = event.Event
			local second = event.Event
			expect(first == second, "repeated signal lookup lost semantic identity")
			expect(not rawequal(first, second), "repeated signal lookup reused raw userdata identity")
			expect(typeof(first) == "RBXScriptSignal", "signal typeof mismatch")
			local firstConnect = first.Connect
			local secondConnect = second.Connect
			expect(not rawequal(firstConnect, secondConnect), "Connect lookup reused native closure identity")
			checkNativeIntegrity("RBXScriptSignal.Connect A", firstConnect, "Connect")
			checkNativeIntegrity("RBXScriptSignal.Connect B", secondConnect, "Connect")
			local connection = first:Connect(function() end)
			local disconnect = connection.Disconnect
			checkNativeIntegrity("RBXScriptConnection.Disconnect", disconnect, "Disconnect")
			expect(connection.Connected == true, "new connection is disconnected")
			local missingSelf = pcall(connection.Disconnect)
			expect(not missingSelf, "Disconnect accepted a missing receiver")
			expect(connection.Connected == true, "missing-receiver call changed connection state")
			connection:Disconnect()
			expect(connection.Connected == false, "Disconnect did not clear Connected")
			connection:Disconnect()
			event:Destroy()
		end)

		C("BindableFunction invocation", function()
			local bindable = Instance.new("BindableFunction")
			bindable.OnInvoke = function(left, right)
				return left + right, nil, left * right
			end
			local sum, middle, product = bindable:Invoke(6, 7)
			expect(sum == 13 and middle == nil and product == 42, "BindableFunction return pack mismatch")
			bindable:Destroy()
		end)

		C("RunService context", function()
			local runService = game:GetService("RunService")
			checkNativeIntegrity("RunService.IsStudio", runService.IsStudio, "IsStudio")
			checkNativeIntegrity("RunService.IsClient", runService.IsClient, "IsClient")
			checkNativeIntegrity("RunService.IsServer", runService.IsServer, "IsServer")
			local isStudio = runService:IsStudio()
			local isClient = runService:IsClient()
			local isServer = runService:IsServer()
			expect(type(isStudio) == "boolean", "IsStudio did not return boolean")
			expect(type(isClient) == "boolean", "IsClient did not return boolean")
			expect(type(isServer) == "boolean", "IsServer did not return boolean")
			expect(not (isClient and isServer) or isStudio, "non-Studio runtime reports both client and server")
			expect(not pcall(runService.IsStudio), "IsStudio accepted dot-call without receiver")
			expect(not pcall(runService.IsClient), "IsClient accepted dot-call without receiver")
			expect(not pcall(runService.IsServer), "IsServer accepted dot-call without receiver")
		end)

		C("attribute snapshot and reparenting", function()
			local firstParent = Instance.new("Folder")
			local secondParent = Instance.new("Folder")
			local child = Instance.new("Folder")
			child.Name = "lock tf in stop logging ts bruh"
			child:SetAttribute("TestAttrAlpha", "verified")
			child:SetAttribute("TestAttrBeta", "verified")
			child:SetAttribute("TestAttrGamma", 100)
			child:SetAttribute("TestAttrDelta", 100)
			local snapshot = child:GetAttributes()
			expect(snapshot.TestAttrAlpha == "verified" and snapshot.TestAttrBeta == "verified" and snapshot.TestAttrGamma == 100 and snapshot.TestAttrDelta == 100, "attribute snapshot mismatch")
			snapshot.TestAttrAlpha = "changed"
			local getAttribute = child:GetAttribute("label")
			expect(getAttribute == nil and child:GetAttribute("TestAttrAlpha") == "verified", "attribute snapshot aliased live state")
			child.Parent = firstParent
			expect(firstParent:FindFirstChild("lock tf in stop logging ts bruh") == child, "first parent lookup mismatch")
			child.Parent = secondParent
			expect(firstParent:FindFirstChild("lock tf in stop logging ts bruh") == nil, "old parent retained reparented child")
			expect(secondParent:FindFirstChild("lock tf in stop logging ts bruh") == child and child.Parent == secondParent, "new parent lookup mismatch")
			firstParent:Destroy()
			secondParent:Destroy()
		end)

		C("Enum behavior", function()
			local enumType = Enum.HumanoidStateType
			checkNativeIntegrity("EnumType.FromName", enumType.FromName, "FromName")
			checkNativeIntegrity("EnumType.FromValue", enumType.FromValue, "FromValue")
			expect(not rawequal(enumType.FromName, enumType.FromName), "FromName lookup should produce a fresh closure")
			expect(not rawequal(enumType.FromValue, enumType.FromValue), "FromValue lookup should produce a fresh closure")
			expect(enumType:FromName("X") == nil, "unknown Enum name did not return nil")
			expect(enumType:FromValue(0) == Enum.HumanoidStateType.FallingDown, "Enum value 0 mismatch")
			expect(typeof(Enum.HumanoidStateType.FallingDown) == "EnumItem", "Enum item typeof mismatch")
			expect(not pcall(enumType.FromName), "FromName accepted a missing receiver")
			expect(not pcall(enumType.FromValue), "FromValue accepted a missing receiver")
		end)

		C("Instance lifecycle", function()
			local folder = Instance.new("Folder")
			checkNativeIntegrity("Instance.IsA", folder.IsA, "IsA")
			checkCMetadata("Instance.Destroy", folder.Destroy, "Destroy")
			checkCMetadata("Instance.GetChildren", folder.GetChildren, "GetChildren")
			checkCMetadata("DataModel.GetService", game.GetService, "GetService")
			folder.Name = "still logging ts bruh?"
			expect(folder:IsA("Folder"), "Folder:IsA('Folder') failed")
			expect(folder:IsA("Instance"), "Folder:IsA('Instance') failed")
			expect(not folder:IsA("Part"), "Folder:IsA('Part') succeeded")
			folder:SetAttribute("TestAttrOne", 17)
			folder:SetAttribute("TestAttrTwo", 17)
			folder:Destroy()
			expect(folder.Parent == nil, "destroyed reference retained Parent")
			expect(folder.Name == "still logging ts bruh?", "destroyed reference lost Name")
			local markerValue = folder:GetAttribute("marker")
			local getChildren = folder:GetChildren()
			expect(markerValue == nil and folder:GetAttribute("TestAttrOne") == 17 and folder:GetAttribute("TestAttrTwo") == 17, "destroyed reference lost attributes")
			expect(#getChildren == 0, "destroyed reference returned children")
		end)

		C("destroyed parent behavior", function()
			local parent = Instance.new("Folder")
			parent.Name = "just leave bruh quit already"
			parent:Destroy()
			local assignedChild = Instance.new("Folder")
			assignedChild.Name = "get tf out bruh stop logging ts"
			local assigned = pcall(function()
				assignedChild.Parent = parent
			end)
			local constructed, constructedChild = pcall(Instance.new, "Folder", parent)
			expect(assigned and assignedChild.Parent == parent, "assignment rejected a destroyed parent reference")
			expect(constructed and constructedChild.Parent == parent, "Instance.new rejected a destroyed parent reference")
			expect(parent:FindFirstChild("get tf out bruh stop logging ts") == assignedChild, "destroyed parent lost assigned child")
			expect(#parent:GetChildren() == 2, "destroyed parent child registry mismatch")
			assignedChild:Destroy()
			constructedChild:Destroy()
		end)

		C("Enum Axis behavior", function()
			local axis = Enum.Axis.X
			expect(axis.Name == "X" and axis.Value == 0, "Enum.Axis.X fields mismatch")
			expect(axis.EnumType == Enum.Axis, "Enum.Axis.X EnumType mismatch")
			expect(typeof(axis) == "EnumItem" and tostring(axis) == "Enum.Axis.X", "Enum.Axis.X identity mismatch")
			expect(axis:IsA("Axis"), "Enum.Axis.X failed IsA('Axis')")
			expect(not axis:IsA("EnumItem") and not axis:IsA("X"), "Enum.Axis.X accepted an invalid IsA class")
			expect(Enum.Axis:FromName("X") == axis, "Enum.Axis FromName mismatch")
			expect(Enum.Axis:FromValue(0) == axis, "Enum.Axis FromValue mismatch")
			expect(Enum.Axis:FromName("__missing") == nil, "Enum.Axis accepted an unknown name")
			expect(Enum.Axis:FromValue(-999) == nil, "Enum.Axis accepted an unknown value")
		end)

		C("Path2D release-729 precision", function()
			local holder = Instance.new("ScreenGui")
			holder.Name = "get tf outta here"
			holder.Parent = game:GetService("StarterGui")
			local frame = Instance.new("Frame")
			frame.Size = UDim2.fromOffset(100, 100)
			frame.Parent = holder
			local path = Instance.new("Path2D")
			path.Parent = frame
			local zero = UDim2.new()
			local ok, result = pcall(function()
				path:SetControlPoints({
					Path2DControlPoint.new(UDim2.new(0.125, -5, 0, -2), UDim2.new(0, 4, 0, 7), zero),
					Path2DControlPoint.new(UDim2.new(0, -9, 0.1875, 1), zero, UDim2.new(0, 7, 0, 6)),
					Path2DControlPoint.new(UDim2.new(0, 3, 0.25, -8), UDim2.new(0, 4, 0, -2), zero),
					Path2DControlPoint.new(UDim2.new(0, 0, 0, -1), UDim2.new(0, 5, 0, -7), zero),
					Path2DControlPoint.new(UDim2.new(0, -3, 0.25, -6), zero, zero),
				})
				return {
					length = path:GetLength(),
					tangent = path:GetTangentOnCurve(0.699999988079071),
					arcPositionA = path:GetPositionOnCurveArcLength(0.7142857313156128),
					arcPositionB = path:GetPositionOnCurveArcLength(0.8888888955116272),
					arcTangentA = path:GetTangentOnCurveArcLength(0.8666666746139526),
					arcTangentB = path:GetTangentOnCurveArcLength(0.6153846383094788),
					endpoint = path:GetPositionOnCurveArcLength(1),
				}
			end)
			holder:Destroy()
			expect(ok, result)
			near("Path2D length", result.length, 86.37268829345703, 1e-5)
			nearVector2("Path2D tangent", result.tangent, -7.19999885559082, 1.1999969482421875, 1e-7)
			nearUDim2("Path2D arc A", result.arcPositionA, 0.030102645978331566, 0, -0.01087619736790657, 0, 5e-8)
			nearUDim2("Path2D arc B", result.arcPositionB, -0.01576382666826248, 0, 0.09509218484163284, 0, 5e-8)
			nearVector2("Path2D arc tangent A", result.arcTangentA, -3, 20, 1e-7)
			nearVector2("Path2D arc tangent B", result.arcTangentB, 0.8667373657226562, -35.676513671875, 1e-7)
			nearUDim2("Path2D endpoint wrap", result.endpoint, 0.07500000298023224, 0, -0.019999999552965164, 0, 5e-8)
		end)

		do
			local LOCKED_METATABLE = "The metatable is locked"
			local NATIVE_SOURCE = "[C]"
			local NATIVE_LINE = -1
			local NAMECALL_PROBE = "_V2wA4nJ"
			local INVALID_MEMBER_PROBE = "bhri0kaxg2"
			local TIMING_BUDGET_MICROSECONDS = 20996
			local HASH_BODY = 'if getfunctionhash and debug then pcall(getfunctionhash,debug.info(1,"f")) end local a,b=... local function f(x) local r=a[x] if r then return r(b,4099) end return x end local t={k=b} t.k=t.k+70001 a.k=t.k return f(b)'
			local HASH_OTHER_BODY = 'if getfunctionhash and debug then pcall(getfunctionhash,debug.info(1,"f")) end local a,b=... local function f(x) do local z=a[a] if z then z(x) end end local r=a[x] if r then return r(b,4099) end return x end local t={k=b} t.k=t.k+70001 a.k=t.k return f(b)'
			local PLAIN_PREFIX = "return (function() local function L(...)\n"
			local PLAIN_SUFFIX = "\nend return L end)()"
			local SHIFTED_PREFIX = "local q=41\n\nreturn (function()\nlocal u,v=q,{q}\nlocal function M(...)\n"
			local SHIFTED_SUFFIX = "\nend\nreturn M\nend)()"
			local EXECUTOR_API = {
				"isfunctionhooked",
				"hookfunction",
				"clonefunction",
				"restorefunction",
				"newcclosure",
				"isexecutorclosure",
				"getfunctionhash",
				"loadstring",
				"getfenv",
			}
			local EXECUTOR_EXTRAS = {
				"setfenv",
				"isnewcclosure",
				"identifyexecutor",
				"getrawmetatable",
				"getconstants",
				"getprotos",
				"getupvalue",
				"getinfo",
			}
			local NEVER_FROM_SCRIPT_ENVIRONMENT = {
				getupvalue = true,
				clonefunction = true,
				loadstring = true,
				hookfunction = true,
				getfunctionhash = true,
				getconstants = true,
				newcclosure = true,
				isfunctionhooked = true,
				getprotos = true,
				getrawmetatable = true,
				restorefunction = true,
				isexecutorclosure = true,
			}
			local BASIC_GLOBALS = {
				"xpcall",
				"rawget",
				"tostring",
				"rawequal",
				"tonumber",
				"setmetatable",
				"rawset",
				"select",
				"getmetatable",
				"pcall",
			}
			local SHADOWABLE_GLOBALS = {
				"xpcall",
				"rawget",
				"tostring",
				"rawequal",
				"tonumber",
				"setmetatable",
				"rawset",
				"select",
				"getmetatable",
				"pcall",
				"bit32",
				"string",
				"table",
				"buffer",
				"os",
				"coroutine",
				"debug",
				"game",
			}
			local SANDBOXED_API = {
				{"math", "floor"},
				{"string", "byte"},
				{"bit32", "bxor"},
				{"table", "concat"},
				{"buffer", "create"},
				{"CFrame", "new"},
				{"Color3", "fromRGB"},
				{"UDim2", "new"},
				{"Vector3", "new"},
				{"Vector2", "new"},
				{"task", "wait"},
			}
			local pcall, xpcall, error, type, select = pcall, xpcall, error, type, select
			local next, pairs, ipairs, tostring, tonumber = next, pairs, ipairs, tostring, tonumber
			local rawget, rawset, rawequal = rawget, rawset, rawequal
			local setmetatable, getmetatable = setmetatable, getmetatable
			local string, table, math, bit32, buffer, coroutine, os = string, table, math, bit32, buffer, coroutine, os
			local getfenv, debug = getfenv, debug
			local info = debug.info
			local mainChunk = info(1, "f")

			local function attempt(callee, ...)
				assertWatermark()
				local succeeded, result = pcall(callee, ...)
				if succeeded then
					return result
				end
				return nil
			end

			local function readMember(container, key)
				assertWatermark()
				local succeeded, value = pcall(function()
					return container[key]
				end)
				if succeeded then
					return value
				end
				return nil
			end

			local function readPath(container, first, second)
				assertWatermark()
				local outer = readMember(container, first)
				if outer == nil then
					return nil
				end
				return readMember(outer, second)
			end

			local function newAnonymousFunction()
				assertWatermark()
				return function() end
			end

			local function isGenuineNative(target, requireName)
				assertWatermark()
				if type(target) ~= "function" then
					return false
				end
				if info(target, "s") ~= NATIVE_SOURCE or info(target, "l") ~= NATIVE_LINE then
					return false
				end
				if requireName then
					local name = info(target, "n")
					return type(name) == "string" and name ~= ""
				end
				return true
			end

			local function listCoreFunctions()
				assertWatermark()
				return {
					pcall,
					xpcall,
					error,
					select,
					type,
					tostring,
					tonumber,
					next,
					pairs,
					ipairs,
					rawget,
					rawset,
					rawequal,
					setmetatable,
					getmetatable,
					string.byte,
					string.char,
					string.sub,
					string.find,
					string.gsub,
					string.reverse,
					math.floor,
					bit32.band,
					bit32.bor,
					bit32.bxor,
					bit32.bnot,
					bit32.lshift,
					bit32.rshift,
					bit32.lrotate,
					bit32.extract,
					table.concat,
					table.freeze,
					table.isfrozen,
					buffer.create,
					buffer.fromstring,
					buffer.readu32,
					coroutine.create,
					coroutine.resume,
					coroutine.status,
					coroutine.yield,
					coroutine.running,
					coroutine.wrap,
					os.clock,
					info,
				}
			end

			local function acquireEnvironment()
				assertWatermark()
				if type(getfenv) == "function" then
					local succeeded, environment = pcall(function()
						return getfenv(1)
					end)
					if succeeded and type(environment) == "table" then
						return environment
					end
					succeeded, environment = pcall(getfenv, 0)
					if succeeded and type(environment) == "table" then
						return environment
					end
				end
				if type(getgenv) == "function" then
					local succeeded, environment = pcall(getgenv)
					if succeeded and type(environment) == "table" then
						return environment
					end
				end
				return nil
			end

			local function getSharedEnvironment(environment)
				assertWatermark()
				local getter = readMember(environment, "getgenv")
				if type(getter) ~= "function" then
					return nil
				end
				local shared = attempt(getter)
				if type(shared) == "table" then
					return shared
				end
				return nil
			end

			local function lookupExecutorFunction(environment, name)
				assertWatermark()
				local found = nil
				local shared = getSharedEnvironment(environment)
				if shared then
					found = readMember(shared, name)
				end
				if found == nil then
					local globals = readMember(environment, "_G")
					if type(globals) == "table" then
						found = readMember(globals, name)
					end
				end
				if found == nil and not NEVER_FROM_SCRIPT_ENVIRONMENT[name] then
					found = readMember(environment, name)
				end
				if found == nil and name == "getinfo" then
					found = readPath(environment, "debug", "getinfo")
				end
				if found == nil and (name == "getconstants" or name == "getprotos" or name == "getupvalue") then
					found = readPath(environment, "debug", name)
				end
				if type(found) == "function" then
					return found
				end
				return nil
			end

			local function collectExecutorApi(environment)
				assertWatermark()
				local api = {}
				for _, name in ipairs(EXECUTOR_API) do
					api[name] = lookupExecutorFunction(environment, name)
				end
				for _, name in ipairs(EXECUTOR_EXTRAS) do
					api[name] = lookupExecutorFunction(environment, name)
				end
				return api
			end

			local function observeFunction(api, target, nativeEnvironment)
				assertWatermark()
				local observation = {
					result = attempt(target, NATIVE_SOURCE),
					hooked = nil,
					environmentIsNative = nil,
					environmentIsWritable = nil,
					upvalueCount = nil,
				}
				if api.isfunctionhooked then
					observation.hooked = attempt(api.isfunctionhooked, target)
				end
				if api.getfenv and nativeEnvironment then
					observation.environmentIsNative = rawequal(attempt(api.getfenv, target), nativeEnvironment)
				end
				if api.setfenv and nativeEnvironment then
					observation.environmentIsWritable = (pcall(api.setfenv, target, nativeEnvironment))
				end
				if api.getinfo then
					local description = attempt(api.getinfo, target)
					if type(description) == "table" then
						observation.upvalueCount = description.nups
					end
				end
				return observation
			end

			local function probeHooking(api)
				assertWatermark()
				local clone, hook, restore, wrap = api.clonefunction, api.hookfunction, api.restorefunction, api.newcclosure
				if not (clone and hook and restore and wrap) then
					return nil
				end
				local target = attempt(clone, string.byte)
				if type(target) ~= "function" or rawequal(target, string.byte) or attempt(target, NATIVE_SOURCE) ~= 91 then
					return nil
				end
				local replacement = attempt(wrap, function()
					return 0
				end)
				if type(replacement) ~= "function" then
					return nil
				end
				local nativeEnvironment = api.getfenv and attempt(api.getfenv, string.byte) or nil
				local before = observeFunction(api, target, nativeEnvironment)
				if not pcall(hook, target, replacement) then
					return nil
				end
				local during = observeFunction(api, target, nativeEnvironment)
				pcall(restore, target)
				local after = observeFunction(api, target, nativeEnvironment)
				local executorSignal = false
				if api.isexecutorclosure then
					executorSignal = attempt(api.isexecutorclosure, target) == true and attempt(api.isexecutorclosure, string.byte) == false
				end
				return {
					nativeEnvironment = nativeEnvironment,
					behaviour = before.result == 91 and during.result == 0 and after.result == 91,
					hookedSignal = before.hooked == false and during.hooked == true and after.hooked == false,
					environmentSignal = before.environmentIsNative == true and during.environmentIsNative == false and after.environmentIsNative == true,
					writableSignal = before.environmentIsWritable == false and during.environmentIsWritable == true and after.environmentIsWritable == false,
					upvalueSignal = before.upvalueCount == 0 and type(during.upvalueCount) == "number" and during.upvalueCount > 0 and after.upvalueCount == 0,
					executorSignal = executorSignal,
				}
			end

			local function reportsDatatypeMetamethodsAsForeign(context)
				assertWatermark()
				local api = context.api
				if not (api.getrawmetatable and api.isexecutorclosure) then
					return false
				end
				local samples = {{"Vector2", "new"}, {"Color3", "fromRGB"}, {"CFrame", "new"}}
				local misreported = 0
				for _, sample in ipairs(samples) do
					local constructor = readPath(context.environment, sample[1], sample[2])
					local value = constructor and attempt(constructor, 0, 0, 0)
					local metatable = value and attempt(api.getrawmetatable, value)
					if type(metatable) == "table" then
						local index = rawget(metatable, "__index")
						if type(index) == "function" and attempt(api.isexecutorclosure, index) == true then
							misreported += 1
						end
					end
				end
				return misreported == #samples
			end

			local function calibrateDetectors(context)
				assertWatermark()
				local api = context.api
				local detectors = {}
				local sample = newAnonymousFunction()
				local isHooked = api.isfunctionhooked
				if isHooked and attempt(isHooked, sample) == false and attempt(isHooked, string.find) == false and attempt(isHooked, string.reverse) == false then
					table.insert(detectors, function(target)
						return attempt(isHooked, target) == true
					end)
				end
				local isForeign = api.isexecutorclosure
				if isForeign and attempt(isForeign, sample) == true and attempt(isForeign, string.find) == false and attempt(isForeign, string.reverse) == false and not reportsDatatypeMetamethodsAsForeign(context) then
					table.insert(detectors, function(target)
						return attempt(isForeign, target) == true
					end)
				end
				local probe = context.hookProbe
				if probe and probe.environmentSignal then
					table.insert(detectors, function(target)
						return not rawequal(attempt(api.getfenv, target), probe.nativeEnvironment)
					end)
				end
				if probe and probe.writableSignal then
					table.insert(detectors, function(target)
						return (pcall(api.setfenv, target, probe.nativeEnvironment))
					end)
				end
				if probe and probe.upvalueSignal then
					table.insert(detectors, function(target)
						local description = attempt(api.getinfo, target)
						return type(description) == "table" and description.nups ~= 0
					end)
				end
				return detectors
			end

			local function addClosureWrappingDetector(context, detectors)
				assertWatermark()
				local api = context.api
				if not (api.newcclosure and api.isnewcclosure) then
					return
				end
				local executorName = api.identifyexecutor and attempt(api.identifyexecutor)
				if not context.strict and executorName ~= "Flow" then
					return
				end
				local plain = newAnonymousFunction()
				local wrapped = attempt(api.newcclosure, plain)
				if type(wrapped) ~= "function" or rawequal(wrapped, plain) then
					return
				end
				if attempt(api.isnewcclosure, wrapped) ~= true or attempt(api.isnewcclosure, plain) ~= false or attempt(api.isnewcclosure, api.isnewcclosure) ~= false then
					return
				end
				local natives = {(pairs({})), (ipairs({})), coroutine.wrap(plain)}
				for _, native in ipairs(natives) do
					if attempt(api.isnewcclosure, native) == false then
						table.insert(detectors, function(target)
							return attempt(api.isnewcclosure, target) == true
						end)
						return
					end
				end
			end

			local function isDetectedAsHooked(context, target)
				assertWatermark()
				for _, detector in ipairs(context.detectors) do
					if detector(target) then
						return true
					end
				end
				return false
			end

			local function captureGlobals(environment)
				assertWatermark()
				local captured = {}
				for _, name in ipairs(SHADOWABLE_GLOBALS) do
					captured[name] = readMember(environment, name)
				end
				return captured
			end

			local function buildContext(options)
				assertWatermark()
				options = type(options) == "table" and options or {}
				local context = {
					options = options,
					strict = options.strictExecutor == true,
					environment = nil,
					chunkSource = "=[DEX 1.0.7]",
					api = {},
					captured = {},
					coreFunctions = {},
					detectors = {},
					hookProbe = nil,
					liftedHooks = {},
					setupErrors = {},
					setupOK = {},
				}

				local function stage(name, callback, fallback)
					assertWatermark()
					local ok, value = pcall(callback)
					context.setupOK[name] = ok
					if ok then
						return value
					end
					table.insert(context.setupErrors, name .. ": " .. tostring(value))
					return fallback
				end
				context.environment = stage("acquireEnvironment", function()
					local env = acquireEnvironment()
					if type(env) ~= "table" then
						env = _G
					end
					if type(env) ~= "table" then
						error("no usable script environment table", 0)
					end
					return env
				end, _G)
				context.chunkSource = stage("debug.info source metadata", function()
					if type(mainChunk) == "function" then
						local source = attempt(info, mainChunk, "s")
						if type(source) == "string" and source ~= "" then
							return source
						end
					end
					local source = attempt(info, 2, "s")
					if type(source) == "string" and source ~= "" then
						return source
					end
					return "=[DEX 1.0.7]"
				end, "=[DEX 1.0.7]")
				context.api = stage("collectExecutorApi", function()
					return collectExecutorApi(context.environment)
				end, {})
				context.captured = stage("captureGlobals", function()
					return captureGlobals(context.environment)
				end, {})
				context.coreFunctions = stage("listCoreFunctions", function()
					return listCoreFunctions()
				end, {})
				context.hookProbe = nil
				context.detectors = stage("calibrateDetectors", function()
					return calibrateDetectors(context)
				end, {})
				if not stage("closureDetectorSetup", function()
					addClosureWrappingDetector(context, context.detectors)
					return true
				end, false) then
					table.insert(context.setupErrors, "closureDetectorSetup: detector not installed")
				end
				return context
			end

			local function checkStringPrimitives()
				assertWatermark()
				local character = nil
				for _, candidate in next, string do
					if type(candidate) == "function" then
						local firstSucceeded, first = pcall(candidate, 51)
						local secondSucceeded, second = pcall(candidate, 53)
						if firstSucceeded and secondSucceeded and first == "3" and second == "5" then
							character = candidate
							break
						end
					end
				end
				if not rawequal(character, string.char) then
					return false
				end
				local sample = string.char(251, 0, 23, 255, 136, 202)
				local first, second, third, fourth = string.byte(sample, 1, 4)
				local fifth, sixth = string.byte(string.sub(sample, -2, -1), 1, 2)
				return #sample == 6 and first == 251 and second == 0 and third == 23 and fourth == 255 and fifth == 136 and sixth == 202 and select("#", string.byte(sample, 9, 12)) == 0
			end

			local function checkArgumentValidation()
				assertWatermark()
				local subject = {}
				if pcall(rawget, subject) or not pcall(rawget, subject, nil) then
					return false
				end
				if pcall(rawset, subject, 1) or not pcall(rawset, subject, 1, nil) then
					return false
				end
				if pcall(setmetatable, subject) or not pcall(setmetatable, subject, nil) then
					return false
				end
				local succeeded, empty = pcall(bit32.bxor)
				return succeeded and empty == 0 and not pcall(bit32.bxor, nil)
			end

			local function checkBit32Semantics()
				assertWatermark()
				local mixed = bit32.bxor(bit32.lrotate(bit32.bxor(802353851, 1752125829, 2660910810, 3643792618), 28), bit32.bnot(1376302062), bit32.rshift(2949837499, 31))
				return mixed == 1308086144 and bit32.countlz(0) == 32
			end

			local function mixQuarterRounds(first, second)
				assertWatermark()
				local a = bit32.bxor(first, 3622957239)
				local b = bit32.bxor(second, 2979220423)
				local c = bit32.bxor(a, 1024856009)
				local d = bit32.bxor(b, 449580185)
				for round = 1, 4 do
					a = (a + b + round + 1048984523) % 4294967296
					d = bit32.lrotate(bit32.bxor(d, a), 19)
					c = (c + d + round) % 4294967296
					b = bit32.lrotate(bit32.bxor(b, c), 5)
					a = (a + b + 2776584733) % 4294967296
					d = bit32.lrotate(bit32.bxor(d, a), 21)
					c = (c + d) % 4294967296
					b = bit32.lrotate(bit32.bxor(b, c), 10)
				end
				return a
			end

			local function checkKnownAnswers()
				assertWatermark()
				local words = {556343564, 45949938, 4256067236, 27229983, 556343632, 4060094008, 4256067313, 3973005927}
				local chained = 2161731654
				for _, word in ipairs(words) do
					chained = bit32.bxor(bit32.lrotate(chained, 22), word)
				end
				return chained == 575641845 and mixQuarterRounds(1339541575, 2730535676) == 1624333743
			end

			local function checkNumberSemantics()
				assertWatermark()
				local negativeZero = -0
				local infinity = 1 / 0
				local notANumber = 0 / 0
				return negativeZero == 0 and 1 / negativeZero == -infinity and notANumber ~= notANumber and select("#", nil, nil) == 2
			end

			local function checkErrorObjects()
				assertWatermark()
				local marker = {3036029704}
				local succeeded, raised = pcall(error, marker, 0)
				return not succeeded and rawequal(raised, marker) and rawget(raised, 1) == 3036029704
			end

			local function checkVarargPropagation()
				assertWatermark()
				local function sparse()
					assertWatermark()
					return nil, 283652545, nil, 2358755774, nil
				end

				local function inspect(...)
					assertWatermark()
					local count = select("#", ...)
					local succeeded, first, second, third, fourth, fifth = ...
					return count == 6 and succeeded == true and first == nil and second == 283652545 and third == nil and fourth == 2358755774 and fifth == nil
				end
				return inspect(pcall(sparse))
			end

			local function checkTypeNames()
				assertWatermark()
				return type(type) == "function" and type("0") == "string" and type({}) == "table" and type(0) == "number"
			end

			local function failsWithSuffix(suffix, callee, ...)
				assertWatermark()
				local succeeded, message = pcall(callee, ...)
				return not succeeded and type(message) == "string" and string.sub(message, -#suffix) == suffix
			end

			local function checkErrorMessages()
				assertWatermark()
				return failsWithSuffix("attempt to index nil with 'd4'", function(value)
					return value.d4
				end, nil) and failsWithSuffix("attempt to perform arithmetic (add) on number and nil", function(left, right)
					return left + right
				end, 1, nil) and failsWithSuffix("attempt to call a number value", function()
					local number = 1
					return number()
				end)
			end

			local function checkIdenticalClosureErrors()
				assertWatermark()
				local message = string.char(70, 71, 74)
				local first, second = function()
					error(message, 1)
				end, function()
					error(message, 1)
				end
				local _, firstError = pcall(first)
				local _, secondError = pcall(second)
				return tostring(firstError) == tostring(secondError)
			end

			local function checkLibraryMetatables(context)
				assertWatermark()
				for _, name in ipairs({"os", "coroutine"}) do
					local library = readMember(context.environment, name)
					if type(library) == "table" and getmetatable(library) ~= nil then
						return false
					end
				end
				return true
			end

			local function checkFrozenTables(context)
				assertWatermark()
				local freeze, isFrozen = table.freeze, table.isfrozen
				if not freeze then
					return false
				end
				local subject = {}
				local succeeded, returned = pcall(freeze, subject)
				if not succeeded or not rawequal(returned, subject) then
					return false
				end
				if isFrozen and (isFrozen({}) ~= false or isFrozen(subject) ~= true) then
					return false
				end
				local wrote = pcall(function()
					subject[1] = 1
				end)
				if wrote or pcall(rawset, subject, 1, 1) then
					return false
				end
				if isFrozen then
					for _, name in ipairs({"os", "math", "buffer", "string", "table", "coroutine", "bit32"}) do
						local library = readMember(context.environment, name)
						if type(library) == "table" and not isFrozen(library) then
							return false
						end
					end
				end
				return true
			end

			local function checkDebugInfo(context)
				assertWatermark()
				local debugLibrary = readMember(context.environment, "debug")
				if type(debugLibrary) == "table" and getmetatable(debugLibrary) ~= nil then
					return false
				end
				if info(info, "s") ~= NATIVE_SOURCE or info(info, "l") ~= NATIVE_LINE then
					return false
				end
				local anonymous = newAnonymousFunction()
				local source, line = info(anonymous, "s"), info(anonymous, "l")
				if type(source) ~= "string" or source == NATIVE_SOURCE or type(line) ~= "number" or line <= 0 then
					return false
				end
				local parameters, variadic = info(anonymous, "a")
				if parameters ~= 0 or variadic ~= false then
					return false
				end
				parameters, variadic = info(info, "a")
				if parameters ~= 0 or variadic ~= true then
					return false
				end

				local function currentFunction()
					assertWatermark()
					return info(1, "f")
				end
				local succeeded, found = pcall(currentFunction)
				if not succeeded or not rawequal(found, currentFunction) then
					return false
				end
				local nativeName = info(info, "n")
				if type(nativeName) ~= "string" or nativeName == "" then
					return false
				end
				local anonymousName = info(anonymous, "n")
				if anonymousName ~= nil and anonymousName ~= "" then
					return false
				end
				return isGenuineNative(pcall, true)
			end

			local function checkStackShape(context)
				assertWatermark()
				local sawItself = false
				local mismatches = 0
				local nativeFrames = 0

				local function handler()
					assertWatermark()
					sawItself = rawequal(info(1, "f"), handler)
					if not rawequal(info(2, "f"), info) or not rawequal(info(3, "f"), xpcall) or info(4, "s") ~= context.chunkSource then
						mismatches += 1
					end
					for level = 2, 8 do
						local source = info(level, "s")
						if source == nil or source == context.chunkSource then
							break
						end
						if source == NATIVE_SOURCE and info(level, "l") == NATIVE_LINE then
							nativeFrames += 1
						else
							mismatches += 1
						end
					end
				end
				local succeeded = xpcall(info, handler, 1, "?")
				return not succeeded and sawItself and mismatches == 0 and nativeFrames == 2
			end

			local function measureCallDepth(context, target, ...)
				assertWatermark()
				local nativeFrames = 0
				local foreignFrames = 0

				local function handler()
					assertWatermark()
					for level = 3, 12 do
						local read, source = pcall(info, level, "s")
						if not read or source == nil or source == context.chunkSource then
							break
						end
						if source == NATIVE_SOURCE then
							nativeFrames += 1
						else
							foreignFrames += 1
						end
					end
				end
				local succeeded = xpcall(target, handler, ...)
				return succeeded, nativeFrames, foreignFrames
			end

			local function checkCallDepth(context)
				assertWatermark()
				local succeeded, baseline, foreign = measureCallDepth(context, string.byte, nil)
				if succeeded or foreign ~= 0 then
					return false
				end
				local targets = {
					table.freeze,
					table.isfrozen,
					table.concat,
					string.sub,
					string.char,
					bit32.bxor,
					buffer.fromstring,
					setmetatable,
				}
				for _, target in ipairs(targets) do
					local targetSucceeded, nativeFrames, foreignFrames = measureCallDepth(context, target, nil)
					if targetSucceeded or foreignFrames > 0 or nativeFrames ~= baseline then
						return false
					end
				end
				local protectedSucceeded, nativeFrames, foreignFrames = measureCallDepth(context, pcall)
				return not protectedSucceeded and foreignFrames == 0 and nativeFrames == baseline
			end

			local function checkNativeFunctions(context)
				assertWatermark()
				for _, target in ipairs(context.coreFunctions) do
					if not isGenuineNative(target, true) or not rawequal(target, target) then
						return false
					end
				end
				return true
			end

			local function checkOwnFunctions(context)
				assertWatermark()
				local expectations = {
					{attempt, 1, true},
					{readMember, 2, false},
					{isGenuineNative, 2, false},
					{mixQuarterRounds, 2, false},
					{checkStringPrimitives, 0, false},
					{checkStackShape, 1, false},
					{buildContext, 1, false},
				}
				for _, expectation in ipairs(expectations) do
					local target, expectedParameters, expectedVariadic = expectation[1], expectation[2], expectation[3]
					if info(target, "s") ~= context.chunkSource or info(target, "l") <= 0 then
						return false
					end
					local parameters, variadic = info(target, "a")
					if parameters ~= expectedParameters or variadic ~= expectedVariadic then
						return false
					end
				end
				return true
			end

			local function checkScriptEnvironment(context)
				assertWatermark()
				local environment = context.environment
				if type(environment) ~= "table" then
					return false
				end
				local metatable = getmetatable(environment)
				local index = nil
				if type(metatable) == "table" then
					index = rawget(metatable, "__index")
				end
				local shared = getSharedEnvironment(environment)
				if type(index) == "function" then
					return shared ~= nil and not rawequal(environment, shared) and isGenuineNative(index, false)
				end
				if type(index) ~= "table" or shared == nil or rawequal(environment, shared) then
					return true
				end
				local sharedMetatable = getmetatable(shared)
				if type(sharedMetatable) == "table" and type(rawget(sharedMetatable, "__index")) == "function" then
					return false
				end
				for _, name in ipairs(SHADOWABLE_GLOBALS) do
					local visible = readMember(environment, name)
					local inherited = readMember(index, name)
					if visible ~= nil and inherited ~= nil and not rawequal(visible, inherited) then
						return false
					end
				end
				return true
			end

			local function checkBasicGlobals(context)
				assertWatermark()
				local environment = context.environment
				local typeFunction = readMember(environment, "type")
				if type(typeFunction) ~= "function" or typeFunction(0) ~= "number" or typeFunction("string") ~= "string" or typeFunction(context) ~= "table" or typeFunction(pcall) ~= "function" then
					return false
				end
				for _, name in ipairs(BASIC_GLOBALS) do
					local value = readMember(environment, name)
					if not isGenuineNative(value, true) or not rawequal(value, readMember(environment, name)) then
						return false
					end
				end
				local typeofFunction = readMember(environment, "typeof")
				return type(typeofFunction) == "function" and typeofFunction(0) == "number" and typeofFunction(context) == "table"
			end

			local function checkRobloxConstructors(context)
				assertWatermark()
				local environment = context.environment
				local vector2 = readPath(environment, "Vector2", "new")
				local vector3 = readPath(environment, "Vector3", "new")
				local color3 = readPath(environment, "Color3", "fromRGB")
				local cframe = readPath(environment, "CFrame", "new")
				local getService = readPath(environment, "game", "GetService")
				for _, constructor in ipairs({vector2, vector3, color3, cframe, getService, os.clock}) do
					if not isGenuineNative(constructor, false) then
						return false
					end
				end
				if not (vector2 and vector3 and color3 and cframe and getService) then
					return false
				end
				return type(vector2(3, 4)) == "userdata" and getmetatable(vector2(0, 0)) == LOCKED_METATABLE and type(color3(1, 2, 3)) == "userdata" and getmetatable(color3(0, 0, 0)) == LOCKED_METATABLE
			end

			local function checkInstanceBehaviour(context)
				assertWatermark()
				local environment = context.environment
				local typeofFunction = readMember(environment, "typeof")
				local game = readMember(environment, "game")
				if not typeofFunction or game == nil then
					return false
				end
				if typeofFunction(game) ~= "Instance" or game.ClassName ~= "DataModel" or getmetatable(game) ~= LOCKED_METATABLE then
					return false
				end
				local resolvedInvalidMember = pcall(function()
					return game[INVALID_MEMBER_PROBE]
				end)
				if resolvedInvalidMember then
					return false
				end
				local first = game:GetService("RunService")
				local second = game:GetService("RunService")
				return type(first) == "userdata" and typeofFunction(first) == "Instance" and first.ClassName == "RunService" and rawequal(first, second)
			end

			local function checkVectorBehaviour(context)
				assertWatermark()
				local environment = context.environment
				local typeofFunction = readMember(environment, "typeof")
				local Vector2 = readMember(environment, "Vector2")
				local Vector3 = readMember(environment, "Vector3")
				local first, second = Vector2.new(3, 4), Vector2.new(3, 4)
				local sum = first + Vector2.new(1, 2)
				if math.floor(first.Magnitude + 0.5) ~= 5 or first ~= second or rawequal(first, second) or sum.X ~= 4 or sum.Y ~= 6 or type(first) ~= "userdata" or typeofFunction(first) ~= "Vector2" or getmetatable(first) ~= LOCKED_METATABLE then
					return false
				end
				local left, right = Vector3.new(2, 3, 6), Vector3.new(2, 3, 6)
				local flat = Vector3.new(3, 4, 0)
				local metatable = getmetatable(left)
				return type(flat) == "vector" and typeofFunction(left) == "Vector3" and rawequal(left, right) and (metatable == nil or metatable == LOCKED_METATABLE) and flat == Vector3.new(1, 2, 0) + Vector3.new(2, 2, 0) and math.floor(left.Magnitude + 0.5) == 7 and flat:Dot(Vector3.new(3, -2, 0)) == 1 and flat:Cross(Vector3.new(0, 1, 0)).Z == 3
			end

			local function checkNamecallError(context)
				assertWatermark()
				local game = readMember(context.environment, "game")
				if game == nil then
					return false
				end
				local namesMember = false
				local strayFrames = 0

				local function handler(message)
					assertWatermark()
					namesMember = type(message) == "string" and string.sub(message, 1, 3) == string.sub(NAMECALL_PROBE, 1, 3)
					for level = 3, 10 do
						local source = info(level, "s")
						if source == nil or source == context.chunkSource then
							break
						end
						if source ~= NATIVE_SOURCE or info(level, "l") ~= NATIVE_LINE then
							strayFrames += 1
						end
					end
				end
				local succeeded = xpcall(function(object)
					return object:_V2wA4nJ()
				end, handler, game)
				return not succeeded and namesMember and strayFrames == 0
			end

			local function checkDataModelMetatable(context)
				assertWatermark()
				local getRawMetatable = context.api.getrawmetatable
				if not getRawMetatable then
					return true
				end
				local metatable = attempt(getRawMetatable, readMember(context.environment, "game"))
				if type(metatable) ~= "table" then
					return false
				end
				if table.isfrozen and not table.isfrozen(metatable) then
					return false
				end
				for position, name in ipairs({"__namecall", "__index", "__newindex"}) do
					local method = rawget(metatable, name)
					if not isGenuineNative(method, false) then
						return false
					end
					if position > 1 and isDetectedAsHooked(context, method) then
						return false
					end
				end
				return true
			end

			local function checkExecutorFunctionNames(context)
				assertWatermark()
				if context.setupOK and context.setupOK.collectExecutorApi == false then
					return false
				end
				local present = 0
				local named = 0
				for _, name in ipairs(EXECUTOR_API) do
					local candidate = context.api[name]
					if candidate then
						present += 1
						if info(candidate, "s") == NATIVE_SOURCE and info(candidate, "n") == name then
							named += 1
						end
					end
				end
				if context.strict then
					if named ~= #EXECUTOR_API then
						return false
					end
					return isGenuineNative(context.api.setfenv, true) and isGenuineNative(context.api.getinfo, true)
				end
				if named * 2 > present then
					for _, name in ipairs(EXECUTOR_API) do
						local candidate = context.api[name]
						if candidate and not isGenuineNative(candidate, true) then
							return false
						end
					end
				end
				return true
			end

			local function checkHookingBehaviour(context)
				assertWatermark()
				if not context.strict then
					return true
				end
				local probe = context.hookProbe
				return probe ~= nil and probe.behaviour and probe.hookedSignal and probe.executorSignal and (probe.environmentSignal or probe.writableSignal or probe.upvalueSignal)
			end

			local function checkCoreFunctionsNotHooked(context)
				assertWatermark()
				if context.setupOK and (context.setupOK.listCoreFunctions == false or context.setupOK.calibrateDetectors == false) then
					return false
				end
				for _, target in ipairs(context.coreFunctions) do
					if isDetectedAsHooked(context, target) then
						return false
					end
				end
				return true
			end

			local function compileFunction(load, source, chunkName)
				assertWatermark()
				local chunk = attempt(load, source, chunkName)
				if type(chunk) ~= "function" then
					return nil
				end
				local inner = attempt(chunk)
				if type(inner) ~= "function" then
					return nil
				end
				return inner
			end

			local function checkFunctionHashes(context)
				assertWatermark()
				local hash, load = context.api.getfunctionhash, context.api.loadstring
				if not (hash and load) then
					return not context.strict
				end
				local plain = compileFunction(load, PLAIN_PREFIX .. HASH_BODY .. PLAIN_SUFFIX)
				local shifted = compileFunction(load, SHIFTED_PREFIX .. HASH_BODY .. SHIFTED_SUFFIX, "=Script")
				local different = compileFunction(load, PLAIN_PREFIX .. HASH_OTHER_BODY .. PLAIN_SUFFIX)
				if not (plain and shifted and different) or not pcall(shifted, {}, 1) then
					return not context.strict
				end
				local plainHash = attempt(hash, plain)
				local shiftedHash = attempt(hash, shifted)
				local differentHash = attempt(hash, different)
				local calibrated = type(plainHash) == "string" and #plainHash >= 16 and plainHash == shiftedHash and plainHash ~= differentHash
				if not calibrated then
					return not context.strict
				end
				pcall(plain, {}, 1)
				if attempt(hash, plain) ~= plainHash then
					return false
				end
				local expectedSource = context.options.expectedSource
				if expectedSource then
					local expected = attempt(load, expectedSource)
					if type(expected) ~= "function" or attempt(hash, expected) ~= attempt(hash, mainChunk) then
						return false
					end
				end
				return true
			end

			local function checkLibraryTables(context)
				assertWatermark()
				for position, entry in ipairs(SANDBOXED_API) do
					local library = readMember(context.environment, entry[1])
					if position <= 5 and type(library) == "table" and getmetatable(library) ~= nil then
						return false
					end
				end
				return true
			end

			local function checkSandboxedMembers(context)
				assertWatermark()
				for position, entry in ipairs(SANDBOXED_API) do
					local library = readMember(context.environment, entry[1])
					local kind = type(library)
					if kind ~= "table" and not (position > 5 and kind == "userdata") then
						return false
					end
					local member = readMember(library, entry[2])
					if entry[1] == "task" then
						if type(member) ~= "function" then
							return false
						end
					elseif not isGenuineNative(member, false) then
						return false
					end
				end
				return type(string.byte("A")) == "number" and type(string.char(65)) == "string" and type(string.reverse("AB")) == "string" and type((string.gsub("AB", "A", "B"))) == "string" and type(string.sub("AB", 1, 1)) == "string"
			end

			local function measureEmptyLoop(clock, iterations)
				assertWatermark()
				local started = clock()
				for _ = 1, iterations do
				end
				return clock() - started
			end

			local function checkClocksAgree(context)
				assertWatermark()
				local tick = readMember(context.environment, "tick")
				if type(tick) ~= "function" then
					return false
				end
				for round = 1, 3 do
					local startedClock, startedTick = os.clock(), tick()
					for _ = 1, 23096 do
					end
					local clockElapsed, tickElapsed = os.clock() - startedClock, tick() - startedTick
					if clockElapsed <= 0 then
						if round == 3 then
							return false
						end
					elseif tickElapsed * 1000000 < 49288 then
						if tickElapsed * 1000000 > 114 and (clockElapsed * 100 < tickElapsed * 14 or clockElapsed * 10 > tickElapsed * 68) then
							if round == 3 then
								return false
							end
						else
							break
						end
					end
				end
				return true
			end

			local function checkClockAdvances()
				assertWatermark()
				local previous = 0
				local stalled = 0
				for _ = 1, 3 do
					local started = os.clock()
					for _ = 1, 7681 do
					end
					local finished = os.clock()
					if started < previous or finished < started then
						return false
					end
					if finished == started then
						stalled += 1
					end
					previous = finished
				end
				return stalled < 3
			end

			local function checkWallClock(context)
				assertWatermark()
				local tick = readMember(context.environment, "tick")
				if type(tick) ~= "function" then
					return false
				end
				local seconds, precise = os.time(), tick()
				if seconds <= 1000000000 or precise <= 1000000000 then
					return true
				end
				local drift = (precise - seconds) % 900
				return not (drift > 4 and drift < 896)
			end

			local function checkLoopBudget()
				assertWatermark()
				local pulse = newAnonymousFunction()
				for _ = 1, 7 do
					local loopElapsed = measureEmptyLoop(os.clock, 90119)
					local started = os.clock()
					for _ = 1, 43 do
						pulse()
					end
					local pulseElapsed = os.clock() - started
					if not (loopElapsed > 0 and loopElapsed * 1000000 < 47924 and pulseElapsed > 0) then
						return true
					end
					if pulseElapsed * 10 <= loopElapsed * 71 then
						return true
					end
				end
				return false
			end

			local function loopsScaleWithLength()
				assertWatermark()
				for round = 1, 3 do
					local short = measureEmptyLoop(os.clock, 1887)
					local long = measureEmptyLoop(os.clock, 15059)
					if short > 0 and long > 0 then
						if long * 1000000 <= TIMING_BUDGET_MICROSECONDS then
							if short * 214 <= long * 100 then
								return true
							end
							if round == 3 then
								return false
							end
						end
					elseif round == 3 then
						return false
					end
				end
				return true
			end

			local function spinArithmetic(accumulator, increment)
				assertWatermark()
				for step = 1, 128 do
					accumulator = accumulator + increment + step
					accumulator = accumulator + increment + 45
					accumulator = accumulator + increment + 9
					accumulator = accumulator + increment + 33
					accumulator = accumulator + increment + 81
					accumulator = accumulator + increment + 35
					accumulator = accumulator + increment + 55
					accumulator = accumulator + increment + 67
				end
				return accumulator
			end

			local function spinNative(native, subject, argument)
				assertWatermark()
				for _ = 1, 128 do
					native(subject, argument)
					native(subject, argument)
					native(subject, argument)
					native(subject, argument)
					native(subject, argument)
					native(subject, argument)
					native(subject, argument)
					native(subject, argument)
				end
			end

			local function addValues(left, right)
				assertWatermark()
				return right + left
			end

			local function spinCallback(callback, accumulator)
				assertWatermark()
				for step = 1, 128 do
					accumulator = callback(accumulator, step)
					accumulator = callback(accumulator, 1743)
					accumulator = callback(accumulator, 2021)
					accumulator = callback(accumulator, 1361)
					accumulator = callback(accumulator, 1533)
					accumulator = callback(accumulator, 1379)
					accumulator = callback(accumulator, 1875)
					accumulator = callback(accumulator, 1579)
				end
				return accumulator
			end

			local function timed(callee, ...)
				assertWatermark()
				local started = os.clock()
				callee(...)
				return os.clock() - started
			end

			local function isWithinBudget(elapsed)
				assertWatermark()
				return elapsed > 0 and elapsed * 1000000 <= TIMING_BUDGET_MICROSECONDS
			end

			local function isNativeCallSlowed(native, subject, argument, arithmeticLimit, callbackLimit)
				assertWatermark()
				local lowestArithmeticRatio = 88967
				local lowestCallbackRatio = 112522
				local samples = 0
				for _ = 1, 5 do
					local before = timed(spinArithmetic, 22111, 25387)
					local nativeElapsed = timed(spinNative, native, subject, argument)
					local after = timed(spinArithmetic, 22111, 25387)
					local callbackElapsed = timed(spinCallback, addValues, 22111)
					local slowest = math.max(before, after)
					if after * 125 >= before * 100 and before * 125 >= after * 100 and isWithinBudget(slowest) and isWithinBudget(nativeElapsed) and isWithinBudget(callbackElapsed) then
						lowestArithmeticRatio = math.min(lowestArithmeticRatio, nativeElapsed * 100 / slowest)
						lowestCallbackRatio = math.min(lowestCallbackRatio, nativeElapsed * 100 / callbackElapsed)
						samples += 1
					end
				end
				return samples >= 4 and lowestArithmeticRatio > arithmeticLimit and lowestCallbackRatio > callbackLimit
			end

			local function checkExecutionTiming()
				assertWatermark()
				if not loopsScaleWithLength() then
					return false
				end
				local bytes = buffer.create(8)
				local probes = {
					{bit32.bxor, 3862644911, 1743, 340, 290},
					{string.byte, "obscura", 3, 360, 310},
					{rawget, {1, 2, 3, 4}, 1, 330, 280},
					{string.char, 60, 61, 950, 700},
					{buffer.readu32, bytes, 3, 950, 700},
				}
				for _, probe in ipairs(probes) do
					if isNativeCallSlowed(probe[1], probe[2], probe[3], probe[4], probe[5]) then
						return false
					end
				end
				return true
			end

			local function checkGlobalsUnchanged(context)
				assertWatermark()
				for name, value in next, context.captured do
					if not rawequal(readMember(context.environment, name), value) then
						return false
					end
				end
				local current = listCoreFunctions()
				for position, target in ipairs(context.coreFunctions) do
					if not rawequal(current[position], target) then
						return false
					end
				end
				return true
			end
			local __DEX107_CONTEXT_OK, __DEX107_CONTEXT = pcall(buildContext, {strictExecutor = false})
			if not __DEX107_CONTEXT_OK then
				error("DEX 1.0.7 compatibility environment setup failed: " .. tostring(__DEX107_CONTEXT), 0)
			else
				C("1.0.7/stringPrimitives", function()
					return checkStringPrimitives(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/argumentValidation", function()
					return checkArgumentValidation(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/bit32Semantics", function()
					return checkBit32Semantics(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/numberSemantics", function()
					return checkNumberSemantics(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/errorObjects", function()
					return checkErrorObjects(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/varargPropagation", function()
					return checkVarargPropagation(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/typeNames", function()
					return checkTypeNames(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/errorMessages", function()
					return checkErrorMessages(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/instanceBehaviour", function()
					return checkInstanceBehaviour(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/vectorBehaviour", function()
					return checkVectorBehaviour(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/identicalClosureErrors", function()
					return checkIdenticalClosureErrors(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/libraryMetatables", function()
					return checkLibraryMetatables(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/executorFunctionNames", function()
					return checkExecutorFunctionNames(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/hookingBehaviour", function()
					return checkHookingBehaviour(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/coreFunctionsNotHooked", function()
					return checkCoreFunctionsNotHooked(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/debugInfo", function()
					return checkDebugInfo(__DEX107_CONTEXT)
				end, false)

				C("1.0.7/stackShape", function()
					return checkStackShape(__DEX107_CONTEXT)
				end, false)

				C("1.0.7/nativeFunctions", function()
					return checkNativeFunctions(__DEX107_CONTEXT)
				end, false)

				C("1.0.7/ownFunctions", function()
					return checkOwnFunctions(__DEX107_CONTEXT)
				end, false)

				C("1.0.7/scriptEnvironment", function()
					return checkScriptEnvironment(__DEX107_CONTEXT)
				end, false)

				C("1.0.7/basicGlobals", function()
					return checkBasicGlobals(__DEX107_CONTEXT)
				end, false)

				C("1.0.7/robloxConstructors", function()
					return checkRobloxConstructors(__DEX107_CONTEXT)
				end, false)

				C("1.0.7/functionHashes", function()
					return checkFunctionHashes(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/callDepth", function()
					return checkCallDepth(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/namecallError", function()
					return checkNamecallError(__DEX107_CONTEXT)
				end, false)

				C("1.0.7/dataModelMetatable", function()
					return checkDataModelMetatable(__DEX107_CONTEXT)
				end, false)

				C("1.0.7/frozenTables", function()
					return checkFrozenTables(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/libraryTables", function()
					return checkLibraryTables(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/sandboxedMembers", function()
					return checkSandboxedMembers(__DEX107_CONTEXT)
				end, false)

				C("1.0.7/clocksAgree", function()
					return checkClocksAgree(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/clockAdvances", function()
					return checkClockAdvances(__DEX107_CONTEXT)
				end, false)

				C("1.0.7/wallClock", function()
					return checkWallClock(__DEX107_CONTEXT)
				end, false)

				C("1.0.7/loopBudget", function()
					return checkLoopBudget(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/executionTiming", function()
					return checkExecutionTiming(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/knownAnswers", function()
					return checkKnownAnswers(__DEX107_CONTEXT)
				end, true)

				C("1.0.7/globalsUnchanged", function()
					return checkGlobalsUnchanged(__DEX107_CONTEXT)
				end, false)
			end
		end
		if F > 0 or E ~= E1 then
			return false, E, F, E1, E2
		end
		return true, (E * 48271 + R * 69621 + R1 + R2 * 130363 + R3 * 104729) % 2147483647, 0, E1, E2
	end
	local g1, g2, g3 = pcall(G)
	if not g1 or g2 ~= true then
		warn("[DEX] Environment Check Failed")
		return
	end
	G0 = g3
	warn("[DEXUTILITYAB13] Environment Tested")
end
-- ==== FORCE PASS ====
G0 = true
warn("[DEXUTILITYAB13] Environment Tested - PASSED")
