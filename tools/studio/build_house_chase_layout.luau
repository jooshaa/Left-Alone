-- Run in the local house test place's Edit DataModel.
assert(game.PlaceId == 0, "Use an unpublished local test place")
local versionName = "LeftAloneChaseLayoutV2"
assert(not workspace:FindFirstChild(versionName), "The chase layout already exists")

local origin = Vector3.new(260, 0, 0)
local model = Instance.new("Model")
model.Name = versionName
local geometry = Instance.new("Folder", model)
geometry.Name = "Architecture"
local slots = Instance.new("Folder", model)
slots.Name = "TrapSlotPreview"

local palette = {
	snow = Color3.fromRGB(199, 216, 232),
	wood = Color3.fromRGB(140, 100, 72),
	wall = Color3.fromRGB(198, 177, 150),
	brick = Color3.fromRGB(149, 71, 61),
	blue = Color3.fromRGB(63, 113, 150),
	green = Color3.fromRGB(66, 131, 104),
	gold = Color3.fromRGB(230, 171, 67),
}

local function part(parent, name, location, size, color)
	local object = Instance.new("Part")
	object.Name = name
	object.Anchored = true
	object.CanTouch = false
	object.Size = size
	object.Position = origin + location
	object.Color = color
	object.TopSurface = Enum.SurfaceType.Smooth
	object.BottomSurface = Enum.SurfaceType.Smooth
	object.Parent = parent
	return object
end

-- One wall edge may have several full-height openings.
local function wall(name, axis, fixed, first, last, base, color, openings)
	local function section(a, b)
		if b - a < 0.05 then
			return
		end
		local center = (a + b) / 2
		if axis == "X" then
			part(geometry, name, Vector3.new(center, base + 6.5, fixed), Vector3.new(b - a, 13, 1), color)
		else
			part(geometry, name, Vector3.new(fixed, base + 6.5, center), Vector3.new(1, 13, b - a), color)
		end
	end
	local cursor = first
	for _, opening in openings do
		section(cursor, opening[1])
		cursor = opening[2]
	end
	section(cursor, last)
end

part(geometry, "Snow yard", Vector3.new(0, -0.8, 3), Vector3.new(166, 1.6, 174), palette.snow)
part(geometry, "Ground floor", Vector3.new(0, 0.25, 0), Vector3.new(108, 0.5, 120), palette.wood)

-- The upstairs deck wraps around two 12-stud-wide stair openings.
local function deck(name, x0, x1, z0, z1)
	part(geometry, name, Vector3.new((x0 + x1) / 2, 13.5, (z0 + z1) / 2),
		Vector3.new(x1 - x0, 1, z1 - z0), palette.wood)
end
deck("Upper central hall", -30, 30, -60, 60)
deck("West side gallery", -54, -42, -60, 60)
deck("East side gallery", 42, 54, -60, 60)
for _, bounds in {{-42, -30}, {30, 42}} do
	deck("Stair landing front", bounds[1], bounds[2], -60, -16)
	deck("Stair landing rear", bounds[1], bounds[2], 16, 60)
end
deck("Rear balcony", -17, 17, 60, 70)

local function ramp(name, bottom, top, width, color)
	local run = top - bottom
	local midpoint = (top + bottom) / 2
	local rampPart = part(geometry, name, midpoint, Vector3.new(width, 0.5, run.Magnitude), color)
	rampPart.CFrame = CFrame.lookAt(origin + midpoint, origin + top) * CFrame.new(0, -0.25, 0)
end
ramp("West staircase", Vector3.new(-36, 0.5, -16), Vector3.new(-36, 14, 16), 12, palette.blue)
ramp("East staircase", Vector3.new(36, 0.5, 16), Vector3.new(36, 14, -16), 12, palette.blue)
ramp("Garden staircase", Vector3.new(0, 0, 87), Vector3.new(0, 14, 70), 12, palette.green)

