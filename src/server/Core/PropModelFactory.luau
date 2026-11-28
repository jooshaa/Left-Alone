-- ServerScriptService/Core/PropModelFactory
-- Клонирует реальные PBR Blender 3D-модели (из LeftAlone_ShopProps_v1 и LeftAlone_ShopPack_v2)
-- как в руку игрока (Tool с WeldConstraint и удобным хватом), так и на слот ловушки в доме!

local ServerStorage = game:GetService("ServerStorage")

local PropModelFactory = {}

local STYLE_MAP = {
	-- Pack v1
	Prop_PaintCan_Mesh  = { Color3.fromRGB(190, 198, 208), Enum.Material.Metal },
	Prop_PaintCan_Mesh2 = { Color3.fromRGB(220, 226, 232), Enum.Material.Metal },
	Prop_PaintCan_Mesh3 = { Color3.fromRGB(210, 36, 36),   Enum.Material.SmoothPlastic },
	Prop_PaintCan_Mesh4 = { Color3.fromRGB(242, 244, 248), Enum.Material.SmoothPlastic },
	Prop_PaintCan_Mesh5 = { Color3.fromRGB(228, 28, 28),   Enum.Material.Glass },
	Prop_PaintCan_Mesh6 = { Color3.fromRGB(130, 82, 46),   Enum.Material.Wood },
	Prop_MiniToys_Mesh  = { Color3.fromRGB(37, 99, 235),   Enum.Material.SmoothPlastic },
	Prop_MiniToys_Mesh2 = { Color3.fromRGB(220, 38, 38),   Enum.Material.SmoothPlastic },
	Prop_MiniToys_Mesh3 = { Color3.fromRGB(147, 197, 253), Enum.Material.Glass },
	Prop_MiniToys_Mesh4 = { Color3.fromRGB(28, 28, 32),    Enum.Material.Rubber },
	Prop_MiniToys_Mesh5 = { Color3.fromRGB(215, 222, 230), Enum.Material.Metal },
	Prop_MiniToys_Mesh6 = { Color3.fromRGB(34, 197, 94),   Enum.Material.Glass },
	Prop_MiniToys_Mesh7 = { Color3.fromRGB(250, 204, 21),  Enum.Material.Glass },
	Prop_FanFeathers_Mesh  = { Color3.fromRGB(45, 52, 64),    Enum.Material.Metal },
	Prop_FanFeathers_Mesh2 = { Color3.fromRGB(185, 194, 204), Enum.Material.Metal },
	Prop_FanFeathers_Mesh3 = { Color3.fromRGB(225, 230, 236), Enum.Material.Metal },
	Prop_FanFeathers_Mesh4 = { Color3.fromRGB(242, 240, 234), Enum.Material.Fabric },
	Prop_FanFeathers_Mesh5 = { Color3.fromRGB(250, 250, 252), Enum.Material.Fabric },
	Prop_MiniFirecrackers_Mesh  = { Color3.fromRGB(215, 38, 38),  Enum.Material.SmoothPlastic },
	Prop_MiniFirecrackers_Mesh2 = { Color3.fromRGB(245, 194, 22), Enum.Material.SmoothPlastic },
	Prop_MiniFirecrackers_Mesh3 = { Color3.fromRGB(28, 30, 36),   Enum.Material.Rubber },
	Prop_MiniFirecrackers_Mesh4 = { Color3.fromRGB(168, 118, 72), Enum.Material.Fabric },
	Prop_MiniFirecrackers_Mesh5 = { Color3.fromRGB(255, 212, 64), Enum.Material.Neon },
	Prop_SuperGlue_Mesh  = { Color3.fromRGB(245, 192, 18), Enum.Material.SmoothPlastic },
	Prop_SuperGlue_Mesh2 = { Color3.fromRGB(244, 246, 250),Enum.Material.SmoothPlastic },
	Prop_SuperGlue_Mesh3 = { Color3.fromRGB(215, 36, 36),  Enum.Material.SmoothPlastic },
	Prop_SuperGlue_Mesh4 = { Color3.fromRGB(230, 32, 32),  Enum.Material.SmoothPlastic },
	Prop_Nails_Mesh  = { Color3.fromRGB(166, 114, 66), Enum.Material.Cardboard },
	Prop_Nails_Mesh2 = { Color3.fromRGB(40, 44, 52),   Enum.Material.Metal },
	Prop_Nails_Mesh3 = { Color3.fromRGB(220, 226, 234),Enum.Material.Metal },
	Prop_Nails_Mesh4 = { Color3.fromRGB(178, 186, 196),Enum.Material.Metal },
	Prop_Crowbar_Mesh  = { Color3.fromRGB(198, 34, 34),   Enum.Material.Metal },
	Prop_Crowbar_Mesh2 = { Color3.fromRGB(195, 202, 212), Enum.Material.Metal },
	Prop_Crowbar_Mesh3 = { Color3.fromRGB(38, 44, 54),    Enum.Material.Metal },
	Prop_Screwdriver_Mesh  = { Color3.fromRGB(245, 190, 18),  Enum.Material.SmoothPlastic },
	Prop_Screwdriver_Mesh2 = { Color3.fromRGB(28, 30, 36),    Enum.Material.Rubber },
	Prop_Screwdriver_Mesh3 = { Color3.fromRGB(224, 230, 238), Enum.Material.Metal },
	Prop_Screwdriver_Mesh4 = { Color3.fromRGB(178, 186, 196), Enum.Material.Metal },
	Prop_Bandage_Mesh  = { Color3.fromRGB(244, 246, 250), Enum.Material.SmoothPlastic },
	Prop_Bandage_Mesh2 = { Color3.fromRGB(218, 34, 34),   Enum.Material.SmoothPlastic },
	Prop_Bandage_Mesh3 = { Color3.fromRGB(240, 238, 232), Enum.Material.Fabric },
	Prop_Bandage_Mesh4 = { Color3.fromRGB(160, 114, 72),  Enum.Material.Cardboard },
	Prop_HardHat_Mesh  = { Color3.fromRGB(246, 194, 18), Enum.Material.SmoothPlastic },
	Prop_HardHat_Mesh2 = { Color3.fromRGB(30, 32, 38),   Enum.Material.Rubber },
	-- Pack v2
	Prop_IceStairs_Mesh  = { Color3.fromRGB(148, 218, 252), Enum.Material.Ice },
	Prop_DoorTorch_Mesh  = { Color3.fromRGB(37, 99, 235),   Enum.Material.Metal },
	Prop_DoorTorch_Mesh2 = { Color3.fromRGB(205, 152, 56),  Enum.Material.Metal },
	Prop_DoorTorch_Mesh3 = { Color3.fromRGB(26, 28, 32),    Enum.Material.Rubber },
	Prop_DoorTorch_Mesh4 = { Color3.fromRGB(195, 204, 214), Enum.Material.Metal },
	Prop_SpringGlove_Mesh  = { Color3.fromRGB(36, 42, 52),    Enum.Material.Metal },
	Prop_SpringGlove_Mesh2 = { Color3.fromRGB(202, 210, 220), Enum.Material.Metal },
	Prop_SpringGlove_Mesh3 = { Color3.fromRGB(242, 244, 248), Enum.Material.Fabric },
	Prop_SpringGlove_Mesh4 = { Color3.fromRGB(215, 34, 34),   Enum.Material.SmoothPlastic },
	Prop_FallingIron_Mesh  = { Color3.fromRGB(200, 208, 218), Enum.Material.Metal },
	Prop_FallingIron_Mesh2 = { Color3.fromRGB(38, 42, 50),    Enum.Material.Metal },
	Prop_FallingIron_Mesh3 = { Color3.fromRGB(136, 86, 48),   Enum.Material.Wood },
	Prop_SpikedBoots_Mesh  = { Color3.fromRGB(24, 26, 30),    Enum.Material.Rubber },
	Prop_SpikedBoots_Mesh2 = { Color3.fromRGB(92, 58, 34),    Enum.Material.Leather },
	Prop_SpikedBoots_Mesh3 = { Color3.fromRGB(210, 218, 228), Enum.Material.Metal },
	Prop_FireExtinguisher_Mesh  = { Color3.fromRGB(215, 34, 34),   Enum.Material.Metal },
	Prop_FireExtinguisher_Mesh2 = { Color3.fromRGB(244, 246, 250), Enum.Material.SmoothPlastic },
	Prop_FireExtinguisher_Mesh3 = { Color3.fromRGB(205, 152, 56),  Enum.Material.Metal },
	Prop_FireExtinguisher_Mesh4 = { Color3.fromRGB(34, 38, 46),    Enum.Material.Metal },
	Prop_FireExtinguisher_Mesh5 = { Color3.fromRGB(22, 24, 28),    Enum.Material.Rubber },
	Prop_SmokeBomb_Mesh  = { Color3.fromRGB(40, 44, 52),    Enum.Material.Metal },
	Prop_SmokeBomb_Mesh2 = { Color3.fromRGB(124, 58, 237),  Enum.Material.SmoothPlastic },
	Prop_SmokeBomb_Mesh3 = { Color3.fromRGB(196, 204, 214), Enum.Material.Metal },
	Prop_SmokeBomb_Mesh4 = { Color3.fromRGB(242, 190, 32),  Enum.Material.Metal },
	Prop_GrappleHook_Mesh  = { Color3.fromRGB(168, 134, 84),  Enum.Material.Fabric },
	Prop_GrappleHook_Mesh2 = { Color3.fromRGB(40, 44, 52),    Enum.Material.Metal },
	Prop_GrappleHook_Mesh3 = { Color3.fromRGB(206, 214, 224), Enum.Material.Metal },
}

