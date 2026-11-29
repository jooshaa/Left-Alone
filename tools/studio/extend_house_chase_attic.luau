-- Add the playable attic to a fresh v2 blockout in the local test place.
local model = workspace:FindFirstChild("LeftAloneChaseLayoutV2")
assert(game.PlaceId == 0 and model and model:FindFirstChild("Architecture"), "Expected the local chase layout")
assert(not model:FindFirstChild("Attic"), "The attic is already installed")
local origin = Vector3.new(260, 0, 0)
local attic = Instance.new("Folder")
attic.Name = "Attic"
local wood = Color3.fromRGB(112, 84, 66)
local plaster = Color3.fromRGB(159, 137, 114)
local brick = Color3.fromRGB(149, 71, 61)
local rail = Color3.fromRGB(63, 113, 150)

local function part(name, position, size, color)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanTouch = false
	p.Size = size
	p.Position = origin + position
	p.Color = color
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = attic
	return p
end

local function stairs(label, x, fromZ, toZ)
	local bottom = origin + Vector3.new(x, 14, fromZ)
	local top = origin + Vector3.new(x, 27.5, toZ)
	local center = (bottom + top) / 2
	local frame = CFrame.lookAt(center, top)
	local length = (top - bottom).Magnitude
	local ramp = part(label, Vector3.zero, Vector3.new(10, 0.5, length), rail)
	ramp.CFrame = frame * CFrame.new(0, -0.25, 0)
	for _, side in {-1, 1} do
		local barrier = part(label .. " rail", Vector3.zero, Vector3.new(0.35, 2.4, length), rail)
		barrier.CFrame = frame * CFrame.new(side * 4.825, 1.2, 0)
	end
end

part("Attic floor", Vector3.new(0, 27, 0), Vector3.new(76, 1, 96), wood)
part("West landing", Vector3.new(-45, 27, 5), Vector3.new(14, 1, 14), wood)
part("East landing", Vector3.new(45, 27, -5), Vector3.new(14, 1, 14), wood)
stairs("West attic staircase", -47, -39, -2)
stairs("East attic staircase", 47, 39, 2)

for _, z in {-48, 48} do
	part("Attic end wall", Vector3.new(0, 31.5, z), Vector3.new(77, 8, 1), brick)
end
for _, side in {-1, 1} do
	local openingStart = side == -1 and -2 or -12
	local openingEnd = side == -1 and 12 or 2
	for _, span in {{-47.5, openingStart}, {openingEnd, 47.5}} do
		part("Attic side wall", Vector3.new(side * 38, 31.5, (span[1]+span[2])/2),
			Vector3.new(1, 8, span[2]-span[1]), brick)
	end
	local landingCenter = side == -1 and 5 or -5
	part("Landing outside rail", Vector3.new(side * 51.75, 28.75, landingCenter),
		Vector3.new(0.35, 2.5, 14), rail)
	part("Landing end rail", Vector3.new(side * 44.75, 28.75, landingCenter-side*6.8),
		Vector3.new(13.65, 2.5, 0.35), rail)
	local capX = side * 40
	part("Landing short rail", Vector3.new(capX, 28.75, landingCenter+side*6.8),
		Vector3.new(3.5, 2.5, 0.35), rail)
end

-- Offset openings create two choices around the attic storage partitions.
for _, span in {{-37.5, -26, -17}, {-15, 12, -17}, {23, 37.5, -17},
	{-37.5, -22, 17}, {-11, 15, 17}, {26, 37.5, 17}} do
	part("Storage partition", Vector3.new((span[1]+span[2])/2, 31.5, span[3]),
		Vector3.new(span[2]-span[1], 8, 1), plaster)
end

local slots = Instance.new("Folder", attic)
slots.Name = "TrapSlotPreview"
for _, marker in {{"West landing", -40, 2}, {"East landing", 40, -2},
	{"Front storage", -20, -26}, {"Rear storage", 20, 26}, {"West aisle", -26, 9}, {"East aisle", 24, -9}} do
	local p = part("Attic slot " .. marker[1], Vector3.new(marker[2], 27.64, marker[3]),
		Vector3.new(3, 0.22, 3), Color3.fromRGB(230, 171, 67))
	p.CanCollide = false
	p.CanQuery = false
	p.Material = Enum.Material.Neon
	p.Parent = slots
end
for _, z in {-32, 0, 32} do
	local p = part("Attic light", Vector3.new(0, 34, z), Vector3.one, plaster)
	p.Transparency = 1
	p.CanCollide = false
	p.CanQuery = false
	local light = Instance.new("PointLight", p)
	light.Color = Color3.fromRGB(255, 217, 177)
	light.Brightness = 0.78
	light.Range = 30
end

-- Extend the front and rear walls over the outer half of the corner.
-- The perpendicular walls already end at the inner faces of these walls.
local corners = 0
for _, p in model.Architecture:GetChildren() do
	if p:IsA("BasePart") and p.Name:find("exterior") and p.Size.X > 1 and math.abs(p.Position.Z) == 60 then
		local left, right = p.Position.X - p.Size.X/2, p.Position.X + p.Size.X/2
		local extendLeft, extendRight = math.abs(left-206)<0.01, math.abs(right-314)<0.01
		if extendLeft or extendRight then
			left = extendLeft and 205.5 or left
			right = extendRight and 314.5 or right
			p.Size = Vector3.new(right-left, p.Size.Y, p.Size.Z)
			p.Position = Vector3.new((left+right)/2, p.Position.Y, p.Position.Z)
			corners += (extendLeft and 1 or 0) + (extendRight and 1 or 0)
		end
	end
end

-- Close the exposed half-stud band between the lower shell and the upstairs shell.
for _, p in model.Architecture:GetChildren() do
	if p:IsA("BasePart") and p.Name:find("exterior") and not p.Name:find("^Upper") then
		p.Size += Vector3.new(0, 0.5, 0)
		p.Position += Vector3.new(0, 0.25, 0)
	end
end

attic.Parent = model
return {corners = corners, atticWidth = 76, atticDepth = 96, atticSlots = #slots:GetChildren()}
