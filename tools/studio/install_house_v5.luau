-- Run once in Left Alone's Edit DataModel after transferring the 354 meshes
-- to ServerStorage.LeftAloneHouseV5Staging["House visuals"] at source origin.
local layout = ...
assert(game.PlaceId == 110357968543226 and not game:GetService("RunService"):IsRunning(),
    "Open Left Alone in Edit mode")

local storage = game:GetService("ServerStorage")
local history = game:GetService("ChangeHistoryService")
local map = workspace:WaitForChild("Map")
local zones, spawns, oldSlots = map.Zones, map.Spawns, map.TrapSlots
local legacyName = "LeftAloneHouseBeforeV5"
assert(not storage:FindFirstChild(legacyName), "A house migration is already archived")
local staging = storage:WaitForChild("LeftAloneHouseV5Staging")
assert(#staging["House visuals"]:GetChildren() == 354, "The v5 mesh transfer is incomplete")
assert(not staging:FindFirstChild("Collision"), "The v5 collision is already staged")
local yard, oldAttic = zones.Zone1_Yard, zones.Zone4_AtticAndTreehouse
local oldHouse = map.McCallisterHouse
local origin = Vector3.new(0, 1.65, -22)

local retainedYard = {
    LobbyGazeboDecor = true, LobbyPlatform = true, SnowGround = true,
    ThiefVan = true, VanStreetGlow = true,
}
local spawnTargets = {
    {spawns.DefenderSpawn, Vector3.new(0, .6, 30), Vector3.new(0, 0, -1)},
    {spawns.EntrySpawns.FrontDoor, Vector3.new(0, .45, 69), Vector3.new(0, 0, -1)},
    {spawns.EntrySpawns.Garage, Vector3.new(-69, .6, 25), Vector3.new(1, 0, 0)},
    {spawns.EntrySpawns.Basement, Vector3.new(63, .45, -17), Vector3.new(-1, 0, 0)},
    {spawns.EntrySpawns.Chimney, Vector3.new(0, .45, -67), Vector3.new(0, 0, 1)},
}

local function vector(v)
    return Vector3.new(table.unpack(v))
end

local function part(parent, name, cf, size, collidable)
    local p = Instance.new("Part")
    p.Name, p.CFrame, p.Size = name, cf, size
    p.Anchored, p.Transparency, p.CastShadow = true, 1, false
    p.CanCollide, p.CanTouch = collidable, false
    p.CanQuery = collidable
    p.Parent = parent
    return p
end

local collision = Instance.new("Folder")
collision.Name = "Collision"
for _, row in layout.boxes do
    local name, center, size, yaw = table.unpack(row)
    part(collision, name, CFrame.new(vector(center)) * CFrame.Angles(0, yaw, 0), vector(size), true)
end
for _, row in layout.ramps do
    local name, start, finish, width = table.unpack(row)
    local a,b = vector(start),vector(finish)
    local cf = CFrame.lookAt(a:Lerp(b, .5), b)
    local length = (b-a).Magnitude
    part(collision, name, cf * CFrame.new(0,-.25,0), Vector3.new(width,.5,length+.04), true)
    for _, side in {-1,1} do
        part(collision, name .. " rail", cf * CFrame.new(side*(width/2+.16),1.35,0),
            Vector3.new(.26,2.7,length), true)
    end
end

local lights = Instance.new("Folder")
lights.Name = "House lights"
for _, row in layout.lamps do
    local name, center, brightness = table.unpack(row)
    local fixture = part(lights, name, CFrame.new(vector(center)), Vector3.one*.2, false)
    local light = Instance.new("PointLight")
    light.Color, light.Range, light.Brightness = Color3.fromRGB(255,195,135), 20, brightness
    light.Parent = fixture
end

local slots = Instance.new("Folder")
slots.Name = "TrapSlots"
local function addSlot(name, slotType, zone, cf, size)
    local marker = part(slots, name, cf, size, false)
    marker.CanQuery = true
    marker:SetAttribute("SlotType", slotType)
    marker:SetAttribute("Zone", zone)
    marker:SetAttribute("Label", name)
    marker:SetAttribute("Occupied", false)
    marker:SetAttribute("TrapId", "")
end
local floors = {
    {"Floor1", .59, {{0,48},{0,29},{0,15},{0,-3},{0,-32},{-40,44},{-44,28},{-39,9},
        {39,44},{38,28},{38,4},{-39,-22},{35,-19},{-70,22}}},
    {"Floor2", 14.09, {{-40,36},{40,36},{-17,5},{17,5},{0,22},{0,-3},{-39,-18},{-39,-39},
        {-12,-18},{-13,-39},{13,-17},{18,-36},{40,-18},{44,-37},{61,4}}},
    {"Attic", 27.59, {{0,33},{0,6},{0,-26},{-23,17},{23,17},{-23,-21},{23,-21}}},
    {"Yard", .23, {{0,71},{61,-20},{0,-70}}},
}
for _, level in floors do
    local zone, y, positions = table.unpack(level)
    for index, p in positions do
        addSlot(zone.." floor "..index, "Floor", zone, CFrame.new(p[1],y,p[2]), Vector3.new(4,.18,4))
    end
end
local doors = {
    {"Front entrance","Floor1",0,.59,60,0},{"Garden doors","Floor1",0,.59,-60,0},
    {"Service door","Floor1",54,.59,-17,math.pi/2},{"Workshop door","Floor1",-54,.59,27,math.pi/2},
    {"Mudroom arch","Floor1",-28,.59,32,math.pi/2},{"Living room arch","Floor1",28,.59,33,math.pi/2},
    {"Kitchen arch","Floor1",-33,.59,-9,0},{"Dining arch","Floor1",33,.59,-9,0},
    {"Blue bedroom","Floor2",-40,14.09,-8,0},{"Green bedroom","Floor2",-14,14.09,-8,0},
    {"Playroom","Floor2",14,14.09,-8,0},{"Library","Floor2",40,14.09,-8,0},
    {"Garden balcony","Floor2",54,14.09,-1,math.pi/2},
    {"West attic storage","Attic",-16,27.59,-24,math.pi/2},
    {"East attic storage","Attic",16,27.59,-24,math.pi/2},
}
for _, row in doors do
    local name,zone,x,y,z,yaw = table.unpack(row)
    addSlot(name, "Door", zone, CFrame.new(x,y,z)*CFrame.Angles(0,yaw,0), Vector3.new(5,.18,2.5))
end
for _, row in layout.ramps do
    local name, start, finish = table.unpack(row)
    local a,b = vector(start),vector(finish)
    for index, fraction in {.32,.68} do
        local point = a:Lerp(b, fraction)
        addSlot(name.." "..index, "Stairs", name:find("loft") and "Attic" or "Floor1",
            CFrame.lookAt(point,b) * CFrame.new(0,.09,0), Vector3.new(5,.18,3.5))
    end
end
for _, row in {{0,12.9,33,"Floor1"},{0,12.9,4,"Floor1"},{-36,12.9,24,"Floor1"},
    {38,12.9,29,"Floor1"},{0,26.4,29,"Floor2"},{-38,26.4,-20,"Floor2"},
    {39,26.4,-22,"Floor2"},{0,26.4,-15,"Floor2"}} do
    local x,y,z,zone = table.unpack(row)
    addSlot(zone.." ceiling "..x.."_"..z, "Ceiling", zone, CFrame.new(x,y,z), Vector3.new(4,.18,4))
end

local newAttic = Instance.new("Folder")
newAttic.Name = oldAttic.Name
-- Keep the round manager's established escape trigger path. The new physical
-- goal is an accessible rear yard refuge reached from the house or balcony.
local goal = part(newAttic, "ZiplineGoal", CFrame.new(origin+Vector3.new(25,2,-90)), Vector3.new(12,4,10), false)
goal.CanTouch = true
local sign = Instance.new("BillboardGui")
sign.Name, sign.Size, sign.StudsOffset = "Escape marker", UDim2.fromOffset(160,32), Vector3.new(0,2.6,0)
sign.MaxDistance = 65
sign.Parent = goal
local textLabel = Instance.new("TextLabel")
textLabel.Size, textLabel.BackgroundTransparency = UDim2.fromScale(1,1), 1
textLabel.Text, textLabel.TextColor3 = "УКРЫТИЕ", Color3.fromRGB(214,255,221)
textLabel.TextScaled, textLabel.Font = true, Enum.Font.GothamBold
textLabel.Parent = sign

local archive = Instance.new("Folder")
archive.Name = legacyName
local yardBackup = Instance.new("Folder")
yardBackup.Name, yardBackup.Parent = yard.Name, archive
local spawnBackup = Instance.new("Folder")
spawnBackup.Name, spawnBackup.Parent = "Original spawn transforms", archive
for _, row in spawnTargets do
    local saved = Instance.new("CFrameValue")
    saved.Name, saved.Value, saved.Parent = row[1].Name, row[1].CFrame, spawnBackup
    saved:SetAttribute("Transparency", row[1].Transparency)
end

history:SetWaypoint("Before replacing the Left Alone house with v5")
for _, mesh in staging["House visuals"]:GetDescendants() do
    if mesh:IsA("MeshPart") and mesh.Name:find("House shell Hand-laid slate courses ", 1, true) == 1 then
        mesh.DoubleSided = true
    end
end
archive.Parent = storage
collision.Parent, lights.Parent, slots.Parent = staging, staging, staging
staging:PivotTo(CFrame.new(origin) * staging:GetPivot())
oldHouse.Parent, oldSlots.Parent, oldAttic.Parent = archive, archive, archive
for _, item in yard:GetChildren() do
    if not retainedYard[item.Name] then
        item.Parent = yardBackup
    end
end
for _, row in spawnTargets do
    local marker, pos, facing = table.unpack(row)
    marker.CFrame = CFrame.lookAt(origin+pos,origin+pos+facing)
    marker.Transparency = 1
end
local slotCount = #slots:GetChildren()
slots.Parent, newAttic.Parent = map, zones
staging.Name, staging.Parent = oldHouse.Name, map
staging:SetAttribute("HouseVersion", 5)
workspace.CurrentCamera.CFrame = CFrame.lookAt(origin+Vector3.new(39,27,112),origin+Vector3.new(-8,13,28))
history:SetWaypoint("Install v5 house and connect gameplay points")
return {house=staging:GetFullName(), previous=archive:GetFullName(), slots=slotCount,
    meshes=#staging["House visuals"]:GetChildren(), collisionParts=#collision:GetChildren()}