local HAND_TUNING = {
	PaintCan         = { scale = 2.0, rot = Vector3.new(0, 0, 0),    mode = "hang",  extra = Vector3.new(0, -0.35, -0.25) },
	MiniToys         = { scale = 1.9, rot = Vector3.new(0, 90, 0),   mode = "carry", extra = Vector3.new(0, 0.15, -0.35) },
	FanFeathers      = { scale = 1.7, rot = Vector3.new(0, 180, 0),  mode = "carry", extra = Vector3.new(0, 0.2, -0.45) },
	MiniFirecrackers = { scale = 2.1, rot = Vector3.new(0, 0, 0),    mode = "carry", extra = Vector3.new(0, 0.15, -0.35) },
	SuperGlue        = { scale = 2.1, rot = Vector3.new(0, 0, 0),    mode = "carry", extra = Vector3.new(0, 0.15, -0.3) },
	Nails            = { scale = 1.9, rot = Vector3.new(0, 0, 0),    mode = "carry", extra = Vector3.new(0, 0.15, -0.35) },
	IceStairs        = { scale = 1.8, rot = Vector3.new(0, 0, 0),    mode = "carry", extra = Vector3.new(0, 0.15, -0.4) },
	DoorTorch        = { scale = 2.1, rot = Vector3.new(0, -90, 0),  mode = "carry", extra = Vector3.new(0, 0.15, -0.35) },
	SpringGlove      = { scale = 2.0, rot = Vector3.new(0, 90, 0),   mode = "carry", extra = Vector3.new(0, 0.1, -0.45) },
	FallingIron      = { scale = 2.0, rot = Vector3.new(0, 90, 0),   mode = "carry", extra = Vector3.new(0, 0.1, -0.35) },
	Crowbar          = { scale = 2.3, rot = Vector3.new(0, 90, 0),   mode = "grip",  extra = Vector3.new(0, 0.3, -0.55) },
	Screwdriver      = { scale = 2.2, rot = Vector3.new(0, 90, 0),   mode = "grip",  extra = Vector3.new(0, 0.1, -0.55) },
	Bandage          = { scale = 1.9, rot = Vector3.new(0, 0, 0),    mode = "carry", extra = Vector3.new(0, 0.15, -0.35) },
	HardHat          = { scale = 2.0, rot = Vector3.new(0, 180, 0),  mode = "carry", extra = Vector3.new(0, 0.15, -0.4) },
	SpikedBoots      = { scale = 1.8, rot = Vector3.new(0, 180, 0),  mode = "carry", extra = Vector3.new(0, 0.18, -0.42) },
	FireExtinguisher = { scale = 2.0, rot = Vector3.new(0, 90, 0),   mode = "carry", extra = Vector3.new(0, 0.15, -0.38) },
	SmokeBomb        = { scale = 2.2, rot = Vector3.new(0, 0, 0),    mode = "carry", extra = Vector3.new(0, 0.15, -0.3) },
	GrappleHook      = { scale = 2.0, rot = Vector3.new(0, 0, 0),    mode = "carry", extra = Vector3.new(0, 0.15, -0.4) },
}

