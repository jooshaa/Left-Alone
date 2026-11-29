-- Run after the chase blockout and attic in the local test place.
local layout = workspace:FindFirstChild("LeftAloneChaseLayoutV2")
assert(game.PlaceId == 0 and layout and layout:FindFirstChild("Attic"), "Expected the local chase layout with attic")
assert(not layout:FindFirstChild("HidingSpots"), "Shortcuts and hiding spots are already installed")
local originX = 260
local edits = {}

-- Two new cross-connections per side on each of the two main floors.
for _, wall in layout.Architecture:GetChildren() do
	if wall:IsA("Part") and (wall.Name == "West rooms" or wall.Name == "East rooms") then
		local first = wall.Position.Z - wall.Size.Z / 2
		local last = wall.Position.Z + wall.Size.Z / 2
		for _, gap in {{-50, -40}, {40, 50}} do
			if first < gap[1] and last > gap[2] then
				table.insert(edits, {wall, first, gap[1], gap[2], last})
			end
		end
	end
end
assert(#edits == 8, "Expected eight independent wall sections")

local function resizeWall(wall, lower, upper)
	wall.Size = Vector3.new(wall.Size.X, wall.Size.Y, upper - lower)
	wall.Position = Vector3.new(wall.Position.X, wall.Position.Y, (lower + upper) / 2)
end
for _, edit in edits do
	local wall, first, near, far, last = table.unpack(edit)
	local continuation = wall:Clone()
	resizeWall(continuation, far, last)
	resizeWall(wall, first, near)
	continuation.Parent = wall.Parent
end

local hidingSpots = Instance.new("Folder")
hidingSpots.Name = "HidingSpots"
local function cover(parent, name, x, floor, z, width, depth)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanTouch = false
	p.Size = Vector3.new(width, 6.5, depth)
	p.Position = Vector3.new(originX + x, floor + 3.25, z)
	p.Color = Color3.fromRGB(111, 77, 61)
	p.Material = Enum.Material.Wood
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
end

-- An L-shaped piece of furniture hides the player from a corridor and leaves
-- the back and one side open. These are ordinary physical cover pieces.
for _, spot in {
	{"Entry bench alcove", -35, 0.5, -43, 1, 1},
	{"Living room bookcase", 35, 0.5, -43, -1, 1},
	{"Kitchen pantry shelf", -35, 0.5, 43, 1, -1},
	{"Dining room cabinet", 35, 0.5, 43, -1, -1},
	{"West bedroom wardrobe", -35, 14, -43, 1, 1},
	{"East bedroom wardrobe", 35, 14, -43, -1, 1},
	{"Upstairs linen shelves", -35, 14, 43, 1, -1},
	{"Library bookshelf", 35, 14, 43, -1, -1},
	{"Attic decorations shelf", -20, 27.5, -32, 1, 1},
	{"Attic hobby shelves", 20, 27.5, 32, -1, -1},
} do
	local label, x, floor, z, side, front = table.unpack(spot)
	local group = Instance.new("Model")
	group.Name = label
	cover(group, "Long screen", x, floor, z, 8, 1)
	cover(group, "Return screen", x - side * 3.5, floor, z + front * 2.75, 1, 4.5)
	group.Parent = hidingSpots
end

hidingSpots.Parent = layout
return {newPassages = #edits, hidingSpots = #hidingSpots:GetChildren()}