-- Outside entries at the front, both sides and the rear. Upstairs there's
-- a third way to change levels through the garden balcony.
wall("Front exterior", "X", -60, -54, 54, 0.5, palette.brick, {{-7, 7}})
wall("Rear exterior", "X", 60, -54, 54, 0.5, palette.brick, {{-35, -24}, {22, 34}})
wall("West exterior", "Z", -54, -59.5, 59.5, 0.5, palette.brick, {{16, 28}})
wall("East exterior", "Z", 54, -59.5, 59.5, 0.5, palette.brick, {{-35, -23}})
wall("Upper front exterior", "X", -60, -54, 54, 14, palette.brick, {})
wall("Upper rear exterior", "X", 60, -54, 54, 14, palette.brick, {{-7, 7}})
wall("Upper west exterior", "Z", -54, -59.5, 59.5, 14, palette.brick, {})
wall("Upper east exterior", "Z", 54, -59.5, 59.5, 14, palette.brick, {})

for _, level in {0.5, 14} do
	-- Short walls create rooms with two approaches and interrupt long sightlines.
	wall("West rooms", "Z", -19, -53, 51, level, palette.wall,
		{{-38, -27}, {-9, 3}, {21, 32}})
	wall("East rooms", "Z", 19, -51, 53, level, palette.wall,
		{{-33, -22}, {-3, 9}, {26, 37}})
	wall("Front crosswall", "X", -22, -53, 53, level, palette.wall,
		{{-48, -34}, {-19.5, -18.5}, {-11, 2}, {18.5, 19.5}, {25, 40}})
	wall("Rear crosswall", "X", 23, -53, 53, level, palette.wall,
		{{-43, -29}, {-19.5, -18.5}, {-2, 11}, {18.5, 19.5}, {34, 48}})
end

for _, x in {-42, -30, 30, 42} do
	part(geometry, "Stair well rail", Vector3.new(x, 15.5, 0), Vector3.new(0.35, 3, 31.5), palette.blue)
end
for _, x in {-16.8, 16.8} do
	part(geometry, "Balcony rail", Vector3.new(x, 15.5, 65), Vector3.new(0.35, 3, 10), palette.green)
end
for _, x in {-11.5, 11.5} do
	part(geometry, "Balcony edge rail", Vector3.new(x, 15.5, 69.8), Vector3.new(10.5, 3, 0.35), palette.green)
end

local locations = {
	{"Foyer", -9, -47, 0.5}, {"West parlor", -25, -33, 0.5},
	{"East room", 28, -30, 0.5}, {"West stair", -28, -15, 0.5},
	{"East stair", 43, 14, 0.5}, {"Mudroom", 25, 46, 0.5},
	{"Rear terrace", -27, 65, 0}, {"Side path", 60, -26, 0},
	{"Upper front gallery", 8, -45, 14}, {"Upper west landing", -43, 19, 14},
	{"Upper east landing", 43, -20, 14}, {"Upper rear hall", -10, 46, 14},
	{"Garden balcony", -10, 65, 14}, {"Upper side room", 28, 39, 14},
}

for _, entry in locations do
	local name, x, z, y = table.unpack(entry)
	local slot = part(slots, name, Vector3.new(x, y + 0.12, z), Vector3.new(3, 0.22, 3), palette.gold)
	slot.Material = Enum.Material.Neon
	slot.CanCollide = false
	slot.CanQuery = false
end

for _, y in {10, 23} do
	for _, position in {Vector3.new(-33, y, -37), Vector3.new(33, y, -37),
		Vector3.new(-33, y, 38), Vector3.new(33, y, 38), Vector3.new(0, y, 0)} do
		local holder = part(geometry, "Layout light", position, Vector3.one, palette.gold)
		holder.Transparency = 1
		holder.CanCollide = false
		holder.CanQuery = false
		local light = Instance.new("PointLight", holder)
		light.Color = Color3.fromRGB(255, 221, 180)
		light.Range = 30
		light.Brightness = 0.78
	end
end

local spawn = Instance.new("SpawnLocation")
spawn.Name = "Chase layout test spawn"
spawn.Neutral = true
spawn.Duration = 0
spawn.Size = Vector3.new(6, 1, 6)
spawn.Anchored = true
spawn.Transparency = 1
spawn.CanCollide = false
spawn.CFrame = CFrame.lookAt(origin + Vector3.new(0, 1, -72), origin + Vector3.new(0, 1, 0))
spawn.Parent = model
model.Parent = workspace

local priorSpawn = workspace:FindFirstChildOfClass("SpawnLocation")
if priorSpawn then
	priorSpawn.Enabled = false
end

return {layout = versionName, width = 108, depth = 120, markers = #slots:GetChildren()}