local function findSourceModel(itemId: string): Model?
	local modelName = "Prop_" .. itemId
	local pkg2 = ServerStorage:FindFirstChild("LeftAlone_ShopPack_v2")
	local pkg1 = ServerStorage:FindFirstChild("LeftAlone_ShopProps_v1")
	local src = (pkg2 and pkg2:FindFirstChild(modelName)) or (pkg1 and pkg1:FindFirstChild(modelName))
	if src and src:IsA("Model") then return src end
	return nil
end

local function styleMeshes(model: Model, anchored: boolean)
	for _, d in ipairs(model:GetDescendants()) do
		if d:IsA("BasePart") then
			d.Anchored = anchored
			d.CanCollide = false
			d.CanTouch = false
			d.CanQuery = false
			d.CastShadow = false
			d.Massless = not anchored
			if d:IsA("MeshPart") then
				local st = STYLE_MAP[d.Name]
				if st then
					d.Color = st[1]
					d.Material = st[2]
				end
			end
		end
	end
end

function PropModelFactory.AttachBlenderVisualToTool(tool: Tool, itemId: string, fallbackColor: Color3?): BasePart
	local handle = Instance.new("Part")
	handle.Name = "Handle"
	handle.Size = Vector3.new(0.45, 0.45, 0.45)
	handle.CanCollide = false
	handle.CanTouch = false
	handle.CanQuery = false
	handle.CastShadow = false
	handle.Massless = true
	handle.Parent = tool

	local src = findSourceModel(itemId)
	if not src then
		handle.Size = Vector3.new(1.0, 1.0, 1.0)
		handle.Color = fallbackColor or Color3.fromRGB(200, 200, 200)
		handle.Material = Enum.Material.SmoothPlastic
		return handle
	end

	handle.Transparency = 1
	local tune = HAND_TUNING[itemId] or { scale = 2.0, rot = Vector3.new(0, 0, 0), mode = "carry", extra = Vector3.new(0, 0.15, -0.35) }
	local clone = src:Clone()
	clone.Name = "VisualModel"
	styleMeshes(clone, false)
	clone:ScaleTo(tune.scale)

	local rotCF = CFrame.Angles(math.rad(tune.rot.X), math.rad(tune.rot.Y), math.rad(tune.rot.Z))
	clone:PivotTo(handle.CFrame * rotCF)
	local cf, size = clone:GetBoundingBox()

	local targetLocalPos
	if tune.mode == "hang" then
		targetLocalPos = Vector3.new(tune.extra.X, -size.Y * 0.42 + tune.extra.Y, tune.extra.Z)
	elseif tune.mode == "grip" then
		targetLocalPos = Vector3.new(tune.extra.X, tune.extra.Y, -size.Z * 0.25 + tune.extra.Z)
	else
		targetLocalPos = Vector3.new(tune.extra.X, size.Y * 0.45 + tune.extra.Y, -size.Z * 0.35 + tune.extra.Z)
	end

	local targetWorldPos = handle.CFrame:PointToWorldSpace(targetLocalPos)
	clone:PivotTo(clone:GetPivot() + (targetWorldPos - cf.Position))

	for _, d in ipairs(clone:GetDescendants()) do
		if d:IsA("BasePart") then
			local weld = Instance.new("WeldConstraint")
			weld.Part0 = handle
			weld.Part1 = d
			weld.Parent = d
		end
	end

	clone.Parent = tool
	return handle
