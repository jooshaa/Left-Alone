-- Run in the Edit DataModel of the local test place, with the exported
-- layout table supplied as the first argument.
local layout = ...
local RunService = game:GetService("RunService")
local ChangeHistoryService = game:GetService("ChangeHistoryService")
assert(RunService:IsStudio() and not RunService:IsRunning() and game.PlaceId == 0,
    "Use a local Studio test place in Edit mode")

local function vector(values)
    return Vector3.new(table.unpack(values))
end

local function meshKey(name)
    return string.lower(name):gsub("[^a-z0-9]", "")
end

local stageName = "LeftAloneHolidayHouseV5Test"
assert(not workspace:FindFirstChild(stageName), "The v5 test house is already staged")
local imported
local meshes
local matches
for _, model in workspace:GetChildren() do
    if not model:IsA("Model") then
        continue
    end
    local parts = {}
    local byName = {}
    for _, item in model:GetDescendants() do
        if item:IsA("MeshPart") then
            table.insert(parts, item)
            for _, sourceName in {item.Name, item.Parent.Name} do
                local key = meshKey(sourceName)
                byName[key] = item
                byName[(key:gsub("node$", ""))] = item
                byName[(key:gsub("mesh$", ""))] = item
            end
        end
    end
    local paired = {}
    for name, center in layout.anchors do
        local part = byName[meshKey(name)]
        if part then
            table.insert(paired, {source = vector(center), part = part})
        end
    end
    if #paired >= 5 and #parts == 354 then
        assert(not imported, "More than one v5 house matched. Keep one import in the test place.")
        imported, meshes, matches = model, parts, paired
    end
end
if not imported then
    return "Waiting for the v5 house import with 354 mesh primitives."
end

local first, second, longest
longest = 0
for i, pair in matches do
    for j = i + 1, #matches do
        local other = matches[j]
        local delta = other.source - pair.source
        local distance = Vector3.new(delta.X, 0, delta.Z).Magnitude
        if distance > longest then
            first, second, longest = pair, other, distance
        end
    end
end
assert(longest > 30, "Could not establish a baseline from the v5 model")
local sourceDelta = second.source - first.source
local meshDelta = second.part.Position - first.part.Position
local scale = Vector3.new(meshDelta.X, 0, meshDelta.Z).Magnitude / longest
assert(scale >= .025 and scale <= 10, "The imported model has an unexpected scale")
local yaw = math.atan2(sourceDelta.Z, sourceDelta.X) - math.atan2(meshDelta.Z, meshDelta.X)
local rotation = CFrame.Angles(0, yaw, 0)
local originalOrigin = first.part.Position - rotation:VectorToWorldSpace(first.source * scale)
for _, pair in matches do
    local expected = originalOrigin + rotation:VectorToWorldSpace(pair.source * scale)
    assert((expected - pair.part.Position).Magnitude / scale < .85,
        "The import does not match the Blender deck orientation or scale")
end

-- Keep the earlier test models accessible, and move the entire v5 set to
-- the open area east of the blockout. Source x/y/z already use Roblox axes.
local origin = Vector3.new(620, .35, 0)
local stage = Instance.new("Model")
stage.Name = stageName
local collision = Instance.new("Folder")
collision.Name = "Collision"
collision.Parent = stage
local lights = Instance.new("Folder")
lights.Name = "Playtest lights"
lights.Parent = stage

local function proxy(name, cf, size)
    local part = Instance.new("Part")
    part.Name = name
    part.Size = size
    part.CFrame = cf
    part.Transparency = 1
    part.Anchored = true
    part.CastShadow = false
    part.CanTouch = false
    part.Parent = collision
    return part
end

for _, row in layout.boxes do
    local name, p, size, angle = table.unpack(row)
    proxy(name, CFrame.new(origin + vector(p)) * CFrame.Angles(0, angle, 0), vector(size))
end
for _, row in layout.ramps do
    local name, start, finish, width = table.unpack(row)
    local a, b = origin + vector(start), origin + vector(finish)
    local mid = a:Lerp(b, .5)
    local cf = CFrame.lookAt(mid, b)
    proxy(name, cf * CFrame.new(0, -.25, 0), Vector3.new(width, .5, (b - a).Magnitude + .04))
    for _, side in {-1, 1} do
        proxy(name .. " rail", cf * CFrame.new(side * (width / 2 + .16), 1.35, 0),
            Vector3.new(.26, 2.7, (b - a).Magnitude))
    end
end
for _, row in layout.lamps do
    local name, p, brightness = table.unpack(row)
    local fixture = Instance.new("Part")
    fixture.Name = name
    fixture.Size = Vector3.one * .2
    fixture.Position = origin + vector(p)
    fixture.Anchored = true
    fixture.Transparency = 1
    fixture.CanCollide = false
    fixture.CanQuery = false
    fixture.CanTouch = false
    fixture.CastShadow = false
    local light = Instance.new("PointLight")
    light.Color = Color3.fromRGB(255, 195, 135)
    light.Range = 20
    light.Brightness = brightness
    light.Parent = fixture
    fixture.Parent = lights
end

local spawn = Instance.new("SpawnLocation")
spawn.Name = "V5 walkthrough start"
spawn.Size = Vector3.new(5, .5, 5)
spawn.CFrame = CFrame.lookAt(origin + Vector3.new(0, .42, 84), origin + Vector3.new(0, .42, 60))
spawn.Transparency = 1
spawn.CanCollide = false
spawn.CanTouch = false
spawn.Anchored = true
spawn.Duration = 0
spawn.Parent = stage

ChangeHistoryService:SetWaypoint("Before staging v5 house walkthrough")
local priorPivot = imported:GetPivot()
local neutralPivot = CFrame.new(origin)
    * rotation:Inverse()
    * CFrame.new((priorPivot.Position - originalOrigin) / scale)
    * priorPivot.Rotation
imported:ScaleTo(imported:GetScale() / scale)
imported:PivotTo(neutralPivot)
for _, part in meshes do
    part.Anchored = true
    part.CanCollide = false
    part.CanTouch = false
    part.CanQuery = false
    if part.Size.Magnitude < 5 or meshKey(part.Parent.Name):find("holidaydecoration", 1, true) then
        part.CastShadow = false
    end
end
for _, spawnInPlace in workspace:GetDescendants() do
    if spawnInPlace:IsA("SpawnLocation") then
        spawnInPlace.Enabled = false
    end
end
imported.Name = "House visuals"
imported.Parent = stage
stage.Parent = workspace
workspace.CurrentCamera.CFrame = CFrame.lookAt(origin + Vector3.new(31, 31, 115), origin + Vector3.new(-8, 13, 0))
ChangeHistoryService:SetWaypoint("Stage playable v5 holiday house")
return {meshCount = #meshes, matchedLandmarks = #matches, scaleCorrection = 1 / scale,
    collisionParts = #collision:GetChildren(), lights = #lights:GetChildren(), origin = tostring(origin)}