end

-- Индивидуальные настройки каждой ловушки при установке в доме:
-- масштаб, высота над полом, поворот и фирменные детали (лужа клея, корка льда, пламя горелки, стойка перчатки, верёвка).
local PLACED_TUNING = {
	FanFeathers      = { scale = 5.4, yLift = 0.05, rotY = 180, accent = "FanBreeze" },
	MiniToys         = { scale = 1.65, yLift = 0.04, rotY = 0,  accent = nil },
	Nails            = { scale = 2.0, yLift = 0.04, rotY = 0,   accent = nil },
	SuperGlue        = { scale = 2.2, yLift = 0.05, rotY = 0,   accent = "GluePuddle" },
	MiniFirecrackers = { scale = 2.4, yLift = 0.05, rotY = 0,   accent = "SparkFuse" },
	IceStairs        = { scale = 3.2, yLift = 0.04, rotY = 0,   accent = "IceSheet" },
	DoorTorch        = { scale = 3.1, yLift = 2.2,  rotY = -90, accent = "TorchFlame" },
	SpringGlove      = { scale = 3.3, yLift = 1.6,  rotY = 90,  accent = "SpringStand" },
	PaintCan         = { scale = 3.1, yLift = 5.4,  rotY = 0,   accent = "OverheadRope" },
	FallingIron      = { scale = 3.2, yLift = 5.6,  rotY = 90,  accent = "OverheadRope" },
}

local function addPlacedAccent(parentModel: Model, accent: string?, surfaceCF: CFrame, targetCenter: Vector3, meshSize: Vector3)
	if not accent then return end
	if accent == "OverheadRope" then
		local rope = Instance.new("Part")
		rope.Name = "TrapRope"
		rope.Size = Vector3.new(0.14, 8.0, 0.14)
		rope.Position = targetCenter + Vector3.new(0, meshSize.Y * 0.5 + 3.8, 0)
		rope.Color = Color3.fromRGB(168, 134, 84)
		rope.Material = Enum.Material.Fabric
		rope.Anchored = true; rope.CanCollide = false; rope.CanQuery = false; rope.CastShadow = false
		rope.Parent = parentModel
	elseif accent == "GluePuddle" then
		local puddle = Instance.new("Part")
		puddle.Name = "GluePuddle"
		puddle.Shape = Enum.PartType.Cylinder
		puddle.Size = Vector3.new(0.08, 4.6, 4.6)
		puddle.CFrame = surfaceCF * CFrame.new(0, 0.04, 0) * CFrame.Angles(0, 0, math.rad(90))
		puddle.Color = Color3.fromRGB(245, 224, 120)
		puddle.Material = Enum.Material.Glass
		puddle.Transparency = 0.35
		puddle.Anchored = true; puddle.CanCollide = false; puddle.CanQuery = false; puddle.CastShadow = false
		puddle.Parent = parentModel
	elseif accent == "IceSheet" then
		local ice = Instance.new("Part")
		ice.Name = "IceSheet"
		ice.Size = Vector3.new(5.2, 0.10, 5.2)
		ice.CFrame = surfaceCF * CFrame.new(0, 0.05, 0)
		ice.Color = Color3.fromRGB(168, 226, 255)
		ice.Material = Enum.Material.Ice
		ice.Transparency = 0.32
		ice.Anchored = true; ice.CanCollide = false; ice.CanQuery = false; ice.CastShadow = false
		ice.Parent = parentModel
	elseif accent == "TorchFlame" then
		local flame = Instance.new("Part")
		flame.Name = "TorchFlame"
		flame.Shape = Enum.PartType.Ball
		flame.Size = Vector3.new(0.55, 0.55, 0.55)
		flame.CFrame = surfaceCF * CFrame.new(0, 2.75, -0.9)
		flame.Color = Color3.fromRGB(80, 185, 255)
		flame.Material = Enum.Material.Neon
		flame.Anchored = true; flame.CanCollide = false; flame.CanQuery = false; flame.CastShadow = false
		flame.Parent = parentModel
	elseif accent == "SpringStand" then
		local stand = Instance.new("Part")
		stand.Name = "SpringStand"
		stand.Size = Vector3.new(0.35, 1.8, 0.35)
		stand.CFrame = surfaceCF * CFrame.new(0, 0.9, 0.4)
		stand.Color = Color3.fromRGB(54, 58, 66)
		stand.Material = Enum.Material.Metal
		stand.Anchored = true; stand.CanCollide = false; stand.CanQuery = false; stand.CastShadow = false
		stand.Parent = parentModel
	end
end

function PropModelFactory.SpawnPlacedTrapAtCFrame(surfaceCF: CFrame, trapId: string, parentModel: Model): BasePart
	local tune = PLACED_TUNING[trapId] or { scale = 2.8, yLift = 0.05, rotY = 0, accent = nil }

	local anchor = Instance.new("Part")
	anchor.Name = "Visual"
	anchor.Size = Vector3.new(1.2, 1.2, 1.2)
	anchor.Anchored = true
	anchor.CanCollide = false
	anchor.CanTouch = false
	anchor.CanQuery = false
	anchor.CastShadow = false
	anchor.CFrame = surfaceCF * CFrame.new(0, tune.yLift + 0.6, 0)
	anchor.Parent = parentModel

	local src = findSourceModel(trapId)
	if not src then
		anchor.Transparency = 0
		return anchor
	end

	anchor.Transparency = 1
	local clone = src:Clone()
	clone.Name = "TrapMesh"
	styleMeshes(clone, true)
	clone:ScaleTo(tune.scale)

	local _, yaw, _ = surfaceCF:ToEulerAnglesYXZ()
	clone:PivotTo(CFrame.new(surfaceCF.Position) * CFrame.Angles(0, yaw + math.rad(tune.rotY), 0))
	local cf, size = clone:GetBoundingBox()
	local targetCenter = Vector3.new(
		surfaceCF.Position.X,
		surfaceCF.Position.Y + tune.yLift + (size.Y * 0.5),
		surfaceCF.Position.Z
	)
	clone:PivotTo(clone:GetPivot() + (targetCenter - cf.Position))
	clone.Parent = parentModel

	addPlacedAccent(parentModel, tune.accent, surfaceCF, targetCenter, size)
	return anchor
end

function PropModelFactory.SpawnPlacedTrapVisual(slot: BasePart, trapId: string, parentModel: Model): BasePart
	local surfaceCF = CFrame.new(slot.Position.X, slot.Position.Y + slot.Size.Y * 0.5, slot.Position.Z) * (slot.CFrame - slot.CFrame.Position)
	return PropModelFactory.SpawnPlacedTrapAtCFrame(surfaceCF, trapId, parentModel)
end

return PropModelFactory
